import sys,unittest
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import NeedUser,SkippedTask,Halt
from task_preparation import return_to_village
from app import App
class PreparationTests(unittest.TestCase):
 def test_manual_rotation_defers_market_and_chest_without_login_or_refresh(self):
  from engine import Runner
  from winbridge import Backend
  backend=Backend(S(read=lambda:S(path='fixture')),{});backend.validate=Mock()
  backend.bridge_factory=Mock()
  bridge=backend.bridge_factory.return_value
  bridge.request.return_value={'code':'prepare_busy','task':'arena_first','message':'正在手动轮换竞技场首胜'}
  keys=('black_market','resource_ninja');execute=Mock()
  with patch('task_board.Recorder',return_value=None),patch('team_return.marker') as team,patch('beast_return.marker') as beast,\
       patch.dict('workflows.TASKS',{key:(key,execute) for key in keys},clear=True):
   team.return_value.exists.return_value=beast.return_value.exists.return_value=False
   runner=Runner(backend,None,{},Mock(),Mock())
   runner.wait=Mock(side_effect=AssertionError('must defer immediately'))
   runner.connection_recovery=Mock();runner.connection_recovery.recover.return_value=False
   runner.run({key:{'enabled':True} for key in keys})
  self.assertEqual(runner.activity_deferred,set(keys))
  self.assertEqual(runner.pending_tasks,list(keys))
  self.assertFalse(backend.login_checked or runner.failed_tasks or runner.completed_tasks)
  self.assertEqual([c.kwargs['payload'] for c in bridge.request.call_args_list],['13','13'])
  self.assertEqual(bridge.close.call_count,2)
  execute.assert_not_called();runner.connection_recovery.recover.assert_not_called()

 def test_manual_rotation_defers_before_scene_recovery(self):
  from engine import PendingTask
  from winbridge import Backend
  backend=Backend(S(read=lambda:S(path='fixture')),{});backend.bridge_factory=Mock()
  bridge=backend.bridge_factory.return_value
  bridge.request.return_value={'code':'prepare_busy','task':'arena_first'}
  runner=S(backend=backend,check=Mock(),activity_deferred=set())
  with patch('team_return.recover') as team,patch('beast_return.recover') as beast:
   result=backend.prepare_task(runner,'hub_spring')
  self.assertIsInstance(result,PendingTask)
  self.assertEqual(runner.activity_deferred,{'hub_spring'})
  bridge.request.assert_called_once_with('daily_party',runner.check,payload='11:5')
  bridge.close.assert_called_once();team.assert_not_called();beast.assert_not_called()

 def test_manual_rotation_defers_village_only_for_explicit_busy(self):
  from engine import PendingTask
  result=self.run_states([{'code':'prepare_busy','task':'arena_first'}],'resource_ninja')
  self.assertIsInstance(result,PendingTask);self.assertIn('首胜',result.message)
  self.assertEqual(self.runner.activity_deferred,{'resource_ninja'})
  self.runner.wait.assert_not_called();self.bridge.close.assert_called_once()
  self.assertIsNone(self.run_states([{'code':'prepare_busy','task':'arena_rank'},
    {'code':'prepare_pending','task':'arena_first'},{'code':'ok','done':True}]))
  self.assertFalse(self.runner.activity_deferred)

 def test_unidentified_busy_keeps_login_timeout(self):
  from task_preparation import clear_login_windows
  runner=Mock();runner.activity_deferred=set()
  bridge=runner.backend.bridge_factory.return_value
  bridge.request.return_value={'code':'prepare_busy','message':'正在手动轮换竞技场首胜'}
  with patch('task_preparation.time.monotonic',side_effect=[0,91]):
   with self.assertRaises(NeedUser) as error:clear_login_windows(runner,key='black_market')
  self.assertEqual(error.exception.code,'login_timeout');self.assertFalse(runner.activity_deferred)
  bridge.close.assert_called_once()

 def test_startup_boss_check_waits_without_entering_or_leaving(self):
  from task_preparation import check_boss_presence
  from engine import PendingTask
  runner=Mock();runner.boss_deferred=set()
  bridge=runner.backend.bridge_factory.return_value
  bridge.request.side_effect=[{'code':'unavailable'},{'code':'boss_occupied','message':'等待离场'}]
  self.assertIsInstance(check_boss_presence(runner,'hub_spring'),PendingTask)
  self.assertEqual(runner.boss_deferred,{'hub_spring'})
  self.assertEqual([c.kwargs['payload'] for c in bridge.request.call_args_list],['11:5','11:5'])
  bridge.close.assert_called_once()

 def run_states(self,states,key='rank',check=None):
  bridge=S(request=Mock(side_effect=states),close=Mock())
  runner=S(backend=S(),check=check or Mock(),config={},report_step=Mock(),log=Mock(),wait=Mock(),quiz_deferred=set(),activity_deferred=set())
  self.bridge=bridge;self.runner=runner
  return return_to_village(runner,key,lambda b:bridge)
 def test_confirm_actual_arrival(self):
  self.run_states([{'code':'prepare_pending'},{'code':'cleanup_pending'},{'code':'ok','done':True}])
  self.assertEqual(self.bridge.request.call_count,3);self.bridge.close.assert_called_once()
 def test_occupied_defers(self):
  from engine import PendingTask
  self.assertIsInstance(self.run_states([{'code':'activity_occupied','message':'war'}]),PendingTask)
  self.assertEqual(self.runner.activity_deferred,{'rank'})
 def test_failed_never_starts_task(self):
  with self.assertRaises(NeedUser):self.run_states([{'code':'prepare_failed'}])
  self.bridge.close.assert_called_once()
 def test_cancellation_closes_channel(self):
  with self.assertRaises(Halt):self.run_states([],check=Mock(side_effect=Halt('stop','user_stop')))
  self.bridge.request.assert_not_called();self.bridge.close.assert_called_once()
 def test_target_activity_kinds(self):
  for key,kind in [('guild_war',1),('sage_field',2),('sage_arena',3),('guild_beast',4),('world_boss',7),('cat_quiz',8),('rank',0)]:
   self.run_states([{'code':'ok','done':True}],key)
   self.assertEqual(self.bridge.request.call_args.kwargs['payload'],'11:'+str(kind))
 def test_resource_defers_before_game_work_if_quiz_is_occupied(self):
  from engine import PendingTask
  result=self.run_states([{'code':'quiz_occupied','message':'等待本账号离场'}],'resource_mine')
  self.assertIsInstance(result,PendingTask);self.assertEqual(self.runner.quiz_deferred,{'resource_mine'})
  self.assertEqual(self.bridge.request.call_count,1)
 def test_timeout_no_retry_after_deadline(self):
  with patch('task_preparation.time.monotonic',side_effect=[0,61]):
   with self.assertRaises(NeedUser):self.run_states([{'code':'prepare_pending'}])
  self.assertEqual(self.bridge.request.call_count,1)
 def test_battle_wait_then_arrival(self):
  self.run_states([{'code':'prepare_battle'},{'code':'ok','done':True}])
  self.assertEqual(self.bridge.request.call_count,2)
class TabTests(unittest.TestCase):
 def setUp(self):
  self.app=S(root=object(),tab_held=False,switch_account_direction=Mock())
  self.event=S(widget=S(winfo_toplevel=lambda:self.app.root),state=0)
 def test_single_press_and_repeat(self):
  self.assertEqual(App.switch_account_tab(self.app,self.event),'break')
  App.switch_account_tab(self.app,self.event)
  self.app.switch_account_direction.assert_called_once_with(1)
 def test_modifiers_keep_navigation(self):
  for mask in (1,4,16,0x20000):
   self.event.state=mask;self.assertIsNone(App.switch_account_tab(self.app,self.event))
  self.app.switch_account_direction.assert_not_called()
 def test_numlock_capslock_scrolllock_do_not_block_tab(self):
  for mask in (8,2,32,8|2|32):
   self.app.tab_held=False;self.event.state=mask
   self.assertEqual(App.switch_account_tab(self.app,self.event),'break')
  self.assertEqual(self.app.switch_account_direction.call_count,4)
 def test_other_dialog_keeps_tab(self):
  self.event.widget=S(winfo_toplevel=lambda:object())
  self.assertIsNone(App.switch_account_tab(self.app,self.event))
  self.app.switch_account_direction.assert_not_called()

class BusyAccountViewTests(unittest.TestCase):
 def test_browse_does_not_change_worker_or_progress_message(self):
  app=App.__new__(App)
  task=S(owner=17,path='a',name='甲');view=S(owner=17,path='b',name='乙')
  app.shared=Mock();app.shared.read.return_value=task;app.shared.name='fixture'
  app.browsing=False;app.view_shared=None;app.owner_hwnd=17;app.busy=Mock(return_value=True)
  app.status=Mock();app.timetable=Mock()
  with patch('app.SharedContext') as channel,patch('app.switch_account',return_value=1) as switch,patch('app.finish_browsing',return_value=True) as end:
   channel.return_value.read.return_value=view
   app.switch_account_direction(-1)
   switch.assert_called_once_with(17,-1,True);app.timetable.show_account.assert_called_once_with('b','乙')
   app.status.set.assert_not_called()
   app.resume_selected();end.assert_not_called()
   self.assertIs(app.shared.read(),task);self.assertIs(app.view_context(task),view)
   app.busy.return_value=False;app.resume_selected()
   end.assert_called_once_with(17);self.assertIs(app.view_context(task),task)

class TabPriorityTests(unittest.TestCase):
 def setUp(self):
  import tkinter as tk
  from tkinter import ttk
  self.root=tk.Tk();self.root.withdraw();self.addCleanup(self.root.destroy)
  self.frame=ttk.Frame(self.root)
  self.widgets=[ttk.Entry(self.frame),ttk.Combobox(self.frame),ttk.Treeview(self.frame),tk.Text(self.frame),ttk.Checkbutton(self.frame)]
  self.app=App.__new__(App);self.app.root=self.root;self.app.tab_held=False
  self.app.shared=S(read=lambda:S(owner=123));self.app.status=Mock()
  self.app.install_tab_priority()
 def test_tag_precedes_every_widget_and_class(self):
  for widget in [self.root,self.frame]+self.widgets:
   tags=widget.bindtags()
   self.assertEqual(tags[0],self.app.tab_tag)
   self.assertLess(tags.index(self.app.tab_tag),tags.index(widget.winfo_class()))
  self.assertTrue(self.root.bind_class(self.app.tab_tag,'<KeyPress-Tab>'))
 def test_dynamic_widgets_and_idempotence(self):
  from tkinter import ttk
  widget=ttk.Entry(self.frame)
  self.app.tag_tab_widget(widget);self.app.tag_tab_widget(widget)
  self.assertEqual(widget.bindtags()[0],self.app.tab_tag)
  self.assertEqual(widget.bindtags().count(self.app.tab_tag),1)
 def test_dialog_excluded(self):
  import tkinter as tk
  from tkinter import ttk
  dialog=tk.Toplevel(self.root);dialog.withdraw();child=ttk.Entry(dialog)
  self.app.tag_tab_widget(dialog);self.app.tag_tab_widget(child)
  self.assertNotIn(self.app.tab_tag,child.bindtags())

def tearDownModule():
    # Release Tcl cycles on the owning thread before later thread-pool tests.
    import gc
    gc.collect()
