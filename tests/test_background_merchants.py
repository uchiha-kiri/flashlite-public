"""Native background validation and due-slot execution; no real game actions."""
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import ctypes, queue, sys, unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/automation'))
from winbridge import Backend
from engine import Halt
from market_potions import MarketPlan, BEIJING
import app


class BackgroundMerchantsTests(unittest.TestCase):
    def setUp(self):
        self.ctx = NS(owner=100, target=200, target_pid=123, revision=4,
                      path='test-account', allowed=1)
        self.backend = Backend(NS(read=lambda:self.ctx), {})
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        self.patch('IsWindow', return_value=1)
        self.patch('IsWindowEnabled', return_value=1)
        self.patch('GetAsyncKeyState', return_value=0)
        def pid(hwnd, out):
            ctypes.cast(out, ctypes.POINTER(ctypes.c_ulong))[0] = 123
        self.patch('GetWindowThreadProcessId', side_effect=pid)

    def patch(self, name, **kwargs):
        return self.stack.enter_context(patch('winbridge.U.'+name, **kwargs))

    def test_hidden_minimized_and_covered_native_contexts_remain_valid(self):
        for visible, minimized in ((0,0), (0,1), (1,1), (1,0)):
            with self.subTest(visible=visible, minimized=minimized), \
                 patch('winbridge.U.IsWindowVisible',return_value=visible), \
                 patch('winbridge.U.IsIconic',return_value=minimized), \
                 patch('winbridge.U.GetForegroundWindow',return_value=999):
                self.backend.validate()

    def test_background_does_not_bypass_disconnect_closed_window_or_modal(self):
        self.ctx.allowed=0
        with self.assertRaises(Halt):self.backend.validate()
        self.ctx.allowed=1
        with patch('winbridge.U.IsWindow',return_value=0), self.assertRaises(Halt):self.backend.validate()
        with patch('winbridge.U.IsWindowEnabled',return_value=0), self.assertRaises(Halt):self.backend.validate()

    def test_user_stop_and_manual_account_change_still_stop(self):
        with patch('winbridge.U.GetAsyncKeyState',return_value=0x8000), self.assertRaises(Halt) as caught:
            self.backend.validate()
        self.assertEqual(caught.exception.code,'cancelled')
        self.ctx=NS(**{**vars(self.ctx), 'path':'other-account', 'revision':5})
        with self.assertRaises(Halt) as caught:self.backend.validate()
        self.assertEqual(caught.exception.code,'context_changed')

    def test_hidden_idle_scheduler_starts_due_slot_once(self):
        a=app.App.__new__(app.App);a.profile=Path('test-account')
        a.market_plan=MarketPlan(datetime(2026,11,2,8,4,59,tzinfo=BEIJING));a.market_last_poll=0
        a.market_enabled=NS(get=lambda:True);a.market_state={'records':[],'handled':[]}
        a.pending_markets=queue.Queue();a.busy=lambda:False
        a.log=lambda s:None;a.save_market_state=lambda:None;a.render_market_plan=lambda n:None
        started=[]
        a.start=lambda **kw:started.append(kw['market_slot']) or True
        with patch('app.now_beijing',return_value=datetime(2026,11,2,8,5,tzinfo=BEIJING)), \
             patch('app.slot_expired',return_value=False), \
             patch('winbridge.U.IsWindowVisible',return_value=0), \
             patch('winbridge.U.IsIconic',return_value=1):
            a.market_tick(self.ctx)
            a.market_last_poll=0
            a.market_tick(self.ctx)
        self.assertEqual(len(started),1)
        self.assertEqual(started[0].merchant,'black_market')
        self.assertTrue(a.pending_markets.empty())


if __name__=='__main__':unittest.main()
