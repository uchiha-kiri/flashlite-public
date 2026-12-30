"""Both processes share theme names, not account settings."""
import os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/automation'))
import theme_store as store


class ThemeStorageTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        env=patch.dict(os.environ,LOCALAPPDATA=str(self.root))
        env.start()
        self.addCleanup(env.stop)
        self.path=self.root/'FlashLite64Trial'/'ui-theme.txt'

    def test_no_write_on_fallback_or_invalid_input(self):
        self.assertEqual(store.read_theme(),'leaf')
        self.assertFalse(store.write_theme('../classic'))
        self.assertFalse(self.path.exists())
        self.path.parent.mkdir()
        for bad in (b'child',b'classic\0x',b'simple\nleaf',b'\xff',b'leaf'+b' '*500):
            self.path.write_bytes(bad)
            self.assertEqual(store.read_theme(),'leaf')
            self.assertEqual(self.path.read_bytes(),bad)

    def test_change_is_global_and_does_not_touch_user_data(self):
        for theme in ('classic','simple','leaf'):
            self.assertTrue(store.write_theme(theme))
            self.assertEqual(store.read_theme(),theme)
            self.assertEqual([self.path],list(self.path.parent.iterdir()))

    def test_failed_replace_keeps_selection_and_cleans_up(self):
        self.assertTrue(store.write_theme('simple'))
        with patch.object(store.os,'replace',side_effect=OSError('refused')):
            self.assertFalse(store.write_theme('classic'))
        self.assertEqual('simple',store.read_theme())
        self.assertEqual([self.path],list(self.path.parent.iterdir()))

    def test_consistent_names_across_home_native_and_helper(self):
        header=(ROOT/'src/ui_theme.h').read_text('utf-8-sig')
        page=(ROOT/'assets/start.html').read_text('utf-8-sig')
        source=(ROOT/'src/main.c').read_text('utf-8-sig')
        self.assertIn(','.join('"'+t+'"' for t in store.THEMES),header)
        for key in store.THEMES:
            self.assertIn('name="palette" value="'+key+'"',page)
            self.assertIn('#theme-'+key,source)
            self.assertIn(store.NAMES[key],page)
        self.assertIn('!gesture||!is_main_browser(browser)||!home_frame(frame)',source)
        self.assertIn('document.getElementById(\'account-name\').textContent=alias',page)
        self.assertIn('open-panel',page)
        self.assertNotIn('innerHTML',page)


if __name__=='__main__':unittest.main()
