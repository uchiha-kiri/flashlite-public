"""Keep terminal game receipts separate from later attempts on the same account."""
from datetime import datetime,timedelta
from pathlib import Path
import hashlib
import json
import threading
import re
from functools import lru_cache
from account_run_log import log_directory
from engine import save_json
from daily_native import RETIRED_TASKS

FILE_NAME='timetable-completed.json'
LEGACY_QUIZ_MILESTONE='日常锻炼：忍者测验剩余奖励次数为零'
FINAL_MESSAGES={
    'online_rewards':('每日在线礼包三档均已确认领取',),
    'home_orders':('受命所今日指派和奖励清理已完成',),
    'escort':('押镖今日次数已用完，午间和晚间共用每日额度','押镖未开放或今日次数已用完，已领取 3 次'),
    'hub_plenty':('丰饶之间今日开放试炼的扫荡次数已用完',),
    'wanted':('今日通缉任务已完成并退出，继续下一项',),
    'rank':('排位次数已用完，未购买次数',),
    'spacetime':('时空间可用挑战次数已用完，未购买次数','时空间挑战赛当前未开放，已跳过','时空间当前没有可挑战对手，已跳过'),
    'ninja_exam':('忍考扫荡已完成并退出','忍考已完成，当前无可扫荡关卡'),
    'skill_books':('两个困难技能书副本今日次数已用完','今日技能书扫荡（两个困难宝库）次数已核对完成'),
    'infinite_illusion':('今日无限幻象次数已核对完成',),
    'spacetime_potion':('今日商店已处理',),
    'home':('日常家园：问好检查已结束；本轮已领取点券，许愿树仍显示成熟，已跳过重复领取；不重复许愿，继续后续日常',),
    'guild':(), 'activity_rewards':(), 'training_record':(),
    'arena':('竞技场任务奖励已全部领取，停止休闲匹配',),
    'survival':('生存演习完成：已按积分上限战斗、领取可领奖励并处理一次免费重置','生存演习已达积分上限、无待领奖励，且免费重置次数已用完'),
    'team':('组队副本奖励次数已用完，未购买次数',),
    'strong':('强者降临普通奖励次数已用完',),
    'quiz':('忍者测验奖励已领取，已退出测验',),
    'world_boss':(),
    'cat_quiz':('喵问答结算已确认',),
    'sage_field':('仙界战场活动已结束，已确认离场',),
    'sage_arena':('仙界活动已结束','仙界活动已结束，奖励以游戏结算为准'),
    'guild_beast':('通灵兽抓捕奖励次数已用完',),
}
_lock=threading.RLock()
HUB_RESULTS=(
    ('team','日常锻炼：组队副本剩余奖励次数为零'),
    ('strong','日常锻炼：强者指标已达成，周次数以副本回报为准'),
    ('quiz','日常锻炼：忍者测验指标已达成，领奖以测验页面为准'),
    ('cat_quiz','限时活动：本账号已获得喵问答活跃值'),
    ('sage_arena','限时活动：本账号已获得仙界竞技场活跃值'),
    ('hub_login','日常锻炼：登录次数已达成'),
    ('arena','日常锻炼：竞技场任务数已达成'),
    ('ninja_exam','日常锻炼：忍者考试剩余奖励次数为零'),
    ('hub_plenty','日常锻炼：丰饶指标已达成，剩余次数以副本为准'),
    ('survival','日常锻炼：生存演习剩余重置次数为零'),
    ('hub_spring','日常锻炼：泡温泉剩余奖励时间为零'),
    ('wanted','日常锻炼：通缉指标已达成，交付状态以通缉任务为准'),
    ('hub_bond','限时活动：羁绊对决活跃值已领'),
    ('escort_am','限时活动：午间押镖剩余奖励次数为零'),
    ('escort_pm','限时活动：晚间押镖剩余奖励次数为零'),
    ('jinchuuriki','限时活动：拯救人柱力活跃值已领'),
    ('sage_field','限时活动：仙界战场活跃值已领'),
    ('worship_field','限时活动：斗祭战场活跃值已领'),
    ('guild_war','限时活动：今日忍战活跃值已领'),
    ('world_boss','限时活动：九尾入侵活跃值已领'),
    ('rebel','限时活动：叛忍再临活跃值已领'),
    ('guild_beast','限时活动：通灵兽抓捕剩余奖励次数为零'),
    ('worship','限时活动：斗祭竞技场活跃值已领'),
    ('hub_trial','限时活动：试炼之地活跃值已领'),
    ('wanted','今日通缉任务已完成并退出，继续下一项'),
    ('survival','生存演习已达积分上限、无待领奖励，且免费重置次数已用完'),
    ('sealed_ninja','封印忍者：已收到游戏的今日奖励上限提示，今日已完成'),
    ('activity_rewards','游戏进度：每日活跃度奖励各档均已领取'),
)
# These dashboard milestones may precede claims, delivery, later rounds or fights.
HUB_NOTES=frozenset(('strong','quiz','hub_spring','hub_plenty','arena','ninja_exam','survival','wanted','jinchuuriki','sage_field','worship_field','guild_war','world_boss','rebel','worship'))

# Single daily quotas. Ranked battles, spacetime challenges, merchants and
# cooldown checks keep their own occurrence and availability rules.
FIVE_AM=frozenset(('survival','team','strong','arena','quiz','wanted','hub_plenty','sealed_ninja',
                   'home','home_orders','guild','spacetime_potion','online_rewards','infinite_illusion','skill_books',
                   'ninja_exam','activity_rewards','training_record','hub_login'))

def cycle_start(now):
    return (now-timedelta(hours=5)).replace(hour=5,minute=0,second=0,microsecond=0)

def valid_daily(key,value,now):
    start=cycle_start(now) if key in FIVE_AM else now.replace(hour=0,minute=0,second=0,microsecond=0)
    return start.timestamp()<=value.get('tick',0)<=now.timestamp()

def terminal(key,message):
    if message in FINAL_MESSAGES.get(key,()):return True
    pattern=FINAL_PATTERNS.get(key)
    return bool(pattern and isinstance(message,str) and pattern.fullmatch(message))

FINAL_PATTERNS={
    'world_boss':re.compile(r'九尾已结束，确认结算 [1-9]\d* 场战斗'),
    'home':re.compile(r'日常家园完成：一键问好 \d+ 名，(?:已浇水|今日无需浇水)，(?:领取点券 \d+|许愿树未成熟，无需领取)'),
    'guild':re.compile(r'日常组织已结束：[^；\n]+；今日转盘次数已用尽（本次转盘 \d+ 次并领取奖励）'),
    'infinite_illusion':re.compile(r'无限幻象本轮确认扫荡 \d+ 次'+''.join(
        rf'；副本{i}：确认\d+次，(?:剩余0次（\d+/\d+）|未解锁|本轮已扫两次)' for i in (1,2,3))),
    'activity_rewards':re.compile(r'每日活跃度奖励：活跃度 \d+，已领取 (\d+)/\1 档，本轮领取 \d+ 档；全部领完'),
    'training_record':re.compile(r'忍者修行录：(?:本期已结束|当前可领奖励已处理)，本轮领取任务奖励 \d+ 项，等级奖励 \d+ 项'),
}

def receipt(message,at,source):
    return dict(status='completed',message=message,tick=at.timestamp(),source=source)

def recover(profile,now):
    labels={'组队副本':'team','强者降临':'strong','忍者测验':'quiz',
            '喵问答（报名／作答／结算）':'cat_quiz','仙界竞技场（自动战斗）':'sage_arena',
            '组织通灵兽抓捕（预约检查／组队）':'guild_beast','自动押镖（免费刷新／S与SS）':'escort'}
    from workflows import TASKS
    labels.update({TASKS[k][0]:k for k in FINAL_MESSAGES if k in TASKS})
    identity=hashlib.sha256(str(profile.resolve()).casefold().encode('utf8')).hexdigest()[:10]
    found={}
    prefixes=tuple({now.date().isoformat()+' ',cycle_start(now).date().isoformat()+' '})
    for path in log_directory(profile).glob('*_'+identity+'/*.log*'):
        if path.suffix not in ('.log','.1','.2','.3'):continue
        with path.open(encoding='utf-8-sig',errors='replace') as stream:
            for line in stream:
                if not line.startswith(prefixes):continue
                parts=line.rstrip('\r\n').split(' | ',3)
                if len(parts)!=4:continue
                stamp,_,label,message=parts
                key=labels.get(label)
                if not key or not terminal(key,message):continue
                try:at=datetime.strptime(stamp,'%Y-%m-%d %H:%M:%S').replace(tzinfo=now.tzinfo)
                except ValueError:continue
                if valid_daily(key,{'tick':at.timestamp()},now) and at.timestamp()>=found.get(key,{}).get('tick',0):
                    found[key]=receipt(message,at,'game')
    return found

def _today(profile,now):
    path=profile/'automation'/FILE_NAME
    try:data=json.loads(path.read_text('utf-8-sig'))
    except (FileNotFoundError,ValueError):data={}
    if isinstance(data.get('records'),dict):
        for key in RETIRED_TASKS:data['records'].pop(key,None)
    day=now.date().isoformat()
    cycle=cycle_start(now).date().isoformat()
    from completion_reset import cutoff
    reset=cutoff(profile)
    if data.get('day')==day and data.get('cycle')==cycle and data.get('receipt_version')==7 and data.get('reset_after',0)==reset:
        return data
    if data.get('day','')>day or not path.parent.is_dir():
        return dict(day=day,records={},read_only=True)
    records={key:v for key,v in data.get('records',{}).items() if valid_daily(key,v,now)
             and not (key in HUB_NOTES and v.get('source')=='hub' and not terminal(key,v.get('message')))}
    # Restore verified rows from older installations as well as the account log.
    try:board=json.loads((path.parent/'task-board-state.json').read_text('utf-8-sig'))
    except (OSError,ValueError):board={}
    for key,row in board.get('records',{}).items():
        if row.get('status') in ('completed','skipped') and valid_daily(key,row,now) and terminal(key,row.get('message')):
            records[key]=dict(row,status='completed',source='game')
    records.update(recover(profile,now))
    # Stamina cleanup can finish these tasks under another task's log label.
    # This journal is written only after all three trials or both vaults settle.
    try:stamina=json.loads((path.parent/'stamina-priorities.json').read_text('utf-8-sig'))
    except (OSError,ValueError):stamina={}
    if isinstance(stamina,dict):
        for key in ('infinite_illusion','skill_books'):
            if stamina.get(key)==cycle and key not in records:
                records[key]=receipt(FINAL_MESSAGES[key][-1],cycle_start(now),'game')
    records={k:r for k,r in records.items() if r.get('tick',0)>reset}
    data=dict(day=day,cycle=cycle,receipt_version=7,reset_after=reset,records=records)
    save_json(path,data)
    return data

@lru_cache(maxsize=64)
def previous_schedule(profile,start):
    """Older installs discarded board-state at midnight; recover explicit per-tab successes."""
    from rotation import profile_root
    try:data=json.loads((profile_root(profile)/'automation/timetable.json').read_text('utf-8-sig'))
    except (OSError,ValueError):return {}
    found={}
    for job in data.get('records',[]):
        key=job.get('task')
        if key not in FIVE_AM or key in FINAL_MESSAGES:continue
        try:at=datetime.fromisoformat(job['at'])
        except (TypeError,ValueError,KeyError):continue
        if at.tzinfo is None or at.date()!=start.date() or at<start:continue
        for account in job.get('accounts',[]):
            if (account.get('profile') and Path(account['profile'])==profile
                    and key in (account.get('completed_tasks') or [])
                    and key not in (account.get('waiting_tasks') or [])
                    and key not in (account.get('failed_tasks') or {})):
                found[key]=receipt((account.get('tasks') or {}).get(key,'本账号上一轮已完成'),at,'schedule')
    return found

def dashboard(profile,now):
    folder=Path(profile)/'automation'
    from completion_reset import cutoff,observation_ready
    if not observation_ready(now):return {}
    reset=cutoff(profile)
    cycle=cycle_start(now)
    try:
        hub=json.loads((folder/'activity-hub-cycle.json').read_text('ascii'))
        expected=int(cycle.strftime('%Y%m%d'))
    except (OSError,ValueError):
        # The old host accumulated bits from midnight. Only import this
        # morning's legacy sample before the 05:00 reset.
        if now.hour>=5:return {}
        try:hub=json.loads((folder/'activity-hub-progress.json').read_text('ascii'))
        except (OSError,ValueError):return {}
        expected=int(now.strftime('%Y%m%d'))
    if not isinstance(hub,dict) or hub.get('day')!=expected or type(hub.get('mask'))!=int or not 0<hub['mask']<1<<len(HUB_RESULTS):return {}
    if hub.get('reset',0)!=reset:return {}
    return {key:message for bit,(key,message) in enumerate(HUB_RESULTS)
            if hub['mask']&(1<<bit) and (expected==int(now.strftime('%Y%m%d')) or key in FIVE_AM)}


SERVER_RESULTS={
    1:('arena','竞技场任务指标已达成，奖励列表已清空'),
    2:('wanted','通缉次数已用完，无进行中或待交付任务'),
    4:('strong','当前开放的强者降临周奖励次数已用完'),
    8:('ninja_exam','单人忍考已无重置或扫荡，组队忍考无可扫次数'),
    16:('home','家园无需问好、浇水或许愿'),
    32:('home_orders','受命所已指派完毕，当前无可领奖励'),
    256:('infinite_illusion','三个幻象均已核对，已开放副本次数用完'),
    512:('skill_books','两个困难宝库的扫荡次数均已用完'),
    1024:('online_rewards','在线礼包三档均已领取'),
    2048:('rank','排位战剩余挑战次数为零'),
    4096:('spacetime','时空间剩余挑战次数为零'),
}

def server_receipts(profile,now):
    from completion_reset import cutoff,observation_ready
    if not observation_ready(now):return {}
    try:state=json.loads((profile/'automation/game-observation.json').read_text('ascii'))
    except (OSError,ValueError):return {}
    if not isinstance(state,dict) or state.get('day')!=int(cycle_start(now).strftime('%Y%m%d')):return {}
    if state.get('reset',0)!=cutoff(profile):return {}
    mask=state.get('mask')
    if type(mask)!=int or not 0<=mask<=8191 or type(state.get('tick'))!=int:return {}
    def result(message):
        return dict(status='completed',message='游戏进度：'+message,tick=state['tick'],source='hub')
    found={key:result(message) for bit,(key,message) in SERVER_RESULTS.items()
           if mask&bit and valid_daily(key,state,now)
           and (key not in ('rank','spacetime') or now.timestamp()-state['tick']<=600)}
    if mask&64 and valid_daily('guild',state,now):
        try:settings=json.loads((profile/'automation/settings.json').read_text('utf-8-sig'))
        except FileNotFoundError:settings={}
        except (OSError,ValueError):settings=None
        if mask&128 or (isinstance(settings,dict) and not settings.get('guild_full_donation')):
            found['guild']=result('今日转盘次数已用完'+('，组织捐献已满' if mask&128 else ''))
    return found

def confirmed(profile,now,observed=None):
    with _lock:
        profile=Path(profile)
        data=_today(profile,now)
        if observed is None:observed=dashboard(profile,now)
        changed=False
        for key,message in observed.items():
            if key in RETIRED_TASKS:continue
            if (key not in HUB_NOTES or terminal(key,message)) and data['records'].get(key,{}).get('source') not in ('hub','game'):
                data['records'][key]=receipt(message,now,'hub');changed=True
        if 'escort' not in data['records'] and any(data['records'].get(k,{}).get('source')=='hub' for k in ('escort_am','escort_pm')):
            data['records']['escort']=receipt(FINAL_MESSAGES['escort'][0],now,'hub');changed=True
        if changed and not data.get('read_only'):save_json(profile/'automation'/FILE_NAME,data)
        return {**server_receipts(profile,now),**data['records']}

def remember(profile,key,message,now,source='game'):
    if source=='game' and not terminal(key,message):return
    if key not in FINAL_MESSAGES or source not in ('game','user'):raise ValueError('无效的完成记录')
    profile=Path(profile)
    with _lock:
        data=_today(profile,now)
        path=profile/'automation'/FILE_NAME
        if data.get('read_only'):return
        previous=data['records'].get(key,{})
        if previous.get('source') in ('game','hub',source):return
        data['records'][key]=receipt(message,now,source)
        save_json(path,data)
