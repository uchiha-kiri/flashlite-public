import sys,unittest,tempfile,threading
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock,patch
from datetime import datetime,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import Runner,Halt,NeedUser,DeferredTask,PendingTask
from task_preparation import finish_task
from merchant_status import next_merchants,account_merchant_status
from market_potions import BEIJING
from workflows import TASKS,default_config
from merchant_priority import Receipt

class FinishTests(unittest.TestCase):
 def run_states(self,states,check=None):
  bridge=S(request=Mock(side_effect=states),close=Mock());self.bridge=bridge
  self.clock=0.
  def wait(t):self.clock+=t
  r=S(backend=S(),check=check or Mock(),progress=Mock(),log=Mock(),wait=wait)
  with patch('task_preparation.time.monotonic',side_effect=lambda:self.clock):
   finish_task(r,'home',lambda b:bridge)
 def test_two_clean_samples_and_delayed_dialog(self):
  self.run_states([{'code':'ok','done':True},{'code':'cleanup_pending'},*({'code':'ok','done':True} for _ in range(4))])
  self.assertGreaterEqual(self.bridge.request.call_count,5);self.bridge.close.assert_called_once()
 def test_connection_error_is_not_dismissed_or_retried(self):
  with self.assertRaises(NeedUser) as cm:self.run_states([{'code':'unrelated_dialog','message':'重新登录'}])
  self.assertEqual(cm.exception.code,'task_cleanup_failed');self.assertEqual(self.bridge.request.call_count,1)
 def test_busy_is_bounded(self):
  with self.assertRaises(NeedUser) as cm:self.run_states([{'code':'finish_busy'}]*80)
  self.assertEqual(cm.exception.code,'task_cleanup_timeout');self.assertLess(self.bridge.request.call_count,80)
 def test_cancel_preserved(self):
  with self.assertRaises(Halt):self.run_states([],check=Mock(side_effect=Halt('F8','cancelled')))
  self.bridge.request.assert_not_called();self.bridge.close.assert_called_once()
 def test_deferred_sweep_is_not_closed_but_pending_cooldown_is(self):
  b=S(validate=lambda:None,finish_task=Mock());r=Runner(b,None,default_config(),Mock(),Mock());r.wait=lambda n:None
  with patch.dict(TASKS,{'ninja_exam':('忍考',lambda r:DeferredTask('sweep')),'online_rewards':('在线',lambda r:PendingTask('cooldown'))},clear=True):
   r.run({k:{'enabled':True} for k in TASKS})
  self.assertEqual([c.args[1] for c in b.finish_task.call_args_list],['online_rewards'])
 def test_cleanup_failure_keeps_successful_purchase_receipt(self):
  with tempfile.TemporaryDirectory() as temp:
   from market_potions import now_beijing
   now=now_beijing();job=dict(key='slot',task='black_market',at=now.isoformat(),until=(now+timedelta(hours=1)).isoformat())
   b=S(shared=S(read=lambda:S(path=temp)),validate=lambda:None,finish_task=Mock(side_effect=NeedUser('popup','task_cleanup_failed')))
   config=default_config();config['_merchant_job']=job
   r=Runner(b,None,config,Mock(),Mock());r.wait=lambda n:None
   with patch.dict(TASKS,{'black_market':('黑市',lambda r:'已购买3件')},clear=True):
    with self.assertRaises(NeedUser):r.run({'black_market':{'enabled':True}})
   receipt=Receipt(temp,job).read()['slot']
   self.assertEqual(receipt['status'],'settled');self.assertIn('已购买3件',receipt['message'])

class MerchantStatusTests(unittest.TestCase):
 def setUp(self):
  self.now=datetime(2026,11,5,23,6,tzinfo=BEIJING)
  self.rows=[dict(task='black_market',available=True,_monitor_enabled=True,days=list(range(7)),start='08:05',end='11:00',interval=0)]
 def test_next_time_rolls_over_midnight(self):
  self.assertEqual(next_merchants(self.rows,self.now)[0]['time'],'明日 08:05')
 def test_paused_merchants_have_no_next_dispatch(self):
  self.rows[0]['_monitor_enabled']=False;self.assertEqual(next_merchants(self.rows,self.now),[])
 def test_custom_weekly_schedule_not_hardcoded(self):
  self.rows[0].update(days=[6],start='10:21')
  self.assertEqual(next_merchants(self.rows,self.now)[0]['time'],'11-08 10:21')
 def test_account_result_and_wait_reason(self):
  records=dict(records={'a':dict(task='black_market',at=self.now.isoformat(),status='finished',message='点券不足，跳过药水')})
  current=dict(key='ninja_exam',label='忍考',status='running',tick=self.now.timestamp(),message='等待扫荡')
  result=account_merchant_status(records,current,self.now)
  self.assertIn('等待扫荡',result[0]);self.assertIn('点券不足',result[1])
 def test_old_and_future_receipts_hidden(self):
  records=dict(records={str(i):dict(task='black_market',at=(self.now+timedelta(days=i)).isoformat(),status='finished') for i in (-1,1)})
  self.assertEqual(account_merchant_status(records,None,self.now),[])
 def test_unknown_outcome_not_displayed_as_success(self):
  records=dict(records={'a':dict(task='black_market',at=self.now.isoformat(),status='uncertain')})
  self.assertIn('结果未确认',account_merchant_status(records,None,self.now)[0])

if __name__=='__main__':unittest.main()
