import copy,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from worship_teams import selected_team,load_arena_teams
from workflows import default_config,DAILY_TASKS,ACTIVITY_TASKS,arena
from daily_native import run_native_daily
import test_worship_restart as restart

class ArenaTests(unittest.TestCase):
 def preset(self):return {'selected':0,'teams':[[{'sequence':i,'location':s} for i,s in enumerate((0,3,6,1))],None]}
 def test_daily_order_and_opt_in(self):
  c=default_config();self.assertIn('arena',DAILY_TASKS);self.assertNotIn('arena',ACTIVITY_TASKS)
  self.assertFalse(c['tasks']['arena']['enabled']);self.assertLess(DAILY_TASKS.index('arena'),DAILY_TASKS.index('ninja_exam'))
 def test_requires_main_and_preserves_positions(self):
  c={'arena_teams':self.preset()};self.assertEqual(selected_team(c,'arena'),'0:0,1:3,2:6,3:1')
  c['arena_teams']['teams'][0][0]['sequence']=9
  with self.assertRaises(ValueError):selected_team(c,'arena')
 def test_per_account_presets_never_fall_back_to_main_account(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);self.assertEqual(load_arena_teams(p)['teams'],[None,None])
   own=self.preset();own['teams'][0][1]['sequence']=123
   (p/'settings.json').write_text(json.dumps({'arena_teams':own}),'utf8')
   self.assertEqual(load_arena_teams(p),own)
   (p/'settings.json').write_text('broken','utf8');self.assertEqual(load_arena_teams(p)['teams'],[None,None])
 def test_unconfigured_account_skips_without_native_request(self):
  self.assertIn('跳过',arena(NS(config=default_config())))
 def test_configures_own_team_before_start_and_stops_after_done(self):
  r=restart.WorshipRestartTests().runner();r.config['arena_teams']=self.preset();r.task='竞技场'
  b=restart.Bridge([{'code':'ok'},{'version':1,'code':'ok','task':'arena','done':True,'message':'任务领完'}])
  self.assertEqual(run_native_daily(r,'arena',lambda _:b),'任务领完')
  self.assertEqual(b.ops,[('daily_arena_team','0:0,1:3,2:6,3:1'),('daily_arena',None),('daily_stop',None)])
