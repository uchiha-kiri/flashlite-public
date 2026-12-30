import sys,unittest,tempfile,threading,copy
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock,patch
from datetime import datetime,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import Runner,Halt,NeedUser
from merchant_priority import Receipt,MerchantPriority,safe_connection_retry
from workflows import TASKS,default_config
from market_potions import BEIJING
from timetable import Plan,defaults,restore_rows,validate
from timetable_ui import Timetable
from resume_queue import new_round,prepare_accounts,Checkpoint
from monitor_status import monitor_rows
from rotation import AccountRotation

class MarketRecoveryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)
  self.now=datetime(2026,11,5,11,5,tzinfo=BEIJING)
  self.job=dict(key='slot',task='black_market',label='黑市',row_id='black_market_11',status='running',at=self.now.isoformat(),until=(self.now+timedelta(hours=2)).isoformat())
 def runner(self,prepare=None):
  r=Runner(S(shared=S(read=lambda:S(path=str(self.path),name='A')),validate=lambda:None,prepare_task=prepare),None,default_config(),Mock(),Mock())
  r.config['_merchant_job']=self.job;r.wait=lambda n:None;return r
 def test_rejected_before_workflow_retries_after_recovery_once(self):
  prepare=Mock(side_effect=NeedUser('重连中','prepare_failed',dict(code='target_reconnecting')))
  calls=[]
  with patch('merchant_priority.now_beijing',return_value=self.now),patch.dict(TASKS,{'black_market':('黑市',lambda r:calls.append('buy'))},clear=True):
   with self.assertRaises(NeedUser) as cm:self.runner(prepare).run({'black_market':{'enabled':True}})
   self.assertTrue(cm.exception.merchant_retryable)
   with self.assertRaises(Halt):self.runner().run({'black_market':{'enabled':True}})
   self.assertFalse(calls)
  with patch('merchant_priority.now_beijing',return_value=self.now+timedelta(seconds=31)),patch.dict(TASKS,{'black_market':('黑市',lambda r:calls.append('buy'))},clear=True):
   self.runner().run({'black_market':{'enabled':True}});self.runner().run({'black_market':{'enabled':True}})
  self.assertEqual(calls,['buy']);self.assertEqual(Receipt(self.path,self.job).read()['slot']['status'],'finished')
 def test_error_after_workflow_started_is_never_retryable(self):
  def buy(r):raise NeedUser('重连中','native_daily_error',dict(code='target_reconnecting'))
  with patch('merchant_priority.now_beijing',return_value=self.now),patch.dict(TASKS,{'black_market':('黑市',buy)},clear=True):
   with self.assertRaises(NeedUser) as cm:self.runner().run({'black_market':{'enabled':True}})
  self.assertFalse(cm.exception.merchant_retryable);self.assertEqual(Receipt(self.path,self.job).read()['slot']['status'],'uncertain')
 def test_dispatched_or_cancelled_never_retry(self):
  r=self.runner();r.task_started=False
  self.assertFalse(safe_connection_retry(r,NeedUser('x','prepare_failed',dict(code='target_reconnecting',dispatched=True))))
  r.stop.set();self.assertFalse(safe_connection_retry(r,NeedUser('x','prepare_failed',dict(code='target_reconnecting'))))
 def table(self,accounts):
  t=Timetable.__new__(Timetable);t.active=copy.deepcopy(self.job)
  t.app=S(stop=threading.Event(),batch_outcome={'accounts':accounts},log=Mock())
  t.safe_save=Mock(return_value=True);t.render=Mock();t.pause=Mock();return t
 def test_one_offline_account_requeues_without_losing_successes(self):
  t=self.table([dict(name='A',status='finished'),dict(name='B',status='waiting_connection')]);record=t.active
  with patch('timetable_ui.now_beijing',return_value=self.now):t.finished('done')
  self.assertEqual(record['status'],'queued');self.assertIn('B',record['message']);self.assertEqual(len(record['accounts']),2)
  p=Plan(defaults(TASKS),self.now);p.records=[record]
  self.assertFalse(p.pending(self.now+timedelta(seconds=29)));self.assertEqual(len(p.pending(self.now+timedelta(seconds=31))),1)
  t.pause.assert_not_called()
 def test_unknown_result_does_not_requeue(self):
  t=self.table([dict(name='A',status='failed')]);record=t.active;t.finished('unknown')
  self.assertEqual(record['status'],'failed');self.assertNotIn('not_before',record)
 def test_expired_and_f8_never_requeue(self):
  for stopped in (False,True):
   t=self.table([dict(name='A',status='waiting_connection')]);record=t.active
   if stopped:t.app.stop.user_requested=True;t.app.stop.set()
   with patch('timetable_ui.now_beijing',return_value=self.now+timedelta(hours=3)):t.finished('done')
   self.assertIn(record['status'],('expired','cancelled'))
 def test_offline_rotation_does_not_execute_and_keeps_pending(self):
  a=S(id='a',name='A',path=str(self.path),runnable=False);execute=Mock()
  route=S(select=lambda account:a,snapshot=lambda:[a]);rotation=AccountRotation(route,lambda:None,execute,retry_offline=True)
  result=rotation.one(a,1,1,None)
  self.assertEqual(result['status'],'waiting_connection');execute.assert_not_called()

class PauseDailyTests(unittest.TestCase):
 def test_pause_waits_for_task_end_and_preserves_checkpoint(self):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder);event=threading.Event();stop=threading.Event();calls=[]
   config=default_config();config['tasks']={'online_rewards':{'enabled':True},'home':{'enabled':True}}
   config['_checkpoint']=new_round(config,'daily',True,True,path)
   prepare_accounts(config,[S(id='a',path=str(path),name='A')])
   r=Runner(S(shared=S(read=lambda:S(path=str(path))),validate=lambda:None),None,config,Mock(),Mock(),stop)
   r.daily_pause=event;r.wait=lambda n:None
   def first(r):calls.append('start');event.set();calls.append('end');return 'done'
   with patch.dict(TASKS,{'online_rewards':('在线礼包',first),'home':('家园',lambda r:calls.append('home'))},clear=True):
    with self.assertRaises(Halt) as cm:r.run(config['tasks'])
   self.assertEqual(cm.exception.code,'daily_paused');self.assertEqual(calls,['start','end']);self.assertFalse(stop.is_set())
   self.assertEqual(Checkpoint(path,config['_checkpoint']).remaining(),['home'])
 def test_pause_button_does_not_pause_monitor_or_set_f8(self):
  from app import App
  a=S(busy=lambda:True,active_config={'_manual_daily':True},daily_pause=threading.Event(),stop=threading.Event(),pause_button=Mock(),status=Mock(),log=Mock(),timetable=Mock())
  App.pause_daily(a);self.assertTrue(a.daily_pause.is_set());self.assertFalse(a.stop.is_set());a.timetable.pause.assert_not_called()
 def test_schedule_run_ignores_manual_pause_request(self):
  from app import App
  a=S(busy=lambda:True,active_config={'_manual_daily':False},daily_pause=threading.Event())
  App.pause_daily(a);self.assertFalse(a.daily_pause.is_set())
 def test_f8_still_wins_over_boundary_pause(self):
  r=Runner(S(validate=lambda:None),None,default_config(),Mock(),Mock());r.daily_pause=threading.Event();r.daily_pause.set();r.stop.set()
  with self.assertRaises(Halt) as cm:r.run({'online_rewards':{'enabled':True}})
  self.assertEqual(cm.exception.code,'cancelled')

class OvernightMerchantTests(unittest.TestCase):
 def test_late_black_slot_survives_midnight_until_refresh(self):
  start=datetime(2026,11,5,23,4,59,tzinfo=BEIJING);rows=defaults(TASKS)
  p=Plan(rows,start);p.poll(start+timedelta(seconds=1),False,['black_market'])
  self.assertEqual(p.records[0]['until'],'2026-11-06T08:00:00+08:00')
  self.assertEqual(len(p.pending(start+timedelta(hours=2))),1)
  self.assertFalse(p.pending(datetime(2026,11,6,8,0,tzinfo=BEIJING)))
 def test_evening_traveler_until_next_noon(self):
  start=datetime(2026,11,5,18,4,59,tzinfo=BEIJING);p=Plan(defaults(TASKS),start)
  p.poll(start+timedelta(seconds=1),False,['traveling_market'])
  self.assertEqual(p.records[0]['until'],'2026-11-06T12:00:00+08:00')
 def test_default_migration_but_custom_deadline_retained(self):
  rows=restore_rows([dict(id='black_market_23',start='23:05',end='24:00',interval=0),dict(id='traveling_market_18',start='18:06',end='23:00')],TASKS)
  self.assertEqual(next(r for r in rows if r['id']=='black_market_23')['end'],'次日08:00')
  self.assertEqual(next(r for r in rows if r['id']=='traveling_market_18')['end'],'23:00')
  for row in rows:validate(row)
 def test_carried_queued_slot_visible_after_midnight(self):
  now=datetime(2026,11,6,1,0,tzinfo=BEIJING)
  row=next(r for r in defaults(TASKS) if r['id']=='black_market_23');row.update(enabled=True,_monitor_enabled=True)
  record=dict(row_id=row['id'],at='2026-11-05T23:05:00+08:00',until='2026-11-06T08:00:00+08:00',status='queued')
  self.assertIn('已到点',monitor_rows([row],[record],True,now)[0]['state'])

if __name__=='__main__':unittest.main()
