import sys,tempfile,unittest,json
from pathlib import Path
from datetime import datetime,timedelta
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from sealed_progress import SealedProgress
from market_potions import BEIJING
from engine import Halt,Runner
from daily_native import run_native_daily
from workflows import default_config

class SealedProgressTests(unittest.TestCase):
 def runner(self,directory):
  ctx=NS(target=1,revision=1,path=directory);backend=NS(shared=NS(read=lambda:ctx),validate=lambda:None,native_mode=True)
  r=Runner(backend,None,default_config(),lambda s:None,lambda *a:None);r.wait=lambda s:r.check();r.task='sealed'
  return r
 def test_reservations_survive_restart_and_do_not_refund_uncertainty(self):
  with tempfile.TemporaryDirectory() as d:
   p=SealedProgress(d);p.reserve();p=SealedProgress(d);self.assertEqual(p.remaining,1);p.reserve()
   with self.assertRaises(Halt):SealedProgress(d).reserve()
 def test_board_uses_account_receipt_and_beijing_five_am(self):
  from task_board import progress_state
  with tempfile.TemporaryDirectory() as d:
   a=Path(d)/'a';b=Path(d)/'b';now=datetime(2026,11,14,23,55,tzinfo=BEIJING)
   p=SealedProgress(a,lambda:now);p.reserve();p.confirm()
   now=now+timedelta(hours=5)
   p=SealedProgress(a,lambda:now);self.assertEqual(p.remaining,1);p.reserve()
   self.assertNotIn('sealed_ninja',progress_state(a,now)['confirmed'])
   p.confirm()
   self.assertIn('sealed_ninja',progress_state(a,now)['confirmed'])
   self.assertNotIn('sealed_ninja',progress_state(b,now)['confirmed'])
   now=now.replace(hour=5,minute=0)
   self.assertNotIn('sealed_ninja',progress_state(a,now)['confirmed'])
   self.assertEqual(SealedProgress(a,lambda:now).remaining,2)
 def test_observed_limit_survives_restart(self):
  with tempfile.TemporaryDirectory() as d:
   SealedProgress(d).mark_limit();self.assertEqual(SealedProgress(d).remaining,0)
 def test_new_day_and_profiles_are_independent(self):
  with tempfile.TemporaryDirectory() as d:
   day=datetime(2026,10,31,12,tzinfo=BEIJING)
   p=SealedProgress(Path(d)/'a',lambda:day);p.mark_limit()
   self.assertEqual(SealedProgress(Path(d)/'b',lambda:day).remaining,2)
   self.assertEqual(SealedProgress(Path(d)/'a',lambda:day+timedelta(days=1)).remaining,2)
 def test_corrupt_record_never_resets_to_two(self):
  with tempfile.TemporaryDirectory() as d:
   p=SealedProgress(d);p.mark_limit();p.path.write_text('bad')
   with self.assertRaises(Halt):SealedProgress(d)
 def test_legacy_attempts_are_not_claimed_as_completed(self):
  with tempfile.TemporaryDirectory() as d:
   p=SealedProgress(d);p.path.parent.mkdir(parents=True)
   p.path.write_text(json.dumps(dict(version=1,day=p.day,spent=2,limit_seen=False)))
   p=SealedProgress(d)
   self.assertEqual(p.confirmed,0);self.assertEqual(p.remaining,0)
   self.assertIn('结果未确认',p.limit_message())
 def test_only_current_explicitly_unissued_reservation_can_be_refunded(self):
  with tempfile.TemporaryDirectory() as d:
   p=SealedProgress(d);p.reserve();p=SealedProgress(d);p.release_unissued()
   self.assertEqual(p.spent,1)
   p.reserve();p.release_unissued();self.assertEqual(SealedProgress(d).spent,1)
   p.reserve();p.confirm();p.confirm()
   self.assertEqual(SealedProgress(d).confirmed,1)
 def test_native_rejection_before_dispatch_returns_reservation(self):
  with tempfile.TemporaryDirectory() as d:
   calls=[]
   class Bridge:
    def request(self,op,check):
     calls.append(op)
     if op=='daily_stop':return {}
     if op=='daily_sealed_fight':return dict(version=1,code='ok',task='sealed',running=False,done=False,sealedActionSent=False,message='目标已消失')
     return dict(version=1,code='ok',task='sealed',running=True,phase='sealed_ready')
    def close(self):pass
   result=run_native_daily(self.runner(d),'sealed',lambda b:Bridge())
   self.assertIn('目标已消失',result);self.assertEqual(SealedProgress(d).spent,0)
   self.assertEqual(calls.count('daily_sealed_fight'),1)
 def test_contested_target_refunds_once_then_next_target_can_finish(self):
  with tempfile.TemporaryDirectory() as d:
   p=SealedProgress(d);p.reserve();p.confirm()
   states=iter([dict(phase='sealed_ready'),dict(phase='battle',sealedActionSent=True),
                dict(phase='sealed_ready',sealedRejections=1,sealedRejectedTarget='20:555'),
                dict(done=True,battles=1,sealedRejections=1)])
   class Bridge:
    def request(self,op,check):
     if op=='daily_stop':return {}
     return dict(version=1,code='ok',task='sealed',running=True,**next(states))
    def close(self):pass
   run_native_daily(self.runner(d),'sealed',lambda b:Bridge())
   p=SealedProgress(d);self.assertEqual((p.spent,p.confirmed),(2,2))
 def test_transport_uncertainty_does_not_refund(self):
  with tempfile.TemporaryDirectory() as d:
   class Bridge:
    def request(self,op,check):
     if op=='daily_stop':return {}
     if op=='daily_sealed_fight':raise Halt('timeout','native_timeout')
     return dict(version=1,code='ok',task='sealed',running=True,phase='sealed_ready')
    def close(self):pass
   with self.assertRaises(Halt):run_native_daily(self.runner(d),'sealed',lambda b:Bridge())
   self.assertEqual(SealedProgress(d).spent,1)
 def test_corrupt_receipt_skips_only_sealed_without_sending(self):
  with tempfile.TemporaryDirectory() as d:
   p=SealedProgress(d);p.mark_limit();p.path.write_text('bad')
   class Bridge:
    def request(self,op,check):raise AssertionError('must not send with an unreadable limit')
    def close(self):pass
   self.assertIn('暂跳过',run_native_daily(self.runner(d),'sealed',lambda b:Bridge()))
 def test_queue_reserves_before_dispatch_and_never_sends_third(self):
  with tempfile.TemporaryDirectory() as d:
   ctx=NS(target=1,revision=1,path=d);backend=NS(shared=NS(read=lambda:ctx),validate=lambda:None,native_mode=True)
   r=Runner(backend,None,default_config(),lambda s:None,lambda *a:None);r.wait=lambda s:r.check();r.task='sealed'
   calls=[]
   class Bridge:
    def request(self,op,check):
     calls.append(op)
     if op=='daily_stop':return {}
     if op=='daily_sealed_fight':
      count=calls.count(op);self_outer.assertEqual(SealedProgress(d).spent,count)
      return dict(version=1,code='ok',task='sealed',done=True,battles=1)
     return dict(version=1,code='ok',task='sealed',running=True,phase='sealed_ready')
    def close(self):pass
   self_outer=self
   run_native_daily(r,'sealed',lambda b:Bridge())
   self.assertEqual(calls.count('daily_sealed_fight'),2)
   run_native_daily(r,'sealed',lambda b:Bridge())
   self.assertEqual(calls.count('daily_sealed_fight'),2)

if __name__=='__main__':unittest.main()
