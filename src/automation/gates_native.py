"""Eight Gates through the game's existing events and response state."""
import time
from engine import Halt, NeedUser

def run_native_gates(r, bridge_factory=None):
    if bridge_factory is None:
        from native_bridge import NativeBridge
        bridge_factory = getattr(r.backend,'bridge_factory',NativeBridge)
    interval = max(.1, min(3., float(r.config.get("gates_interval", .2))))
    bridge = bridge_factory(r.backend)
    epoch = None

    def call(op):
        r.step = "八门直接模式 · " + {"read":"读取状态", "open":"打开八门", "auto_sell":"自动出售灰色", "summon":"召唤", "merge":"一键合成"}[op]
        r.target = {"kind":"native", "label":r.step, "operation":op}
        state = bridge.request(op, r.check)
        r.observation = {"native":state, "operation":op}
        r.observation_frame = r.frame_number
        r.last_frame = None
        if state.get("code") == "unavailable":
            raise NeedUser("八门直接接口尚未加载：请刷新游戏并手动打开一次八门，再开始。", "native_unavailable")
        if state.get("version") != 1:
            raise Halt("八门直接通道中断："+str(state.get("code", "无回报"))+"；未改用系统鼠标", "native_connection", state)
        if epoch is not None and (state.get("epoch") != epoch or not state.get("open")):
            raise Halt("八门面板已关闭或重新打开，任务已停止", "native_panel_changed", state)
        return state

    def wait_ready(state, reply_after=None):
        deadline = time.monotonic() + r.wait_timeout
        while True:
            r.check()
            replied = reply_after is None or state.get("replies", 0) > reply_after
            if replied and state.get("error", 0):
                raise NeedUser("八门返回错误："+str(state.get("errorText") or state["error"]), "native_game_error", state)
            if replied and state.get("open") and not state.get("busy"):
                return state
            if time.monotonic() >= deadline:
                raise Halt("等待八门操作完成超时，未重复发送召唤／合成", "native_operation_timeout", state)
            r.wait(.05)
            state = call("read")

    def action(op):
        deadline = time.monotonic() + r.wait_timeout
        while True:
            state = call(op)
            code = state.get("code")
            if code not in ("busy", "covered", "npc_not_ready"):
                return state
            if time.monotonic() >= deadline:
                raise NeedUser("八门暂时不能操作（"+code+"），请检查弹窗或面板状态", "native_not_ready", state)
            r.wait(.1)

    try:
        r.report_step('检查八门启动前的弹窗')
        limit=time.monotonic()+12
        while True:
            prepared=bridge.request('daily_party',r.check,payload='10')
            if prepared.get('code')=='ok':break
            if prepared.get('code')!='cleanup_pending' or time.monotonic()>=limit:
                raise NeedUser('八门启动前检查未通过：'+str(prepared.get('message') or prepared.get('code')),'preflight_failed',prepared)
            r.wait(.25)
        state = call("read")
        if not state.get("open"):
            state = call("open")
        state = wait_ready(state)
        epoch = state["epoch"]
        state = action("auto_sell")
        if not state.get("autoSell"):
            raise NeedUser("未能开启自动出售灰色查克拉", "native_auto_sell", state)
        r.log(f"八门直接模式：使用游戏原有按钮事件；不截图、不移动鼠标；最小间隔 {interval:g} 秒，每 19 次确认召唤后合成；F8 停止")
        r.report_step("准备自动召唤")
        total = batch = 0
        last = 0.
        while True:
            r.wait(max(0, interval-(time.monotonic()-last)))
            state = wait_ready(call("read"))
            # Direct occupancy also handles an already-full bag at task start.
            op = "merge" if batch >= 19 or state.get("occupied", 0) >= 20 else "summon"
            before = state["replies"]
            r.report_step(f"{'一键合成' if op == 'merge' else '自动召唤'} · 已确认召唤 {total} 次")
            state = action(op)
            code = state.get("code")
            if op == "merge" and code == "nothing_to_merge":
                batch = 0
                continue
            if code != "sent":
                raise NeedUser("八门操作未继续（"+str(code)+"）；请检查游戏中的提示或合成确认框", "native_action_stopped", state)
            last = time.monotonic()
            r.last_action = {"kind":"native", "operation":op, "replies_before":before}
            state = wait_ready(state, before)
            if op == "merge":
                batch = 0
                r.log("八门直接模式：合成返回成功，继续召唤")
            else:
                total += 1
                batch += 1
                r.report_step(f"自动召唤 · 已确认召唤 {total} 次")
    finally:
        bridge.close()
