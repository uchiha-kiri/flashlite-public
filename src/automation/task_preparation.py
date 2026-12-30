"""Task boundaries: dismiss old UI and confirm a legal starting scene."""
import time
from engine import NeedUser, SkippedTask, PendingTask


def _defer_arena_first(runner, key, state):
    # Keep polling ordinary busy replies unless the game identifies a manual rotation.
    if state.get('code')!='prepare_busy' or state.get('task')!='arena_first':
        return
    key=key or getattr(runner,'task_key',None)
    if key:runner.activity_deferred.add(key)
    return PendingTask('正在手动轮换竞技场首胜，恢复原阵容后补做本项')


def check_boss_presence(runner,key):
    from native_bridge import NativeBridge
    bridge=getattr(runner.backend,'bridge_factory',NativeBridge)(runner.backend)
    try:
        deadline=time.monotonic()+20
        state=bridge.request('daily_party',runner.check,payload='11:5')
        if state.get('code')=='unavailable':
            runner.report_step('游戏接口正在加载，等待核对九尾场景')
        while state.get('code')=='unavailable' and time.monotonic()<deadline:
            runner.wait(.75)
            state=bridge.request('daily_party',runner.check,payload='11:5')
        if state.get('code')=='unavailable':
            return PendingTask('游戏接口仍在加载，本次未能核对九尾场景，待下轮再查')
        waiting=_defer_arena_first(runner,key,state)
        if waiting:return waiting
        if state.get('code')=='boss_occupied':
            runner.boss_deferred.add(key)
            return PendingTask(state['message'])
        if state.get('code') in ('activity_occupied','quiz_occupied'):
            runner.activity_deferred.add(key)
            return PendingTask(state['message'])
        if state.get('code')!='ok':
            raise NeedUser('未能核对九尾场景：'+str(state.get('message') or state.get('code')),'prepare_failed',state)
    finally:
        bridge.close()


def clear_login_windows(runner, bridge_factory=None, *, key=None):
    from native_bridge import NativeBridge
    bridge=(bridge_factory or getattr(runner.backend,'bridge_factory',NativeBridge))(runner.backend)
    started=time.monotonic();quiet=None
    try:
        runner.report_step('任务准备：逐层检查登录弹窗')
        while True:
            runner.check()
            state=bridge.request('daily_party',runner.check,payload='13')
            waiting=_defer_arena_first(runner,key,state)
            if waiting:return waiting
            code=state.get('code')
            closed=state.get('preflightClosed')
            if closed:runner.log('已关闭登录弹窗：'+str(closed))
            now=time.monotonic()
            if code=='ok' and state.get('done') and not closed:
                if quiet is None:quiet=now
                if now-quiet>=2:return
            elif (code in ('ok','cleanup_pending','prepare_pending','prepare_busy','unavailable')
                  or code=='bridge_error' and str(state.get('message','')).startswith(('ReferenceError: Error #1065','TypeError: Error #1009'))):
                quiet=None
            else:
                raise NeedUser('登录检查未通过：'+str(state.get('message') or code),'login_preflight',state)
            if now-started>=90:
                raise NeedUser('登录界面在90秒内未就绪：'+str(state.get('message') or code),'login_timeout',state)
            runner.wait(.5)
    finally:
        bridge.close()


def finish_task(runner, key, bridge_factory=None):
    """Verify release/settlement after a receipt; never approve another action."""
    if key in ('guild_war','hub_spring'):return  # Closing these views leaves the field or stops stamina recovery.
    from native_bridge import NativeBridge
    bridge=(bridge_factory or getattr(runner.backend,'bridge_factory',NativeBridge))(runner.backend)
    started=time.monotonic();quiet=None;previous=None
    try:
        while True:
            runner.check()
            state=bridge.request('daily_party',runner.check,payload='12')
            runner.observation={'native':state,'operation':'finish_cleanup'}
            code=state.get('code');message=state.get('message') or str(code)
            runner.step='任务收尾：'+message
            if message!=previous:
                runner.progress(key,runner.step);runner.log(runner.step);previous=message
            if state.get('preflightClosed'):runner.log('任务收尾已主动关闭弹窗：'+str(state['preflightClosed']))
            if code=='ok' and state.get('done'):
                if quiet is None:quiet=time.monotonic()
                # A second clean sample catches delayed reward dialogs.
                if time.monotonic()-quiet>=.6:return
            elif code in ('finish_busy','finish_scene','finish_battle','cleanup_pending'):
                quiet=None
            else:
                raise NeedUser('任务结果已记录，但收尾未确认：'+message,'task_cleanup_failed',state)
            if time.monotonic()-started>=20:
                raise NeedUser('任务结果已记录，收尾等待超过20秒；未重复执行本项','task_cleanup_timeout',state)
            runner.wait(.3)
    finally:
        bridge.close()


def return_to_village(runner, key, bridge_factory=None):
    from native_bridge import NativeBridge
    factory=bridge_factory or getattr(runner.backend,'bridge_factory',NativeBridge)
    bridge=factory(runner.backend)
    from timetable import WINDOW_ACTIVITIES
    treasure_since=None
    kind={'guild_war':1,'sage_field':2,'sage_arena':3,'guild_beast':4,'world_boss':7,'cat_quiz':8}.get(key,6 if key in WINDOW_ACTIVITIES else 0)
    if key=='escort' and runner.config.get('_escort_resume_ids',{}).get(str(runner.backend.shared.read().path)):kind=9
    started=time.monotonic(); battle_started=None; previous=None
    try:
        runner.report_step('任务准备：检查弹窗与当前地图')
        while True:
            runner.check()
            state=bridge.request('daily_party',runner.check,payload='11:'+str(kind))
            runner.observation={'native':state,'operation':'prepare_village'}
            waiting=_defer_arena_first(runner,key,state)
            if waiting:return waiting
            if state.get('preflightClosed'):runner.log('任务准备已主动关闭弹窗：'+str(state['preflightClosed']))
            code=state.get('code');message=state.get('message') or str(code)
            if message!=previous:runner.report_step(message);runner.log(message);previous=message
            if code=='prepare_pending' and state.get('treasureStopping'):
                if treasure_since is None:treasure_since=time.monotonic()
                if time.monotonic()-treasure_since>=6:
                    raise NeedUser('连续 6 秒未能释放挖宝流程','treasure_stalled',state)
            else:
                treasure_since=None
            if code=='ok' and state.get('done'):
                if key=='guild_war':runner.war_presence=state.get('war')
                return
            if code=='boss_occupied':
                runner.boss_deferred.add(key)
                return PendingTask(message)
            if code=='quiz_occupied':
                runner.quiz_deferred.add(key)
                return PendingTask(message)
            if code=='activity_occupied':
                runner.activity_deferred.add(key)
                return PendingTask(message+'；活动结束后补做')
            if code not in ('prepare_pending','prepare_battle','prepare_busy','cleanup_pending'):
                raise NeedUser('任务准备未通过：'+message,'prepare_failed',state)
            if code=='prepare_battle':
                if battle_started is None:battle_started=time.monotonic()
                if time.monotonic()-battle_started>runner.config.get('battle_timeout',600):
                    raise NeedUser('任务准备等待战斗结束超时','battle_timeout',state)
                started=time.monotonic()
            elif time.monotonic()-started>60:
                raise NeedUser('任务准备未能确认回到木叶村，未发起后续任务','prepare_timeout',state)
            runner.wait(.5)
    finally:
        bridge.close()
