"""Cooperative merchant dispatch at task boundaries, with per-account receipts.

The UI publishes immutable pending slots. Workers never touch Tk or each other's
game channels; each account services its own slot using its existing backend.
"""
import copy
import json
import threading
from datetime import datetime,timedelta
from pathlib import Path
from engine import Halt, Runner, save_json
from market_potions import now_beijing
from timetable import MERCHANT_TASKS, WINDOW_ACTIVITIES

_receipt_lock = threading.RLock()


class Receipt:
    def __init__(self, profile, job):
        self.path = Path(profile) / 'automation' / 'merchant-runs.json'
        self.job = job

    def read(self):
        if not self.path.exists():return {}
        data = json.loads(self.path.read_text('utf8'))
        if not isinstance(data, dict) or not isinstance(data.get('records'), dict):
            raise ValueError('商人执行记录格式无效，未重新购买')
        return data['records']

    def reserve(self):
        with _receipt_lock:
            records = self.read()
            previous = records.get(self.job['key'])
            if previous is not None and not retry_ready(previous):return previous
            records[self.job['key']] = dict(status='attempting', task=self.job['task'],
                at=self.job['at'], until=self.job['until'], message='已预记执行；结果未确认时不重复购买')
            self.save(records)
            return None

    def save(self, records):
        # Slots remain deduplicated across helper restarts and dispatch paths.
        records = dict(list(records.items())[-128:])
        save_json(self.path, dict(version=1, records=records))

    def finish(self, status, message):
        with _receipt_lock:
            records = self.read()
            records[self.job['key']].update(status=status, message=message,
                                            finished=now_beijing().isoformat())
            if status=='retryable':records[self.job['key']]['retry_after']=(now_beijing()+timedelta(seconds=30)).isoformat()
            self.save(records)


def retry_ready(receipt):
    if receipt.get('status')=='failed' and '本项未启动' in str(receipt.get('message','')) and '忍战' in str(receipt.get('message','')):
        return True
    # An explicit resume reopens the shop and queries current stock before buying.
    # Recover legacy cancellation receipts too; never replay an unknown timeout.
    if receipt.get('status')=='uncertain' and str(receipt.get('message','')).endswith('[cancelled]'):
        return True
    if receipt.get('status')!='retryable':return False
    try:return now_beijing()>=datetime.fromisoformat(receipt['retry_after'])
    except (KeyError,ValueError,TypeError):return False


def safe_connection_retry(runner,error):
    """Only a host rejection before this task's game workflow was invoked."""
    detail=getattr(error,'details',None)
    return (not runner.stop.is_set() and not getattr(runner,'task_started',True)
            and isinstance(detail,dict) and detail.get('code') in ('target_reconnecting','target_not_ready')
            and detail.get('dispatched') is not True)


def run_reserved(runner, tasks, execute):
    job = runner.config.get('_merchant_job')
    if not job or job.get('task') not in MERCHANT_TASKS:return execute(tasks)
    key = job['task']
    runner.check()
    if now_beijing() >= datetime.fromisoformat(job['until']):
        runner.failed_tasks[key] = '商人执行窗口已结束，本账号未购买'
        runner.log(runner.failed_tasks[key]);return
    receipt = Receipt(runner.backend.shared.read().path, job)
    previous = receipt.reserve()
    if previous is not None:
        message = '本时段已有结果，不重复执行：' + previous['message']
        if previous['status'] in ('finished','settled'):
            if hasattr(runner,'completed_tasks'):runner.completed_tasks.add(key)
        else:runner.failed_tasks[key] = message
        if previous['status']=='retryable':
            error=Halt('等待连接恢复后补买；尚未到下一次检查时间','merchant_waiting_connection')
            error.merchant_retryable=True
            raise error
        runner.progress(key, message);runner.log(message);return
    try:
        result = execute(tasks)
        if key in getattr(runner,'boss_deferred',()):
            error=Halt('等待本账号退出九尾后补买','boss_occupied')
            error.merchant_retryable=True
            raise error
        if key in getattr(runner,'quiz_deferred',()):
            error=Halt('等待本账号退出喵问答后补买','quiz_occupied')
            error.merchant_retryable=True
            raise error
        if key in getattr(runner,'activity_deferred',()):
            error=Halt('等待本账号当前活动结束后补买','activity_occupied')
            error.merchant_retryable=True
            raise error
        if key in runner.pending_tasks and not getattr(runner,'merchant_result',''):
            # A pending scene check never reached the shop. Once the workflow
            # started, lack of a receipt is ambiguous and must block a replay.
            if runner.task_key==key and runner.task_started is False:
                error=Halt('商人任务准备未完成，尚未发起购买，稍后补查','merchant_preparation_pending')
                error.merchant_retryable=True
                raise error
            raise Halt('商人任务已启动，结果尚未确认，未重复购买','merchant_unconfirmed')
        receipt.finish('failed' if runner.failed_tasks else 'finished',
                       getattr(runner,'merchant_result','')+'；'+runner.completion_message())
        return result
    except Exception as error:
        confirmed=getattr(runner,'merchant_result','')
        retryable=not confirmed and (getattr(error,'merchant_retryable',False) or safe_connection_retry(runner,error)
                                    or getattr(error,'code','')=='cancelled')
        error.merchant_retryable=retryable
        receipt.finish('retryable' if retryable else 'settled' if confirmed else 'uncertain',
                       (confirmed+'；后续收尾／补查未完成：' if confirmed else '')+str(error)+' ['+getattr(error,'code',type(error).__name__)+']')
        raise


class MerchantPriority:
    def __init__(self):
        self.lock = threading.RLock()
        self.jobs = []

    def publish(self, jobs):
        with self.lock:
            self.jobs = copy.deepcopy([j for j in jobs if j['task'] in MERCHANT_TASKS and j['status']=='queued'])

    def clear(self):
        self.publish([])

    def service(self, parent, *, run_finished=False):
        if parent.config.get('_merchant_job') or not run_finished and getattr(parent,'task_key',None) in WINDOW_ACTIVITIES:return
        with self.lock:jobs = copy.deepcopy(self.jobs)
        for job in jobs:
            parent.check()
            if now_beijing() >= datetime.fromisoformat(job['until']):continue
            # Check again after obtaining the snapshot: F8/pause withdraws offers.
            with self.lock:
                if not any(j['key']==job['key'] for j in self.jobs):continue
            receipt = Receipt(parent.backend.shared.read().path, job)
            with _receipt_lock:
                previous=receipt.read().get(job['key'])
                if previous is not None and not retry_ready(previous):continue
            from resume_queue import without_checkpoint
            from sealed_progress import scheduled_market_trigger
            config = without_checkpoint(parent.config)
            config.update(_merchant_job=job, _sealed_market_trigger=scheduled_market_trigger(job),
                          _board_single=False, _defer_exam=False)
            config['tasks'] = {job['task']: {'enabled':True}}
            parent.log('商人到点优先处理：'+job['label']+'；完成后继续原任务队列')
            child = Runner(parent.backend,parent.resources,config,parent.log,parent.progress,
                           parent.stop,parent.daily_progress)
            child.market_connection_recovery=getattr(parent,'market_connection_recovery',None)
            # Purchasing cannot run beyond this stock window, even if a scene stalls.
            import time
            child.deadline = time.monotonic()+max(0,(datetime.fromisoformat(job['until'])-now_beijing()).total_seconds())
            began = time.monotonic()
            try:
                child.run(config['tasks'])
                if child.failed_tasks:parent.log('本账号商人结果待检查：'+child.completion_message())
            except Halt as error:
                if error.code=='merchant_preparation_pending':
                    parent.log(str(error))
                    continue
                if error.code in ('quiz_occupied','boss_occupied','activity_occupied'):
                    parent.log('本账号活动进行中，商人留待离场后补查');continue
                # Do not turn a broken IPC channel, account change or F8 into a retry.
                raise
            finally:
                if parent.deadline is not None:parent.deadline += time.monotonic()-began
            parent.log('商人优先处理结束，继续原任务队列')
