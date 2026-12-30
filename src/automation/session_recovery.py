"""Resume a manual daily round only across a host-confirmed reconnect of the same game."""
import time
from pathlib import Path
from engine import Halt

# These workflows read the current server entitlement before claiming anything.
RECHECK_AFTER_LOGIN = frozenset(('online_rewards', 'activity_rewards', 'survival'))


def market_ui_blocked(runner, error):
    if runner.task_key!='black_market':return False
    state=error.details if isinstance(error.details,dict) else {}
    info=state.get('info') or {}
    dialog=(info.get('blockingDialog') or {}).get('text','')
    if info.get('connectionSignal') or any(word in dialog for word in ('验证码','二级密码','实名认证','异地登录')):
        return False
    code=state.get('code')
    if code=='unrelated_dialog':return True
    if code=='cleanup_pending':return error.code in ('login_timeout','prepare_timeout','preflight_timeout','task_cleanup_timeout')
    if error.code!='native_daily_stopped':return False
    phase=getattr(runner,'native_last_active_phase',None)
    message=str(state.get('message') or '')
    if phase not in ('opening','market_ready'):return False
    return message.startswith(('等待游戏状态超时：','黑市商店已关闭','当前商店类型不符','商品控件不唯一：'))


class DailyConnection:
    def __init__(self, account, snapshot):
        self.account = account
        self.snapshot = snapshot

    def current(self):
        for account in self.snapshot():
            if account.id == self.account.id:
                if account.target == self.account.target and Path(account.path) == Path(self.account.path):
                    return account
                break
        raise Halt('原账号已关闭或游戏窗口已更换，保留断点', 'recovery_account_changed')

    def recover(self, runner, error):
        if runner.stop.is_set() or not isinstance(error, Halt):
            return False
        treasure=error.code=='treasure_stalled' and not getattr(runner,'task_started',False)
        market_ui=market_ui_blocked(runner,error)
        if treasure:
            if getattr(runner,'treasure_reloaded',False):
                raise Halt('重登后仍无法释放挖宝，本轮暂停刷新','treasure_recovery_limit')
            account=self.current()
            if account.connection_stamp==self.account.connection_stamp and account.runnable:
                from native_bridge import NativeBridge
                bridge=getattr(runner.backend,'bridge_factory',NativeBridge)(runner.backend)
                try:
                    runner.check()
                    runner.log('挖宝未释放，刷新本账号原区服，重登后重新检查任务')
                    try:reply=bridge.request('daily_treasure_reload',runner.check)
                    except Halt as transition:
                        if transition.code not in ('context_changed','window_changed'):raise
                    else:
                        if reply.get('code')!='ok':
                            raise Halt('挖宝刷新未获确认：'+str(reply.get('code')),'treasure_reload_failed',reply)
                finally:bridge.close()
            runner.treasure_reloaded=True
            error=Halt('挖宝未释放，等待原账号重新上线','target_reconnecting')
        if market_ui:
            if getattr(runner,'market_ui_reloads',0):
                raise Halt('黑市重登后仍有异常界面，本轮保留待检查','market_ui_recovery_limit',error.details)
            account=self.current()
            if account.connection_stamp==self.account.connection_stamp and account.runnable:
                from native_bridge import NativeBridge
                bridge=getattr(runner.backend,'bridge_factory',NativeBridge)(runner.backend)
                try:
                    runner.check()
                    runner.log('黑市界面无法处理：'+str(error)+'；刷新本账号原区服入口')
                    try:reply=bridge.request('daily_market_reload',runner.check)
                    except Halt as transition:
                        if transition.code not in ('context_changed','window_changed'):raise
                        # The refresh can invalidate the selected tab before its ack is read.
                        runner.log('黑市刷新期间页面状态变化，等待本账号重连确认')
                    else:
                        if reply.get('code')!='ok':
                            raise Halt('黑市刷新未获确认：'+str(reply.get('code')),'market_reload_failed',reply)
                finally:bridge.close()
            runner.market_ui_reloads=1
            runner.market_ui_recheck=getattr(runner,'native_last_active_phase',None)!='market_reply'
            error=Halt('黑市等待原账号重新上线','target_reconnecting')
        stalled_survival=(runner.task_key=='survival' and (
            error.code=='survival_stalled' or
            error.code=='battle_timeout' and getattr(runner,'survival_reloads',0)>0))
        if stalled_survival:
            if getattr(runner,'survival_reloads',0)>=2:
                raise Halt('生存演习本轮已刷新恢复两次仍未推进，保留待重试', 'survival_recovery_limit')
            account=self.current()
            if account.connection_stamp==self.account.connection_stamp and account.runnable:
                from native_bridge import NativeBridge
                factory=getattr(runner.backend,'bridge_factory',NativeBridge)
                bridge=factory(runner.backend)
                try:
                    runner.check()
                    runner.log('生存演习卡住：'+str(error)+'；请求刷新原账号，重登后核对积分、奖励和重置次数')
                    reply=bridge.request('daily_survival_reload',runner.check)
                    if reply.get('code')!='ok':
                        raise Halt('生存演习刷新未获确认：'+str(reply.get('code')), 'survival_reload_failed',reply)
                    runner.survival_reloads=getattr(runner,'survival_reloads',0)+1
                finally:bridge.close()
            error=Halt('等待生存演习账号重新上线','target_reconnecting')
        detail = error.details if isinstance(error.details, dict) else {}
        code = detail.get('code', error.code)
        offline_box = (detail.get('info') or {}).get('connectionSignal') == 2
        missed_reply = code=='reply_timeout'
        lost_workflow = error.code in ('native_task_changed','native_daily_stopped')
        if not missed_reply and not offline_box and not lost_workflow and code not in ('target_status_changed', 'target_reconnecting', 'target_not_ready',
                'context_revision_changed', 'context_changed', 'window_changed', 'unavailable'):
            return False
        # The game can report its disconnect dialog before the host's 3 s poll.
        until = time.monotonic() + 360
        signal_until = time.monotonic() + (40 if missed_reply else 8)
        announced = False
        while True:
            if runner.stop.is_set():
                raise Halt('已停止等待重连', 'cancelled')
            now = time.monotonic()
            if runner.deadline is not None and now >= runner.deadline:
                raise Halt('等待重连时达到任务时长上限，保留断点', 'queue_timeout')
            # Cancelling an in-flight single-account request may leave the
            # native mailbox busy briefly. Retry only this read-only list query.
            try:
                account = self.current()
            except Halt as route_error:
                busy = isinstance(route_error.details, dict) and route_error.details.get('result') == 3
                if busy and now < signal_until:
                    runner.stop.wait(.25)
                    continue
                raise
            phase = account.connection_stamp & 3
            if phase == 3:
                raise Halt('重连已停止或需要手动登录，保留本账号断点', 'recovery_halted')
            confirmed = phase != 0 or account.connection_stamp != self.account.connection_stamp
            if not confirmed and not announced and not ((missed_reply or offline_box or code=='target_reconnecting') and now < signal_until):
                return False
            if confirmed and not announced:
                # report_step writes a running checkpoint; a disconnect in
                # post-task cleanup must preserve the completion receipt.
                note='挖宝未释放，等待本账号刷新重登' if treasure else '黑市：等待本账号刷新重登' if market_ui else '本账号掉线，等待原账号重连'
                runner.progress(runner.task_key,note)
                runner.log(note)
                announced = True
            if confirmed and phase == 0 and account.runnable:
                backend = runner.backend
                if getattr(backend.shared, 'parallel', False):
                    backend.shared.account = account
                ctx = backend.shared.read()
                old = backend.context
                if any(getattr(ctx, k) != getattr(old, k) for k in ('owner','owner_pid','target','target_pid','path')):
                    raise Halt('重连后的游戏账号或窗口不匹配，保留断点', 'recovery_account_changed')
                backend.context = ctx
                backend.validate()
                backend.login_checked = False
                self.account = account
                runner.log('原账号已恢复，重新检查登录弹窗与地图')
                return True
            if now >= until:
                raise Halt('等待原账号重连超过六分钟，保留断点', 'recovery_timeout')
            runner.stop.wait(1)
