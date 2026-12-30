import sys,unittest,re
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from timed_activities import choose_cat_answer,open_activity_page
from workflows import default_config,select_task_group
from native_bridge import OPS

class TimedActivitiesTests(unittest.TestCase):
 def test_new_tasks_are_activity_only_and_default_disabled(self):
  c=default_config()
  for key in ('world_boss','cat_quiz'):
   self.assertFalse(c['tasks'][key]['enabled']);c['tasks'][key]['enabled']=True
  select_task_group(c,'daily');self.assertFalse(c['tasks']['cat_quiz']['enabled']);self.assertFalse(c['tasks']['world_boss']['enabled'])
 def test_ipc_matches_host_and_preserves_existing_numbers(self):
  source=(Path(__file__).resolve().parents[1]/'src/automation.c').read_text('utf8')
  table=re.findall(r'L"([^"]*)"',source.split('static const wchar_t *ops[]={',1)[1].split('};',1)[0])
  self.assertEqual(len(table),max(OPS.values())+1)
  self.assertEqual(table[OPS['daily_escort_reload']],'')  # This operation runs in the host.
  for name,operation in [('world_boss','begin_world_boss'),('cat_quiz','begin_cat_quiz'),('world_boss_page','begin_world_boss_page'),('cat_quiz_page','begin_cat_quiz_page'),('cat_bet_on','cat_bet_on'),('cat_bet_off','cat_bet_off')]:
   self.assertEqual(table[OPS['daily_'+name]],operation)
  self.assertEqual(OPS['daily_worship_field_team'],45)
 def test_text_answer_and_eliminated_answers(self):
  info={'question':'q','options':['a','b','c'],'excluded':[1]}
  self.assertEqual(choose_cat_answer(info,{},lambda *a:2)[0],2)
  for _ in range(20):self.assertIn(choose_cat_answer(info,{},lambda *a:1)[0],(0,2))
 def test_image_question_does_not_pretend_text_identifies_image(self):
  matcher=Mock(side_effect=AssertionError('text match forbidden'))
  self.assertEqual(choose_cat_answer({'question':'q','options':['a','b'],'excluded':[0],'hasImage':True},{},matcher)[0],1)
 def test_no_remaining_options_rejects(self):
  with self.assertRaises(ValueError):choose_cat_answer({'options':['a','b'],'excluded':[0,1]},{},lambda *a:0)
 def test_preview_only_uses_open_and_read_steps(self):
  bridge=Mock();bridge.request.side_effect=[dict(code='ok',task='cat_quiz',running=True),dict(code='ok',task='cat_quiz',done=True,message='opened')]
  self.assertEqual(open_activity_page(bridge,'cat_quiz',lambda:None,wait=lambda _:None),'opened')
  self.assertEqual([c.args[0] for c in bridge.request.call_args_list],['daily_cat_quiz_page','daily_step'])
 def test_preview_never_retries_uncertain_open(self):
  bridge=Mock();bridge.request.side_effect=RuntimeError('timeout')
  with self.assertRaises(RuntimeError):open_activity_page(bridge,'world_boss',lambda:None)
  self.assertEqual(bridge.request.call_count,1)
 def test_preview_timeout_bounded(self):
  bridge=Mock();bridge.request.return_value=dict(code='ok',task='world_boss',running=True)
  with self.assertRaises(ValueError):open_activity_page(bridge,'world_boss',lambda:None,clock=Mock(side_effect=[0,46]))
 def test_preview_rejects_other_task(self):
  bridge=Mock();bridge.request.return_value=dict(code='ok',task='home',done=True)
  with self.assertRaises(ValueError):open_activity_page(bridge,'cat_quiz',lambda:None)

if __name__=='__main__':unittest.main()
