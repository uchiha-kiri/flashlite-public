import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/automation'))
from task_status import daily_step_text


class SealedStatusTests(unittest.TestCase):
    def test_route_target_and_priority_reach_account_log(self):
        for message in ('巡查刷新地点：死亡森林（已查 1 张地图）', '巡查刷新地点：木叶训练场（已查 2 张地图）'):
            self.assertEqual(daily_step_text(dict(task='sealed', phase='sealed_route', lastAction=message, blockedBy='waiting_sealed_route')), message)

    def test_daily_cap_message_kept(self):
        self.assertEqual(daily_step_text(dict(task='sealed', phase='done', done=True, message='今日奖励已达上限')), '今日奖励已达上限')


if __name__ == '__main__':
    unittest.main()
