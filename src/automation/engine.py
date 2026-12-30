"""Cancellable queue using game objects only. No capture or OS input APIs."""
import json
import re
import threading
import time
from difflib import SequenceMatcher
from pathlib import Path
class Halt(RuntimeError):
    def __init__(self, message, code="interrupted", details=None):
        super().__init__(message)
        self.code = code
        self.details = details

class NeedUser(Halt):
    pass

class DeferredTask:
    """Game confirmed a background operation; its completion is still pending."""
    def __init__(self, message):self.message = message

class PendingTask:
    """No active game operation: wait for a future scheduled trigger."""
    def __init__(self, message):self.message = message

class UnconfirmedTask:
    """The task ended without a reliable result. Keep it eligible for review."""
    def __init__(self, message):self.message = message

class SkippedTask:
    """No completion receipt: this task could not safely run this round."""
    def __init__(self, message):self.message = message

def clean(text):
    return re.sub(r"[^\w\u4e00-\u9fff]", "", str(text)).lower()

def choose_answer(question, options, database):
    """Return a reliable database match, or None for the caller's fallback."""
    q = clean(question)
    if len(q) < 4:
        return None
    ranked = sorted(((SequenceMatcher(None, q, clean(k)).ratio(), k)
                     for k, v in database.items() if v.get("answer")), reverse=True)
    if not ranked or ranked[0][0] < .88:
        return None
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < .07:
        return None
    answer = clean(database[ranked[0][1]]["answer"])
    scores = sorted(((SequenceMatcher(None, answer, clean(t)).ratio(), i)
                     for i, t in enumerate(options)), reverse=True)
    if not scores or scores[0][0] < .86:
        return None
    if len(scores) > 1 and scores[0][0] - scores[1][0] < .10:
        return None
    return scores[0][1]

class Runner:
    def __init__(self, backend, resources, config, log, progress, stop=None, daily_progress=None):
        self.backend, self.resources, self.config = backend, Path(resources) if resources else None, config
        self.log, self.progress = log, progress
        self.stop = stop or threading.Event()
        self.daily_progress = daily_progress
        self.checkpoint = None
        self.board=None
        try:
            from task_board import Recorder
            if hasattr(backend,'shared'):self.board=Recorder(backend.shared.read().path,config,log)
        except (Halt,AttributeError):pass
        self.deferred_tasks = []
        self.pending_tasks = []
        self.skipped_tasks = set()
        self.quiz_deferred = set()
        self.boss_deferred = set()
        self.activity_deferred = set()
        self.completed_tasks = set()
        self.failed_tasks = {}
        self.deadline = time.monotonic() + min(180, max(1, int(config.get("total_minutes", 90))))*60
        self.started = time.monotonic()
        self.step = "准备"
        self.task = None
        self.task_key = None
        self.last_step_text = None
        self.target = None
        self.observation = {}
        self.last_action = None
        self.last_frame = None
        self.frame_at = None
        self.frame_time = None
        self.frame_number = 0
        self.observation_frame = None
        self.last_click = 0.
        self.wait_timeout = max(10, min(120, int(config.get("step_timeout", 35))))
    def check(self):
        if self.stop.is_set():
            raise Halt(getattr(self.stop, "reason", "已停止"), getattr(self.stop, "code", "cancelled"))
        if self.deadline is not None and time.monotonic() >= self.deadline:
            raise Halt("达到本次任务总时长上限", "queue_timeout")
        self.backend.validate()
        if self.board:self.board.pulse()
    def diagnostic(self, error):
        return {"task":self.task, "step":self.step, "target":self.target,
                "code":getattr(error,"code","internal_error"), "reason":str(error),
                "exception":type(error).__name__, "error_details":getattr(error,"details",None),
                "observation":self.observation, "last_action":self.last_action,
                "mode":"native", "elapsed_seconds":round(time.monotonic()-self.started,1)}
    def report_step(self, text):
        self.step = text
        if text != self.last_step_text:
            self.last_step_text = text
            if self.board and self.task_key:self.board.mark(self.task_key,"running",text)
            if self.checkpoint and self.task_key:self.checkpoint.mark(self.task_key,"running",text)
            if self.task_key:
                self.progress(self.task_key, text)
    def wait(self, seconds):
        until = time.monotonic()+seconds
        while time.monotonic() < until:
            self.check()
            self.stop.wait(min(.10, max(0, until-time.monotonic())))
    def run(self, tasks):
        from merchant_priority import run_reserved
        return run_reserved(self,tasks,self._run)

    def finish_boundary(self,key,status):
        finish=getattr(self.backend,'finish_task',None)
        if finish:
            finish(self,key)
            self.progress(key,status)

    def defer_compatibility(self,key,message):
        # Account-local runner config. A later stamina prerequisite must not
        # reopen the same unpatched window under another task's name.
        self.config['_compatibility_blocked']={**self.config.get('_compatibility_blocked',{}),key:message}
        if self.board:self.board.mark(key,'pending',message)
        if self.checkpoint:self.checkpoint.mark(key,'pending',message)
        if key not in self.pending_tasks:self.pending_tasks.append(key)
        self.progress(key,message)
        self.log(message)

    def _run(self, tasks):
        from workflows import TASKS
        from daily_native import task_uses_native
        # Saved settings can predate new tasks or have a different JSON order.
        # Always use the declared queue order, especially before endless Gates.
        selected = [key for key in TASKS if tasks.get(key, {}).get("enabled")]
        if self.config.get('_checkpoint'):
            from resume_queue import configure_runner
            configure_runner(self)
            if self.config.get('_continue') or self.config.get('_manual_daily'):
                remaining=set(self.checkpoint.remaining())
                for key in selected:
                    if key not in remaining:
                        stored=self.checkpoint.data['states'].get(key,{})
                        note=stored.get('message','') if stored.get('source')=='timetable' else '上次已完成，本次跳过'
                        self.progress(key,note)
                        if stored.get('source')=='timetable':self.log(TASKS[key][0]+'：'+note)
                selected=[k for k in selected if k in remaining]
                if not selected:
                    self.log('该账号上次已完成，无需继续')
                    return
                if self.config.get('_continue'):self.log('继续上次任务：'+TASKS[selected[0]][0]+'；从游戏当前状态重新核对，不重放点击')

        if not selected:
            raise Halt("尚未勾选任务")
        for index, key in enumerate(selected):
            priority=getattr(self,'merchant_priority',None)
            label, function = TASKS[key]
            self.task = label
            self.task_key = key
            if getattr(self,'daily_pause',None) is not None and self.daily_pause.is_set():
                self.check()
                message='本轮日常已暂停；从'+label+'继续，黑市监视保留'
                if self.checkpoint:self.checkpoint.mark(key,'paused',message)
                if self.board:self.board.mark(key,'pending',message)
                self.progress(key,message);self.log(message)
                raise Halt(message,'daily_paused')
            self.last_step_text = None
            self.step = "准备任务"
            self.target = None
            self.observation = {}
            self.native_last_active_phase=None
            self.market_ui_recheck=False
            self.task_started=False
            outcome_known=False
            # Automatic tasks ignore legacy count settings. Only continuous
            # Eight Gates suspends the queue deadline; bounded daily workflows
            # such as survival retain the user's total time limit.
            saved_deadline = self.deadline
            self.backend.native_mode = task_uses_native(self.config, key)
            if key == "gates":
                self.deadline = None
            try:
                if priority:priority.service(self)
                self.check()
                blocked=self.config.get('_compatibility_blocked',{}).get(key)
                if not blocked and self.config.get('_module_report_path'):
                    from module_status import transaction_guard
                    blocked=transaction_guard(self.config['_module_report_path'],key)
                if blocked:
                    if key in ('black_market','traveling_market'):self.activity_deferred.add(key)
                    self.defer_compatibility(key,blocked)
                    continue
                if self.config.get('_board_single') and key not in ('activity_rewards','training_record'):
                    from task_board import plan
                    rows=plan(self.config,self.config.get('_board_table'))
                    if not any(row['key']==key and row['ready'] for row in rows):
                        self.progress(key,'已过开放时间，跳过');continue
                if self.checkpoint:self.checkpoint.mark(key,"running",self.step)
                # Completion receipts are history, not current game eligibility.
                # The quiz's server reset can differ from the local calendar day;
                # always query its live question/reward state, even with legacy
                # skip_completed_daily settings or an earlier successful receipt.
                self.progress(key, "进行中")
                if self.board:self.board.mark(key,"running","准备执行")
                self.log("开始："+label)
                if key in ('activity_rewards','training_record','hub_spring','spacetime_potion') and 'ninja_exam' in self.deferred_tasks:
                    message='等待忍考后台扫荡收尾后检查'+label
                    self.deferred_tasks.append(key)
                    if self.board:self.board.mark(key,'pending',message)
                    if self.checkpoint:self.checkpoint.mark(key,'deferred',message)
                    self.progress(key,message);self.log(message)
                    continue
                started = self.daily_progress.stamp() if self.daily_progress else None
                prepare=getattr(self.backend,'prepare_task',None)
                if prepare:
                    preparation=prepare(self,key)
                    if isinstance(preparation,PendingTask):
                        if self.board:self.board.mark(key,'pending',preparation.message)
                        if self.checkpoint:self.checkpoint.mark(key,'pending',preparation.message)
                        if key not in self.pending_tasks:self.pending_tasks.append(key)
                        self.progress(key,preparation.message);self.log(preparation.message);continue
                    if isinstance(preparation,SkippedTask):
                        if self.board:self.board.mark(key,'skipped',preparation.message)
                        if self.checkpoint:self.checkpoint.mark(key,'skipped',preparation.message)
                        self.skipped_tasks.add(key)
                        self.failed_tasks[key]=preparation.message;self.progress(key,preparation.message);self.log(preparation.message)
                        continue
                group_executor = getattr(self, 'group_executor', None)
                self.task_started=True
                result = group_executor(self, key, function) if group_executor else function(self)
                outcome_known=True
                if isinstance(result, UnconfirmedTask):
                    self.failed_tasks[key]=result.message
                    if self.board:self.board.mark(key,"stopped",result.message)
                    if self.checkpoint:self.checkpoint.mark(key,"stopped",result.message)
                    self.progress(key,result.message)
                    self.log(result.message+"："+label)
                    self.finish_boundary(key,result.message)
                    continue
                if isinstance(result, SkippedTask):
                    if self.board:self.board.mark(key,"skipped",result.message)
                    if self.checkpoint:self.checkpoint.mark(key,"skipped",result.message)
                    self.skipped_tasks.add(key)
                    self.failed_tasks[key] = result.message
                    self.step = result.message
                    self.progress(key, result.message)
                    self.log(result.message+"："+label)
                    continue
                if isinstance(result, PendingTask):
                    if self.board:self.board.mark(key,"resource_cooldown" if key.startswith('resource_') else "pending",result.message)
                    if self.checkpoint:self.checkpoint.mark(key,"pending",result.message)
                    if key not in self.pending_tasks:self.pending_tasks.append(key)
                    self.progress(key, result.message)
                    self.log(result.message+"："+label)
                    self.finish_boundary(key,result.message)
                    continue
                if isinstance(result, DeferredTask):
                    if self.board:self.board.mark(key,"pending",result.message)
                    if self.checkpoint:self.checkpoint.mark(key,"deferred",result.message)
                    self.deferred_tasks.append(key)
                    self.progress(key, result.message)
                    self.log(result.message+"："+label)
                    continue
                if key in self.pending_tasks:self.pending_tasks.remove(key)
                if self.daily_progress and key not in ("black_market", "traveling_market"):
                    self.daily_progress.complete(key, result, started)
                status = result if isinstance(result, str) and result else "完成"
                if key==(self.config.get('_merchant_job') or {}).get('task'):self.merchant_result=status
                from completion_history import terminal
                skipped=not terminal(key,status) and any(t in status for t in ("跳过","不足","未开放","未开启","未完成"))
                if skipped:self.skipped_tasks.add(key)
                else:self.completed_tasks.add(key)
                if self.board:self.board.mark(key,"skipped" if skipped else "completed",status)
                if self.checkpoint:self.checkpoint.mark(key,"completed",status)
                self.progress(key, status)
                self.log(status+"："+label)
                self.finish_boundary(key,status)
                # Keep direct-mode validation throughout the gap between tasks.
                self.wait(1)
                if key == 'black_market' and not self.config.get('_single_run') and self.config.get('_sealed_market_trigger'):
                    from sealed_progress import SealedProgress
                    from market_retry import MarketRetry
                    followups = []
                    retry = False
                    try:
                        pending = SealedProgress(self.backend.shared.read().path)
                        retry = pending.claim_market_retry(self.config['_sealed_market_trigger'])
                    except (Halt, OSError) as error:
                        self.log('黑市已处理；封印忍者待重试记录无法读取或保存，本次未追加挑战：'+str(error))
                    if retry:
                        self.log('定时黑市处理完成，触发本账号待重试的封印忍者')
                        self.config['_sealed_retry_claimed']=self.config['_sealed_market_trigger']['key']
                        followups.append('sealed_ninja')
                    try:
                        followups.extend(MarketRetry(self.backend.shared.read().path).claim(self.config['_sealed_market_trigger']))
                    except (Halt, OSError) as error:
                        self.log('黑市已处理；日常待重试记录无法读取或保存，本次未追加：'+str(error))
                    for next_key in reversed([k for k in TASKS if k in followups and k not in selected[index+1:]]):
                        self.log('定时黑市处理完成，追加检查：'+TASKS[next_key][0])
                        selected.insert(index+1,next_key)
            except Exception as error:
                from module_status import runtime_wait_message
                mismatch=runtime_wait_message(error)
                if mismatch and not outcome_known and key not in ('black_market','traveling_market','spacetime_potion','gates'):
                    self.check()
                    self.defer_compatibility(key,mismatch)
                    continue
                recovery=getattr(self,'market_connection_recovery',None) if key=='black_market' or getattr(error,'code',None)=='treasure_stalled' else None
                recovery=recovery or getattr(self,'connection_recovery',None)
                recovered=False
                if recovery:
                    try:recovered=recovery.recover(self,error)
                    except Halt as recovery_error:error=recovery_error
                if recovered:
                    from session_recovery import RECHECK_AFTER_LOGIN
                    if outcome_known:
                        self.log('重连前已记录本项结果，继续剩余日常：'+label)
                    elif not self.task_started or key in RECHECK_AFTER_LOGIN or key=='black_market' and self.market_ui_recheck:
                        self.log('重连后从游戏当前状态重新检查：'+label)
                        selected.insert(index+1,key)
                    else:
                        message='断线时已启动，结果待核对；继续后续日常'
                        self.failed_tasks[key]=message
                        if self.board:self.board.mark(key,'stopped',message)
                        if self.checkpoint:self.checkpoint.mark(key,'stopped',message)
                        self.progress(key,message);self.log(label+'：'+message)
                    continue
                if self.board and self.board.status!="completed":self.board.mark(key,"stopped",str(error))
                if self.checkpoint and self.checkpoint.data['states'].get(key,{}).get('status')!='completed':
                    try:self.checkpoint.mark(key,'stopped',str(error)+' ['+getattr(error,'code',type(error).__name__)+']')
                    except OSError as save_error:self.log('断点保存失败：'+str(save_error))
                self.progress(key, "已停止／待检查")
                # Only explicit pre-dispatch/UI failures are local to a task.
                # Cancellation, unknown replies and transport errors still stop.
                from task_failure import can_continue
                if can_continue(self,error):
                    self.check()
                    self.failed_tasks[key]=str(error)
                    self.log('本项未完成，保留待检查；继续后续任务：'+label+' / '+str(error))
                    continue
                raise error
            finally:
                self.deadline = saved_deadline
                self.backend.native_mode = True
                # A skip during preparation bypasses group_executor. Release
                # peers for this task unless reconnect queued another attempt.
                finished=getattr(self,'group_task_finished',None)
                if finished and key not in selected[index+1:]:finished(key)
        self.log("本账号日常已推进，忍考扫荡等待收尾" if self.deferred_tasks else self.completion_message())

    def completion_message(self):
        from workflows import TASKS
        if self.failed_tasks:
            return '队列已结束；'+ '、'.join(TASKS.get(k,(k,))[0] for k in self.failed_tasks)+'未完成，待检查'+('；另有任务待下次触发' if self.pending_tasks else '')
        if self.pending_tasks==['guild_beast']:
            return '队列已结束；组织通灵兽抓捕待下一次预约检查'
        return ('队列已结束；'+ '、'.join(TASKS.get(k,(k,))[0] for k in self.pending_tasks)+
                '待下次触发') if self.pending_tasks else '本次任务队列完成'

def save_json(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
