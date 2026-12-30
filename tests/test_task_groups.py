import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from workflows import TASKS,DAILY_TASKS,ACTIVITY_TASKS,default_config,select_task_group

class TaskGroupTests(unittest.TestCase):
 def test_retired_signin_is_absent_from_new_queues(self):
  self.assertNotIn('signin',TASKS)
  self.assertNotIn('signin',ACTIVITY_TASKS)
 def test_daily_does_not_launch_saved_endless_activity(self):
  stored=default_config()
  for settings in stored['tasks'].values():settings['enabled']=True
  run=copy.deepcopy(stored);select_task_group(run)
  self.assertFalse(run['tasks']['gates']['enabled'])
  self.assertTrue(stored['tasks']['gates']['enabled'])
  self.assertEqual(DAILY_TASKS[-7:],('infinite_illusion','skill_books','ninja_exam','activity_rewards','training_record','hub_spring','spacetime_potion'))
  self.assertEqual([k for k in TASKS if run['tasks'][k]['enabled']],list(DAILY_TASKS))
 def test_activity_does_not_launch_daily(self):
  run=default_config()
  for settings in run['tasks'].values():settings['enabled']=True
  select_task_group(run,'activities')
  self.assertEqual([k for k in TASKS if run['tasks'][k]['enabled']],list(ACTIVITY_TASKS))

if __name__=='__main__':unittest.main()
