import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/automation'))
from engine import Runner, PendingTask, Halt
from market_retry import MarketRetry, RETRY_TASKS
from market_potions import now_beijing
from daily_native import run_native_daily
import workflows

class MarketRetryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.now = now_beijing()
        self.trigger = dict(key='slot', at=(self.now-timedelta(minutes=5)).isoformat())

    def defer(self, key='online_rewards'):
        store = MarketRetry(self.path, lambda:self.now-timedelta(minutes=10))
        store.defer(key, '冷却中')

    def runner(self, trigger=None):
        ctx = NS(path=str(self.path), target=1, revision=1)
        backend = NS(shared=NS(read=lambda:ctx), validate=lambda:None)
        r = Runner(backend, None, {'_sealed_market_trigger':trigger}, lambda s:None, lambda *a:None)
        r.wait = lambda s:r.check()
        return r

    def test_persist_account_isolation_and_consumption(self):
        for key in RETRY_TASKS:self.defer(key)
        self.assertEqual(set(MarketRetry(self.path).claim(self.trigger)), RETRY_TASKS)
        self.assertEqual(MarketRetry(self.path).claim(self.trigger), [])
        self.assertEqual(MarketRetry(self.path/'other').claim(self.trigger), [])

    def test_new_cooldown_cannot_retry_same_slot(self):
        self.defer()
        s=MarketRetry(self.path);s.claim(self.trigger);s.defer('online_rewards','仍冷却')
        self.assertEqual(MarketRetry(self.path).claim(self.trigger), [])

    def test_unstarted_task_survives_queue_interruption(self):
        self.defer();MarketRetry(self.path).claim(self.trigger)
        later=MarketRetry(self.path,lambda:self.now+timedelta(hours=4))
        self.assertEqual(later.claim(dict(key='next-slot',at=(self.now+timedelta(hours=3)).isoformat())),['online_rewards'])

    def test_manual_old_future_invalid_trigger_rejected(self):
        self.defer()
        for value in (None,{},dict(key='old',at=(self.now-timedelta(hours=1)).isoformat()),
                      dict(key='future',at=(self.now+timedelta(hours=1)).isoformat()),dict(key='bad',at='bad')):
            self.assertEqual(MarketRetry(self.path).claim(value), [])
        self.assertIn('online_rewards', MarketRetry(self.path).pending)

    def test_only_explicit_success_sets_pending(self):
        r=self.runner()
        class Bridge:
            def request(self,*args):return dict(version=1,code='ok',task='online',done=True,info={'retryAfterMarket':True,'retryReason':'还有一档'})
            def close(self):pass
        self.assertIsInstance(run_native_daily(r,'online',lambda b:Bridge()), PendingTask)
        self.assertIn('online_rewards',MarketRetry(self.path).pending)

    def test_unknown_result_consumes_old_pending_without_retry(self):
        self.defer();r=self.runner()
        class Bridge:
            def request(self,*args):return dict(version=1,code='ok',task='online',running=False,done=False,info={'retryAfterMarket':True})
            def close(self):pass
        with self.assertRaises(Halt):run_native_daily(r,'online',lambda b:Bridge())
        self.assertEqual(MarketRetry(self.path).pending,{})

    def test_completed_all_rewards_clears_pending(self):
        self.defer();r=self.runner()
        class Bridge:
            def request(self,*args):return dict(version=1,code='ok',task='online',done=True,info={'received':3})
            def close(self):pass
        self.assertNotIsInstance(run_native_daily(r,'online',lambda b:Bridge()), PendingTask)
        self.assertEqual(MarketRetry(self.path).pending,{})

    def test_three_verified_tiers_survive_half_hour_slots_until_five_per_account(self):
        from completion_history import confirmed, cycle_start
        from timetable import completed_slot, defaults, restore_rows
        from workflows import TASKS
        task='online_rewards'
        old=dict(id=task,enabled=True,start='08:05',end='23:59',interval=0)
        row=next(r for r in restore_rows([old],TASKS) if r['id']==task)
        self.assertEqual((row['enabled'],row['interval'],row['start'],row['end']),(True,30,'00:00','24:00'))
        at=cycle_start(self.now)+timedelta(hours=2)
        self.defer()
        class Bridge:
            def __init__(self):self.ops=[]
            def request(self,op,*args):
                self.ops.append(op)
                return dict(version=1,code='ok',task='online',done=True,info={'received':3})
            def close(self):pass
        bridge=Bridge()
        with patch('market_potions.now_beijing',return_value=at):
            first=run_native_daily(self.runner(),'online',lambda _:bridge)
        later=at+timedelta(minutes=30)
        with patch('market_potions.now_beijing',return_value=later):
            self.assertEqual(run_native_daily(self.runner(),'online',lambda _:bridge),first)
        self.assertEqual(bridge.ops,['daily_online','daily_stop'])
        job=dict(task=task,at=later.isoformat(),until=(later+timedelta(minutes=30)).isoformat(),plan_row=row)
        self.assertEqual(completed_slot(self.path,job,later)['status'],'finished')
        self.assertIsNone(completed_slot(self.path/'other',job,later))
        self.assertNotIn(task,confirmed(self.path,cycle_start(at)+timedelta(days=1)))

    def test_market_appends_in_task_order_without_duplicate(self):
        self.defer('online_rewards');self.defer('resource_mine');calls=[];r=self.runner(self.trigger)
        table={'black_market':('黑市',lambda r:calls.append('market')),
               'online_rewards':('在线',lambda r:calls.append('online')),
               'resource_mine':('矿',lambda r:calls.append('mine'))}
        with patch.dict(workflows.TASKS,table,clear=True):
            r.run({'black_market':{'enabled':True},'resource_mine':{'enabled':True}})
        self.assertEqual(calls,['market','online','mine'])

    def test_market_failure_or_stop_does_not_consume(self):
        for stop in (True,False):
            self.defer();r=self.runner(self.trigger)
            def market(r):
                if stop:r.stop.set()
                else:raise Halt('unknown market result')
            with patch.dict(workflows.TASKS,{'black_market':('黑市',market)},clear=True):
                with self.assertRaises(Halt):r.run({'black_market':{'enabled':True}})
            self.assertIn('online_rewards',MarketRetry(self.path).pending)

    def test_pending_not_written_as_completed_receipt(self):
        r=self.runner();completed=[]
        r.daily_progress=NS(stamp=lambda:0,complete=lambda *a:completed.append(a))
        with patch.dict(workflows.TASKS,{'online_rewards':('在线',lambda r:PendingTask('冷却'))},clear=True):
            r.run({'online_rewards':{'enabled':True}})
        self.assertEqual(completed,[])
        self.assertEqual(r.pending_tasks,['online_rewards'])

if __name__=='__main__':unittest.main()
