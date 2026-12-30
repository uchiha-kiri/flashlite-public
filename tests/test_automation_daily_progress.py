"""Queue restart/calendar/account isolation; no live game input."""
from datetime import datetime, timedelta
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/automation'))
from daily_progress import DailyProgress, VERIFIED, SKIPPED
from engine import Runner, Halt
from market_potions import BEIJING
from workflows import TASKS, default_config


class DailyProgressTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.clock = [datetime(2026, 10, 29, 22, 50, tzinfo=BEIJING)]

    def ledger(self, folder=None):
        return DailyProgress(folder or self.path, now=lambda: self.clock[0])

    def runner(self, ledger, config=None):
        states = []
        r = Runner(SimpleNamespace(validate=lambda: None), None, config or default_config(),
                   lambda message: None, lambda *args: states.append(args), daily_progress=ledger)
        r.wait = lambda seconds: r.check()
        return r, states

    def test_restart_after_later_failure_rechecks_quiz_and_continues(self):
        calls = []
        def quiz(r):
            calls.append('quiz'); return VERIFIED['quiz']
        def fail(r):
            calls.append('wanted'); raise Halt('blocked')
        def later(r): calls.append('later')
        tasks = dict(quiz=('quiz', quiz), wanted=('wanted', fail),
                     later=('later', later))
        selected = {key: {'enabled': True, 'count': 1} for key in tasks}
        r, _ = self.runner(self.ledger())
        with patch.dict(TASKS, tasks, clear=True), self.assertRaises(Halt): r.run(selected)
        self.assertEqual(calls, ['quiz', 'wanted'])
        tasks['wanted'] = ('wanted', lambda r: calls.append('wanted'))
        r, states = self.runner(self.ledger())
        with patch.dict(TASKS, tasks, clear=True): r.run(selected)
        self.assertEqual(calls, ['quiz', 'wanted', 'quiz', 'wanted', 'later'])
        self.assertNotIn(('quiz', SKIPPED), states)

    def test_failed_or_partial_task_does_not_write_success(self):
        ledger = self.ledger()
        for result in (None, '完成', '已点击领取', '已跳过（未见确认）'):
            ledger.complete('quiz', result, ledger.stamp())
            self.assertFalse(self.ledger().completed_today('quiz'))
        def fail(r): raise Halt('quiz_finish_pending')
        r, _ = self.runner(ledger)
        with patch.dict(TASKS, {'quiz': ('quiz', fail)}), self.assertRaises(Halt):
            r.run({'quiz': {'enabled': True, 'count': 10}})
        self.assertFalse(self.ledger().completed_today('quiz'))

    def test_account_and_calendar_isolation(self):
        ledger = self.ledger(); ledger.complete('quiz', VERIFIED['quiz'], ledger.stamp())
        self.assertTrue(self.ledger().completed_today('quiz'))
        self.assertFalse(self.ledger(self.path / 'another-account').completed_today('quiz'))
        self.clock[0] += timedelta(days=1)
        self.assertFalse(self.ledger().completed_today('quiz'))
        self.clock[0] -= timedelta(days=2)
        self.assertFalse(self.ledger().completed_today('quiz'))

    def test_run_across_midnight_does_not_skip_new_day(self):
        ledger = self.ledger(); start = ledger.stamp()
        self.clock[0] += timedelta(days=1)
        ledger.complete('quiz', VERIFIED['quiz'], start)
        self.assertFalse(self.ledger().completed_today('quiz'))

    def test_exact_legacy_success_recovers_after_last_run_overwritten(self):
        success = self.clock[0].astimezone().strftime('%Y-%m-%d %H:%M:%S')
        (self.path / 'automation.log.1').write_text(success + ',100 已点击领取并退出：忍者测验\n', encoding='utf-8')
        (self.path / 'last-run.json').write_text('{"tasks":{"quiz":"已停止／待检查"}}', encoding='utf-8')
        ledger = self.ledger()
        self.assertTrue(ledger.completed_today('quiz'))
        (self.path / 'automation.log.1').unlink()
        self.assertTrue(self.ledger().completed_today('quiz'))

    def test_missing_entry_or_claim_attempt_is_not_legacy_success(self):
        day = self.clock[0].astimezone().strftime('%Y-%m-%d %H:%M:%S')
        old = (self.clock[0] - timedelta(days=1)).astimezone().strftime('%Y-%m-%d %H:%M:%S')
        lines = [day + ',100 点击 忍者测验 · 领取奖励 (940,694)', day + ',200 完成：忍者测验',
                 day + ',300 未识别到忍者测验', old + ',100 已点击领取并退出：忍者测验']
        (self.path / 'automation.log').write_text('\n'.join(lines), encoding='utf-8')
        self.assertFalse(self.ledger().completed_today('quiz'))

    def test_legacy_skip_option_still_queries_game_and_stop_prevents_actions(self):
        ledger = self.ledger(); ledger.complete('quiz', VERIFIED['quiz'], ledger.stamp())
        config = default_config(); config['skip_completed_daily'] = True
        r, _ = self.runner(ledger, config); calls = []
        with patch.dict(TASKS, {'quiz': ('quiz', lambda r: calls.append('quiz'))}):
            r.run({'quiz': {'enabled': True, 'count': 10}})
        self.assertEqual(calls, ['quiz'])
        r, states = self.runner(ledger); r.stop.set()
        with self.assertRaises(Halt): r.run({'quiz': {'enabled': True, 'count': 10}})
        self.assertNotIn(('quiz', SKIPPED), states)

    def test_corrupted_state_does_not_skip_or_crash(self):
        for value in ('not json', '[]', '{"version":1,"records":{"quiz":false}}'):
            (self.path / 'daily-progress.json').write_text(value, encoding='utf-8')
            self.assertFalse(self.ledger().completed_today('quiz'))


if __name__ == '__main__': unittest.main(verbosity=2)
