"""Smoke checks for the offline management screen, not a game window."""
import unittest,sys,tkinter as tk,tempfile,time
from tkinter import ttk
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/automation'))
import module_manager_ui as ui

def widgets(w):
    for c in w.winfo_children():
        yield c
        yield from widgets(c)

class PanelTests(unittest.TestCase):
    def test_report_and_button(self):
        root=tk.Tk();root.withdraw();self.addCleanup(root.destroy)
        path=ROOT/'assets/native-daily/compatibility.json'
        w=ui.open_manager(root,path);w.withdraw()
        tree=next(c for c in widgets(w) if isinstance(c,ttk.Treeview))
        self.assertEqual(set(tree.get_children()),{r['module'] for r in ui.read(path)['modules']})
        self.assertIn('DungeonPlugin',tree.get_children())
        self.assertEqual(tree.set('DungeonPlugin','status'),'已验证')
        button=next(c for c in widgets(w) if isinstance(c,ttk.Button) and c.cget('text')=='检查更新')
        with patch.object(ui,'check',return_value={'message':'offline-only'}) as check:
            button.invoke()
            end=time.monotonic()+3
            while button.instate(['disabled']) and time.monotonic()<end:
                root.update();time.sleep(.01)
            check.assert_called_once_with(ROOT,force=True,bundle=None)
            self.assertFalse(button.instate(['disabled']))
        w.destroy()

    def test_archive_junction_escape(self):
        import _winapi
        from local_asset_index import _reparse
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            destination=root/'outside'
            destination.mkdir()
            alias=root/'junction'
            _winapi.CreateJunction(str(destination),str(alias))
            self.assertTrue(_reparse(alias.lstat()))
            self.assertEqual(alias.resolve(),destination.resolve())

def tearDownModule():
    # Release Tcl cycles on the owning thread before later thread-pool tests.
    import gc
    gc.collect()

if __name__=='__main__':unittest.main()
