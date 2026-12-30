import sys, unittest
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from activity_speed import escort_speed
from daily_native import run_native_daily
from engine import Runner, Halt
from timetable import defaults
from workflows import TASKS, default_config
from parallel_tasks import PARALLEL_TASKS

class WorldActivityTests(unittest.TestCase):
 def test_stalled_escort_reloads_only_once_for_confirmed_scheduled_order(self):
  from tempfile import TemporaryDirectory
  with TemporaryDirectory() as folder:
   r,ctx=self.runner();ctx.path=folder;calls=[]
   class Bridge:
    def request(self,op,check):
     calls.append(op)
     if op=='daily_escort':return dict(version=1,code='ok',task='escort',phase='stopped',running=False,info={'escortTravelRetry':321})
     return dict(code='ok')
    def close(self):pass
   for slot in ({},{'task':'escort','at':'2026-11-10T12:00:00+08:00'},{'task':'escort','at':'2026-11-10T12:00:00+08:00'}):
    r.config['_timetable_row']=slot
    with self.assertRaises(Halt):run_native_daily(r,'escort',lambda _:Bridge())
   self.assertEqual(calls.count('daily_escort_reload'),1)
   self.assertEqual(r.escort_retry_id,321)
 def test_escort_epoch_change_can_resume_only_confirmed_travel(self):
  for dispatched in (False,True):
   r,_=self.runner();r.wait=lambda _:None
   class Bridge:
    def request(self,op,check):
     if op=='daily_stop':return {}
     if op=='daily_escort':return dict(version=1,code='ok',task='escort',phase='escort_travel',running=True,info={'taskId':321})
     return dict(code='account_epoch_changed',dispatched=dispatched)
    def close(self):pass
   with self.assertRaises(Halt):run_native_daily(r,'escort',lambda _:Bridge())
   self.assertEqual(r.escort_retry_id,None if dispatched else 321)
 def test_escort_waits_for_known_unsent_step_only(self):
  cases=[('recovered',321,False,2,None),('expired',321,False,17,321),
         ('lease expired',321,False,2,321),('new page',321,False,2,321),
         ('uncertain',321,True,1,None),('no order',None,False,1,None)]
  for mode,order,dispatched,steps,resume_id in cases:
   with self.subTest(mode=mode):
    r,_=self.runner();clock=[0.0];calls=[]
    r.wait=lambda dt:clock.__setitem__(0,clock[0]+dt)
    def reply(**changes):
     return dict(dict(version=1,code='ok',task='escort',phase='escort_travel',running=True,info={'taskId':order}),**changes)
    class Bridge:
     def request(self,op,check):
      check();calls.append(op)
      if op=='daily_stop':return {}
      if op=='daily_escort':return reply()
      if calls.count('daily_step')==2:
       if mode=='recovered':return reply(running=False,done=True,message='押镖完成')
       if mode=='lease expired':return reply(running=False,message='通道中断超过 10 秒，旧任务已停止')
       if mode=='new page':return reply(task='',running=False,info={})
      return dict(code='target_not_ready',dispatched=dispatched)
     def close(self):pass
    with patch('daily_native.time.monotonic',lambda:clock[0]):
     if mode=='recovered':self.assertEqual(run_native_daily(r,'escort',lambda _:Bridge()),'押镖完成')
     else:
      with self.assertRaises(Halt):run_native_daily(r,'escort',lambda _:Bridge())
    self.assertEqual(calls.count('daily_step'),steps)
    self.assertEqual(calls.count('daily_escort'),1)
    self.assertEqual(r.escort_retry_id,resume_id)
 def test_single_sage_binds_only_the_original_account_and_target(self):
  from app import App
  from queue import Queue
  import threading
  a=App.__new__(App);a.batch_mode=False;a.profile=Path('C:/fixture/sage');a.profile_name='fixture'
  a.shared=Mock();a.backend=Mock();a.batch_start_context=S(target=123);a.stop=threading.Event()
  a.active_config={'tasks':{'sage_arena':{'enabled':True}}};a.events=Queue();a.log=Mock();a.data=a.profile/'automation';a.record_failure=Mock()
  original=S(path=str(a.profile),target=123);other=S(path='C:/fixture/B',target=124)
  with patch('app.AccountBridge') as bridge,patch('parallel_tasks.Coordinator') as coord,patch('app.Runner') as run,patch('app.AccountRunLog'),patch('app.DailyProgress'):
   bridge.return_value.snapshot.return_value=[other,original]
   a.work(False)
   coord.return_value.backend.assert_called_once_with(original,a.active_config)
   self.assertIs(run.call_args.args[0],coord.return_value.backend.return_value)
   bridge.return_value.close.assert_called_once()
   bridge.return_value.snapshot.return_value=[other,S(path=str(a.profile),target=125)]
   a.work(False)
   self.assertEqual(run.call_count,1);self.assertEqual(a.record_failure.call_args.args[0].code,'recovery_account_changed')
 def runner(self):
  ctx=S(target=123,path='C:/fixture/world',revision=1)
  r=Runner(S(shared=S(read=lambda:ctx),validate=lambda:None),None,default_config(),lambda s:None,lambda *a:None)
  return r,ctx
 def test_real_clock_wave_wait_and_resume_once(self):
  for task,phase,operation,seconds in [('rebel','rebel_wave_wait','rebel_next_wave',177),('escort','escort_natural_wait','escort_depart',177),('escort','escort_delay','escort_depart',30),('escort','escort_delay','escort_depart',45)]:
   with self.subTest(task=task):
    r,ctx=self.runner();clock=[0.0];calls=[]
    if phase=='escort_delay' and seconds==45:r.config['escort_wait_seconds']=seconds
    r.wait=lambda dt:clock.__setitem__(0,clock[0]+dt)
    class Bridge:
     def request(self,op,check):
      check();calls.append((op,clock[0]))
      if op=='daily_stop':return {}
      return dict(version=1,code='ok',task=task,phase=phase,running=op!='daily_'+operation,done=op=='daily_'+operation,info={'waitSeconds':seconds})
     def close(self):pass
    with patch('daily_native.time.monotonic',lambda:clock[0]):run_native_daily(r,task,lambda _:Bridge())
    sent=[at for op,at in calls if op=='daily_'+operation]
    self.assertEqual(len(sent),1);self.assertGreaterEqual(sent[0],seconds);self.assertLess(sent[0],seconds+.3)
 def speed_case(self,change=None,fail=False):
  r,ctx=self.runner();value=[500];calls=[]
  def send(target,op,new=0):
   self.assertEqual(target,123);calls.append((op,new));old=value[0]
   if op==26:value[0]=new
   return old
  try:
   with escort_speed(r,send):
    self.assertEqual(value[0],2000)
    if change is not None:value[0]=change
    if fail:raise Halt('cancelled')
  except Halt:
   if not fail:raise
  return value[0],calls
 def test_speed_restored_on_finish_and_f8_exception(self):
  for fail in (False,True):self.assertEqual(self.speed_case(fail=fail)[0],500)
 def test_user_changed_speed_is_not_overwritten(self):self.assertEqual(self.speed_case(change=100)[0],100)
 def test_schedule_available_parallel_default_off(self):
  rows=defaults(TASKS)
  for key in ('escort_am','escort_pm','sage_field','sage_arena'):
   row=next(r for r in rows if r['id']==key)
   self.assertTrue(row['available']);self.assertFalse(row['enabled']);self.assertEqual(row['mode'],'parallel');self.assertIn(row['task'],PARALLEL_TASKS)

if __name__=='__main__':unittest.main()
