"""Bounded daily actions driven by original in-game handlers; no OS input."""
import time
import json
import random
from task_status import daily_step_text

ESCORT_DEFAULT_WAIT_SECONDS = 30
ESCORT_READY_GRACE_SECONDS = 8  # Keep the in-game task's 10-second lease alive if the page returns quickly.

NATIVE_TASKS = {"ninja_exam":"exam", "infinite_illusion":"illusion", "spacetime_potion":"potion",
                "black_market":"market", "traveling_market":"traveling", "survival":"survival",
                "team":"team", "strong":"strong", "rank":"rank", "spacetime":"spacetime", "quiz":"quiz", "wanted":"wanted", "home":"home", "guild":"guild", "online_rewards":"online", "sealed_ninja":"sealed"}
NATIVE_TASKS.update({"resource_"+name:"resource_"+name for name in ("ninja","beast","scroll","cave","mine","forge")})
NATIVE_TASKS.update(skill_books='skill_books',home_orders='commission',hub_spring='spring',hub_plenty='plenty',activity_rewards='activity_rewards',training_record='training_record')
NATIVE_TASKS["worship"] = "worship"
NATIVE_TASKS["arena"] = "arena"
NATIVE_TASKS["arena_rank"] = "arena_rank"
NATIVE_TASKS["worship_field"] = "worship_field"
NATIVE_TASKS.update(world_boss="world_boss",cat_quiz="cat_quiz")
NATIVE_TASKS['weekend_dharma']='weekend_dharma'
NATIVE_TASKS.update(jinchuuriki="jinchuuriki",rebel="rebel",guild_war="guild_war",guild_beast="guild_beast",escort="escort",sage_field="sage_field",sage_arena="sage_arena")
SAGE_FIELD_PHASES=frozenset(('sage_field_wait','sage_field_result','sage_field_leaving'))

# Kept only for filtering existing profiles, pending jobs and resume journals.
# First-win rotation now belongs to the in-game arena button.
RETIRED_TASKS = ('signin', 'arena_first', 'arena_first_leader')

def drop_retired_settings(config):
    config.pop('arena_first_leader', None)
    tasks = config.get('tasks', {})
    for key in RETIRED_TASKS:
        tasks.pop(key, None)

def task_uses_native(config, key):
    return key == "gates" or key in NATIVE_TASKS

def queue_uses_only_native(config):
    selected = [k for k,v in config.get("tasks", {}).items() if v.get("enabled")]
    return bool(selected) and all(task_uses_native(config, k) for k in selected)

def run_native_daily(r, task, bridge_factory=None, until_exhausted=False):
    from engine import Halt, NeedUser, DeferredTask, PendingTask, choose_answer
    if task in RETIRED_TASKS:
        raise NeedUser("此任务已从日常助手移除", "retired_task")
    if bridge_factory is None:
        from native_bridge import NativeBridge
        bridge_factory = getattr(r.backend,'bridge_factory',NativeBridge)
    bridge = bridge_factory(r.backend)
    receipt_rows = 0
    previous = None
    started = False
    initial = r.backend.shared.read()
    if task=='escort':r.escort_in_transit=r.escort_retry_id=None
    database = json.loads((r.resources/"quiz_db.json").read_text(encoding="utf-8-sig")) if task in ("quiz","cat_quiz") else None
    attempts = 0
    phase_since = time.monotonic()
    last_phase = None
    saved_deadline = r.deadline
    deadline_pause_started = None
    chase_speed = None
    survival_progress = None
    survival_progress_at = time.monotonic()

    def reload_stalled_escort(order,reason):
        nonlocal started
        from pathlib import Path
        from engine import save_json
        slot=r.config.get('_timetable_row') or {}
        if not order or slot.get('task')!='escort' or not slot.get('at'):return
        r.check()
        ctx=r.backend.shared.read()
        if (ctx.target,ctx.revision,ctx.path)!=(initial.target,initial.revision,initial.path):return
        path=Path(initial.path)/'automation'/'escort-reload.json'
        try:
            memo=json.loads(path.read_text('utf-8-sig')) if path.exists() else {}
            if memo.get('slot')==slot['at']:return
            save_json(path,dict(slot=slot['at'],order=order))
        except (OSError,ValueError,AttributeError) as exc:
            r.log('押镖刷新记录不可用，保留镖单：'+str(exc));return
        r.escort_retry_id=order
        note=f'押镖单 {order}：{reason}，请求只刷新本账号的原区服入口'
        r.report_step(note);r.log(note)
        reply=bridge.request('daily_escort_reload',r.check)
        if reply.get('code')=='ok':
            started=False
            r.log(f'已请求刷新，待本账号重新上线后核对原镖单 {order}')
        else:r.log('刷新未获确认：'+str(reply.get('code')))

    def call(op):
        nonlocal started
        r.step = "直接模式 · " + op
        r.target = {"kind":"native", "label":r.task, "operation":op}
        resume_id=r.config.get('_escort_resume_ids',{}).get(str(initial.path)) if op=='escort' else None
        def send():
            if resume_id:return bridge.request('daily_party',r.check,payload='14:'+str(resume_id))
            if op=="guild" and r.config.get("guild_full_donation") is True:
                return bridge.request("daily_guild_full",r.check)
            return bridge.request("daily_"+op,r.check)
        try:state=send()
        except Halt as exc:
            if task=='escort' and op in ('step','escort_depart'):
                if exc.code=='account_epoch_changed' or (
                        getattr(r,'native_last_active_phase',None)=='escort_travel'
                        and exc.code in ('native_timeout','context_changed','native_connection')):
                    r.escort_retry_id=r.escort_in_transit
            raise
        if (task=='escort' and op=='step' and state.get('code')=='reply_timeout'
                and getattr(r,'native_last_active_phase',None)=='escort_travel' and r.escort_in_transit):
            # A step in travel can only request the task list. Never retry an unacknowledged claim/accept.
            r.escort_retry_id=r.escort_in_transit
            if (r.config.get('_timetable_row') or {}).get('task')=='escort':
                silent_since=time.monotonic()
                while time.monotonic()-silent_since<150:
                    r.wait(10)
                    probe=bridge.request('daily_read',r.check)
                    if probe.get('code')!='reply_timeout':break
                else:reload_stalled_escort(r.escort_in_transit,'游戏连续 150 秒未响应只读检查')
        if state.get("preflightClosed"):r.log("任务启动前已主动关闭弹窗："+str(state["preflightClosed"]))
        waiting=None; wait_until=0
        while True:
            code=state.get('code')
            if code=='cleanup_pending':
                category='cleanup';seconds=12;delay=.25
                message=state.get('message') or '主动清理任务启动前弹窗'
            elif op==task and code=='already_in_battle' and (r.config.get('_continue') or task in ('worship','worship_field','arena','arena_rank')):
                category='battle';seconds=r.config.get('battle_timeout',600);delay=1
                message='等待当前战斗正常结束，再核对任务状态继续'
            elif op==task and r.config.get('_continue') and code=='already_running' and state.get('task')==task:
                category='lease';seconds=12;delay=.5
                message='等待上次任务通道释放，再继续'
            elif (task=='escort' and op in ('step','escort_depart') and r.escort_in_transit
                    and code=='target_not_ready' and state.get('dispatched') is False):
                category='escort_ready';seconds=ESCORT_READY_GRACE_SECONDS;delay=.5
                message=f'押镖单 {r.escort_in_transit}：游戏页面暂不可用，等待恢复后核对原单'
            else:break
            if waiting!=category:
                waiting=category;wait_until=time.monotonic()+seconds
                r.log(message)
            r.report_step(message)
            if time.monotonic()>=wait_until:
                if category=='escort_ready':break
                raise NeedUser(message+'超时', 'battle_timeout' if category=='battle' else 'preflight_timeout', state)
            r.wait(delay)
            # Only explicit rejection/preflight replies are retried. No action
            # is resent after a transport timeout or an uncertain game response.
            state=send()
            if state.get('preflightClosed'):r.log('任务启动前已主动关闭弹窗：'+str(state['preflightClosed']))
        r.last_frame = None
        r.observation = {"native":state, "operation":op}
        r.observation_frame = r.frame_number
        if state.get("code") == "unavailable":
            raise NeedUser("日常直接接口尚未加载，请更新并重启 FlashLite／刷新游戏。未改用鼠标。", "native_unavailable", state)
        if state.get("version") != 1 or state.get("code") != "ok":
            if (task in ('sage_field','sage_arena') and op=='step' and state.get('dispatched') is False
                    and state.get('code') in ('account_epoch_changed','target_reconnecting','context_changed')
                    and getattr(r,'native_last_active_phase',None)=='sage_entry'):
                r.sage_entry_retry=True
            if (task=='escort' and op in ('step','escort_depart') and state.get('dispatched') is False
                    and state.get('code') in ('account_epoch_changed','target_reconnecting','target_not_ready','context_changed')):
                r.escort_retry_id=getattr(r,'escort_in_transit',None)
            if (op == task or op.startswith('resource_forge_')) and state.get("code") in ("already_running", "another_game_auto_running"):
                started = False
            raise NeedUser("日常直接模式未继续："+str(state.get("message") or state.get("code")), "native_daily_error", state)
        if waiting=='escort_ready' and state.get('task')!='escort':
            r.escort_retry_id=r.escort_in_transit
        return state

    try:
        from market_retry import MarketRetry, RETRY_TASKS
        retry_key = {'online':'online_rewards','plenty':'hub_plenty'}.get(task,task)
        retry_store = MarketRetry(initial.path) if retry_key in RETRY_TASKS else None
        if retry_store: retry_store.clear(retry_key)
        if task=='online':
            from completion_history import confirmed
            from market_potions import now_beijing
            prior=confirmed(initial.path,now_beijing()).get(retry_key)
            if prior:return prior['message']
        if task=="cat_quiz":
            option="daily_cat_bet_on" if r.config.get('cat_bet',True) else "daily_cat_bet_off"
            configured=bridge.request(option,r.check)
            if configured.get('code')!='ok':raise NeedUser('无法设置喵问答押注规则：'+str(configured.get('message') or configured.get('code')),'native_daily_error',configured)
        sealed=None
        seen_rejections=0
        if task=="sealed":
            from sealed_progress import SealedProgress
            sealed=SealedProgress(initial.path)
            from completion_history import dashboard
            if not sealed.limit_seen and 'sealed_ninja' in dashboard(initial.path,sealed.now()):
                sealed.mark_limit()
            if not sealed.remaining:
                sealed.clear_retry()
                return sealed.limit_message()
            if sealed.retry_pending and r.config.get('_sealed_retry_claimed') != sealed.retry_slot:
                return PendingTask('待重试：等待下次定时黑市购买后巡查封印忍者')
        if task in ("worship", "worship_field", "arena", "arena_rank"):
            from worship_teams import formation_plan
            team_task='arena' if task=='arena_rank' else task
            try: payload=formation_plan(r.config,team_task)
            except ValueError as error: raise NeedUser(str(error), "worship_team_missing")
            configured=bridge.request("daily_"+team_task+"_team",r.check,payload=payload)
            if configured.get('code')=='already_running' and configured.get('task')==task:
                deadline=time.monotonic()+12
                r.report_step("等待上次任务释放，再应用所选队伍")
                r.log("上次斗祭任务尚未释放，等待正常通道超时；不会强制停止仍在推进的任务")
                while configured.get('code')=='already_running' and configured.get('task')==task and time.monotonic()<deadline:
                    r.wait(.5)
                    configured=bridge.request("daily_"+team_task+"_team",r.check,payload=payload)
            if configured.get('code')!='ok':
                raise NeedUser("无法应用所选队伍："+str(configured.get('message') or configured.get('code')), "worship_team_rejected",configured)
        if task == 'commission':
            from home_commission import RewardPass, open_friend_keys
            rewards = RewardPass(initial.path)
            preferred = open_friend_keys(r, initial)

            def commission_input(action):
                result = bridge.request('daily_commission_input', r.check, payload=action)
                if result.get('code') != 'ok' or result.get('task') != task:
                    raise NeedUser('受命所状态已变化，请重新核对', 'commission_changed', result)
                return result
        started = True
        operation=task
        if task=="resource_forge":
            kind=int(r.config.get('forge_kind',4))
            if kind not in (1,2,3,4):raise NeedUser("宝具类型设置无效", "resource_forge_type")
            operation += "_"+str(kind)
        state = call(operation)
        r.log("日常直接模式：调用游戏原有处理函数并等待状态回报；不截图、不移动鼠标。F8 停止。助手内 Tab 或左右箭头可切号查看进度。")
        while True:
            r.check()
            if task in ("market","traveling") and state.get("catalog") and getattr(r,"shop_catalog_seen",None)!=state["catalog"]:
                from shop_orders import remember
                remember(initial.path,6 if task=="market" else 7,state["catalog"])
                r.shop_catalog_seen=state["catalog"]
            if task == "weekend_dharma":
                if chase_speed is None and state.get("phase") == "week_chase_map":
                    from activity_speed import ChaseTravelSpeed
                    chase_speed = ChaseTravelSpeed(r, initial)
                if chase_speed is not None:
                    chase_speed.update(bool(state.get("running")) and state.get("phase") == "week_chase_map")
                info=state.get("info",{})
                errors=info.get('weekendErrors',{})
                if "weekend" in info:
                    rows=[(int(item["id"]),int(item["used"]),int(item["max"])) for item in info["weekend"]]
                    if (rows,errors)!=(getattr(r,"weekend_snapshot",None),getattr(r,"weekend_errors",None)):
                        r.weekend_snapshot=rows
                        r.weekend_errors=errors
                        if getattr(r,"board",None):r.board.note_weekend(rows,errors)
                receipts = info.get("rewardReceipts",[])
                for receipt in receipts[receipt_rows:]:
                    r.report_step("领奖回执 · " + receipt)
                    r.log("领奖回执 · " + receipt)
                receipt_rows = len(receipts)
            if state.get("task") != task:
                raise Halt("日常直接任务归属发生变化", "native_task_changed", state)
            if task in ('survival','guild_beast') and state.get('phase')=='battle' and state.get('running'):
                marker=(state.get('battles'),(state.get('info') or {}).get('battleProgress'))
                if marker!=survival_progress:
                    survival_progress=marker;survival_progress_at=time.monotonic()
                elif time.monotonic()-survival_progress_at>=180:
                    if task=='guild_beast':
                        raise NeedUser('通灵战斗阶段和回合连续 180 秒未推进，复核结算', 'beast_stalled',state)
                    raise NeedUser('生存演习回合和战斗阶段连续 180 秒未推进，准备刷新本账号',
                                   'survival_stalled',state)
            elif task in ('survival','guild_beast'):
                survival_progress=None;survival_progress_at=time.monotonic()
            if task=='escort':
                info=state.get('info') or {}
                phase=state.get('phase')
                if phase in ('escort_travel','escort_delay','escort_robbery_wait','escort_robbery_check') or info.get('robbery'):
                    r.escort_in_transit=info.get('taskId') or getattr(r,'escort_in_transit',None)
                elif phase!='escort_query':r.escort_in_transit=None
                if info.get('escortTravelRetry'):
                    r.escort_retry_id=info['escortTravelRetry']
                    reload_stalled_escort(r.escort_retry_id,state.get('message') or '镖单长时间未推进')
            if sealed and state.get("sealedRejections",0)>seen_rejections:
                seen_rejections=state["sealedRejections"]
                sealed.release_unissued()
                note="封印忍者 "+str(state.get("sealedRejectedTarget"))+" 未进入战斗，退回本次预留，继续找下一个"
                r.log(note)
                r.report_step(note)
            if sealed and state.get("info",{}).get("dailyLimit"):
                sealed.mark_limit()
            progress = (state.get("phase"), state.get("lastAction"), state.get("sweeps"), state.get("blockedBy"), state.get("info"))
            if state.get('running'):r.native_last_active_phase=state.get('phase')
            if progress != previous:
                r.report_step(daily_step_text(state))
                r.last_action = {"kind":"native", "operation":state.get("lastAction"), "phase":state.get("phase")}
                r.log("直接状态："+str(state))
                previous = progress
            if state.get("done"):
                if task=='guild_beast' and state.get('info',{}).get('open') is False:
                    return PendingTask(state['message'])
                if task=='world_boss' and not state.get('info',{}).get('bossSettled',0):
                    r.boss_closed=bool(state.get('info',{}).get('bossClosed'))
                    return PendingTask('九尾本轮未确认战斗结算，待检查')
                if task=="home" and state.get('info',{}).get('wishUnconfirmed'):
                    return PendingTask(state['message'])
                if task=="guild" and state.get("info",{}).get("guildPending"):
                    return PendingTask(state["message"])
                if task == 'commission' and state.get('info', {}).get('commissionPending'):
                    return PendingTask(state['message'])
                if task=="weekend_dharma" and state.get("info",{}).get("weekendPending"):
                    r.weekend_scroll_pending=any(item.get('id')==3 and item.get('max',0)>item.get('used',0)
                                                 for item in state['info'].get('weekend',[]))
                    return PendingTask(state["message"])
                if task=="skill_books" and state.get("info",{}).get("skillPending"):
                    return PendingTask(state["message"])
                if task=="illusion" and state.get("illusionPending"):
                    return PendingTask(state["message"])
                if sealed and state.get('info',{}).get('searchPending'):
                    sealed.defer_search(state.get('message') or '本轮未找到封印忍者')
                    return PendingTask('待重试：'+sealed.retry_reason)
                if state.get("exhausted"):
                    return state.get("message") or "游戏剩余次数已用完"
                if retry_store and state.get('info', {}).get('retryAfterMarket') is True:
                    reason = state['info'].get('retryReason') or '游戏明确显示尚在冷却'
                    retry_store.defer(retry_key, reason)
                    when='；下次半小时巡检或定时黑市后再检查' if task=='online' else '；待下次定时黑市后再检查'
                    return PendingTask((state.get('message') or reason) + when)
                if task=='online':
                    from completion_history import FINAL_MESSAGES, remember
                    if state.get('info',{}).get('received')!=3:
                        return PendingTask('每日在线礼包三档领取状态尚未确认，待下次巡检')
                    message=FINAL_MESSAGES[retry_key][0]
                    remember(initial.path,retry_key,message,now_beijing())
                    return message
                if sealed:
                    if int(state.get('battles') or 0)<1:
                        raise NeedUser('封印忍者未返回战斗结束记录，保留预留次数','sealed_unconfirmed',state)
                    sealed.confirm()
                    if not sealed.remaining:return sealed.limit_message()
                    seen_rejections=0
                    state=call(task)
                    continue
                attempts += 1
                if not until_exhausted:
                    return state.get("message") or "直接任务完成"
                r.log(f"{r.task} 已确认完成 {attempts} 次，重新读取游戏剩余次数")
                r.report_step(f"已完成 {attempts} 次，正在检查剩余次数")
                r.wait(.5)
                state=call(task)
                last_phase=None
                continue
            if task=='world_boss' and not state.get('running') and (
                    state.get('info',{}).get('bossClosed') or
                    state.get('message')=='游戏已报告九尾活动结束，未确认入场'):
                r.boss_closed=True
                return PendingTask(state['message'])
            if not state.get("running"):
                if task=='guild_beast' and str(state.get('message','')).startswith('等待游戏状态超时：battle'):
                    raise NeedUser('通灵结算超时，复核本组战斗状态','beast_stalled',state)
                if task=='survival' and str(state.get('message','')).startswith('等待游戏状态超时：battle '):
                    raise NeedUser('生存演习战斗结算超时，准备刷新本账号','survival_stalled',state)
                if task=='escort' and r.escort_in_transit and str(state.get('message','')).startswith('通道中断超过 10 秒'):
                    r.escort_retry_id=r.escort_in_transit
                raise NeedUser("日常直接模式停止："+str(state.get("message") or state.get("phase")), "native_daily_stopped", state)
            phase=state.get("phase")
            if task == 'commission' and phase == 'commission_review':
                for key in preferred:
                    commission_input('1:' + key)
                preferred = []
                action=rewards.next_action(state['info'])
                if action=='4':
                    r.wait(.6)
                elif action=='3' or action.startswith('2:'):
                    r.log("受命所 · "+("领取受指派奖励" if action=='3' else "领取委托 "+action[2:]+" 的奖励"))
                state = commission_input(action)
                continue
            if task=="exam" and state.get("sweepRunning") is True:
                # A clicked Start button is not an acknowledgement. Only the
                # actual type-2 sweep model can yield this account to the queue.
                if r.config.get('_defer_exam'):
                    return DeferredTask("忍考后台扫荡中，先处理后续账号，稍后收尾")
                # Ordinary queue time excludes the game's long, server-timed sweep.
                # The native bridge still bounds a stalled sweep independently.
                r.deadline = None
                if deadline_pause_started is None:deadline_pause_started=time.monotonic()
            elif task=="exam" and r.deadline is None:
                r.deadline = time.monotonic()+60
            if task=='sage_field' and phase in SAGE_FIELD_PHASES:
                r.deadline=None
                if deadline_pause_started is None:deadline_pause_started=time.monotonic()
            if phase!=last_phase:
                last_phase=phase;phase_since=time.monotonic()
            if phase in ('escort_delay','escort_natural_wait','rebel_wave_wait'):
                seconds=max(0,min(300,int(r.config.get('escort_wait_seconds',ESCORT_DEFAULT_WAIT_SECONDS)))) if phase=='escort_delay' else max(2,min(10802,int(state.get('info',{}).get('waitSeconds',10))))
                if time.monotonic()-phase_since>=seconds:
                    state=call('rebel_next_wave' if phase=='rebel_wave_wait' else 'escort_depart')
                    continue
            if phase=="battle" and time.monotonic()-phase_since>r.config.get("battle_timeout",600):
                raise NeedUser("等待游戏战斗结算超时，未重复发起挑战", "survival_stalled" if task=='survival' else "battle_timeout", state)
            if sealed and phase=="sealed_ready":
                info=state.get('info') or {}
                target=tuple(info.get(key) for key in ('server','scene','npc'))
                coordinator=getattr(r.backend.shared,'coordinator',None)
                if coordinator and all(type(value) is int and value>0 for value in target) and not coordinator.claim_sealed_target(target):
                    r.log(f'封印忍者 {target[1]}:{target[2]} 已由本轮其他挑战占用，继续找下一个')
                    state=call("sealed_skip")
                    seen_rejections=max(seen_rejections,state.get("sealedRejections",0))
                    continue
                sealed.reserve()
                r.log("封印忍者：已保存今日第 "+str(sealed.spent)+" 次挑战记录，再调用游戏寻路／挑战；中断不自动退回次数。")
                state=call("sealed_fight")
                if state.get('task')=='sealed' and state.get('sealedActionSent') is False and not state.get('running'):
                    sealed.release_unissued()
                    if state.get('info',{}).get('dailyLimit'):
                        sealed.mark_limit()
                        return sealed.limit_message()
                    r.log('游戏明确未发出挑战，本次预留次数已退回')
                    return '封印忍者本轮跳过：'+str(state.get('message') or '目标状态变化，未发起挑战')
                continue
            if task=="quiz" and phase=="quiz_answer" or task=="cat_quiz" and phase=="cat_answer":
                info=state.get("info",{});question=info.get("question");options=info.get("options")
                if not isinstance(question,str) or not isinstance(options,list) or not 2<=len(options)<=4 or not all(isinstance(o,str) for o in options):
                    raise NeedUser("游戏题目数据不完整，未提交答案", "native_quiz_data", state)
                from timed_activities import choose_cat_answer
                if task=="cat_quiz":choice,method=choose_cat_answer(info,database,choose_answer)
                else:
                    choice=choose_answer(question,options,database)
                    method="题库匹配"
                    if choice is None:choice=random.randrange(len(options));method="随机选择（无可靠题库答案）"
                r.log(f"测验 [{method}]：{question} → {options[choice]}")
                state=call("answer_"+str(choice))
                if task=="cat_quiz" and state.get('phase')=='cat_answer':r.wait(.2)
                continue
            r.wait(1 if task=='sage_field' and phase in SAGE_FIELD_PHASES else .2)
            state = call("step")
    except Halt as error:
        if task=='sage_field' and getattr(r,'native_last_active_phase',None) in SAGE_FIELD_PHASES:
            detail=error.details if isinstance(error.details,dict) else {}
            if error.code in ('context_changed','native_connection') or detail.get('code') in (
                    'account_epoch_changed','context_changed','host_context_cancelled','target_not_ready','target_reconnecting'):
                r.sage_entry_retry=True
        if error.code=='native_daily_error' and isinstance(error.details,dict) and error.details.get('code')=='another_game_auto_running':
            r.check()
            r.activity_deferred.add(r.task_key)
            return PendingTask(str(error.details.get('message') or '等待游戏自动流程结束后补做'))
        if (task=='escort' and error.code=='context_changed'
                and getattr(r,'native_last_active_phase',None)=='escort_travel'):
            r.escort_retry_id=r.escort_in_transit
        if task=='sealed' and error.code in ('sealed_receipt','sealed_new_day','sealed_limit','sealed_unconfirmed'):
            r.log('封印忍者记录／结果待检查：'+str(error))
            return '封印忍者暂跳过：'+str(error)+'；继续后续日常'
        raise
    finally:
        if chase_speed is not None:
            chase_speed.update(False)
        r.deadline = saved_deadline
        if r.deadline is not None and deadline_pause_started is not None:
            r.deadline += time.monotonic()-deadline_pause_started
        # Cancellation must never stop a different account after a tab switch.
        if started:
            try:
                now = r.backend.shared.read()
                if (now.target,now.revision,now.path) == (initial.target,initial.revision,initial.path):
                    bridge.request("daily_stop", lambda:None)
            except Exception:
                pass
        bridge.close()
