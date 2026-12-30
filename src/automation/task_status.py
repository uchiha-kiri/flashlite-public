"""Readable progress from confirmed game states, without extra game queries."""

PHASES = {
    'rebel_wave_wait':'叛忍本波已清空，等待下一波',
    'escort_query':'押镖：读取任务与免费次数', 'escort_route':'押镖：前往组织',
    'escort_permit':'押镖：刷新背包，核对押运许可证',
    'escort_accept':'押镖：等待接取确认', 'escort_delay':'押镖：组织内等待出发',
    'escort_travel':'押镖：寻路／等待可交付', 'escort_claim':'押镖：领取奖励',
    'escort_refresh':'押镖：使用免费刷新','escort_natural_wait':'押镖：等待自然刷新后继续寻找 SS',
    'sage_entry':'仙界：报名／入场', 'sage_query':'仙界：读取玩家与排名',
    'sage_wait':'仙界：等待复活／排名／可挑战目标', 'sage_power':'仙界：按战力选敌',
    'sage_power_reply':'仙界：读取候选玩家战力', 
    'war_query':'忍界大战：查询类型与资格', 'war_cross_query':'忍界大战：查询跨服资格',
    'war_enter':'忍界大战：等待入场／匹配', 'war_wait':'忍界大战：已入场，等待组织战斗',
    'beast_booking':'通灵兽抓捕：核对组织预约', 'beast_enter':'通灵兽抓捕：进入副本',
    'beast_query':'通灵兽抓捕：读取目标与剩余奖励', 'beast_scan':'通灵兽抓捕：寻找当前目标',
    'beast_refresh':'通灵兽抓捕：等待目标刷新', 
    'party_wait':'队员等待队长推进', 'jin_query':'查询拯救人柱力次数及队伍条件',
    'group_refresh':'等待活动后续状态', 'rebel_query':'查询叛忍分布',
    'rebel_route':'前往叛忍所在地图', 'rebel_scan':'查找当前地图可挑战叛忍',
    "arena_tasks":"竞技场：检查剩余任务", "arena_downgrade":"竞技场：降低任务难度",
    "arena_claim":"竞技场：领取任务奖励", "arena_roster":"竞技场：核对预设队伍",
    "arena_arrange":"竞技场：按预设布阵", "arena_matching":"竞技场：休闲模式匹配中",
    "arena_tab":"竞技场：切回普通竞技场",
    "arena_rank_status":"竞技场冲六道：读取服务器段位",
    "cat_vote":"喵问答：支持当前票数最多的忍者",
    "timed_enter":"等待报名／进入确认", "world_boss_preheat":"九尾：等待活动开始",
    "world_boss_wait":"九尾：原生自动挑战中", "world_boss_revive":"九尾：等待免费复活",
    "world_boss_reward":"九尾：等待结算", "cat_signup_wait":"喵问答：已报名，等待入场",
    "cat_wait":"喵问答：等待题目", "cat_answer":"喵问答：选择答案",
    "cat_answer_wait":"喵问答：已前往答案区域，等待判题", "cat_reward":"喵问答：等待结算",
    "worship_enter":"进入斗祭竞技场", "worship_signup":"报名并确认参战名单",
    "worship_ready":"检查斗祭阵容", "worship_arrange":"补齐斗祭存活忍者",
    "worship_revive":"使用已有复活药复活忍者", "worship_verify":"核对斗祭操作结果",
    "worship_ui_refresh":"刷新斗祭布阵", "worship_rewards":"确认斗祭结算和奖励",
    "resource_load_cards":"加载宝箱免费规则", "resource_cards":"检查免费宝箱",
    "resource_draw":"等待免费抽取回报", "resource_baoju_gate":"检查宝具解锁状态",
    "resource_cave_query":"检查免费探险冷却", "resource_cave_claim":"等待免费探险奖励",
    "resource_forge_query":"检查打造冷却与材料", "resource_forge_make":"等待普通打造结果",
    "resource_home":"前往家园收矿", "resource_mines":"读取矿洞状态",
    "resource_gather":"等待收矿结果", "resource_dig":"原忍者配置续挖",
    "resource_mine_formation":"读取矿洞现有布阵",
    "resource_cave_verify":"领取后检查免费探险冷却", "resource_forge_verify":"打造后检查冷却",
    "resource_leave_home":"退出家园", "resource_home_left":"等待返回地图",
    "sealed_query":"读取本地图封印忍者位置", "sealed_route":"巡查附近地图的封印忍者",
    "opening":"正在打开任务界面", "ready":"准备下一步操作",
    "battle":"战斗进行中", "settlement":"正在结算并领取奖励",
    "claim_wait":"等待领取奖励确认", "reset":"检查免费重置次数",
    "reset_wait":"等待关卡重置", "quiz_answer":"正在选择答案",
    "quiz_answer_wait":"等待答题结果", "quiz_reward_wait":"等待测验领奖完成",
    "wanted_running":"自动通缉进行中",
    "online_query":"查询每日在线礼包", "online_claim":"领取在线礼包",
    "online_verify":"核对在线礼包领取结果",
    "sealed_ready":"已找到封印忍者，准备寻路挑战",
    "guild_route":"准备进入组织", "guild_leave_home":"正在离开家园",
    "guild_leave_home_scene":"等待离开家园后进入组织",
    "guild_donation_query":"查询今日组织捐献", "guild_donation_verify":"核对捐献结果",
    "guild_donation_wait":"等待铜币捐献完成", "guild_wheel_query":"查询组织转盘次数",
    "guild_spin_wait":"等待转盘结果", "guild_reward_wait":"领取转盘奖励",
    "guild_spin_verify":"核对转盘剩余次数",
    "home_ninja_query":"查询可问好的忍者", "home_greeting_wait":"等待一键问好完成",
    "home_tree_query":"检查许愿树", "home_water_wait":"等待浇水完成",
    "home_wish_wait":"等待领取许愿树点券",
    "exam_team_open":"打开组队忍考", "exam_team_wait":"等待组队忍考扫荡",
    "exam_team_back":"返回单人忍考", "exam_single":"检查单人忍考",
    "exam_single_open":"打开单人忍考", "exam_single_ready":"准备单人忍考扫荡",
    "exam_reset_wait":"等待单人忍考重置", "exam_wipe_open":"打开忍考扫荡",
    "exam_sweeping":"忍考扫荡进行中", "exam_finished":"确认忍考奖励",
    "exam_existing_sweep":"等待已有忍考扫荡完成", "exam_existing_finish":"确认已有扫荡完成，继续忍考",
    "illusion_select":"选择幻象副本", "illusion_ready":"准备幻象扫荡",
    "illusion_reply":"等待幻象扫荡结果",
    "market_ready":"检查商店药水与点券", "market_reply":"等待购买结果",
    "potion_ready":"检查时空间药水兑换", "potion_reply":"等待药水兑换结果",
    "activity_query":"检查每日活跃度奖励", "activity_claim":"领取已达标活跃度宝箱", "activity_verify":"确认活跃度奖励领取结果",
    "done":"已完成", "stopped":"已停止",
}

WAITING = {
    "waiting_cat_vote_reply":"等待押注确认；每期只提交一次",
    "waiting_activity_page":"等待活动页面加载", "waiting_activity_state":"等待活动状态",
    "waiting_activity_enter":"等待游戏报名／入场回报", "waiting_cat_result":"等待喵问答结算通知",
    "waiting_cat_answer_npc":"等待答案区域加载", "waiting_world_boss_controls":"等待九尾自动战斗控件",
    "waiting_worship_match":"等待斗祭匹配对手", "waiting_worship_reply":"等待游戏确认斗祭操作",
    "waiting_worship_roster":"加载斗祭忍者及布阵", "waiting_worship_rewards":"等待斗祭结算奖励",
    "waiting_worship_signup":"等待报名确认", "waiting_worship_enter":"等待进入斗祭战场",
    "waiting_worship_data":"读取活动状态", "waiting_worship_panel":"等待斗祭页面",
    "waiting_worship_start":"等待匹配按钮可用",
    "waiting_resource_reply":"等待游戏资源操作回报", "waiting_resource_module":"等待资源模块加载",
    "resource_battle":"等待当前战斗结束",
    "waiting_mine_formation":"等待矿洞原阵容返回",
    "waiting_sealed_locations":"等待服务器 NPC 位置返回", "waiting_sealed_route":"等待游戏自动寻路到达",
    "waiting_confirmation_reply":"等待弹窗确认返回",
    "waiting_difficulty":"等待选择强者难度", "waiting_first_dungeon":"等待副本列表加载",
    "waiting_greeting_reply":"等待问好结果", "waiting_guild_module":"等待组织界面加载",
    "waiting_guild_scene":"等待进入组织", "waiting_home_module":"等待家园界面加载",
    "waiting_home_scene":"等待进入家园", "waiting_original_command_reply":"等待游戏操作返回",
    "waiting_quiz_animation":"等待答题动画结束", "waiting_quiz_reply_or_animation":"等待答题结果或动画结束",
    "waiting_rank_attempt_update":"等待排位剩余次数更新", "waiting_reset_reply":"等待重置结果",
    "waiting_reward_state":"等待奖励状态更新", "waiting_score_limit":"等待积分数据加载",
    "waiting_strong_reward":"等待强者奖励", "waiting_survival_panel":"等待生存界面加载",
    "waiting_strong_strength":"等待体力与所选难度消耗数据",
    "waiting_team_availability":"等待组队副本开放状态",
    "waiting_spacetime_panel":"等待时空间界面打开",
    "waiting_spacetime_challenge_page":"等待时空间挑战页",
    "waiting_spacetime_data":"等待时空间挑战次数与对手列表",
    "waiting_spacetime_attempt_update":"等待时空间挑战结算与次数更新",
    "waiting_survival_score_update":"等待生存积分更新", "waiting_task_model":"等待任务数据加载",
    "waiting_team_attempt_update":"等待副本剩余次数更新", "waiting_team_rewards":"等待组队副本奖励",
    "waiting_wanted_start":"等待自动通缉开始",
    "waiting_online_panel":"等待福利大厅打开", "waiting_online_module":"等待在线礼包模块加载",
    "waiting_online_reply":"等待在线礼包操作返回",
    "waiting_sealed_npcs":"等待当前地图忍者列表加载",
    "waiting_scene_transition":"等待当前地图切换完成",
    "waiting_leave_home_reply":"等待离开家园确认", "waiting_leave_home_scene":"等待家园场景退出",
}

def daily_step_text(state):
    if state.get("done") or state.get("phase") == "stopped":
        return state.get("message") or ("已完成" if state.get("done") else "已停止")
    if state.get('task')=='escort' and state.get('lastAction'):
        action=state['lastAction']
        if state.get('phase') in ('escort_robbery_wait','escort_robbery_check','escort_accept','escort_delay','escort_permit','escort_natural_wait') or '劫镖' in action:
            return action
    if state.get('task')=='world_boss' and state.get('phase') in ('world_boss_entry','world_boss_wait','world_boss_preheat','world_boss_revive','battle'):
        info=state.get('info') or {}
        if info.get('enteredMap') or state.get('phase')=='battle':
            blocked=state.get('blockedBy','')
            if blocked.startswith('modal:'):return '九尾已入场，等待弹窗处理 · '+blocked.split(':',1)[1]
            if blocked=='waiting_world_boss_status':return '九尾已入场，等待游戏返回可挑战次数'
            if blocked=='waiting_world_boss_open':return '九尾已入场，等待游戏开放挑战'
            action=state.get('lastAction') or '九尾场内等待'
            return (f'{action} · 开战 {info.get("bossStarted",0)} 场，结算 {info.get("bossSettled",0)} 场')
        return state.get('lastAction') or '九尾入场中，等待地图确认'
    if state.get('task') == 'resource_mine' and state.get('lastAction'):
        return state['lastAction']
    if state.get('task') in ('sage_field','sage_arena') and state.get('phase')=='sage_entry':
        info=state.get('info') or {}
        action=state.get('lastAction') or '等待读取仙界入口'
        if info.get('entryPanel') is False:
            return (action+f" · 场内面板={info.get('fieldPanel')}，地图={info.get('scene')}→{info.get('destination')}，切图失败标志={info.get('mapError')}")
        if info.get('entryPanel') is True:
            return (action+f" · 跨服={info.get('cross')}，报名状态={info.get('playerState')}，服务器自动进入={info.get('serverAuto')}，界面勾选={info.get('checked')}")
    if state.get('task')=='cat_quiz' and state.get('phase')=='cat_wait':
        seconds=state.get('info',{}).get('remainingSeconds',0)
        return '喵问答：等待出题，游戏倒计时约 %d 分钟'%((seconds+59)//60) if seconds>=60 else '喵问答：等待题目或判题'
    if state.get('task') in ('sage_field','sage_arena','cat_quiz') and state.get('phase') in ('sage_entry','sage_chase','sage_wait','sage_field_wait','sage_field_result','sage_field_leaving','cat_signup_wait','timed_enter') and state.get('lastAction'):
        return state['lastAction']
    if state.get("task")=="skill_books" and state.get("lastAction"):
        return "技能书 · "+state["lastAction"]
    if state.get("task")=="weekend_dharma" and state.get("lastAction"):
        return state.get("blockedBy") or state["lastAction"]
    if state.get("task") == "sealed" and state.get("phase") == "sealed_route" and state.get("lastAction"):
        return state["lastAction"]
    if state.get("task") in ("market", "traveling"):
        blocked = state.get("blockedBy") or ""
        if blocked.startswith("waiting_market_receipt:"):
            return "等待购买确认：" + blocked.split(":", 2)[-1]
        if state.get("lastAction") and state.get("phase") in ("market_ready", "market_reply"):
            return state["lastAction"]
    phase = PHASES.get(state.get("phase"), "正在处理游戏任务")
    if state.get("task") == "arena_rank" and state.get("phase") == "arena_matching":
        phase = "竞技场冲六道：段位战匹配中"
    blocked = state.get("blockedBy") or ""
    if blocked:
        reason = WAITING.get(blocked)
        if reason is None:
            prefix = blocked.split(":", 1)[0]
            reason = ("等待游戏弹窗处理" if "modal" in prefix else
                      "等待按钮可用" if prefix == "disabled" else
                      "等待界面显示" if prefix in ("hidden", "not_on_stage") else "等待游戏状态返回")
        return phase + " · " + reason
    return phase
