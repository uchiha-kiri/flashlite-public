import sys,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta
from types import SimpleNamespace as S
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from task_board import plan,snapshot,remaining,Recorder,publish
from engine import save_json,Halt
from market_potions import BEIJING
from quick_activity import QuickCommand,consume
from helper_account_switch import switch_account
class BoardTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)
  self.now=datetime(2026,11,5,12,10,tzinfo=BEIJING)
  self.config={'tasks':{'home':{'enabled':True},'rank':{'enabled':True},'gates':{'enabled':True}}}
  self.table={'rows':[dict(task='world_boss',enabled=True,available=True,days=[3],start='20:10',end='21:00'),dict(task='rebel',enabled=True,available=True,days=[1],start='20:10',end='21:00')]}
 def test_today_only_and_daily_not_endless_gates(self):
  rows=plan(self.config,self.table,self.now)
  self.assertEqual([r['key'] for r in rows],['rank','home','world_boss'])
  self.assertFalse(rows[-1]['ready'])
 def test_merged_board_uses_only_current_schedule_and_hides_completed(self):
  from timetable import defaults
  from workflows import TASKS
  table=dict(daily_source='timetable',rows=defaults(TASKS))
  for row in table['rows']:row['enabled']=row['id'] in ('home','world_boss','escort_pm','rebel')
  with patch('task_board.now_beijing',return_value=self.now):
   Recorder(self.path,self.config).mark('home','completed','领取成功')
   rows=snapshot(self.path,self.config,table,self.now)['rows']
   self.assertEqual({r['key'] for r in rows},{'world_boss','escort'})
   self.assertTrue(all(not r['ready'] for r in rows))
   self.assertIn('home',remaining(self.path/'other',self.config,table,self.now))
 def test_completed_removed_but_pending_stopped_unknown_remain(self):
  with patch('task_board.now_beijing',return_value=self.now):
   r=Recorder(self.path,self.config);r.mark('home','completed','done');r.mark('rank','pending','cooldown')
   self.assertEqual(remaining(self.path,self.config,self.table),['rank'])
   r.mark('home','stopped','F8');self.assertEqual(remaining(self.path,self.config),['rank','home'])
 def test_other_account_independent_and_midnight_reset(self):
  with patch('task_board.now_beijing',return_value=self.now):Recorder(self.path,self.config).mark('home','completed','done')
  self.assertIn('home',remaining(self.path,self.config,now=self.now+timedelta(days=1)))
  self.assertIn('home',remaining(self.path/'other',self.config,now=self.now))
 def test_stale_running_becomes_retryable(self):
  with patch('task_board.now_beijing',return_value=self.now):Recorder(self.path,self.config).mark('home','running','go')
  row=next(r for r in snapshot(self.path,self.config,now=self.now+timedelta(seconds=100))['rows'] if r['key']=='home')
  self.assertEqual(row['status'],'stopped')
 def test_market_new_refresh_reopens_completed(self):
  config={'tasks':{'black_market':{'enabled':True}}}
  with patch('task_board.now_beijing',return_value=self.now):Recorder(self.path,config).mark('black_market','completed','done')
  self.assertEqual(remaining(self.path,config,now=self.now),[])
  self.assertEqual(remaining(self.path,config,now=self.now.replace(hour=14,minute=6)),['black_market'])
 def test_war_board_keeps_evening_status_across_rounds(self):
  from task_board import slot
  self.assertEqual(slot('guild_war',self.now.replace(hour=19,minute=35)),slot('guild_war',self.now.replace(hour=21,minute=5)))
 def test_publish_stable_does_not_rewrite(self):
  with patch('task_board.now_beijing',return_value=self.now):
   publish(self.path,self.config);file=self.path/'automation/task-board.json';stamp=file.stat().st_mtime_ns
   publish(self.path,self.config);self.assertEqual(file.stat().st_mtime_ns,stamp)
 def test_write_failure_does_not_interrupt_game(self):
  log=Mock();r=Recorder(self.path,self.config,log)
  with patch('task_board.save_json',side_effect=OSError('disk')):r.mark('home','running','go')
  log.assert_called_once()
 def test_quick_daily_is_bound_and_consumed_once(self):
  ctx=S(target=100,revision=3,allowed=True);d=QuickCommand(request=1,version=1,action=3,revision=3,target=100,tick=1000);calls=[]
  consume(d,ctx,2000,lambda a:calls.append(a) or True);consume(d,ctx,2000,lambda a:calls.append(a) or True)
  self.assertEqual(calls,[3]);self.assertEqual(d.result,1)
 def test_switched_account_rejects_old_daily_click(self):
  ctx=S(target=101,revision=4,allowed=True);d=QuickCommand(request=1,version=1,action=3,revision=3,target=100,tick=1000);fn=Mock()
  consume(d,ctx,2000,fn);fn.assert_not_called();self.assertEqual(d.result,2)
class AccountControlTests(unittest.TestCase):
 def test_acknowledged_directions(self):
  def reply(*args):args[-1]._obj.value=1;return 1
  with patch('helper_account_switch.U.SendMessageTimeoutW',side_effect=reply) as send:
   self.assertEqual(switch_account(123,-1),1);self.assertEqual(send.call_args.args[3],-1)
   switch_account(123,1);self.assertEqual(send.call_args.args[3],1)
 def test_no_other_accounts(self):
  def reply(*args):args[-1]._obj.value=2;return 1
  with patch('helper_account_switch.U.SendMessageTimeoutW',side_effect=reply):self.assertEqual(switch_account(123,1),2)
 def test_rejection_and_timeout_never_retried(self):
  for returned in (0,1):
   with patch('helper_account_switch.U.SendMessageTimeoutW',return_value=returned) as send:
    with self.assertRaises(Halt):switch_account(123,1)
    send.assert_called_once()
