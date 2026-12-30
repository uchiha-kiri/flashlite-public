"""Every selectable task uses the original in-game handler bridge."""
from daily_native import ESCORT_DEFAULT_WAIT_SECONDS, run_native_daily
from gates_native import run_native_gates
from engine import Halt, NeedUser, UnconfirmedTask, PendingTask
from market_potions import default_market_config

def gates(r):
    return run_native_gates(r)

def worship_field(r):
    return run_native_daily(r, "worship_field")

def worship(r):
    return run_native_daily(r, "worship")

def world_boss(r):
    return run_native_daily(r, "world_boss")

def cat_quiz(r):
    return run_native_daily(r, "cat_quiz")

def group_activity(r):
    if r.task_key=='guild_war':
        from engine import PendingTask
        presence=getattr(r,'war_presence',None)
        if presence:return PendingTask(presence['message'])
        from group_tasks import apply_formation
        apply_formation(r, 'guild_war')
        result=run_native_daily(r,'guild_war')
        return PendingTask(result) if isinstance(result,str) else result
    if r.task_key=='escort':
        from activity_speed import escort_speed
        with escort_speed(r):return run_native_daily(r,r.task_key)
    return run_native_daily(r, r.task_key)

def survival(r):
    return run_native_daily(r, "survival")

def team(r):
    return run_native_daily(r, "team", until_exhausted=not getattr(r,"team_one_round",False))

def strong(r):
    return run_native_daily(r, "strong", until_exhausted=not getattr(r,"team_one_round",False))

def rank(r):
    return run_native_daily(r, "rank", until_exhausted=True)

def arena(r):
    from worship_teams import selected_team
    try: selected_team(r.config,'arena')
    except (ValueError, TypeError, AttributeError):
        return "本账号尚未保存有效的竞技场队伍，本轮跳过"
    return run_native_daily(r, "arena")

def arena_rank(r):
    from worship_teams import selected_team
    try:selected_team(r.config,'arena')
    except (ValueError, TypeError, AttributeError):
        raise NeedUser('请先在「队伍设置」中保存本账号的预设队伍，再启动冲六道。', 'arena_team_missing')
    deadline=r.deadline;r.deadline=None
    try:return run_native_daily(r,"arena_rank")
    finally:r.deadline=deadline

def spacetime(r):
    return run_native_daily(r, "spacetime", until_exhausted=True)

def quiz(r):
    return run_native_daily(r, "quiz")

def wanted(r):
    return run_native_daily(r, "wanted")

def home(r):
    return run_native_daily(r, "home")

def guild(r):
    return run_native_daily(r, "guild")

def online_rewards(r):
    return run_native_daily(r, "online")

def training_record(r):
    return run_native_daily(r, "training_record")

def activity_rewards(r):
    return run_native_daily(r, 'activity_rewards')

def sealed_ninja(r):
    return run_native_daily(r, "sealed")

def configure_merchant(r,k):
    from contextlib import closing
    from native_bridge import NativeBridge
    from shop_orders import merchant_rules
    profile=r.backend.shared.read().path
    with closing(getattr(r.backend,"bridge_factory",NativeBridge)(r.backend)) as bridge:
        merchant_rules(bridge,r,k,profile)

def run_black_market(r):
    configure_merchant(r,6)
    return run_native_daily(r, "market")

def run_traveling_market(r):
    configure_merchant(r,7)
    return run_native_daily(r, "traveling")

def run_spacetime_potion(r):
    from shop_orders import daily_shops
    return daily_shops(r)

def stamina_task(r,key,native):
    from shop_orders import game_day,path,read,put
    profile=r.backend.shared.read().path
    today=game_day()
    from completion_history import remember,terminal
    from market_potions import now_beijing
    if read(path(profile,"stamina-priorities")).get(key)==today:
        message="今日"+TASKS[key][0]+"次数已核对完成"
        remember(profile,key,message,now_beijing())
        return message
    result=run_native_daily(r,native)
    if isinstance(result,str) and terminal(key,result):
        if game_day()!=today:return PendingTask("扫荡跨过凌晨5点，下轮重新核对剩余次数")
        put(profile,"stamina-priorities",key,today)
        remember(profile,key,result,now_beijing())
    elif isinstance(result,str):
        return PendingTask(result)
    return result

def stamina_priority(r,before_materials):
    from module_status import runtime_wait_message,waiting
    config=r.config if isinstance(r.config,dict) else {}
    if config.get('_single_run'):return None
    plan=config.get('_stamina_tasks',())
    blocked=config.get('_compatibility_blocked',{})
    # Batch rows have separate Runners. Keep this account's failed prerequisite
    # reserved until its own row has rechecked it, including after a restart.
    previous={}
    if plan and getattr(r,'board',None):
        from task_board import load
        from completion_history import valid_daily
        from market_potions import now_beijing
        records=load(r.board.profile/'automation'/'task-board-state.json').get('records',{})
        now=now_beijing()
        previous={k:v['message'] for k,v in records.items() if k in plan and v.get('status')=='pending'
                  and waiting(v.get('message')) and valid_daily(k,v,now)}
    tasks=[("infinite_illusion","illusion")]
    if before_materials:tasks.append(("skill_books","skill_books"))
    for key,native in tasks:
        if key not in plan:continue
        reason=blocked.get(key) or previous.get(key)
        if reason:
            r.log("保留体力："+TASKS[key][0]+" "+reason)
            return PendingTask(reason)
        try:result=stamina_task(r,key,native)
        except Halt as error:
            reason=runtime_wait_message(error)
            if not reason:raise
            r.check()
            config['_compatibility_blocked']={**blocked,key:reason}
            if getattr(r,'board',None):r.board.mark(key,'pending',reason)
            result=PendingTask(reason)
        if not isinstance(result,str):
            r.log("保留体力："+result.message)
            return result
    return None

def run_skill_books(r):
    pending=stamina_priority(r,False)
    return pending or stamina_task(r,"skill_books","skill_books")

def stamina_tail(r):
    config=r.config if isinstance(r.config,dict) else {}
    # Only the optional materials sweep needs the dungeon windows.
    if (config.get('_single_run') or config.get('_compatibility_blocked',{}).get('skill_books')
            or stamina_priority(r,True)):
        return run_native_daily(r,"spring")
    note=run_native_daily(r, "awake_materials")
    r.log("体力收尾："+note)
    if note=="已有忍考扫荡，直接衔接忍考收尾":
        return PendingTask("忍考仍在扫荡，下轮再检查材料和温泉")
    return run_native_daily(r, "spring")

def run_ninja_exam(r):
    if not r.config.get('_single_run') and not r.config.get("_exam_sweep_resume") and not stamina_priority(r,True):
        note = run_native_daily(r, "awake_materials")
        r.log("忍考前觉醒："+note)
    return run_native_daily(r, "exam")

def run_infinite_illusion(r):
    return stamina_task(r,"infinite_illusion","illusion")

def resource(r):
    try:return run_native_daily(r,r.task_key)
    except NeedUser as error:
        if error.code not in ('native_daily_error','native_daily_stopped'):raise
        r.check()  # Never swallow F8, account changes or connection loss.
        r.log('资源检查待确认：'+str(error)+'；游戏状态：'+str(error.details))
        return UnconfirmedTask('本轮结果待检查：'+str(error))

TASKS = {
    "survival": ("生存演习", survival),
    "team": ("组队副本", team),
    "strong": ("强者降临", strong),
    "rank": ("排位战", rank),
    "arena": ("竞技场（休闲／任务奖励）", arena),
    "spacetime": ("时空间挑战", spacetime),
    "quiz": ("忍者测验", quiz),
    "wanted": ("通缉任务", wanted),
    "hub_plenty": ("丰饶之间扫荡", lambda r: run_native_daily(r,"plenty")),
    "sealed_ninja": ("封印忍者（自动巡查，每日最多 2 次）", sealed_ninja),
    "home": ("日常家园", home),
    "home_orders": ("忍者受命所", lambda r: run_native_daily(r, "commission")),
    "guild": ("日常组织", guild),
    "black_market": ("黑市药水／铜币商品", run_black_market),
    "traveling_market": ("行脚商人药水", run_traveling_market),
    "online_rewards": ("每日在线礼包", online_rewards),
    "resource_ninja": ("忍者宝箱（免费）", resource),
    "resource_beast": ("通灵宝箱（免费）", resource),
    "resource_scroll": ("技能卷轴宝箱（免费）", resource),
    "resource_cave": ("神秘洞穴（免费探险）", resource),
    "resource_forge": ("宝具普通打造", resource),
    "resource_mine": ("忍者矿洞收矿／原阵容续挖", resource),
    "infinite_illusion": ("无限幻象", run_infinite_illusion),
    "skill_books": ("技能书扫荡（两个困难宝库）", run_skill_books),
    "ninja_exam": ("忍者考试", run_ninja_exam),
    "worship": ("斗祭竞技场（布阵／战斗／复活／领奖）", worship),
    "worship_field": ("斗祭战场（布阵／战斗／复活）", worship_field),
    "weekend_dharma": ("周末福利", lambda r: run_native_daily(r, "weekend_dharma")),
    "world_boss": ("九尾入侵（自动挑战／免费复活）", world_boss),
    "cat_quiz": ("喵问答（报名／作答／结算）", cat_quiz),
    "jinchuuriki": ("拯救人柱力", group_activity),
    "rebel": ("叛忍再临", group_activity),
    "escort": ("自动押镖（免费刷新／S与SS）", group_activity),
    "sage_field": ("仙界战场（入场挂机）", group_activity),
    "sage_arena": ("仙界竞技场（自动战斗）", group_activity),
    "guild_war": ("忍界大战（资格检查／自动挂机）", group_activity),
    "guild_beast": ("组织通灵兽抓捕（预约检查／组队）", group_activity),
    "arena_rank": ("竞技场冲六道（预设队伍／段位战）", arena_rank),
    "activity_rewards": ("每日活跃度奖励（收尾检查）", activity_rewards),
    "training_record": ("忍者修行录领奖", training_record),
    "hub_spring": ("体力收尾（觉醒材料／泡温泉）", stamina_tail),
    "spacetime_potion": ("每日商店（自动购买／出售）", run_spacetime_potion),
    "gates": ("八门遁甲", gates),
}

ACTIVITY_TASKS = ("worship", "worship_field", "weekend_dharma", "world_boss", "cat_quiz", "jinchuuriki", "rebel", "escort", "sage_field", "sage_arena", "guild_war", "guild_beast", "arena_rank", "gates")
RESOURCE_TASKS = tuple(key for key in TASKS if key.startswith('resource_') or key in ('online_rewards','hub_spring'))
DAILY_TASKS = tuple(key for key in TASKS if key not in ACTIVITY_TASKS)
PARALLEL_TASKS=frozenset(DAILY_TASKS)|frozenset(('weekend_dharma','worship','worship_field','world_boss','cat_quiz','jinchuuriki','rebel','guild_war','guild_beast','escort','sage_field','sage_arena'))

def select_task_group(config, group="daily"):
    """Filter only the copied run configuration; keep saved choices intact."""
    allowed = RESOURCE_TASKS if group == "resources" else ACTIVITY_TASKS if group == "activities" else DAILY_TASKS
    for key, settings in config["tasks"].items():
        settings["enabled"] = bool(settings.get("enabled") and key in allowed)

def default_config():
    tasks={key:{"enabled":key=="hub_spring"} for key in TASKS}
    return {"version":3,"tasks":tasks,"parallel_daily":True,"group_formations":{"jinchuuriki":1,"rebel":1,"guild_beast":1,"guild_war":1,"team":0,"strong":0},"gates_interval":.2,"step_timeout":60,
            "escort_wait_seconds":ESCORT_DEFAULT_WAIT_SECONDS,"battle_timeout":600,"total_minutes":90,
            "market_potions":default_market_config(),"forge_kind":4,"cat_bet":True,"guild_full_donation":False,
            "arena_teams":{"selected":0,"teams":[None,None]},
            "worship_teams":{"selected":0,"teams":[None,None,None]},
            "worship_field_teams":{"selected":0,"teams":[None,None,None]}}
