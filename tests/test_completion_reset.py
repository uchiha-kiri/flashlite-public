import json,sys,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from completion_reset import clear_completed,clear_plan,observation_ready
from completion_history import confirmed,remember,receipt,valid_daily,dashboard,server_receipts
from task_board import progress_state
from timetable import Plan,defaults,completed_slot
from workflows import TASKS
from market_potions import BEIJING
from engine import save_json

class CompletionResetTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.profile=Path(self.tmp.name);self.folder=self.profile/'automation';self.folder.mkdir()
  self.now=datetime(2026,11,19,9,tzinfo=BEIJING)
 def test_clear_blocks_old_log_restore_but_accepts_later_completion(self):
  old=self.now-timedelta(minutes=1);message='今日通缉任务已完成并退出，继续下一项'
  remember(self.profile,'wanted',message,old)
  save_json(self.folder/'merchant-runs.json',{'keep':'purchase receipt'})
  stamp=clear_completed(self.profile,self.now)
  with patch('completion_history.recover',return_value={'wanted':receipt(message,old,'game')}):
   # Rebuild persisted data to exercise legacy-log recovery too.
   data=json.loads((self.folder/'timetable-completed.json').read_text());data['receipt_version']=0
   save_json(self.folder/'timetable-completed.json',data)
   self.assertNotIn('wanted',confirmed(self.profile,self.now))
  remember(self.profile,'wanted',message,self.now+timedelta(seconds=2))
  self.assertIn('wanted',confirmed(self.profile,self.now+timedelta(seconds=3)))
  self.assertEqual(json.loads((self.folder/'merchant-runs.json').read_text()),{'keep':'purchase receipt'})
 def test_old_observations_cannot_repopulate_after_clear(self):
  stamp=clear_completed(self.profile,self.now)
  save_json(self.folder/'activity-hub-cycle.json',{'day':20261119,'mask':1})
  save_json(self.folder/'game-observation.json',{'day':20261119,'tick':stamp+2,'mask':2})
  self.assertFalse(dashboard(self.profile,self.now+timedelta(seconds=3)))
  self.assertFalse(server_receipts(self.profile,self.now+timedelta(seconds=3)))
  save_json(self.folder/'game-observation.json',{'day':20261119,'tick':stamp+2,'mask':2,'reset':stamp})
  self.assertIn('wanted',server_receipts(self.profile,self.now+timedelta(seconds=3)))
 def test_seven_check_is_separate_from_five_quota_reset(self):
  self.assertTrue(observation_ready(self.now.replace(hour=4,minute=59)))
  self.assertFalse(observation_ready(self.now.replace(hour=5)))
  self.assertFalse(observation_ready(self.now.replace(hour=6,minute=59)))
  self.assertTrue(observation_ready(self.now.replace(hour=7)))
  self.assertFalse(valid_daily('wanted',{'tick':self.now.replace(hour=4).timestamp()},self.now.replace(hour=5)))
 def test_old_schedule_completion_cannot_skip_and_other_profile_is_preserved(self):
  row=next(r for r in defaults(TASKS) if r['id']=='wanted');row['enabled']=True
  plan=Plan([row],self.now);job=plan.poll(self.now,True,on_enable=True)[0]
  job.update(status='finished',accounts=[{'profile':str(self.profile),'status':'finished','completed_tasks':['wanted']},
                                         {'profile':'closed','status':'finished','completed_tasks':['wanted']}])
  clear_completed(self.profile,self.now);clear_plan(plan,[self.profile])
  self.assertEqual(job['accounts'][0]['profile'],'closed')
  self.assertIsNone(completed_slot(self.profile,dict(job,plan_row=row),self.now))
  keys,done,total=plan.queue_current(self.now,[('test',str(self.profile))])
  self.assertEqual(len(keys),1);self.assertEqual(done,0)
 def test_delayed_poll_catches_daily_once(self):
  rows=[r for r in defaults(TASKS) if r['id'] in ('team','wanted')]
  for r in rows:r['enabled']=True
  plan=Plan(rows,self.now.replace(hour=8,minute=4))
  self.assertEqual({r['task'] for r in plan.poll(self.now.replace(hour=8,minute=7),True)},{'team','wanted'})
  self.assertFalse(plan.poll(self.now.replace(hour=8,minute=10),True))
