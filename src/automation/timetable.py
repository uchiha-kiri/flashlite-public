"""Weekly, Beijing-time task plans. Persistent reservations precede execution."""
from datetime import datetime, timedelta
import copy
import re
from market_potions import BEIJING, as_beijing
from module_status import TRANSACTION_TASKS, waiting
from daily_native import RETIRED_TASKS

DAYS=('一','二','三','四','五','六','日')
MERCHANT_TASKS=frozenset(('black_market','traveling_market'))
STARTUP_CHECKS=frozenset(('black_market','resource_ninja','resource_beast','resource_scroll','resource_cave'))
WINDOW_ACTIVITIES=frozenset(('world_boss','cat_quiz','sage_field','sage_arena','guild_war','rebel','jinchuuriki','escort','worship','worship_field','guild_beast'))
# A queued capture job still has to check the guild's reservation before entering.
WINDOW_PRIORITY_ACTIVITIES=WINDOW_ACTIVITIES-{'guild_beast'}
WINDOW_CATCHUP=MERCHANT_TASKS|WINDOW_ACTIVITIES
HUB_ONLY_ROWS=(
    ('hub_login','登录',range(7),'00:00','24:00'),
    ('hub_bond','羁绊对决',range(7),'08:00','24:00'),
    ('hub_trial','试炼之地',[4],'19:25','20:00'),
)

def effective_rows(rows,enabled,merchant_watch=(),merchant_paused=False):
    def watched(row):
        return row['task'] in MERCHANT_TASKS and (row['task'] in merchant_watch or row.get('id') in merchant_watch)
    return [dict(r,enabled=bool(r.get('enabled') or watched(r)),
                 _monitor_enabled=bool(enabled and r.get('enabled') or not merchant_paused and watched(r))) for r in rows]
def minute(value, end=False):
    if end and value=='24:00':return 1440
    if end and isinstance(value,str) and value.startswith('次日'):return 1440+minute(value[2:])
    if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',str(value)):raise ValueError('时间请填写 HH:mm，例如 19:30')
    h,m=map(int,value.split(':'));return h*60+m

def defaults(tasks):
    from workflows import PARALLEL_TASKS
    rows=[]
    def add(key,days,start,end,opening='',suffix='',interval=0):
        rows.append(dict(id=key+suffix,task=key,label=tasks[key][0] if key in tasks else {'escort':'自动押镖','sage_field':'仙界战场','sage_arena':'仙界竞技场'}[key],
                         days=list(days),start=start,end=end,interval=interval,enabled=False,
                         mode='parallel' if key in PARALLEL_TASKS else 'serial',
                         available=key in tasks,opening=opening or '每日；以游戏状态为准'))
    timed={'weekend_dharma','worship','worship_field','world_boss','cat_quiz','black_market','traveling_market','jinchuuriki','rebel','guild_war','guild_beast','escort','sage_field','sage_arena'}
    for key in tasks:
        if key in timed or key in ('arena_rank','gates'):continue
        if key=='spacetime_potion':
            add(key,range(7),'05:00','24:00','日常收尾按本账号自动购买设置执行')
            rows[-1]['enabled']=True
            continue
        if key=='hub_spring':
            add(key,range(7),'00:00','24:00','每半小时及日常收尾检查：体力至少60时补觉醒材料，结束后低于150时尝试入浴')
            rows[-1]['enabled']=True
            continue
        resource=key.startswith('resource_') or key=='online_rewards'
        add(key,range(7),'00:00' if resource else '08:05','24:00' if resource else '23:59',interval=30 if resource else 0)
    add('worship',[6],'15:00','18:00','周日 15:00–18:00')
    add('worship_field',[0,3],'19:30','22:00','周一、四 19:30–22:00')
    if 'weekend_dharma' in tasks:
        add('weekend_dharma',[5,6],'05:05','次日05:00','周六、周日延续至次日05:00；以游戏剩余次数为准',interval=30)
    add('world_boss',[3],'20:10','21:00','周四 20:10–21:00')
    add('jinchuuriki',[3,4,6],'18:00','22:30','周四、五、日18:00–22:30；以游戏开放状态为准')
    add('rebel',[1],'20:10','20:40','周二20:10–20:40；以游戏开放状态为准')
    add('guild_war',[2,5],'19:30','21:45','周三／六监视整晚；按本服、跨服或混战资格入场，留场时由游戏续战',interval=1)
    add('guild_beast',[2,3,5,6],'17:55','23:00','按组织预约；开放时段至23:00，每5分钟检查',interval=5)
    add('cat_quiz',[4],'18:30','21:30','周五 18:30–21:30','_fri')
    add('cat_quiz',[5],'15:00','18:00','周六 15:00–18:00','_sat')
    for h in (8,11,14,17,20,23):add('black_market',range(7),f'{h:02d}:05','次日08:00' if h==23 else f'{h+3:02d}:00','每日刷新后5分钟；允许等待当前任务结束后补买',f'_{h}')
    for h in (12,18):add('traveling_market',range(7),f'{h}:05','18:00' if h==12 else '次日12:00','每日12:05／18:05；补买截至下次库存刷新',f'_{h}')
    add('escort',range(7),'11:05','14:00','每日11:00–14:00、18:00–21:00','_am')
    add('escort',range(7),'18:05','21:00','每日11:00–14:00、18:00–21:00','_pm')
    add('sage_field',[1,6],'19:30','20:05','周二、日19:30–20:05')
    add('sage_arena',[5],'15:30','16:05','周六15:30–16:05')
    for key,label,days,start,end in HUB_ONLY_ROWS:
        rows.append(dict(id=key,task=key,label=label,days=list(days),start=start,end=end,interval=0,
                         enabled=False,available=False,read_only=True,mode='serial',opening='只显示日常锻炼进度'))
    return rows

def single_job(row,profile,now):
    """Transient run. Never reserve, cancel or reschedule a normal timetable slot."""
    from group_tasks import GROUP_TASKS
    from workflows import PARALLEL_TASKS
    if not row.get('available') or row.get('read_only') or row['task'] not in PARALLEL_TASKS:
        raise ValueError('此行仅显示进度或尚未支持执行')
    now=as_beijing(now)
    job=next((j for j in Plan([dict(row,enabled=True)],now).poll(now,True,on_enable=True)
              if j['row_id']==row['id']),None)
    if not job:
        if row['task'] in WINDOW_ACTIVITIES|MERCHANT_TASKS|{'weekend_dharma'}:
            raise ValueError('当前不在此行的执行时段：'+row['start']+'–'+row['end'])
        job=dict(key='once/'+row['id']+'/'+now.isoformat(),task=row['task'],row_id=row['id'],
                 label=row['label'],at=now.isoformat(),until=(now+timedelta(minutes=90)).isoformat())
    job.update(single_run=True,mode='parallel',plan_row=dict(row),main_path=str(profile),
               single_profile=None if row['task'] in GROUP_TASKS else str(profile))
    if row['task'] not in WINDOW_ACTIVITIES|MERCHANT_TASKS|{'weekend_dharma'}:
        job['execution_until']=(now+timedelta(minutes=90)).isoformat()
    return job


def daily_batch(pending):
    from workflows import DAILY_TASKS
    jobs=[]
    for job in pending:
        if job['task'] not in DAILY_TASKS or job['task'] in MERCHANT_TASKS or job.get('weekend_scroll_accounts'):
            break
        jobs.append(job)
    return jobs

def validate(row):
    if row['task']=='hub_spring' and row['interval']:raise ValueError('泡温泉随日常收尾检查，重复间隔请设为0')
    if not row['days'] or any(type(d)!=int or d not in range(7) for d in row['days']):raise ValueError('请至少选择一个星期')
    if minute(row['start'])>=minute(row['end'],True) or minute(row['end'],True)-minute(row['start'])>1440:raise ValueError('截止时间须在开始后24小时内；跨日可填写次日08:00')
    if type(row['interval'])!=int or not 0<=row['interval']<=1440:raise ValueError('重复间隔为0（每天一次）或1–1440分钟')
    if minute(row['end'],True)>1440 and row['interval'] and row['task']!='weekend_dharma':raise ValueError('跨日时段请使用单次执行，重复任务请分成两行')
    if row['enabled'] and not row['available']:raise ValueError('此任务尚未接入执行器')
    if row.get('mode','serial') not in ('serial','parallel'):raise ValueError('多账号方式无效')

def verified_slot_history(job):
    task=job.get('task')
    if task not in ('quiz','world_boss'):return job
    from completion_history import LEGACY_QUIZ_MILESTONE,terminal
    reports=job.get('accounts',[])
    if task=='quiz':
        kept=[a for a in reports if (a.get('tasks') or {}).get(task)!=LEGACY_QUIZ_MILESTONE]
        message='待核对测验领奖状态'
    else:
        kept=[a for a in reports if a.get('status')!='finished'
              or task in a.get('waiting_tasks',[]) or terminal(task,(a.get('tasks') or {}).get(task))]
        message='旧九尾记录未确认实际战斗，待检查'
    unsupported=task=='world_boss' and job.get('status')=='finished' and not reports
    if len(kept)==len(reports) and not unsupported:return job
    job=dict(job,accounts=kept)
    if job['status']=='finished':
        job.update(status='cancelled',dispatched=False,message=message)
    return job

def slot_record(row, records, now):
    """Show the receipt for this occurrence; yesterday's success cannot clear today's box."""
    now=as_beijing(now)
    for record in reversed(records):
        if record['row_id']!=row['id'] or record['task']!=row['task']:continue
        at=as_beijing(datetime.fromisoformat(record['at']))
        until=as_beijing(datetime.fromisoformat(record['until']))
        if at>now:continue
        if at.date()!=now.date() and now>=until:continue
        if row['interval'] and now>=until and until<at.replace(hour=0,minute=0,second=0,microsecond=0)+timedelta(minutes=minute(row['end'],True)):
            continue
        return verified_slot_history(record)
    return None

def result_state(record):
    status=record['status']
    if status not in ('finished','failed','pending'):return status
    accounts=record.get('accounts',[])
    if not accounts:return 'failed' if status=='failed' else 'pending'
    task=record['task']
    pending=False
    for a in accounts:
        if task=='weekend_dharma' and a.get('weekend_errors'):return 'failed'
        skipped=task in (a.get('skipped_tasks') or [])
        if not skipped and (task in (a.get('failed_tasks') or {}) or a.get('status') in ('failed','interrupted','cancelled')):return 'failed'
        # Older helpers saved only the last task text, even on a deferred run.
        pending|=(skipped or a.get('status')!='finished' or task in (a.get('waiting_tasks') or [])
                  or waiting((a.get('tasks') or {}).get(task))
                  or task not in a.get('completed_tasks',a.get('tasks') or {}))
    return 'pending' if pending else 'finished'

def account_receipt(row,now,data):
    """Read the selected profile's receipt, bounded by this row's actual slot."""
    from workflows import DAILY_TASKS
    if data.get('day')!=str(now.date()):return {}
    task=row['task']
    final=data.get('confirmed',{}).get(row['id']) or data.get('confirmed',{}).get(task)
    def checked(receipt):
        # A contradictory legacy receipt is neither a success nor permission
        # to repeat an operation whose outcome is unknown.
        if receipt.get('status')=='completed' and waiting(receipt.get('message')):
            return dict(receipt,status='pending',source='conflict')
        return receipt
    if final and now.weekday() in row['days']:return checked(final)
    if task=='escort' and now.weekday() in row['days']:
        from completion_history import terminal
        for old in (data.get('records',{}).get(task,{}),*data.get('schedule',{}).values()):
            if (old.get('task',task)==task and old.get('status')=='completed'
                    and terminal(task,old.get('message'))):
                return dict(old,source='game')
    candidates=[checked(data.get('records',{}).get(task,{})),checked(data.get('schedule',{}).get(row['id'],{}))]
    if task=='world_boss':
        from completion_history import terminal
        candidates=[dict(r,status='pending',message='旧九尾记录未确认实际战斗，待检查')
                    if r.get('status')=='completed' and not terminal(task,r.get('message')) else r for r in candidates]
    if task in ('strong','sealed_ninja'):
        # Legacy rows sometimes inherited the captain's quota or used calendar days.
        candidates=[r for r in candidates if r.get('status')!='completed']
    from completion_history import FIVE_AM,valid_daily
    if task in FIVE_AM and not row['interval'] and now.weekday() in row['days']:
        return max((r for r in candidates if r and valid_daily(task,r,now)),key=lambda r:r['tick'],default={})
    day=now.replace(hour=0,minute=0,second=0,microsecond=0)
    lo,hi=minute(row['start']),minute(row['end'],True)
    for base in (day,day-timedelta(days=1)):
        if base.weekday() not in row['days']:continue
        start=base+timedelta(minutes=lo);end=base+timedelta(minutes=hi)
        if base!=day and not start<=now<end:continue
        manual_daily=task in DAILY_TASKS and task not in MERCHANT_TASKS and not row['interval'] and base==day
        if now<start and not manual_daily:continue
        if row['interval']:
            offset=min(max(0,int((now-start).total_seconds())//60),hi-lo-1)
            start+=timedelta(minutes=offset//row['interval']*row['interval'])
            end=min(end,start+timedelta(minutes=row['interval']))
        valid=[r for r in candidates if r and (
               r.get('at')==start.isoformat() if 'at' in r else
               (base if manual_daily else start).timestamp()<=r.get('tick',0)<end.timestamp())]
        return max(valid,key=lambda r:r.get('tick',0),default={})
    return {}

def completed_slot(profile,job,now=None,data=None):
    row=(job or {}).get('plan_row')
    if not row or row['task']!=job['task']:return None
    job=verified_slot_history(job)
    from task_board import progress_state
    from market_potions import now_beijing
    at=as_beijing(datetime.fromisoformat(job['at']))
    now=now or now_beijing()
    if not at<=now<datetime.fromisoformat(job.get('until') or job['at']):now=at
    # Recovery may have excluded an unreadable profile. Do not reopen its
    # files while selecting workers for the other accounts.
    if data is None and job.get('compatibility_retries') and job.get('retry_profiles') and str(profile) not in job['retry_profiles']:
        data={}
    if data is None:data=progress_state(profile,now)
    if row['task'] in MERCHANT_TASKS:
        from merchant_status import confirmed_market_result
        message=confirmed_market_result(data.get('merchant_receipts',{}),job)
        if message:
            return {'profile':str(profile),'status':'finished','message':'本账号本时段商人已处理',
                    'tasks':{row['task']:message},'completed_tasks':[row['task']]}
    receipt=account_receipt(row,now,data)
    if receipt.get('source')=='conflict':
        return {'profile':str(profile),'status':'pending','message':'旧回执矛盾，需核对游戏进度',
                'tasks':{row['task']:receipt['message']},'waiting_tasks':[row['task']]}
    if (row['task']=='quiz' and job.get('manual_quiz_check')
            and (not job.get('retry_profiles') or str(profile) in job['retry_profiles'])):
        from completion_history import terminal
        if receipt.get('status')!='completed' or not terminal('quiz',receipt.get('message')):
            return None  # Open the quiz and read the live question/reward state.
    if row['task']=='hub_spring' and receipt.get('tick',0)<job.get('spring_check_at',0):receipt={}
    if receipt.get('status')!='completed':
        if job.get('retry_profiles') and str(profile) not in job['retry_profiles']:
            prior=next((a for a in job.get('accounts',[]) if a.get('profile')==str(profile)),None)
            return dict(prior) if prior else {'profile':str(profile),'status':'skipped','message':'本账号没有本次待重试的异常','tasks':{}}
        if job.get('retry_after_quiz'):
            for previous in job.get('accounts',[]):
                if previous.get('profile')==str(profile) and row['task'] not in previous.get('quiz_deferred',[]):
                    return dict(previous)
    if receipt.get('status')=='resource_cooldown' and row['task'].startswith('resource_'):
        return {'profile':str(profile),'status':'pending','message':'本账号本时段已巡检，等待冷却',
                'tasks':{row['task']:receipt.get('message','等待冷却')},'waiting_tasks':[row['task']]}
    if receipt.get('status')!='completed':
        from completion_history import FIVE_AM,cycle_start
        if row['task'] in FIVE_AM and at<cycle_start(now):return None
        for previous in job.get('accounts',[]):
            if data is not None and data.get('completion_reset',0)>at.timestamp() and previous.get('status')=='finished':continue
            if previous.get('profile')==str(profile) and str(profile) in job.get('manual_hold_profiles',[]):
                return dict(previous)
            if (row['task'] not in ('strong','sealed_ninja') and previous.get('profile')==str(profile) and previous.get('status')=='finished'
                    and row['task'] in previous.get('completed_tasks',[])
                    and not waiting((previous.get('tasks') or {}).get(row['task']))
                    and row['task'] not in previous.get('waiting_tasks',[])):
                return dict(previous)
        if str(profile) in job.get('manual_hold_profiles',[]):
            return {'profile':str(profile),'status':'interrupted','message':'上次已启动但没有结束回执，需手动清理重试','tasks':{}}
        return None
    return {'profile':str(profile),'status':'finished','message':'本账号本时段已完成',
            'tasks':{row['task']:receipt.get('message','已完成')},'completed_tasks':[row['task']]}

def row_progress(row,record,now,profile,data):
    account=next((a for a in (record or {}).get('accounts',[]) if a.get('profile')==str(profile)),{})
    if row['task'] in MERCHANT_TASKS:
        from merchant_status import confirmed_market_result
        message=confirmed_market_result(data.get('merchant_receipts',{}),record)
        if message:return 'finished',message,account
    receipt=account_receipt(row,now,data)
    if row['task']=='guild_war' and not receipt and data.get('day')==str(now.date()):
        previous=data.get('records',{}).get('guild_war',{})
        if previous.get('tick') and now.weekday() in row['days'] and row['start']<=datetime.fromtimestamp(previous['tick'],now.tzinfo).strftime('%H:%M')<row['end']:
            receipt=previous
    if receipt.get('source') in ('game','hub','user'):return 'finished',receipt['message'],account
    # Per-slot history fills a gap when a later execution has replaced the
    # selected profile's latest task record. Never borrow another tab's result.
    from completion_history import FIVE_AM,cycle_start
    if account and row['task'] in FIVE_AM and datetime.fromisoformat(record['at'])<cycle_start(now):
        account={}
    if account and (not receipt or (record.get('source')!='manual' and
            datetime.fromisoformat(record['at']).timestamp()>receipt.get('tick',0))):
        phase=result_state(dict(record,accounts=[account],status='finished'))
        if phase=='finished' and row['task'] in ('strong','sealed_ninja'):return 'pending','待本账号确认剩余次数',account
        return phase,account.get('tasks',{}).get(row['task'],account.get('message','')),account
    status=receipt.get('status')
    phase={'completed':'finished','stopped':'failed','running':'running','pending':'pending','resource_cooldown':'pending','skipped':'pending'}.get(status,'')
    if status=='running' and now.timestamp()-receipt.get('tick',0)>90:phase='failed'
    if row['task']=='weekend_dharma' and receipt and data.get('weekend',{}).get('errors'):
        phase='failed'
    return phase,receipt.get('message',''),account

class Plan:
    def __init__(self, rows, now, records=()):
        self.rows=rows;self.cursor=as_beijing(now);self.records=[]
        for r in records if isinstance(records,list) else []:
            try:
                if not isinstance(r,dict) or not all(isinstance(r[k],str) for k in ('key','row_id','task','label','at','until','status','message')):continue
                if r['task'] in RETIRED_TASKS or r['row_id'] in RETIRED_TASKS:continue
                as_beijing(datetime.fromisoformat(r['until']));as_beijing(datetime.fromisoformat(r['at']))
                self.records.append(verified_slot_history(dict(r)))
            except (ValueError,KeyError,TypeError):continue
        self.records=self.records[-2048:];self.order={r['id']:i for i,r in enumerate(rows)}
        # A process crash must not replay uncertain purchases or activity entries.
        for r in self.records:
            if r.get('status')=='queued' and not r.get('dispatched') and not r.get('manual_scan'):continue
            if r.get('status')=='queued' and (r.get('retry_after_quiz') or r.get('retry_market_key') and not r.get('dispatched')):continue
            if r.get('status')=='queued' and r.get('manual_scan') and not r.get('dispatched'):
                r.update(status='cancelled',dispatched=False,message='上次未启动，可继续课程表')
                continue
            if r.get('status') in ('queued','running'):r.update(status='interrupted',message='上次助手中断，本时点不重复执行')
    def poll(self, now, enabled, merchant_watch=(), on_enable=False, daily_round=False):
        now=as_beijing(now);before=self.cursor;self.cursor=max(self.cursor,now)
        watching=set(merchant_watch)
        if not enabled and not watching:return []
        gap=now-before>timedelta(seconds=120)
        if not on_enable and not gap:
            if now<=before:return []
            # All scheduled slots start on a minute boundary. Pending retries
            # and expirations are still evaluated by pending() on every tick.
            if now.replace(second=0,microsecond=0)<=before:return []
        days={now.date(),(now-timedelta(days=1)).date()} if on_enable or gap else {before.date(),now.date(),(now-timedelta(days=1)).date()}
        known={r['key']:r for r in self.records};due=[]
        for day in days:
            midnight=datetime(day.year,day.month,day.day,tzinfo=BEIJING)
            for row in self.rows:
                if row['task'] in ('hub_spring','spacetime_potion'):continue  # Inserted at the tail of eligible rounds below.
                # Recover enabled daily slots too after a delayed timer or sleep.
                monitored=row['task'] in MERCHANT_TASKS and (row['id'] in watching or row['task'] in watching)
                if not (enabled and row['enabled'] or monitored) or not row['available'] or day.weekday() not in row['days']:continue
                start,end=minute(row['start']),minute(row['end'],True)
                for t in range(start,end,row['interval'] or 1440):
                    at=midnight+timedelta(minutes=t);key=f'{day}/{row["id"]}/{t}'
                    expiry=midnight+timedelta(minutes=min(end,t+row['interval']) if row['interval'] else end)
                    in_window=at<=now<expiry if on_enable or gap else before<at<=now
                    if in_window and key in known:
                        old=known[key]
                        if on_enable and old['status']=='cancelled' and old.get('dispatched') is False:
                            old.update(status='queued',message='重新启用课程表，恢复尚未启动的任务')
                            due.append(old)
                    elif in_window:
                        record=dict(key=key,row_id=row['id'],task=row['task'],label=row['label'],mode=row.get('mode','serial'),at=at.isoformat(),until=expiry.isoformat(),status='queued',message='等待执行')
                        if row['task'] in ('guild_war','guild_beast'):
                            record['execution_until']=(midnight+timedelta(minutes=end)).isoformat()
                        due.append(record)
        from workflows import DAILY_TASKS,RESOURCE_TASKS
        regular_daily=any(j['task'] in DAILY_TASKS and j['task'] not in MERCHANT_TASKS and j['task'] not in RESOURCE_TASKS for j in due)
        shop=next((r for r in self.rows if r['task']=='spacetime_potion' and r['enabled']),None)
        if enabled and shop and (daily_round or regular_daily):
            from completion_history import cycle_start
            cycle=cycle_start(now)
            if cycle.weekday() in shop['days']:
                key=f"{cycle.date()}/{shop['id']}/tail"
                if key not in known:
                    due.append(dict(key=key,row_id=shop['id'],task=shop['task'],label=shop['label'],mode=shop['mode'],
                                    at=cycle.isoformat(),until=(cycle+timedelta(days=1)).isoformat(),
                                    status='queued',message='等待日常结束后处理商店'))
        half_hour=on_enable or int(now.timestamp())//1800 > int(before.timestamp())//1800
        if enabled and (half_hour or daily_round or any(j['task'] in DAILY_TASKS and j['task'] not in MERCHANT_TASKS and j['task'] not in RESOURCE_TASKS for j in due)):
            spring=next((r for r in self.rows if r['task']=='hub_spring' and r['enabled']),None)
            if spring:
                midnight=now.replace(hour=0,minute=0,second=0,microsecond=0)
                for day in (midnight,midnight-timedelta(days=1)):
                    start=minute(spring['start']);at=day+timedelta(minutes=start)
                    until=day+timedelta(minutes=minute(spring['end'],True))
                    if day.weekday() not in spring['days'] or not at<=now<until:continue
                    key=f"{day.date()}/{spring['id']}/{start}"
                    job=dict(key=key,row_id=spring['id'],task='hub_spring',label=spring['label'],mode=spring['mode'],
                             at=at.isoformat(),until=until.isoformat(),status='queued',message='等待本轮日常收尾',spring_check_at=now.timestamp())
                    previous=known.get(key)
                    if previous is None:due.append(job)
                    elif previous['status'] not in ('queued','running'):
                        previous.clear();previous.update(job);due.append(previous)
                    break
        due.sort(key=lambda r:(r['until'],r['at'],self.order[r['row_id']]))
        self.records=(self.records+[job for job in due if job['key'] not in known])[-2048:]
        return due
    def retry_compatibility(self,now,report,enabled,manual_keys=(),log=None):
        """Reopen only explicit compatibility waits, never a failed/unknown operation."""
        from task_board import progress_state
        from completion_history import FIVE_AM,cycle_start
        if not report.checked_at or report.checked_at>now.timestamp() or not (enabled or manual_keys):return []
        rows={r['id']:r for r in self.rows if r['available'] and r['enabled']}
        states={};queued=[]
        for job in self.records:
            key=job['task']
            if (job['status'] not in ('pending','failed','finished') or key in TRANSACTION_TASKS
                    or key in report.blocked or not enabled and job['key'] not in manual_keys):continue
            row=rows.get(job['row_id'])
            if not row or row['task']!=key:continue
            start=as_beijing(datetime.fromisoformat(job['at']))
            if not start<=now<as_beijing(datetime.fromisoformat(job['until'])):continue
            if key in FIVE_AM and start<cycle_start(now):continue
            targets={}
            for account in job.get('accounts',[]):
                profile=account.get('profile')
                message=(account.get('tasks') or {}).get(key)
                if (not profile or account.get('status') not in ('finished','pending') or not waiting(message)
                        or key not in (account.get('waiting_tasks') or []) or account.get('failed_tasks')
                        or key in (account.get('completed_tasks') or []) or profile in job.get('manual_hold_profiles',())):
                    continue
                wait=account.get('compatibility_wait') or {}
                if report.checked_at<=wait.get('tick',0):continue
                revision=report.revision(message,verified=True)
                if not revision or revision==wait.get('revision'):continue
                if profile not in states:
                    try:states[profile]=progress_state(profile,now)
                    except OSError as error:
                        states[profile]=None
                        note=f"模块复查跳过账号 {account.get('name') or profile}，进度不可读：{error}"
                        if log:log(note)
                        else:
                            import logging
                            logging.getLogger(__name__).warning(note)
                if states[profile] is None:continue
                receipt=account_receipt(row,now,states[profile])
                if receipt and (receipt.get('status')!='pending' or receipt.get('source')=='conflict'
                                or receipt.get('message')!=message):continue
                since=max(receipt.get('tick',0),wait.get('tick',0))
                if not 0<since<report.checked_at:continue
                if revision!=(job.get('compatibility_retries') or {}).get(profile):
                    targets[profile]=revision
            if not targets:continue
            # The row may have been edited since its original reservation.
            current=Plan([row],now).poll(now,True,on_enable=True)
            if not any(j['key']==job['key'] and j['at']==job['at'] and j['until']==job['until'] for j in current):
                continue
            job.setdefault('compatibility_retries',{}).update(targets)
            job.update(status='queued',dispatched=False,retry_profiles=sorted(targets),
                       message='模块已更新，等待按账号复查')
            queued.append(job)
        return queued

    def queue_current(self,now,accounts):
        """Share timer reservations and skip completed accounts before starting a worker."""
        from task_board import progress_state
        if not accounts:raise ValueError('没有已打开的账号')
        self.initial_checks(now)
        states={path:progress_state(path,now) for _,path in accounts}
        rows={r['id']:r for r in self.rows}
        existing={j['key']:j for j in self.records}
        current=Plan(self.rows,now).poll(now,True,on_enable=True,daily_round=True)
        from completion_history import cycle_start
        quiz=next((r for r in self.rows if r['task']=='quiz' and r['enabled'] and r['available']
                   and now.weekday() in r['days']),None)
        if quiz and not any(j['task']=='quiz' for j in current):
            start=cycle_start(now)
            current.append(dict(key=f"{start.date()}/{quiz['id']}/manual",row_id=quiz['id'],task='quiz',
                                label=quiz['label'],mode=quiz['mode'],at=start.isoformat(),
                                until=(start+timedelta(days=1)).isoformat(),status='queued',message='手动核对测验剩余题目和奖励'))
        queued=set(); complete=0
        for candidate in current:
            job=existing.get(candidate['key'])
            if job is None:
                job=candidate
                self.records.append(job)
            if job is not candidate and job['task']=='hub_spring' and job['status']!='running':
                job.clear()
                job.update(candidate)
            previous={a.get('profile') for a in job.get('accounts',[])}
            status=job['status']
            # A confirmed wait or offline skip can be checked again. Preserve
            # ambiguous results if a newly opened tab needs this same occurrence.
            reports=job.get('accounts',[])
            if status=='running':continue
            if job['task']=='quiz':
                job['manual_quiz_check']=True
                job['until']=(cycle_start(now)+timedelta(days=1)).isoformat()
                job.pop('not_before',None)
            # The explicit retry button narrows one run. A new full scan checks all open accounts.
            retry_profiles=job.pop('retry_profiles',())
            retrying=retry_profiles if status=='queued' else ()
            held=set(job.get('manual_hold_profiles',[]))
            held.update(a['profile'] for a in reports if a.get('profile') and
                        (a.get('status') in ('failed','interrupted','cancelled') or a.get('failed_tasks')))
            if status in ('interrupted','cancelled','failed') and job.get('dispatched') is not False:
                scope=job.get('dispatch_profiles',job.get('manual_profiles'))
                for path,data in states.items():
                    if path in previous:continue
                    receipt=account_receipt(rows[job['row_id']],now,data)
                    if (scope is not None and path in scope or scope is None and not reports
                            or receipt.get('status') in ('running','stopped')):
                        held.add(path)
            job['manual_hold_profiles']=sorted(held.difference(retrying))
            query=dict(job,plan_row=rows[job['row_id']])
            receipts=[]
            for name,path in accounts:
                receipt=completed_slot(path,query,now,states[path])
                if receipt:receipts.append(dict(receipt,name=name))
            if len(receipts)==len(accounts):
                # Preserve results for tabs closed between manual scans.
                old=[a for a in job.get('accounts',[]) if a.get('profile') not in states]
                if all(a.get('status')=='interrupted' for a in receipts) and status=='interrupted':
                    job['accounts']=old+receipts
                    continue
                job.update(accounts=old+receipts,status='finished',message='已复用本时段账号记录')
                job['status']=result_state(job)
                if job['status'] in ('finished','pending'):complete+=1
            else:
                job.update(status='queued',manual_scan=True,manual_profiles=sorted(states),dispatched=False,
                           message='有账号尚未完成，等待补跑')
                queued.add(job['key'])
        return queued,complete,len(current)

    def initial_checks(self,now,watching=(),enabled=True):
        rows=[r for r in self.rows if r['task'] in STARTUP_CHECKS|WINDOW_CATCHUP]
        known={j['key']:j for j in self.records}
        for candidate in Plan(rows,now).poll(now,enabled,watching,on_enable=True):
            job=known.get(candidate['key'])
            if not job:
                job=candidate
                self.records.append(job)
            elif job['status']=='cancelled' and job.get('dispatched') is False:
                job.update(status='queued',message='等待启用时巡检')
            if job['status']=='queued' and job['task'] in STARTUP_CHECKS:job['initial_check']=True

    def retry_failed(self,row,profile,now,visible_failure):
        current=Plan([dict(row,enabled=True)],now).poll(now,True,on_enable=True,daily_round=True)
        if not current:raise ValueError('该项目当前不在执行时段')
        candidate=current[0]
        job=next((j for j in self.records if j['key']==candidate['key']),None)
        if job and job['status'] in ('running','queued'):raise ValueError('该项目已在执行或排队')
        targets={a['profile'] for a in (job or {}).get('accounts',[]) if a.get('profile') and
                 (a.get('status') in ('failed','interrupted','stopped') or row['task'] in (a.get('failed_tasks') or {}))}
        if visible_failure:targets.add(str(profile))
        if not targets:raise ValueError('该时段没有可重试的异常账号')
        return self.queue_retry(candidate,job,targets)

    def queue_retry(self,candidate,job,targets):
        if job is None:
            job=candidate
            self.records.append(job)
        job.update(status='queued',message='异常已清理，等待重试',retry_profiles=sorted(targets),
                   manual_hold_profiles=[],manual_scan=True,dispatched=False)
        job.pop('not_before',None)
        return job

    def retry_all_failed(self,now,accounts,market_key=None):
        from task_board import progress_state
        if not accounts:raise ValueError('没有已打开的账号')
        states={path:progress_state(path,now) for _,path in accounts}
        # An explicit retry also covers a previously run row whose checkbox was later cleared.
        rows=[dict(row,enabled=True) for row in self.rows if row['available'] and not row.get('read_only')
              and (not market_key or row['enabled'] and row['task'] not in MERCHANT_TASKS)]
        by_id={row['id']:row for row in rows}
        existing={job['key']:job for job in self.records}
        queued=[]
        for candidate in Plan(rows,now).poll(now,True,on_enable=True,daily_round=True):
            job=existing.get(candidate['key'])
            merge=bool(market_key and job and job['status']=='queued' and job.get('retry_market_key')==market_key)
            if job and job['status'] in ('running','queued') and not merge:continue
            row=by_id[candidate['row_id']]
            targets=[]
            for path,data in states.items():
                phase,_,account=row_progress(row,job,now,path,data)
                if phase in ('failed','interrupted'):
                    targets.append(path)
                elif not phase and job and job['status'] in ('interrupted','failed','cancelled') and (
                        path in job.get('manual_hold_profiles',()) or not account and job.get('dispatched') and
                        path in job.get('dispatch_profiles',job.get('manual_profiles',()))):
                    targets.append(path)
            if targets:
                if merge:targets.extend(job.get('retry_profiles',[]))
                retry=self.queue_retry(candidate,job,set(targets))
                if market_key:retry['retry_market_key']=market_key
                queued.append(retry)
        return queued

    def resume_cat_window(self,now):
        # The signup page asks the server whether to register, enter, or wait.
        # Resume only on startup/re-enable, using the original reservation.
        now=as_beijing(now)
        rows={r['id']:r for r in self.rows if r['task']=='cat_quiz' and r['available'] and r['enabled']}
        for job in self.records:
            row=rows.get(job['row_id'])
            old_timeout=job['status']=='failed' and any('cat_wait' in a.get('message','') or 'ambiguous_panel:com.tencent.morefun.naruto.plugin.knowledgeTest' in a.get('message','') for a in job.get('accounts',[]))
            if not row or job['task']!='cat_quiz' or job['status'] not in ('interrupted','cancelled') and not old_timeout:continue
            start=as_beijing(datetime.fromisoformat(job['at']))
            if start.weekday() not in row['days'] or start.strftime('%H:%M')!=row['start']:continue
            if start<=now<as_beijing(datetime.fromisoformat(job['until'])) and minute(row['start'])<=now.hour*60+now.minute<minute(row['end'],True):
                job.update(status='queued',message='重新查询喵问答报名及入场状态')
                job.pop('not_before',None)
        # Recover incomplete entry attempts after an update during the live slot.
        boss_rows={r['id']:r for r in self.rows if r['task']=='world_boss' and r['enabled'] and r['available']}
        for job in self.records:
            if job['row_id'] not in boss_rows or job['status'] not in ('failed','interrupted'):continue
            if datetime.fromisoformat(job['at'])<=now<datetime.fromisoformat(job['until']):
                job.update(status='queued',dispatched=False,manual_hold_profiles=[],message='重新核对各账号九尾地图')
        rows.update(boss_rows)
        # The helper may have been closed at the start of this signup window.
        known={job['key'] for job in self.records}
        for job in Plan(list(rows.values()),now).poll(now,True,on_enable=True):
            if job['key'] not in known:self.records.append(job)
    def pending(self,now):
        now=as_beijing(now)
        for r in self.records:
            if r['status']=='queued' and now>=datetime.fromisoformat(r['until']):r.update(status='expired',message='已过执行窗口，不再补跑')
        modes={row['id']:row.get('mode','serial') for row in self.rows}
        def ready(r):
            if r['status']!='queued':return False
            if r['row_id'] in modes and not r.get('weekend_scroll_accounts'):
                r['mode']=modes[r['row_id']]
            try:return not r.get('not_before') or now>=datetime.fromisoformat(r['not_before'])
            except (ValueError,TypeError):return False
        def priority(job):
            task=job['task']
            return (task!='escort',task not in WINDOW_PRIORITY_ACTIVITIES,
                    task not in ('world_boss','cat_quiz','sage_field','sage_arena','guild_war','rebel'),
                    task=='spacetime_potion',task=='hub_spring',task not in MERCHANT_TASKS,
                    not job.get('initial_check'),job['until'],job['at'],self.order.get(job['row_id'],999))
        return sorted((job for job in self.records if ready(job)),key=priority)
    def cancel_pending(self,reason):
        for r in self.records:
            if r['status']=='queued':
                r.setdefault('dispatched',False)
                r.update(status='cancelled',message=reason)

def restore_rows(saved, tasks, *, migrate_modes=False):
    rows=defaults(tasks);by_id={r.get('id'):r for r in saved if isinstance(r,dict)} if isinstance(saved,list) else {}
    old_windows=(('guild_war','19:30','19:40'),('guild_war_round2','20:15','20:25'),('guild_war_round3','21:00','21:10'))
    present=[(by_id[key],start,end) for key,start,end in old_windows if key in by_id]
    if present:
        first=present[0][0]
        standard=all(r.get('start',start)==start and r.get('end',end)==end and r.get('interval',1)==1 and
                     all(r.get(k)==first.get(k) for k in ('days','enabled','mode')) for r,start,end in present)
        if standard:
            by_id['guild_war']={k:first[k] for k in ('days','enabled','mode') if k in first}
        elif any(key in by_id for key,_,_ in old_windows[1:]):
            # Keep deliberately customized or disabled legacy windows across upgrades.
            base=next(r for r in rows if r['id']=='guild_war')
            for key,start,end in reversed(old_windows[1:]):
                if key in by_id:rows.insert(rows.index(base)+1,dict(base,id=key,start=start,end=end))
    for row in rows:
        if row.get('read_only'):continue
        previous=by_id.get(row['id'],{})
        if row['id']=='online_rewards' and previous.get('interval')==0:
            previous=dict(previous,interval=30)
            if (previous.get('start'),previous.get('end'))==('08:05','23:59'):
                previous.update(start='00:00',end='24:00')
        if row['id']=='home_orders' and 'home_orders' not in by_id:
            previous=by_id.get('home', {})
        if row['task']=='hub_spring' and previous.get('read_only'):previous={}
        if (row['id']=='guild_beast' and previous.get('opening')=='按组织预约；每5分钟检查，未开放不组队'
                and previous.get('start')=='17:55' and previous.get('end')=='22:00' and previous.get('interval')==5
                and previous.get('days')==row['days']):
            previous=dict(previous,end=row['end'])
        if (row['task']=='weekend_dharma' and previous.get('label')=='周末福利（达摩挑战）'
                and previous.get('start')=='05:05' and previous.get('end')=='24:00' and previous.get('interval')==0):
            previous=dict(previous,interval=row['interval'])
        if (row['task']=='weekend_dharma' and previous.get('start')=='05:05'
                and previous.get('end')=='24:00' and previous.get('interval')==30):
            previous=dict(previous,end=row['end'])
        if row['id'] in ('black_market_23','traveling_market_18') and previous.get('end')=='24:00' and previous.get('start')==row['start'] and not previous.get('interval'):
            previous=dict(previous,end=row['end'])
        if row['task']=='guild_war':
            if row['id']=='guild_war' and previous.get('start')=='19:00' and previous.get('end')=='22:00' and previous.get('interval')==5:
                previous={k:v for k,v in previous.items() if k not in ('start','end','interval')}

        candidate=dict(row,**{k:previous[k] for k in ('days','start','end','interval','enabled','mode') if k in previous})
        if migrate_modes and row['mode']=='parallel':
            candidate['mode']='parallel'
        candidate['enabled']=bool(candidate['enabled']) and candidate['available']
        try:validate(candidate);row.update(candidate)
        except (ValueError,TypeError):pass
    return rows
