"""Independent native workers; serialize only IPC, never wait for another battle."""
import copy
import ctypes as C
from ctypes import wintypes as W
import json
import threading
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime
from engine import Halt,Runner,save_json
from winbridge import Backend,U
from native_bridge import NativeBridge
from daily_progress import DailyProgress
from daily_native import drop_retired_settings
from workflows import default_config,PARALLEL_TASKS,TASKS
from account_run_log import AccountRunLog
from market_potions import now_beijing
from group_tasks import GroupTasks, GROUP_TASKS, partition


def epoch_mismatch(error):
    detail=error.details if isinstance(error.details,dict) else {}
    return (error.code=='rotation_interrupted' and detail.get('expected_epoch')
            and detail.get('actual_epoch') and detail['expected_epoch']!=detail['actual_epoch'])


class BoundContext:
    parallel=True
    def __init__(self,coordinator,account):
        self.coordinator,self.account=coordinator,account
        self.name=coordinator.shared.name
        self.pid=W.DWORD();U.GetWindowThreadProcessId(account.target,C.byref(self.pid))
    def read(self):
        ctx=self.coordinator.shared.read()
        ctx.target=self.account.target;ctx.target_pid=self.pid.value
        ctx.path=self.account.path;ctx.name=self.account.name
        ctx.revision=self.coordinator.epoch;ctx.allowed=int(self.account.runnable)
        return ctx

class BoundBridge:
    def __init__(self,backend):
        self.backend=backend;self.coordinator=backend.shared.coordinator
        self.inner=NativeBridge(backend)
    def request(self,operation,check,payload=None):
        c=self.coordinator
        # One shared request mailbox, held only for a single request/reply.
        # Waiting, animations, battles and retries happen outside this lock.
        with c.lock:
            if c.escort_epoch_changed:
                raise Halt('账号操作已变化，原镖单交由课程表复核','account_epoch_changed')
            if c.broken:raise Halt('并行通道已停止，未继续发送','parallel_interrupted')
            # A failure before publishing anything belongs to this account only.
            check()
            if operation!='daily_stop':
                c.check()
                if time.monotonic()-c.checked_at>1:
                    try:c.route.snapshot()
                    except Halt as error:
                        if c.escort and epoch_mismatch(error):
                            c.escort_epoch_changed=True
                            raise Halt('账号操作已变化，原镖单交由课程表复核','account_epoch_changed') from error
                        c.broken=True;c.stop.set();raise
                    except Exception:
                        c.broken=True;c.stop.set();raise
                    c.checked_at=time.monotonic()
            try:return self.inner.request(operation,check,payload)
            except Exception:
                # An uncertain mailbox result must not be overwritten by a
                # different account. Stop all workers; never resend the action.
                c.broken=True;c.stop.set();raise
    def close(self):
        with self.coordinator.lock:self.inner.close()

class Coordinator:
    def __init__(self,shared,route,stop,check):
        self.shared,self.route,self.stop,self.check=shared,route,stop,check
        self.epoch=route.epoch;self.lock=threading.RLock();self.checked_at=0.;self.broken=False
        self.escort=False;self.escort_epoch_changed=False
        self.sealed_targets=set()
    def claim_sealed_target(self, target):
        with self.lock:
            if target in self.sealed_targets:return False
            self.sealed_targets.add(target)
            return True
    def snapshot(self):
        with self.lock:
            self.check()
            return self.route.snapshot()
    def backend(self,account,config):
        backend=Backend(BoundContext(self,account),config)
        backend.bridge_factory=BoundBridge
        return backend

def account_config(base,account,source_profile):
    config=copy.deepcopy(base)
    drop_retired_settings(config)
    if Path(account.path)!=Path(source_profile):
        try:local=json.loads((Path(account.path)/'automation/settings.json').read_text('utf8'))
        except (OSError,ValueError):local={}
        if not isinstance(local,dict):local={}
        fallback=default_config()
        for key in ('arena_teams','worship_teams','worship_field_teams','cat_bet','forge_kind','group_formations','guild_full_donation'):
            config[key]=local.get(key,fallback[key])
    config['_defer_exam']=False
    return config

def run_parallel(app,route,check):
    job=app.schedule_job
    monitor_war=bool(job and job.get('task')=='guild_war')
    chosen={k for k,v in app.active_config['tasks'].items() if v.get('enabled')}
    enabled_tasks=chosen
    if not chosen or not chosen<=PARALLEL_TASKS:raise Halt('该任务尚未接入并行执行','parallel_unsupported')
    batch=(job or {}).get('daily_batch',[])
    accounts=route.snapshot()
    opened_accounts=accounts
    single=bool(job and job.get('single_run'))
    if single and job.get('single_profile'):
        accounts=[a for a in accounts if Path(a.path)==Path(job['single_profile'])]
        if len(accounts)!=1:raise Halt('选中账号已关闭或发生变化','rotation_interrupted')
    if job and 'weekend_scroll_accounts' in job:
        allowed=set(job['weekend_scroll_accounts'])
        accounts=[a for a in accounts if a.id in allowed]
    if not accounts:raise Halt('没有已打开的账号','rotation_interrupted')
    from timetable import completed_slot
    already_done=[]
    todo=[]
    for account in accounts:
        receipt=None if batch or single else completed_slot(account.path,job)
        if receipt:already_done.append(dict(receipt,name=account.name))
        else:todo.append(account)
    accounts=todo
    if not accounts:
        main=next((a for a in opened_accounts if Path(a.path)==app.batch_main_path),None)
        returned=bool(main and not monitor_war and not app.stop.is_set() and route.select(main) is not None)
        return already_done,returned
    coordinator=Coordinator(app.shared,route,app.stop,check)
    coordinator.escort=(job or {}).get('task')=='escort'
    from resume_queue import prepare_accounts
    accounts,remaining,group_ids=prepare_accounts(app.active_config,accounts)
    if group_ids is None and job and job['task'] in GROUP_TASKS and not batch:
        # An existing receipt or a targeted retry can leave holes in a trio.
        # Assign the original tab order before filtering out those accounts.
        group_ids={a.id:index for index,trio in enumerate(partition(opened_accounts)) for a in trio}
    manual=bool(app.active_config.get("_manual_daily") or app.active_config.get('_recover_schedule_daily'))
    groups=GroupTasks(accounts,task_members=remaining,group_ids=group_ids)
    groups.recovering_members={a.id for a in accounts if manual and getattr(a,"reconnecting",False)}
    unfinished={a.id for a in accounts};finished_lock=threading.Lock()
    batch_runners={}
    def execute(account,job=job,groups=groups,base=None):
        chosen={job['task']} if job else enabled_tasks
        data=Path(account.path)/'automation';runner=None;steps={};lines=[]
        timeline=AccountRunLog(account.path,account.name,app.log)
        timeline.start('多账号并行',[TASKS[k][0] for k in TASKS if k in chosen])
        def log(text):
            lines.append(str(text));del lines[:-60]
            app.log('['+account.name+'] '+str(text))
        def progress(key,state):
            timeline.progress(TASKS[key][0],state)
            steps[key]=state;app.events.put(('parallel_progress',account.id,account.name,key,state))
        try:
            check()
            if remaining is not None and not remaining[account.id]:
                timeline.finish('本轮跳过','上次已完成，本次不重跑')
                return dict(name=account.name,profile=str(account.path),status='finished',message='上次已完成，本次跳过',tasks={})
            if not account.runnable and account.id not in groups.recovering_members:
                merchant=job and job.get('task') in ('black_market','traveling_market')
                progress(next(iter(chosen)),'等待恢复后补买' if merchant else '跳过：未进入游戏或已掉线')
                timeline.finish('等待恢复补买' if merchant else '本轮跳过','未进入游戏或已掉线')
                return dict(name=account.name,profile=str(account.path),status='waiting_connection' if merchant else 'skipped',not_ready=True,message='未进入游戏或已掉线；恢复后补买' if merchant else '未进入游戏或已掉线')
            if job and now_beijing()>=datetime.fromisoformat(job['until']):
                progress(next(iter(chosen)),'跳过：已过执行窗口')
                timeline.finish('本轮跳过','已过执行窗口')
                return dict(name=account.name,profile=str(account.path),status='expired',message='已过执行窗口')
            config=account_config(base or app.active_config,account,app.profile)
            backend=coordinator.backend(account,config)
            runner=Runner(backend,app.resources_path,config,log,progress,app.stop,DailyProgress(data,log))
            if batch:batch_runners[account.id]=runner
            runner.merchant_priority=None if single else getattr(app,'merchant_priority',None)
            runner.daily_pause=getattr(app,'daily_pause',None) if config.get('_manual_daily') else None
            from session_recovery import DailyConnection
            runner.market_connection_recovery=DailyConnection(account,coordinator.snapshot)
            if manual or batch:runner.connection_recovery=runner.market_connection_recovery
            runner.group_executor=lambda r,k,fn:groups.run(account,r,k,fn) if k in GROUP_TASKS else fn(r)
            if not batch:
                runner.group_task_finished=lambda key:groups.task_finished(account,key)
            # Long activities may span the ordinary daily queue's 90-minute
            # limit, but may never continue initiating actions past the slot.
            if job:runner.deadline=time.monotonic()+max(0,(datetime.fromisoformat(job.get('execution_until',job['until']))-now_beijing()).total_seconds())
            runner.run(config['tasks'])
            summary=runner.completion_message()
            # Keep the last task's pending result; do not overwrite it as done.
            failures=getattr(runner,'failed_tasks',{})
            result=dict(name=account.name,status='failed' if failures else 'finished',message=summary,tasks=steps,waiting_tasks=runner.pending_tasks,failed_tasks=failures)
            if getattr(runner,'boss_closed',False):result['boss_closed']=True
            result['completed_tasks']=sorted(getattr(runner,'completed_tasks',()))
            result['skipped_tasks']=sorted(getattr(runner,'skipped_tasks',()))
            result['quiz_deferred']=sorted(getattr(runner,'quiz_deferred',()))
            result['boss_deferred']=sorted(getattr(runner,'boss_deferred',()))
            result['activity_deferred']=sorted(getattr(runner,'activity_deferred',()))
            if hasattr(runner,'weekend_snapshot'):result['weekend']=runner.weekend_snapshot;result['weekend_errors']=getattr(runner,'weekend_errors',{})
            if getattr(runner,'weekend_scroll_pending',False) and not failures:
                result['weekend_scroll_account']=account.id
            timeline.finish('本轮待检查' if failures else '等待下次触发' if runner.pending_tasks else '本轮完成',summary,runner)
        except Exception as error:
            paused=getattr(error,'code','')=='daily_paused'
            retryable=getattr(error,'merchant_retryable',False)
            resource_retry=bool(job and job['task'].startswith('resource_') and runner
                                and not getattr(runner,'task_started',True)
                                and isinstance(error,Halt) and epoch_mismatch(error))
            timeline.finish('本轮暂停' if paused else '等待重连补买' if retryable else '本轮停止' if app.stop.is_set() else '本轮异常',str(error)+' ['+getattr(error,'code',type(error).__name__)+']',runner)
            log(str(error));progress(runner.task_key if runner and runner.task_key else next(iter(chosen)),'停止：'+str(error))
            result=dict(name=account.name,status='paused' if paused else 'waiting_connection' if retryable else 'failed',message=str(error),tasks=steps)
            if resource_retry:result['resource_roster_retry']=True
            if runner and getattr(runner,'escort_retry_id',None):result['escort_retry_id']=runner.escort_retry_id
            if runner and getattr(runner,'sage_entry_retry',False):result['sage_entry_retry']=True
            diagnostic=runner.diagnostic(error) if runner else dict(reason=str(error),code=getattr(error,'code','internal_error'))
            diagnostic['recent_logs']=lines
            if not paused:save_json(data/'parallel-diagnostic.json',diagnostic)
        finally:
            groups.finished(account)
            if not batch:
                with finished_lock:unfinished.discard(account.id)
        # A finished account remains available for due merchants while another
        # account is still battling/sweeping. No second worker owns this backend.
        if not single and not batch and (job or {}).get('task')!='world_boss' and runner and result['status'] in ('finished','failed','paused') and not app.stop.is_set():
            service_waiting(runner,result,log)
        result['profile']=str(account.path)
        save_json(data/'parallel-last-run.json',dict(at=now_beijing().isoformat(),**result))
        return result

    def run_boss_account(account):
        # Each open tab retries independently while peers are already in the event.
        until=datetime.fromisoformat(job['until'])
        while True:
            result=execute(account)
            if result.get('status') not in ('failed','skipped','waiting_connection') or result.get('boss_closed') or app.stop.is_set():return result
            delay=min(20,(until-now_beijing()).total_seconds())
            if delay<=0 or app.stop.wait(delay) or now_beijing()>=until:return result
            current=next((a for a in coordinator.snapshot() if a.id==account.id and a.path==account.path),None)
            if current is None:return result
            account=current

    def service_waiting(runner,result,log):
        runner.deadline=None
        priority=getattr(app,'merchant_priority',None)
        try:
            while priority and not app.stop.is_set():
                with finished_lock:waiting=bool(unfinished)
                if not waiting:break
                priority.service(runner,run_finished=True)
                app.stop.wait(.5)
        except Exception as error:
            log('商人优先监视结束：'+str(error))
            result.update(status='failed',message=str(error))
    if batch:
        # Per-row coordinators preserve each original trio even when an account
        # already has a receipt for this row. Serial rows lock only that row.
        managers={j['key']:GroupTasks(accounts) for j in batch}
        locks={j['key']:threading.Lock() for j in batch if j.get('mode')!='parallel' and j['task'] not in GROUP_TASKS}
        def run_account(account):
            from contextlib import nullcontext
            reports={}
            try:
                for item in batch:
                    if app.stop.is_set() or app.daily_pause.is_set():break
                    key=item['key']
                    group=managers[key]
                    with locks.get(key,nullcontext()):
                        if app.stop.is_set() or app.daily_pause.is_set():break
                        previous=completed_slot(account.path,item)
                        if now_beijing()>=datetime.fromisoformat(item['until']):
                            report=dict(name=account.name,profile=str(account.path),status='expired',message='已过执行窗口',tasks={})
                        elif previous:
                            report=dict(previous,name=account.name)
                        else:
                            ticket={'event':threading.Event(),'ok':False}
                            app.events.put(('batch_account',key,str(account.path),None,ticket))
                            while not ticket['event'].wait(.1):check()
                            if not ticket['ok']:break
                            check()
                            # Re-read the same tab after a reconnect or a long group wait.
                            current=next((a for a in coordinator.snapshot() if a.id==account.id and
                                          a.path==account.path and a.target==account.target),None)
                            if current is None:
                                report=dict(name=account.name,profile=str(account.path),status='skipped',
                                            not_ready=True,message='本账号已关闭',tasks={})
                            else:
                                base=dict(app.active_config,tasks={item['task']:{'enabled':True}},
                                          _timetable_row={k:item[k] for k in ('row_id','task','at','until')})
                                base['_timetable_row']['interval']=item['plan_row'].get('interval',0)
                                if current.reconnecting or current.runnable and not account.runnable:
                                    group.recovering_members.add(current.id)
                                report=execute(current,item,group,base)
                        reports[key]=report
                        app.events.put(('batch_account',key,str(account.path),report))
                        group.finished(account)
            finally:
                for group in managers.values():group.finished(account)
                with finished_lock:unfinished.discard(account.id)
            result=dict(name=account.name,profile=str(account.path),rows=reports,
                        status='failed' if any(r['status']=='failed' for r in reports.values()) else 'finished')
            runner=batch_runners.pop(account.id,None)
            if runner:service_waiting(runner,result,runner.log)
            return result
        for group in managers.values():group.recovering_members=set()
    results=[]
    # All open accounts begin promptly; no worker slot is held by account A
    # for the entire event while account B waits outside.
    worker=execute
    if batch:worker=run_account
    elif not single and (job or {}).get('task')=='world_boss':worker=run_boss_account
    with ThreadPoolExecutor(max_workers=len(accounts),thread_name_prefix='FlashLiteActivity') as workers:
        for future in as_completed([workers.submit(worker,a) for a in accounts]):results.append(future.result())
    # No account tab is selected during the run. Restore the configured main
    # only on an ordinary finish; F8/manual takeover must never switch it back.
    returned=False
    if not single and not monitor_war and not app.stop.is_set():
        main=next((a for a in opened_accounts if Path(a.path)==app.batch_main_path),None)
        if main:
            try:
                returned=route.select(main) is not None
            except Halt as error:
                if not epoch_mismatch(error) or not coordinator.escort:
                    raise
                app.log('账号操作已变化，保留各账号押镖结果，交由课程表核对原镖单')
    return already_done+results,returned
