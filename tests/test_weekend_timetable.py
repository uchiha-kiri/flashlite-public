import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/automation'))
from market_potions import now_beijing
from timetable import Plan
from timetable_ui import Timetable


class WeekendTimetableTests(unittest.TestCase):
    def test_bulk_selection_preserves_running_receipts(self):
        rows=[dict(id='a', enabled=False, available=True),dict(id='b', enabled=False, available=False)]
        table=Timetable.__new__(Timetable)
        table.enabled=Mock()
        table.enabled.get.return_value=False
        table.plan=Plan(rows, now_beijing())
        table.plan.records=[dict(status='running'),dict(status='queued')]
        table.merchant_watch={'black_market'}
        table.safe_save=Mock(return_value=True)
        table.render=Mock()
        table.select_all(True)
        self.assertEqual([row['enabled'] for row in rows],[True,False])
        table.select_all(False)
        self.assertFalse(table.merchant_watch)
        self.assertEqual(table.plan.records,[dict(status='running')])
        self.assertFalse(any(row['enabled'] for row in rows))

    def test_scroll_uses_only_confirmed_accounts_once(self):
        from datetime import datetime
        from unittest.mock import patch
        table=Timetable.__new__(Timetable)
        table.manual_keys=set()
        table.active=dict(key='slot1',row_id='weekend_dharma',until='2026-11-07T15:05:00+08:00')
        table.plan=SimpleNamespace(records=[],rows=[dict(id='weekend_dharma',enabled=True)])
        reports=[{'weekend_scroll_account':'profile2'},{'name':'other'}]
        with patch('timetable_ui.now_beijing',return_value=datetime.fromisoformat('2026-11-07T14:35:00+08:00')):
            table.queue_scroll(reports)
            table.queue_scroll(reports)
        self.assertEqual(len(table.plan.records),1)
        job=table.plan.records[0]
        self.assertEqual((job['task'],job['mode'],job['weekend_scroll_accounts']),('team','parallel',['profile2']))
