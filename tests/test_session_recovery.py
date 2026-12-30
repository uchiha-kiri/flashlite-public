import sys
import unittest
import threading
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from account_bridge import Account
from engine import Runner, Halt, NeedUser
from session_recovery import DailyConnection
from task_preparation import clear_login_windows


def account(stamp=0, target=100):
    return Account('id','account','D:/test/account',target,not (stamp & 3),stamp)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        ctx=S(owner=1,owner_pid=2,target=100,target_pid=3,path='D:/test/account')
        self.backend=S(context=ctx,shared=S(read=lambda:ctx),validate=Mock(),login_checked=True)
        self.stop=threading.Event()
        self.runner=S(backend=self.backend,deadline=None,stop=self.stop,task_key="rank",progress=Mock(),log=Mock())
        self.offline=NeedUser('offline','prepare_failed',{'code':'target_not_ready'})

    def test_wait_for_same_account_then_rebind(self):
        snapshot=Mock(side_effect=[[account(5)],[account(6)],[account(4)]])
        watch=DailyConnection(account(),snapshot)
        with patch.object(self.stop,'wait'):
            self.assertTrue(watch.recover(self.runner,self.offline))
        self.assertFalse(self.backend.login_checked)
        self.assertEqual(watch.account.connection_stamp,4)
        self.backend.validate.assert_called_once()

    def test_already_recovered_between_samples(self):
        self.assertTrue(DailyConnection(account(),lambda:[account(4)]).recover(self.runner,self.offline))

    def test_nonconnection_or_old_disconnect(self):
        watch=DailyConnection(account(4),lambda:[account(4)])
        self.assertFalse(watch.recover(self.runner,self.offline))
        watch.snapshot=Mock(side_effect=AssertionError)
        for code in ('cancelled','native_timeout','account_epoch_changed','manual_login_required','queue_timeout'):
            self.assertFalse(watch.recover(self.runner,Halt('stop',code)))

    def test_account_replaced_or_manual_login(self):
        for results in ([account(4,101)], [], [account(7)]):
            with self.assertRaises(Halt):
                DailyConnection(account(),lambda:results).recover(self.runner,self.offline)
        self.assertTrue(self.backend.login_checked)

    def test_f8_during_wait(self):
        with patch.object(self.stop,'wait',side_effect=lambda _:self.stop.set()):
            with self.assertRaisesRegex(Halt,'停止'):
                DailyConnection(account(),lambda:[account(5)]).recover(self.runner,self.offline)
        self.assertTrue(self.backend.login_checked)

    def test_signed_disconnect_box_before_host_poll(self):
        snapshot=Mock(side_effect=[[account()],[account(5)],[account(4)]])
        with patch.object(self.stop,'wait'):
            self.assertTrue(DailyConnection(account(),snapshot).recover(self.runner,
                NeedUser('popup','prepare_failed',{'code':'unrelated_dialog','info':{'connectionSignal':2}})))

    def queue(self,key,when):
        # A known receipt survives loss during cleanup. A dispatched purchase
        # remains uncertain. Read-before-claim tasks re-query their entitlement.
        calls=[];later=[]
        error=NeedUser('offline','native_daily_error',{'code':'target_not_ready'})
        def task(r):
            calls.append(key)
            if len(calls)==1 and when=='inflight':raise error
            return '有回执'
        self.backend.prepare_task=Mock(side_effect=[error,None,None] if when=='prepare' else None)
        self.backend.finish_task=Mock(side_effect=[error,None] if when=='finish' else None)
        r=Runner(self.backend,None,{},lambda _:None,lambda *_:None)
        r.board=None;r.wait=lambda _:None
        r.checkpoint=S(mark=Mock())
        r.connection_recovery=DailyConnection(account(),lambda:[account(4)])
        funcs={key:(key,task),'rank':('rank',lambda _:later.append(True))}
        with patch.dict('workflows.TASKS',funcs,clear=True):
            r.run({k:{'enabled':True} for k in funcs})
        self.assertEqual(later,[True])
        if when=='finish':
            states=[c.args[1] for c in r.checkpoint.mark.call_args_list if c.args[0]==key]
            self.assertEqual(states[-1],'completed')
        return calls,r.failed_tasks

    def test_prepare_retries_same_task(self):
        self.assertEqual(self.queue('black_market','prepare'),(['black_market'],{}))
    def test_dispatched_purchase_not_repeated(self):
        calls,failed=self.queue('black_market','inflight')
        self.assertEqual(calls,['black_market']);self.assertIn('black_market',failed)
    def test_requery_entitlement(self):
        self.assertEqual(self.queue('online_rewards','inflight'),(['online_rewards']*2,{}))
        self.assertEqual(self.queue('survival','inflight'),(['survival']*2,{}))

    def test_survival_reload_targets_original_account_and_honors_limit(self):
        self.runner.task_key='survival';self.runner.check=Mock()
        bridge=S(request=Mock(return_value={'code':'ok'}),close=Mock())
        self.backend.bridge_factory=Mock(return_value=bridge)
        snapshots=Mock(side_effect=[[account()],[account(6)],[account(4)]])
        with patch.object(self.stop,'wait'):
            self.assertTrue(DailyConnection(account(),snapshots).recover(self.runner,Halt('stalled','survival_stalled')))
        self.assertEqual(bridge.request.call_args.args[0],'daily_survival_reload')
        self.assertEqual(self.runner.survival_reloads,1)
        bridge.close.assert_called_once()
        self.runner.survival_reloads=2
        with self.assertRaises(Halt) as failure:
            DailyConnection(account(),Mock()).recover(self.runner,Halt('stalled','survival_stalled'))
        self.assertEqual(failure.exception.code,'survival_recovery_limit')
        self.assertEqual(bridge.request.call_count,1)
    def test_settled_never_repeated(self):
        self.assertEqual(self.queue('black_market','finish'),(['black_market'],{}))

    def test_scheduled_treasure_stall_recovers_before_dispatch(self):
        bridge=S(request=Mock(return_value={'code':'ok'}),close=Mock())
        self.backend.bridge_factory=lambda _:bridge
        r=Runner(self.backend,None,{},Mock(),Mock(),self.stop)
        r.board=None;r.wait=lambda _:None
        r.market_connection_recovery=DailyConnection(account(),Mock(side_effect=[[account()],[account(6)],[account(4)]]))
        self.backend.prepare_task=Mock(side_effect=[NeedUser('busy','treasure_stalled'),None])
        run=Mock(return_value='ok')
        with patch.object(self.stop,'wait'),patch.dict('workflows.TASKS',{'guild_war':('war',run)},clear=True):
            r.run({'guild_war':{'enabled':True}})
        bridge.request.assert_called_once_with('daily_treasure_reload',r.check)
        self.assertEqual(self.backend.prepare_task.call_count,2)
        run.assert_called_once_with(r)
        self.assertEqual(r.completed_tasks,{'guild_war'})

    def test_treasure_timeout_and_priority(self):
        from task_preparation import return_to_village
        for task,kind in [('guild_beast',4),('guild_war',1),('rebel',6),('rank',0)]:
            r=self.runner
            r.check=Mock();r.wait=Mock();r.report_step=Mock()
            bridge=S(request=Mock(return_value={'code':'prepare_pending','treasureStopping':True}),close=Mock())
            with patch('task_preparation.time.monotonic',side_effect=range(100)):
                with self.assertRaises(NeedUser) as exc:
                    return_to_village(r,task,lambda backend:bridge)
            self.assertEqual(exc.exception.code,'treasure_stalled')
            self.assertGreater(bridge.request.call_count,1)
            bridge.request.assert_called_with('daily_party',r.check,payload='11:'+str(kind))

    def test_market_ui_reloads_original_account_and_checks_stock_again(self):
        bridge=S(request=Mock(return_value={'code':'ok'}),close=Mock())
        self.backend.bridge_factory=lambda _:bridge
        r=Runner(self.backend,None,{},Mock(),Mock(),self.stop)
        r.board=None;r.wait=lambda _:None
        r.market_connection_recovery=DailyConnection(account(),Mock(side_effect=[[account()],[account(6)],[account(4)]]))
        calls=[]
        def market(r):
            calls.append(r.backend.login_checked)
            if len(calls)==1:
                r.native_last_active_phase='market_ready'
                raise NeedUser('弹窗遮挡','native_daily_stopped',{'message':'等待游戏状态超时：market_ready modal:Fixture'})
            return '黑市库存已核对'
        with patch.object(self.stop,'wait'),patch.dict('workflows.TASKS',{'black_market':('黑市',market)},clear=True):
            r.run({'black_market':{'enabled':True}})
        self.assertEqual(calls,[True,False])
        bridge.request.assert_called_once_with('daily_market_reload',r.check)
        self.assertEqual(r.completed_tasks,{'black_market'})
        with self.assertRaisesRegex(Halt,'重登后仍有异常界面'):
            r.market_connection_recovery.recover(r,NeedUser('popup','prepare_failed',{'code':'unrelated_dialog'}))

    def test_market_ui_does_not_reload_for_manual_login_or_unknown_receipt(self):
        self.runner.task_key='black_market'
        watch=DailyConnection(account(),Mock(return_value=[account()]))
        error=NeedUser('popup','prepare_failed',{'code':'unrelated_dialog','info':{'blockingDialog':{'text':'请输入验证码'}}})
        self.assertFalse(watch.recover(self.runner,error))
        self.runner.native_last_active_phase='market_reply'
        error=NeedUser('等待回执超时','native_daily_stopped',{'message':'等待游戏状态超时：market_reply'})
        self.assertFalse(watch.recover(self.runner,error))


class LoginTests(unittest.TestCase):
    def test_late_popup_restarts_quiet_period(self):
        clean={'code':'ok','done':True}
        states=[{'code':'unavailable'},clean,dict(clean,preflightClosed=['activity']),clean,clean,clean,clean,clean]
        bridge=S(request=Mock(side_effect=states),close=Mock())
        r=S(backend=S(),log=Mock(),report_step=Mock(),check=Mock(),wait=Mock())
        with patch('task_preparation.time.monotonic',side_effect=[0,.5,1,1.5,2,2.5,3,3.5,4]):
            clear_login_windows(r,lambda _:bridge)
        self.assertEqual(bridge.request.call_count,len(states))
        bridge.close.assert_called_once()

    def test_manual_login_preserved(self):
        bridge=S(request=Mock(return_value={'code':'manual_login_required'}),close=Mock())
        r=S(backend=S(),log=Mock(),report_step=Mock(),check=Mock())
        with self.assertRaises(NeedUser):
            clear_login_windows(r,lambda _:bridge)
        self.assertEqual(bridge.request.call_count,1)
