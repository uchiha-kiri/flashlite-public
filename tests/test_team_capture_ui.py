"""Exercise the actual assistant buttons with an isolated game channel."""
import json
import sys
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/automation'))
from app import App


class TeamCaptureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        profile = Path(temp.name) / 'profiles' / ('1' * 32)
        profile.mkdir(parents=True)
        self.ctx = SimpleNamespace(path=str(profile), name='fixture', owner=0, target=1, revision=1)
        shared = SimpleNamespace(name='Local\\MissingTeamCaptureFixture', read=lambda: self.ctx, close=lambda: None)
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = App(self.root, shared)
        self.addCleanup(self.remove_handlers)
        self.backend = patch('winbridge.Backend').start()
        self.backend.return_value.context = self.ctx
        self.bridge = patch('native_bridge.NativeBridge').start().return_value
        self.addCleanup(patch.stopall)
        self.team = [dict(sequence=i, location=i, name=str(i)) for i in range(4)]

    def remove_handlers(self):
        for token in self.root.tk.call('after', 'info'):
            self.root.after_cancel(token)
        self.root.update_idletasks()
        for handler in list(self.app.logger.handlers):
            handler.close()
            self.app.logger.removeHandler(handler)
        self.app.quick_activity.close()
        self.app.monitor_status.close()

    def wait_read(self, panel):
        deadline = time.monotonic() + 3
        while panel.reading and time.monotonic() < deadline:
            self.root.update()
            time.sleep(.01)
        self.assertFalse(self.app.busy())
        self.assertFalse(self.app.start_button.instate(['disabled']))
        self.assertTrue(self.app.pause_button.instate(['disabled']))

    def test_first_operation_reads_and_saves_each_mode(self):
        self.bridge.request.return_value = dict(code='ok', team=self.team)
        for mode in ('arena', 'worship', 'worship_field'):
            with self.subTest(mode=mode):
                panel = getattr(self.app, mode + '_teams')
                panel.capture(1)
                self.wait_read(panel)
                saved = json.loads((self.app.data / 'settings.json').read_text('utf-8'))
                slots=[None,self.team] if mode=='arena' else [None,self.team,None]
                self.assertEqual(saved[mode + '_teams'], dict(selected=1, teams=slots))
                self.assertEqual(self.bridge.request.call_args.args[0], 'daily_' + mode + '_roster')

    def test_read_error_and_close_error_unlock_and_allow_retry(self):
        panel = self.app.arena_teams
        for reply, cleanup_error in ((dict(code='reply_timeout', message='读取超时'), None),
                                     (dict(code='ok', team=self.team), RuntimeError('关闭通道失败'))):
            self.bridge.request.return_value = reply
            self.bridge.close.side_effect = cleanup_error
            panel.capture(0)
            self.wait_read(panel)
            self.assertIsNone(panel.teams[0])
        self.bridge.close.side_effect = None
        panel.capture(0)
        self.wait_read(panel)
        self.assertEqual(panel.teams[0], self.team)

    def test_launch_failure_unlocks(self):
        with patch('worship_teams.threading.Thread.start', side_effect=RuntimeError('无法启动线程')):
            self.app.arena_teams.capture(0)
        self.wait_read(self.app.arena_teams)
        self.bridge.request.assert_not_called()

    def test_cancel_keeps_previous_roster_and_disables_stale_daily_pause(self):
        panel = self.app.worship_teams
        panel.teams[0] = self.team
        self.app.active_config = {'_manual_daily': True}
        self.bridge.request.return_value = dict(code='ok', team=list(reversed(self.team)))
        with patch('worship_teams.messagebox.askyesno', return_value=True):
            panel.capture(0)
        self.assertTrue(self.app.pause_button.instate(['disabled']))
        self.app.request_stop()
        self.wait_read(panel)
        self.assertEqual(panel.teams[0], self.team)
        self.assertIn('已停止读取阵容', self.app.status.get())


def tearDownModule():
    # Release Tcl cycles on the owning thread before later thread-pool tests.
    import gc
    gc.collect()

