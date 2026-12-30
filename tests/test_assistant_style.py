"""Exercise live Tk theme transitions offline, with a disposable appearance file."""
import os
import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/automation'))
from app import App
from theme_store import read_theme, write_theme


@unittest.skipUnless(sys.platform == "win32", "Windows desktop widgets")
class AssistantAppearanceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="assistant-appearance-")
        self.addCleanup(temp.cleanup)
        for variant in (patch.dict(os.environ, LOCALAPPDATA=temp.name),
                        patch("app.App.poll"), patch("timetable_ui.Timetable.tick")):
            variant.start()
            self.addCleanup(variant.stop)
        profile = Path(temp.name) / "profiles" / ("1" * 32)
        profile.mkdir(parents=True)
        ctx = SimpleNamespace(path=str(profile), name="示例账号", owner=0, target=1, allowed=1, revision=1)
        shared = SimpleNamespace(name="Local\\MissingAppearanceFixture", read=lambda: ctx, close=lambda: None)
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = App(self.root, shared)
        self.addCleanup(self.release)
        self.app.load_profile(ctx)
        self.root.update_idletasks()

    def release(self):
        for token in self.root.tk.call("after", "info"):
            self.root.after_cancel(token)
        for handler in list(self.app.logger.handlers):
            handler.close()
            self.app.logger.removeHandler(handler)
        self.app.quick_activity.close()
        self.app.monitor_status.close()

    def test_theme_switch_keeps_running_job_editor_and_view(self):
        a = self.app
        self.assertEqual(read_theme(), "leaf")
        self.assertEqual(a.book.tab(2, "text"), "队伍设置")
        a.book.select(2)
        a.group_formations["guild_war"].set("小队4")
        plan, tabs, editor = a.timetable.plan, a.book.tabs(), a.shop_settings
        a.running = True
        a.active_config = {"_manual_daily": True}
        a.set_running(True)
        with patch.object(a, "request_stop") as stop, patch.object(a, "start") as start:
            for name in ("simple", "classic", "leaf", "classic"):
                a.shell.choose(name)
                self.root.update_idletasks()
                self.assertEqual(read_theme(), name)
                self.assertEqual(a.theme_name, name)
                self.assertEqual(a.timetable.visual.theme, name)
                self.assertIs(a.timetable.plan, plan)
                self.assertIs(a.shop_settings, editor)
                self.assertEqual(a.book.tabs(), tabs)
                self.assertEqual(a.book.select(), tabs[2])
                self.assertEqual(a.group_formations["guild_war"].get(), "小队4")
                self.assertTrue(a.start_button.instate(["disabled"]))
                self.assertTrue(a.stop_button.instate(["!disabled"]))
                self.assertTrue(a.pause_button.instate(["!disabled"]))
                self.assertFalse(self.root.winfo_viewable())
            start.assert_not_called()
            stop.assert_not_called()

    def test_external_preference_and_narrow_layout(self):
        shell = self.app.shell
        px = shell.px
        for name in ("classic", "simple", "leaf"):
            self.assertTrue(write_theme(name))
            shell.check_theme()
            self.assertEqual(self.app.theme_name, name)
            for width in (855, 1200, 855):
                shell.arrange(px(width), px(680), force=True)
                self.root.update_idletasks()
                self.assertEqual(shell.side, name != "simple" and width == 1200)
                self.assertLessEqual(shell.top.winfo_reqwidth(), px(width))
                self.assertEqual(int(shell.rail.grid_info()["row"]), int(shell.side))
                self.assertEqual(len(self.app.book.tabs()), 7)


def tearDownModule():
    # Dispose Tk callbacks before later tests start worker threads.
    import gc
    gc.collect()


if __name__ == "__main__":
    unittest.main()
