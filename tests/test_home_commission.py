import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/automation'))
from home_commission import RewardPass
from engine import NeedUser
from workflows import run_ninja_exam


def inventory(*items, inbox=False, remaining=1, replies=0):
    return dict(offers=list(items), inbox=inbox, remaining=remaining, rewardReplies=replies)


class CommissionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.profile = Path(folder.name)
        self.clock = patch('home_commission.now_beijing').start()
        self.addCleanup(patch.stopall)
        self.clock.return_value = datetime(2026, 11, 12, 4, 58)

    def test_newly_completed_and_incoming_rewards_before_assignment(self):
        run = RewardPass(self.profile)
        self.assertEqual(run.next_action(inventory('0:14', inbox=True)), '2:0:14')
        self.assertEqual(run.next_action(inventory('2:32', inbox=True, replies=1)), '2:2:32')
        self.assertEqual(run.next_action(inventory(inbox=True, replies=2)), '3')
        self.assertEqual(run.next_action(inventory(replies=3)), '0')
        self.assertEqual(RewardPass(self.profile).next_action(inventory('1:45', inbox=True)), '2:1:45')

    def test_old_empty_daily_snapshot_cannot_hide_new_rewards(self):
        from engine import save_json
        run = RewardPass(self.profile)
        save_json(run.path, dict(day=run.day, remaining=[], pending=None))
        self.assertEqual(run.next_action(inventory(inbox=True)), '3')

    def test_accepted_claim_with_stale_list_is_not_resubmitted(self):
        run = RewardPass(self.profile)
        self.assertEqual(run.next_action(inventory('0:14')), '2:0:14')
        self.assertEqual(run.next_action(inventory('0:14', replies=1)), '4')
        run.recheck_until=0
        with self.assertRaises(NeedUser):
            run.next_action(inventory('0:14', replies=1))
        self.assertEqual(run.next_action(inventory(replies=1)), '0')

    def test_restart_after_uncertain_reply(self):
        first = inventory('1:99')
        self.assertEqual(RewardPass(self.profile).next_action(first), '2:1:99')
        resumed=RewardPass(self.profile)
        self.assertEqual(resumed.next_action(first),'4')
        resumed.recheck_until=0
        with self.assertRaises(NeedUser):
            resumed.next_action(first)
        self.assertEqual(RewardPass(self.profile).next_action(inventory()), '0')

    def test_reset_per_account_at_five(self):
        old = RewardPass(self.profile)
        self.assertEqual(old.next_action(inventory()), '0')
        self.assertEqual(RewardPass(self.profile / 'other').next_action(inventory(inbox=True)), '3')
        self.clock.return_value = datetime(2026, 11, 12, 5, 0)
        with self.assertRaises(NeedUser):
            old.next_action(inventory(inbox=True))
        self.assertEqual(RewardPass(self.profile).next_action(inventory(inbox=True)), '3')

    def test_exam_preparation_is_skipped_when_collecting_existing_sweep(self):
        runner = SimpleNamespace(config={}, log=lambda note: None)
        with patch('workflows.run_native_daily', return_value='完成') as send:
            run_ninja_exam(runner)
            self.assertEqual([c.args[1] for c in send.call_args_list], ['awake_materials', 'exam'])
            send.reset_mock()
            runner.config['_exam_sweep_resume'] = True
            run_ninja_exam(runner)
            self.assertEqual([c.args[1] for c in send.call_args_list], ['exam'])

