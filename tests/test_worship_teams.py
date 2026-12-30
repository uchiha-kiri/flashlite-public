import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from worship_teams import selected_team,formation_plan
from workflows import default_config,select_task_group,ACTIVITY_TASKS,DAILY_TASKS
from daily_native import task_uses_native

class WorshipTeamsTests(unittest.TestCase):
 def config(self):
  a=[{'sequence':i,'location':slot,'name':str(i)} for i,slot in enumerate((0,3,6,1))]
  b=[{'sequence':i+10,'location':slot,'name':str(i+10)} for i,slot in enumerate((2,5,8,4))]
  return {'worship_teams':{'selected':0,'teams':[a,b]}}
 def test_selected_team_preserves_order_and_positions(self):
  c=self.config();self.assertEqual(selected_team(c),'0:0,1:3,2:6,3:1')
  c['worship_teams']['selected']=1;self.assertEqual(selected_team(c),'10:2,11:5,12:8,13:4')
 def test_missing_team_requires_user_setup(self):
  with self.assertRaises(ValueError):selected_team(default_config())
 def test_legacy_and_three_slot_plans(self):
  c=self.config();a,b=c['worship_teams']['teams']
  self.assertEqual(formation_plan(c,'worship'),selected_team(c)+',,'+selected_team(c,index=1))
  c['worship_teams']['selected']=1
  self.assertEqual(formation_plan(c,'worship'),'2,,'+selected_team(c,index=0)+',,'+selected_team(c,index=1))
  c['worship_teams']['selected']=0
  c['worship_teams']['teams']=[a,None,b]
  self.assertEqual(formation_plan(c,'worship'),selected_team(c)+',,,,'+selected_team(c,index=2))
  c['worship_teams']['selected']=2
  self.assertEqual(formation_plan(c,'worship'),',,,,'+selected_team(c))
 def test_invalid_and_duplicate_records_rejected(self):
  for changes in ({'sequence':True},{'sequence':-1},{'sequence':2**32},{'location':9},{'sequence':0},{'location':0}):
   c=self.config();c['worship_teams']['teams'][0][1].update(changes)
   with self.subTest(changes=changes),self.assertRaises(ValueError):selected_team(c)
 def test_two_accounts_do_not_share_team_defaults(self):
  a=default_config();b=default_config();a['worship_teams']['teams'][0]=self.config()['worship_teams']['teams'][0]
  self.assertIsNone(b['worship_teams']['teams'][0])
 def test_activity_only_and_opt_in(self):
  c=default_config();self.assertFalse(c['tasks']['worship']['enabled']);self.assertIn('worship',ACTIVITY_TASKS);self.assertNotIn('worship',DAILY_TASKS)
  c['tasks']['worship']['enabled']=True;daily=copy.deepcopy(c);select_task_group(daily);self.assertFalse(daily['tasks']['worship']['enabled'])
  select_task_group(c,'activities');self.assertTrue(c['tasks']['worship']['enabled']);self.assertTrue(task_uses_native(c,'worship'))
 def test_field_presets_are_independent_from_arena_and_accounts(self):
  c=self.config();c['worship_field_teams']={'selected':1,'teams':copy.deepcopy(c['worship_teams']['teams'])}
  self.assertEqual(selected_team(c,'worship_field'),'10:2,11:5,12:8,13:4')
  self.assertEqual(selected_team(c),'0:0,1:3,2:6,3:1')
  c=default_config();c['worship_teams']['teams'][0]=self.config()['worship_teams']['teams'][0]
  with self.assertRaises(ValueError):selected_team(c,'worship_field')
 def test_field_is_opt_in_activity_with_native_operation(self):
  c=default_config();self.assertFalse(c['tasks']['worship_field']['enabled']);self.assertNotIn('worship_field',DAILY_TASKS)
  c['tasks']['worship_field']['enabled']=True;select_task_group(c,'activities')
  self.assertTrue(c['tasks']['worship_field']['enabled']);self.assertTrue(task_uses_native(c,'worship_field'))

if __name__=='__main__':unittest.main()
