import sys,unittest,threading
from pathlib import Path
from types import SimpleNamespace as S
from datetime import datetime,timedelta
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from timetable import Plan,defaults,effective_rows
from timetable_ui import Timetable
from workflows import TASKS
from market_potions import BEIJING
from monitor_status import snapshot

class MerchantWatchTests(unittest.TestCase):
 def setUp(self):
  self.now=datetime(2026,11,5,11,4,59,tzinfo=BEIJING)
  self.rows=defaults(TASKS)
  self.table=Timetable.__new__(Timetable)
  t=self.table;t.plan=Plan(self.rows,self.now);t.managed=True;t.active=None;t.manual_keys=set()
  t.merchant_watch=set();t.merchant_paused=False;t.enabled=Mock();t.enabled.get.return_value=False
  t.app=S(profile=Path('C:/main'),log=Mock(),stop=threading.Event())
  t.safe_save=Mock(return_value=True);t.render=Mock()
 def test_manual_merchants_arm_without_enabling_other_tasks(self):
  t=self.table;t.arm_merchants(['black_market','traveling_market','spacetime_potion'])
  self.assertEqual(t.active_merchants(),{'black_market','traveling_market'})
  self.assertFalse(t.enabled.get());self.assertTrue(all(r['enabled']==(r['task'] in ('hub_spring','spacetime_potion')) for r in self.rows))
  due=t.plan.poll(self.now+timedelta(seconds=1),False,t.active_merchants())
  self.assertEqual([r['task'] for r in due],['black_market'])
 def test_manual_table_arms_only_checked_future_slots_and_deduplicates(self):
  t=self.table
  t.app.set_running=Mock();t.app.status=Mock();t.app.timetable_data=Mock()
  for row in t.plan.rows:row['enabled']=row['id']=='black_market_11'
  with patch('timetable_ui.now_beijing',return_value=self.now),patch('task_board.publish'),patch.object(t.plan,'queue_current',return_value=(set(),0,0)):
   t.scanned(str(t.app.profile),[('main',str(t.app.profile))],'')
  self.assertEqual(t.active_merchants(),{'black_market_11'})
  self.assertEqual(snapshot(S(timetable=t),self.now)[0],2)
  due=t.plan.poll(self.now+timedelta(seconds=1),False,t.active_merchants())
  self.assertEqual([r['row_id'] for r in due],['black_market_11'])
  self.assertFalse(t.plan.poll(self.now+timedelta(seconds=2),False,t.active_merchants()))
  self.assertFalse(t.plan.poll(self.now+timedelta(hours=3,seconds=1),False,t.active_merchants()))
 def test_normal_failure_result_does_not_pause_monitor(self):
  t=self.table;t.arm_merchants(['black_market']);t.finished('并行结束：2 个待检查')
  self.assertEqual(t.active_merchants(),{'black_market'})
  self.assertEqual(snapshot(S(timetable=t),self.now)[0],2)
 def test_channel_stop_preserves_later_tasks(self):
  t=self.table;t.arm_merchants(['black_market'])
  t.active={'key':'mine','task':'resource_mine','label':'收矿','status':'running'}
  t.plan.records=[t.active,{'key':'rank','task':'rank','status':'queued'}]
  t.app.stop.set();t.finished('账号或页面校验发生变化')
  self.assertEqual([r['status'] for r in t.plan.records],['interrupted','queued'])
  self.assertEqual(t.active_merchants(),{'black_market'})
 def test_f8_pauses_and_manual_start_resumes_selected_merchants(self):
  t=self.table;t.arm_merchants(['black_market']);t.app.stop.user_requested=True;t.app.stop.set();t.finished('已按F8停止')
  self.assertFalse(t.active_merchants());self.assertEqual(snapshot(S(timetable=t),self.now)[0],3)
  t.app.stop.clear();t.arm_merchants(['black_market']);self.assertEqual(snapshot(S(timetable=t),self.now)[0],2)
 def test_same_slot_has_one_receipt_with_both_entrypoints(self):
  t=self.table;t.arm_merchants(['black_market'])
  for r in t.plan.rows:
   if r['task']=='black_market':r['enabled']=True
  self.assertEqual(len(t.plan.poll(self.now+timedelta(seconds=1),True,t.active_merchants())),1)
  self.assertFalse(t.plan.poll(self.now+timedelta(seconds=2),True,t.active_merchants()))
 def test_watcher_keeps_actual_time_and_other_tasks_paused(self):
  t=self.table;t.arm_merchants(['black_market'])
  row=next(r for r in t.plan.rows if r['id']=='black_market_11');row['start']='11:06'
  other=next(r for r in t.plan.rows if r['id']=='online_rewards');other['enabled']=True
  state,rows=snapshot(S(timetable=t),self.now)
  self.assertEqual(state,2)
  self.assertTrue(any(r['time'].startswith('11:06') and r['state']=='等待到点' for r in rows))
  self.assertTrue(any(r['label']==other['label'] and r['state']=='已暂停' for r in rows))
  self.assertFalse(t.plan.poll(self.now+timedelta(seconds=1),False,t.active_merchants()))
 def test_opening_watcher_does_not_catch_up_old_slot(self):
  t=self.table;t.plan.cursor=self.now+timedelta(minutes=1);t.arm_merchants(['black_market'])
  self.assertFalse(t.plan.poll(t.plan.cursor+timedelta(seconds=1),False,t.active_merchants()))
 def test_manual_start_hooks_watch_before_worker_queue(self):
  import app
  from workflows import default_config
  a=app.App.__new__(app.App);a.busy=lambda:False;a.save=lambda:True
  a.config=default_config();a.config['tasks']={k:{'enabled':k in ('black_market','spacetime_potion')} for k in TASKS}
  a.recent_logs=[];a.stop=threading.Event();a.profile=Path('C:/main')
  a.shared=S(read=lambda:S(path=str(a.profile),allowed=1,name='main'));a.timetable=self.table
  a.log=Mock();a.record_failure=Mock();a.release_hotkey=Mock();a.set_running=Mock();a.states={};a.status=Mock();a.root=Mock()
  a.market_enabled=S(get=lambda:False);a.resources_schedule=S(enabled=S(get=lambda:False))
  with patch('app.App.arm_run_view'),patch('app.StopHotkey') as hotkey,patch('app.Backend'):
   hotkey.return_value.start.return_value=True
   self.assertTrue(a.start())
  self.assertEqual(self.table.active_merchants(),{'black_market'})

if __name__=='__main__':unittest.main()
