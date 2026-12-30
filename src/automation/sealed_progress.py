"""Reserve per-account daily attempts before dispatch; never retry uncertainty."""
import json
from datetime import datetime
from pathlib import Path
from engine import Halt,save_json
from market_potions import as_beijing, now_beijing
from completion_history import cycle_start


def game_day(at):
    return cycle_start(as_beijing(at)).date().isoformat()

class SealedProgress:
    def __init__(self, profile, now=now_beijing):
        self.path=Path(profile)/'automation'/'sealed-progress.json'
        self.now=now
        self.day=game_day(now())
        self.completed_at=None
        self.spent=0
        self.confirmed=0
        self.current_pending=False
        self.limit_seen=False
        self.retry_pending=False
        self.retry_after=''
        self.retry_reason=''
        self.retry_slot=''
        if self.path.exists():
            try:
                data=json.loads(self.path.read_text(encoding='utf-8'))
                if data.get('version') not in (1,2,3):raise ValueError('version')
                self.retry_pending=data.get('retry_pending',False) is True
                self.retry_after=str(data.get('retry_after',''))
                self.retry_reason=str(data.get('retry_reason',''))
                self.retry_slot=str(data.get('retry_slot',''))
                if self.retry_pending:
                    at=datetime.fromisoformat(self.retry_after)
                    if at.tzinfo is None:raise ValueError('retry_after timezone')
                recorded_day=data.get('day')
                if data['version']<3:
                    # Legacy counters used calendar dates. An early-morning last write
                    # belongs to the preceding game day, including across midnight.
                    modified=datetime.fromtimestamp(self.path.stat().st_mtime,as_beijing(now()).tzinfo)
                    if recorded_day==modified.date().isoformat():
                        recorded_day=game_day(modified)
                if recorded_day==self.day:
                    spent=data['spent']
                    if type(spent) is not int or not 0<=spent<=2:raise ValueError('spent')
                    self.spent=spent;self.limit_seen=bool(data.get('limit_seen'))
                    confirmed=data.get('confirmed',0)
                    if type(confirmed) is not int or not 0<=confirmed<=spent:raise ValueError('confirmed')
                    self.confirmed=confirmed
                    if self.limit_seen or confirmed==2:
                        at=datetime.fromisoformat(data['completed_at']) if data['version']==3 else modified
                        if game_day(at)==self.day:self.completed_at=at
            except (OSError,ValueError,KeyError,TypeError,AttributeError) as e:
                raise Halt('封印忍者当天次数记录无法读取，未自动开战','sealed_receipt',str(e)) from e
    @property
    def remaining(self):
        return max(0,2-self.spent)
    def limit_message(self):
        if self.limit_seen:return '封印忍者：已收到游戏的今日奖励上限提示，今日已完成'
        if self.confirmed>=2:return '封印忍者：本机已确认结束 2 场战斗，本轮不再追加挑战'
        return '封印忍者暂跳过：本机已预留 2 次挑战，其中 '+str(self.spent-self.confirmed)+' 次结果未确认；这不代表游戏已完成，未追加第三次挑战'
    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        if game_day(self.now())!=self.day:
            raise Halt('已跨过凌晨5点，下一轮重新核对封印忍者','sealed_new_day')
        save_json(self.path,{'version':3,'day':self.day,'updated_at':self.now().isoformat(),
                             'completed_at':self.completed_at.isoformat() if self.completed_at else None,'spent':self.spent,'confirmed':self.confirmed,'limit_seen':self.limit_seen,
                             'retry_pending':self.retry_pending,'retry_after':self.retry_after,'retry_reason':self.retry_reason,'retry_slot':self.retry_slot})
    def defer_search(self, reason):
        if not self.remaining:
            self.clear_retry();return
        self.retry_pending=True;self.retry_after=self.now().isoformat();self.retry_reason=str(reason)
        self.save()
    def clear_retry(self):
        if self.retry_pending:
            self.retry_pending=False;self.save()
    def claim_market_retry(self, trigger):
        """Reserve once per later scheduled market slot; a manual shop never triggers."""
        if not self.retry_pending or not self.remaining or not isinstance(trigger,dict):return False
        key=trigger.get('key');at=trigger.get('at')
        if not isinstance(key,str) or not key or key==self.retry_slot:return False
        try:
            when=datetime.fromisoformat(at)
            if when.tzinfo is None or when<=datetime.fromisoformat(self.retry_after) or when>self.now():return False
        except (ValueError,TypeError):return False
        self.retry_slot=key;self.save()
        return True
    def reserve(self):
        if game_day(self.now())!=self.day:
            raise Halt('日期已变化，请重新开始封印忍者任务','sealed_new_day')
        if self.remaining<=0:raise Halt('今日封印忍者助手次数已用完','sealed_limit')
        self.spent+=1
        self.retry_pending=False
        try:self.save()
        except OSError as e:raise Halt('无法保存封印忍者次数，未发起挑战','sealed_receipt',str(e)) from e
        self.current_pending=True
    def release_unissued(self):
        """Only refund this run's reservation after an explicit native no-dispatch reply."""
        if not self.current_pending:return
        self.spent-=1;self.current_pending=False
        try:self.save()
        except OSError as e:raise Halt('未发出挑战，但次数退回记录保存失败','sealed_receipt',str(e)) from e
    def confirm(self):
        if not self.current_pending:return
        self.confirmed+=1;self.current_pending=False
        if self.confirmed==2:self.completed_at=self.now()
        try:self.save()
        except OSError as e:raise Halt('战斗结束记录保存失败，保留预留次数','sealed_receipt',str(e)) from e
    def mark_limit(self):
        if self.limit_seen:return
        self.spent=2;self.limit_seen=True;self.retry_pending=False;self.completed_at=self.now()
        try:self.save()
        except OSError as e:raise Halt('已检测到封印忍者奖励上限，但记录保存失败；已停止','sealed_receipt',str(e)) from e


def scheduled_market_trigger(job=None, slot=None):
    if slot is not None:
        return {'key':slot.key,'at':slot.at.isoformat()} if slot.merchant=='black_market' else None
    if job and job.get('task')=='black_market':
        return {'key':job['key'],'at':job['at']}
    return None
