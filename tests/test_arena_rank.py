import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from quick_activity import QuickCommand,consume
from workflows import default_config,select_task_group,arena_rank,DAILY_TASKS,ACTIVITY_TASKS
from daily_native import run_native_daily
import test_worship_restart as restart
import test_arena as arena_tests

class ArenaRankTests(unittest.TestCase):
 def test_opt_in_activity_never_joins_daily_queue(self):
  c=default_config();self.assertFalse(c['tasks']['arena_rank']['enabled'])
  self.assertIn('arena_rank',ACTIVITY_TASKS);self.assertNotIn('arena_rank',DAILY_TASKS)
  c['tasks']['arena_rank']['enabled']=True;select_task_group(c,'daily')
  self.assertFalse(c['tasks']['arena_rank']['enabled'])
 def test_rank_configures_saved_regular_arena_team_then_stops_at_goal(self):
  r=restart.WorshipRestartTests().runner();r.config['arena_teams']=arena_tests.ArenaTests().preset()
  b=restart.Bridge([dict(code='ok'),dict(version=1,code='ok',task='arena_rank',done=True,message='六道')])
  self.assertEqual(run_native_daily(r,'arena_rank',lambda _:b),'六道')
  self.assertEqual([op for op,payload in b.ops],['daily_arena_team','daily_arena_rank','daily_stop'])
 def test_rank_runs_until_goal_without_default_total_minutes(self):
  r=NS(config={'arena_teams':arena_tests.ArenaTests().preset()},deadline=123)
  def run(r,task):self.assertIsNone(r.deadline);self.assertEqual(task,'arena_rank');return 'done'
  with patch('workflows.run_native_daily',side_effect=run):self.assertEqual(arena_rank(r),'done')
  self.assertEqual(r.deadline,123)
 def test_missing_preset_explains_where_to_configure(self):
  from engine import NeedUser
  with self.assertRaisesRegex(NeedUser,'「队伍设置」.*本账号的预设队伍'):
   arena_rank(NS(config={},deadline=123))
 def test_progress_identifies_ranked_mode(self):
  from task_status import daily_step_text
  self.assertIn('段位战',daily_step_text({'task':'arena_rank','phase':'arena_matching'}))
  self.assertIn('休闲',daily_step_text({'task':'arena','phase':'arena_matching'}))
 def test_quick_button_exact_account_once_and_stale_rejected(self):
  ctx=NS(target=100,revision=3,allowed=1);calls=[]
  d=QuickCommand(request=1,version=1,action=1,revision=3,target=100,tick=1000)
  consume(d,ctx,2000,lambda action:calls.append(action) or True)
  consume(d,ctx,2000,lambda action:calls.append(action) or True)
  self.assertEqual(calls,[1]);self.assertEqual(d.result,1)
  for target,revision,tick,allowed in ((101,3,1000,1),(100,4,1000,1),(100,3,0,1),(100,3,19000,0)):
   d=QuickCommand(request=1,version=1,action=1,revision=revision,target=target,tick=tick);ctx.allowed=allowed
   consume(d,ctx,20000,lambda action:calls.append(action) or True)
   self.assertEqual(d.result,2)
  self.assertEqual(calls,[1])
 def test_button_never_starts_another_task_or_stops_unrelated_work(self):
  import app
  a=app.App.__new__(app.App);calls=[];a.busy=lambda:True;a.log=lambda s:None
  a.active_config={'tasks':{'arena':{'enabled':True}}};a.request_stop=lambda *args:calls.append('stop')
  a.start=lambda **kw:calls.append(kw) or True
  self.assertFalse(a.quick_arena(1));self.assertFalse(a.quick_arena(2));self.assertEqual(calls,[])
  a.active_config={'tasks':{'arena_rank':{'enabled':True}}}
  self.assertTrue(a.quick_arena(2));self.assertEqual(calls,['stop'])
  a.busy=lambda:False;self.assertTrue(a.quick_arena(1));self.assertEqual(calls[-1],{'group':'activities','quick_task':'arena_rank'})

if __name__=='__main__':unittest.main()
