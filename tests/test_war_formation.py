import sys, unittest
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from group_tasks import apply_formation, GROUP_TASKS
from workflows import group_activity, default_config
from engine import Halt

class WarFormationTests(unittest.TestCase):
    def runner(self, formation):
        calls=[]
        class Bridge:
            def request(self,op,check,payload=None):
                calls.append((op,payload))
                return dict(code='ok',done=True,info={},formation={'observed':5})
            def close(self):calls.append(('close',None))
        r=S(task_key='guild_war',config={'group_formations':{'guild_war':formation}},backend=S(bridge_factory=lambda _:Bridge()),report_step=lambda _:None,log=lambda _:None,check=lambda:None)
        return r,calls
    def test_war_selects_before_enter_and_does_not_create_party(self):
        r,calls=self.runner(4)
        with patch('workflows.run_native_daily',side_effect=lambda *args:calls.append(('enter',None))):group_activity(r)
        self.assertEqual(calls,[('daily_party','5:4'),('close',None),('enter',None)])
        self.assertNotIn('guild_war',GROUP_TASKS)
        self.assertEqual(default_config()['group_formations']['guild_war'],1)
    def test_keep_current_avoids_formation_request(self):
        r,calls=self.runner(0)
        with patch('workflows.run_native_daily',return_value='started') as run:
            self.assertEqual(group_activity(r).message,'started')
        self.assertFalse(calls);run.assert_called_once_with(r,'guild_war')
    def test_retained_field_or_unavailable_admission_never_switches_formation(self):
        for presence in ({'joined':True,'message':'本服忍战 · 等待下一轮'},{'joined':False,'message':'本轮无资格'}):
            r,calls=self.runner(2);r.war_presence=presence
            with patch('workflows.run_native_daily') as run:
                self.assertEqual(group_activity(r).message,presence['message']);run.assert_not_called()
            self.assertFalse(calls)
    def test_unconfirmed_formation_logs_and_continues(self):
        r,calls=self.runner(1)
        with patch('group_tasks.GroupTasks.action',side_effect=Halt('未确认','group_unconfirmed')),patch('workflows.run_native_daily') as run:
            group_activity(r)
        run.assert_called_once_with(r,'guild_war');self.assertEqual(calls,[('daily_party','9'),('close',None)])
    def test_cancel_or_transport_failure_never_continues(self):
        for code in ('cancelled','context_changed','reply_timeout'):
            r,calls=self.runner(1)
            with patch('group_tasks.GroupTasks.action',side_effect=Halt('停止',code)),patch('workflows.run_native_daily') as run:
                with self.assertRaises(Halt):group_activity(r)
            run.assert_not_called();self.assertEqual(calls,[('close',None)])
    def test_unrelated_running_task_is_not_cancelled(self):
        r,calls=self.runner(1)
        with patch('group_tasks.GroupTasks.action',side_effect=Halt('仍在运行','group_native',{'code':'already_running'})):
            with self.assertRaises(Halt):apply_formation(r,'guild_war')
        self.assertEqual(calls,[('close',None)])
    def test_invalid_selection_rejected(self):
        r,calls=self.runner(9)
        with self.assertRaises(Halt):apply_formation(r,'guild_war')
        self.assertFalse(calls)
