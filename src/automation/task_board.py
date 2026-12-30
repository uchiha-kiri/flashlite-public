"""Per-account today's configured tasks, with explicit execution receipts."""
from pathlib import Path
from datetime import datetime,timedelta
import json,threading,time
from engine import save_json
from market_potions import now_beijing
from daily_native import RETIRED_TASKS

_lock=threading.RLock()
def load(path):
    try:
        value=json.loads(Path(path).read_text('utf-8-sig'))
        return value if isinstance(value,dict) else {}
    except (OSError,ValueError):return {}

def board_day(state,now):
    from completion_history import FIVE_AM,valid_daily
    today=str(now.date())
    if state.get('day')!=today:
        state=dict(day=today,records={key:r for key,r in state.get('records',{}).items()
                   if key in FIVE_AM and valid_daily(key,r,now)})
    else:
        for group in ('records','schedule'):
            if group in state:
                state[group]={k:r for k,r in state[group].items()
                              if r.get('task',k) not in RETIRED_TASKS and
                              (r.get('task',k) not in FIVE_AM or valid_daily(r.get('task',k),r,now))}
        current=state.get('current',{})
        if current.get('key') in RETIRED_TASKS or (current.get('key') in FIVE_AM and not valid_daily(current['key'],current,now)):
            state.pop('current',None)
    from completion_history import LEGACY_QUIZ_MILESTONE
    for group in ('records','schedule'):
        records=state.get(group,{})
        if records.get('quiz',{}).get('message')==LEGACY_QUIZ_MILESTONE:records.pop('quiz')
    return state

def progress_state(profile,now):
    from completion_history import confirmed,dashboard,HUB_NOTES,terminal
    directory=Path(profile)/'automation'
    state=load(directory/'task-board-state.json')
    state=board_day(state,now)
    market=load(directory/'merchant-runs.json').get('records')
    state['merchant_receipts']=market if isinstance(market,dict) else {}
    if now.hour<5:
        from completion_history import previous_schedule,cycle_start
        for key,r in previous_schedule(Path(profile),cycle_start(now)).items():
            if key!='sealed_ninja':state['records'].setdefault(key,r)
    observed=dashboard(profile,now)
    state['confirmed']=dict(confirmed(profile,now,observed))
    from sealed_progress import SealedProgress
    from engine import Halt
    try:
        sealed=SealedProgress(profile,lambda:now)
        if sealed.completed_at and sealed.completed_at<=now:
            from completion_history import receipt
            state['confirmed']['sealed_ninja']=receipt(sealed.limit_message(),sealed.completed_at,'game')
    except Halt:
        pass  # A missing confirmation must never turn a board row green.
    for key in ('sealed_ninja','strong'):
        row=state.get('records',{}).get(key)
        if key not in state['confirmed'] and row and row.get('status')=='completed':
            state['records'][key]=dict(row,status='pending',message='待本账号确认剩余次数')
    from completion_reset import cutoff
    reset=cutoff(profile);state['completion_reset']=reset
    if reset:
        for group in ('records','schedule','confirmed'):
            state[group]={k:r for k,r in state.get(group,{}).items() if r.get('status') not in ('completed','skipped') or r.get('tick',0)>reset}
    state['hub_observed']=observed
    state['hub_notes']={k:message for k,message in observed.items() if k in HUB_NOTES and not terminal(k,message)}
    return state

def plan(config,table=None,now=None):
    from workflows import TASKS,DAILY_TASKS
    from timetable import minute
    now=now or now_beijing();table=table or {}
    merged=table.get('daily_source')=='timetable'
    chosen={} if merged else {k:dict(key=k,label=TASKS[k][0].split('（')[0],ready=True) for k in DAILY_TASKS if k in TASKS and config.get('tasks',{}).get(k,{}).get('enabled')}
    for row in table.get('rows',[]):
        key=row.get('task')
        if not row.get('enabled') or not row.get('available') or key not in TASKS or key in ('gates','arena_rank'):continue
        try:
            clock=now.hour*60+now.minute;start=minute(row['start']);end=minute(row['end'],True)
            today=now.weekday() in row.get('days',[])
            overnight=(now.weekday()-1)%7 in row.get('days',[]) and clock+1440<end
            ready=overnight or today and start<=clock<end
        except (KeyError,ValueError):continue
        if not ready and (not today or merged and clock>=end):continue
        if key not in chosen or ready and not chosen[key]['ready']:
            chosen[key]=dict(key=key,label=TASKS[key][0].split('（')[0],ready=ready,window=row['start']+'–'+row['end'],row_id=row.get('id'))
    return [chosen[k] for k in TASKS if k in chosen]

def snapshot(profile,config=None,table=None,now=None):
    now=now or now_beijing();directory=Path(profile)/'automation'
    config=config if config is not None else load(directory/'settings.json')
    if table is None:
        from rotation import profile_root
        table=load(profile_root(profile)/'automation/timetable.json')
    state=progress_state(profile,now)
    records=state.get('records',{})
    by_id={r.get('id'):r for r in table.get('rows',[])}
    rows=[]
    for row in plan(config,table,now):
        r=records.get(row['key'],{})
        if r.get('slot')!=slot(row['key'],now):r={}
        r=state['confirmed'].get(row['key'],r)
        if table.get('daily_source')=='timetable':
            from timetable import account_receipt,completed_slot,slot_record
            configured=by_id[row['row_id']]
            r=account_receipt(configured,now,state)
            history=slot_record(configured,table.get('records',[]),now)
            if row['ready'] and history and now<datetime.fromisoformat(history['until']):
                previous=completed_slot(profile,dict(history,plan_row=configured),now,state)
                if previous and previous['status']=='finished':continue
        status=r.get('status','unknown');message=r.get('message','未核对')
        if status=='completed':continue
        if status=='resource_cooldown':status='pending'
        if status=='running' and now.timestamp()-r.get('tick',0)>90:status='stopped';message='运行状态已过期，待重新核对'
        if not row['ready'] and status not in ('completed','running'):message='当前不在开放时段 '+row.get('window','')
        rows.append(dict(row,status=status,message=str(message)[:90],tick=r.get('tick',0)*1000))
    expiry=datetime.combine(now.date()+timedelta(days=1),datetime.min.time(),tzinfo=now.tzinfo).timestamp()*1000
    from merchant_status import account_merchant_status
    merchant=account_merchant_status(load(directory/'merchant-runs.json'),state.get('current') if state.get('day')==str(now.date()) else None,now)
    return dict(day=str(now.date()),expires=expiry,rows=rows,merchant=merchant,completion_reset=state.get('completion_reset',0))

def remaining(profile,config,table=None,now=None):
    return [r['key'] for r in snapshot(profile,config,table,now)['rows'] if r['ready'] and r['status']!='completed']

def publish(profile,config=None,table=None):
    with _lock:
        data=snapshot(profile,config,table)
        path=Path(profile)/'automation/task-board.json'
        if load(path)!=data:save_json(path,data)
        return data

def slot(key,now):
    m=now.hour*60+now.minute
    if key=='black_market':return max((h*60+5 for h in (8,11,14,17,20,23) if h*60+5<=m),default=-1)
    if key=='traveling_market':return max((h*60+5 for h in (12,18) if h*60+5<=m),default=-1)
    if key.startswith('resource_'):return m//30
    return 0

def scheduled_daily_receipts(profile,keys,now):
    """Only borrow the latest real observation for this account and occurrence."""
    from workflows import DAILY_TASKS,RESOURCE_TASKS
    data=progress_state(profile,now)
    selected=set(keys)&set(DAILY_TASKS)
    found={k:r for k,r in data['confirmed'].items() if k in selected}
    for row_id,r in data.get('schedule',{}).items():
        key=r.get('task',row_id)
        if key not in selected:
            # Older merchant receipts use IDs such as black_market_14.
            key=next((k for k in ('black_market','traveling_market') if row_id.startswith(k+'_')),None)
        if key not in selected:continue
        latest=data.get('records',{}).get(key,{})
        if not r.get('tick') or r['tick']!=latest.get('tick') or r.get('slot')!=slot(key,now):continue
        status=r.get('status')
        if status!=latest.get('status') or not (status=='completed' or status=='resource_cooldown' and key in RESOURCE_TASKS):continue
        timed=key in RESOURCE_TASKS or key in ('black_market','traveling_market') or r.get('interval')
        if timed and r.get('until') and now>=datetime.fromisoformat(r['until']):continue
        found[key]=r
    return found

class Recorder:
    def __init__(self,profile,config,log=lambda text:None):self.log=log;self.profile=Path(profile);self.config=config;self.key=None;self.last=0;self.status='';self.message=''
    def mark(self,key,status,message=''):
        try:self._mark(key,status,message)
        except (OSError,ValueError,TypeError) as error:self.log('游戏任务列表进度保存失败：'+str(error))
    def _mark(self,key,status,message=''):
        with _lock:
            now=now_beijing();path=self.profile/'automation/task-board-state.json';data=load(path)
            if status=='completed':
                from completion_history import remember
                remember(self.profile,key,str(message),now)
            data=board_day(data,now)
            data['records'][key]=dict(status=status,message=str(message),tick=now.timestamp(),slot=slot(key,now))
            job=self.config.get('_timetable_row')
            if job and job['task']==key:
                data.setdefault('schedule',{})[job['row_id']]=dict(data['records'][key],task=key,at=job['at'],until=job.get('until'),interval=job.get('interval',0))
            from workflows import TASKS
            data['current']=dict(key=key,label=TASKS.get(key,(key,))[0],status=status,message=str(message),tick=now.timestamp())
            save_json(path,data)
            # Prefer this profile's saved selection, not a single scheduled task's temporary queue.
            cfg=load(self.profile/'automation/settings.json') or self.config
            publish(self.profile,cfg)
        self.key=key;self.status=status;self.message=str(message);self.last=time.monotonic()
    def note_weekend(self,rows,errors):
        with _lock:
            path=self.profile/'automation/task-board-state.json'
            now=now_beijing();data=load(path)
            data=board_day(data,now)
            value=dict(rows=rows,errors=errors)
            data['weekend']=value
            try:save_json(path,data)
            except OSError as error:self.log('周末福利账号进度保存失败：'+str(error))
    def pulse(self):
        if self.key and self.status=='running' and time.monotonic()-self.last>=15:self.mark(self.key,self.status,self.message)
