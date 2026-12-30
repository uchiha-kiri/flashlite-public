import json
import sys
import tempfile
import queue
import threading
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/automation'))
from engine import Runner, PendingTask, Halt
from sealed_progress import SealedProgress, scheduled_market_trigger
from market_potions import BEIJING, now_beijing, Slot
from daily_native import run_native_daily
import workflows


class SealedRetryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.profile = Path(self.temp.name)
        self.now = now_beijing()

    def pending(self):
        p = SealedProgress(self.profile, lambda: self.now - timedelta(minutes=20))
        p.defer_search('五张地图未找到')
        return p

    def trigger(self):
        return dict(key='black_market-slot-test', at=(self.now - timedelta(minutes=5)).isoformat())

    def runner(self, trigger=None):
        context = NS(target=1, revision=1, path=str(self.profile))
        backend = NS(shared=NS(read=lambda:context), validate=lambda:None, native_mode=True)
        r = Runner(backend,None,{'_sealed_market_trigger':trigger},lambda s:None,lambda *a:None)
        r.wait = lambda seconds:r.check()
        return r

    def test_pending_survives_restart_and_cross_day_without_spending(self):
        self.pending()
        p = SealedProgress(self.profile)
        self.assertTrue(p.retry_pending)
        self.assertEqual(p.spent,0)
        p = SealedProgress(self.profile, lambda:self.now + timedelta(days=1))
        self.assertTrue(p.retry_pending)
        self.assertEqual(p.remaining,2)

    def test_only_later_slot_once_per_account(self):
        p = self.pending()
        old = dict(key='old', at=(self.now-timedelta(hours=1)).isoformat())
        p = SealedProgress(self.profile)
        self.assertFalse(p.claim_market_retry(old))
        self.assertTrue(p.claim_market_retry(self.trigger()))
        self.assertFalse(SealedProgress(self.profile).claim_market_retry(self.trigger()))
        self.assertFalse(SealedProgress(self.profile/'other').claim_market_retry(self.trigger()))

    def test_future_or_malformed_trigger_cannot_start(self):
        self.pending();p=SealedProgress(self.profile)
        for t in (None,{},dict(key='x',at='bad'),dict(key='x',at=(self.now+timedelta(hours=1)).isoformat())):
            self.assertFalse(p.claim_market_retry(t))

    def test_daily_limit_clears_pending_and_reservation_never_refunded(self):
        self.pending();p=SealedProgress(self.profile);p.reserve()
        self.assertFalse(SealedProgress(self.profile).retry_pending)
        self.assertEqual(SealedProgress(self.profile).spent,1)
        p.defer_search('第二场未找到');p.mark_limit()
        self.assertFalse(SealedProgress(self.profile).retry_pending)
        self.assertEqual(SealedProgress(self.profile).remaining,0)

    def test_only_scheduled_black_market_creates_trigger(self):
        job=dict(task='black_market',**self.trigger())
        self.assertEqual(scheduled_market_trigger(job),self.trigger())
        self.assertIsNone(scheduled_market_trigger(dict(job,task='traveling_market')))
        self.assertIsNone(scheduled_market_trigger())
        self.assertIsNotNone(scheduled_market_trigger(slot=Slot(self.now,'black_market')))
        self.assertIsNone(scheduled_market_trigger(slot=Slot(self.now,'traveling')))

    def test_pending_native_task_does_not_run_again_manually(self):
        self.pending();r=self.runner()
        class Bridge:
            def request(self,*a):raise AssertionError('must wait for later market')
            def close(self):pass
        self.assertIsInstance(run_native_daily(r,'sealed',lambda b:Bridge()),PendingTask)

    def test_native_no_target_saves_pending_not_completion(self):
        r=self.runner()
        class Bridge:
            def request(self,op,check):
                return dict(version=1,code='ok',task='sealed',done=True,info={'searchPending':True},message='五张地图未找到')
            def close(self):pass
        self.assertIsInstance(run_native_daily(r,'sealed',lambda b:Bridge()),PendingTask)
        p=SealedProgress(self.profile)
        self.assertTrue(p.retry_pending);self.assertEqual(p.spent,0)

    def test_already_claimed_same_server_target_is_skipped_before_reserving(self):
        from parallel_tasks import Coordinator
        r=self.runner();coordinator=Coordinator(None,NS(epoch=1),threading.Event(),lambda:None)
        r.backend.shared.coordinator=coordinator
        self.assertTrue(coordinator.claim_sealed_target((310,1004001,555)))
        self.assertTrue(coordinator.claim_sealed_target((311,1004001,555)))
        calls=[]
        class Bridge:
            def request(self,op,check):
                calls.append(op)
                assert SealedProgress(self_outer.profile).spent==0
                common=dict(version=1,code='ok',task='sealed')
                if op=='daily_sealed':
                    return dict(common,running=True,phase='sealed_ready',info=dict(server=310,scene=1004001,npc=555))
                return dict(common,done=True,info={'searchPending':True},message='没有其它目标')
            def close(self):pass
        self_outer=self
        self.assertIsInstance(run_native_daily(r,'sealed',lambda b:Bridge()),PendingTask)
        self.assertEqual(calls[:2],['daily_sealed','daily_sealed_skip'])

    def test_market_success_triggers_pending_task_then_continues_queue(self):
        self.pending();calls=[];r=self.runner(self.trigger())
        def sealed(r):
            calls.append('sealed')
            self.assertEqual(r.config['_sealed_retry_claimed'],self.trigger()['key'])
            return PendingTask('待重试')
        table={'black_market':('黑市',lambda r:calls.append('market') or '完成'),
               'sealed_ninja':('封印',sealed),'online_rewards':('在线奖励',lambda r:calls.append('online'))}
        with patch.dict(workflows.TASKS,table,clear=True):
            r.run({'black_market':{'enabled':True},'online_rewards':{'enabled':True}})
        self.assertEqual(calls,['market','sealed','online'])
        self.assertEqual(r.pending_tasks,['sealed_ninja'])
        self.assertEqual(r.deferred_tasks,[])
        self.assertIn('待下次',r.completion_message())

    def test_manual_market_does_not_immediately_retry_after_daily_search(self):
        calls=[];r=self.runner();completed=[]
        r.daily_progress=NS(stamp=lambda:self.now,complete=lambda key,*args:completed.append(key))
        table={'sealed_ninja':('封印',lambda r:calls.append('sealed') or PendingTask('等待黑市')),
               'black_market':('黑市',lambda r:calls.append('market')),'online_rewards':('在线',lambda r:calls.append('online'))}
        with patch.dict(workflows.TASKS,table,clear=True):r.run({k:{'enabled':True} for k in table})
        self.assertEqual(calls,['sealed','market','online'])
        self.assertNotIn('sealed_ninja',completed)

    def test_failed_market_does_not_claim_retry(self):
        self.pending();r=self.runner(self.trigger())
        def fail(r):raise Halt('购买失败')
        with patch.dict(workflows.TASKS,{'black_market':('黑市',fail)},clear=True):
            with self.assertRaises(Halt):r.run({'black_market':{'enabled':True}})
        self.assertEqual(SealedProgress(self.profile).retry_slot,'')

    def test_stop_after_market_prevents_followup(self):
        self.pending();r=self.runner(self.trigger())
        def market(r):r.stop.set();return '完成'
        with patch.dict(workflows.TASKS,{'black_market':('黑市',market)},clear=True):
            with self.assertRaises(Halt):r.run({'black_market':{'enabled':True}})
        self.assertEqual(SealedProgress(self.profile).retry_slot,'')

    def test_corrupt_pending_does_not_invalidate_successful_market(self):
        p=self.pending();p.path.write_text('bad');calls=[];r=self.runner(self.trigger())
        table={'black_market':('黑市',lambda r:'完成'),'online_rewards':('在线',lambda r:calls.append('online'))}
        with patch.dict(workflows.TASKS,table,clear=True):r.run({k:{'enabled':True} for k in table})
        self.assertEqual(calls,['online'])

    def test_parallel_market_triggers_each_account_independently(self):
        from parallel_tasks import run_parallel
        accounts=[NS(id=str(i),name=str(i),target=i+1,path=str(self.profile/str(i)),runnable=True) for i in range(2)]
        for a in accounts:SealedProgress(a.path,lambda:self.now-timedelta(minutes=20)).defer_search('未找到')
        config=workflows.default_config()
        config['tasks']['black_market']['enabled']=True
        config['_sealed_market_trigger']=self.trigger()
        app=NS(schedule_job=None,active_config=config,profile=Path(accounts[0].path),batch_main_path=Path(accounts[0].path),
               shared=None,stop=threading.Event(),resources_path=self.profile,events=queue.Queue(),log=lambda s:None)
        route=NS(snapshot=lambda:accounts,select=lambda a:a,epoch=1)
        calls=[]
        def backend(coordinator,account,config):
            ctx=NS(path=account.path,target=account.target,revision=1)
            return NS(shared=NS(read=lambda:ctx),validate=lambda:None,native_mode=True)
        def sealed(r):
            path=r.backend.shared.read().path;calls.append(path)
            SealedProgress(path).defer_search('仍未找到')
            return PendingTask('待重试')
        table={'black_market':('黑市',lambda r:'完成'),'sealed_ninja':('封印',sealed)}
        with patch.dict(workflows.TASKS,table,clear=True),patch('parallel_tasks.Coordinator.backend',backend),patch.object(Runner,'wait',lambda r,s:r.check()):
            results,returned=run_parallel(app,route,lambda:None)
        self.assertEqual(set(calls),{a.path for a in accounts})
        self.assertTrue(returned)
        self.assertTrue(all(r['waiting_tasks']==['sealed_ninja'] and r['status']=='finished' for r in results))


if __name__=='__main__':unittest.main()
