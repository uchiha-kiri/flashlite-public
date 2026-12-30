import sys,unittest,tempfile,threading
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import patch,Mock
from datetime import timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import Runner,PendingTask,DeferredTask,Halt
from daily_native import run_native_daily
from market_retry import MarketRetry
from market_potions import now_beijing
from workflows import TASKS,default_config

class ActivityRewardTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)
 def runner(self):
  ctx=S(path=str(self.path),target=1,revision=1)
  r=Runner(S(shared=S(read=lambda:ctx),validate=lambda:None),None,default_config(),lambda s:None,lambda *a:None)
  r.wait=lambda s:r.check();return r
 def bridge(self,done=True,pending=False):
  class Bridge:
   def request(b,op,check):
    check()
    return dict(version=1,code='ok',task='activity_rewards',done=done,running=False,message='reward result',info={'retryAfterMarket':pending,'retryReason':'剩余未达标'})
   def close(b):pass
  return Bridge()
 def test_partial_marks_retry_and_complete_clears(self):
  r=self.runner()
  self.assertIsInstance(run_native_daily(r,'activity_rewards',lambda b:self.bridge(pending=True)),PendingTask)
  self.assertIn('activity_rewards',MarketRetry(self.path).pending)
  run_native_daily(r,'activity_rewards',lambda b:self.bridge())
  self.assertNotIn('activity_rewards',MarketRetry(self.path).pending)
 def test_unknown_claim_does_not_retain_retry(self):
  MarketRetry(self.path).defer('activity_rewards','old pending')
  with self.assertRaises(Halt):run_native_daily(self.runner(),'activity_rewards',lambda b:self.bridge(done=False,pending=True))
  self.assertFalse(MarketRetry(self.path).pending)
 def test_market_rechecks_pending_reward_once_after_purchase(self):
  now=now_beijing();store=MarketRetry(self.path,lambda:now-timedelta(minutes=5));store.defer('activity_rewards','pending')
  r=self.runner();r.config['_sealed_market_trigger']=dict(key='slot',at=now.isoformat());calls=[]
  table={'black_market':('黑市',lambda r:calls.append('market')),'activity_rewards':('活跃',lambda r:calls.append('reward'))}
  with patch.dict(TASKS,table,clear=True):r.run({'black_market':{'enabled':True}})
  self.assertEqual(calls,['market','reward'])
 def test_exam_deferred_also_defers_reward_tail(self):
  calls=[];r=self.runner()
  with patch.dict(TASKS,{'ninja_exam':('忍考',lambda r:DeferredTask('后台扫荡')),'activity_rewards':('活跃',lambda r:calls.append('reward'))},clear=True):
   r.run({k:{'enabled':True} for k in TASKS})
  self.assertEqual(calls,[]);self.assertEqual(r.deferred_tasks,['ninja_exam','activity_rewards'])
 def test_tail_runs_after_exam_and_can_finish_on_resume(self):
  calls=[];r=self.runner()
  with patch.dict(TASKS,{'ninja_exam':('忍考',lambda r:calls.append('exam')),'activity_rewards':('活跃',lambda r:calls.append('reward'))},clear=True):
   r.run({k:{'enabled':True} for k in TASKS})
  self.assertEqual(calls,['exam','reward'])
 def test_start_adds_tail_to_copied_daily_plan_only(self):
  import app
  a=app.App.__new__(app.App);a.busy=lambda:False;a.save=lambda:True;a.config=default_config()
  a.config['tasks']['online_rewards']['enabled']=True
  a.recent_logs=[];a.stop=threading.Event();a.profile=self.path;a.shared=S(read=lambda:S(path=str(self.path),allowed=1,name='test'))
  a.log=Mock();a.record_failure=Mock();a.release_hotkey=Mock();a.set_running=Mock();a.states={};a.status=Mock();a.root=Mock()
  a.market_enabled=S(get=lambda:False);a.resources_schedule=S(enabled=S(get=lambda:False))
  with patch('app.App.arm_run_view'),patch('app.StopHotkey') as hotkey,patch('app.Backend'):
   hotkey.return_value.start.return_value=True
   self.assertTrue(a.start())
  self.assertEqual([k for k,v in a.active_config['tasks'].items() if v['enabled']],['online_rewards','activity_rewards','training_record','hub_spring'])
  self.assertFalse(a.config['tasks']['activity_rewards']['enabled'])
  self.assertEqual(a.active_config['_checkpoint']['queue'],['online_rewards','activity_rewards','training_record','hub_spring'])

if __name__=='__main__':unittest.main()
