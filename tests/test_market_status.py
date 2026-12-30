import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/automation'))
from task_status import daily_step_text


class MarketStatusTests(unittest.TestCase):
    def test_item_skip_reason_reaches_account_log(self):
        message = '跳过 烤肉 ×5（货位 0）：铜币不足：需要 100000，现有 50000'
        self.assertEqual(daily_step_text(dict(task='market', phase='market_ready', lastAction=message)), message)

    def test_pending_purchase_identifies_item(self):
        text = daily_step_text(dict(task='market', phase='market_reply', blockedBy='waiting_market_receipt:0:烤肉；已提交，等待售完回执，未重复购买'))
        self.assertIn('烤肉', text)
        self.assertIn('未重复购买', text)

    def test_completed_summary_preserved(self):
        self.assertEqual(daily_step_text(dict(task='market', done=True, message='完成')), '完成')


if __name__ == '__main__':
    unittest.main()
