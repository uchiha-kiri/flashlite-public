"""Reconcile the live reward list before each commission assignment."""
import json
import time
from pathlib import Path
from completion_history import cycle_start
from engine import save_json, NeedUser
from market_potions import now_beijing


class RewardPass:
    def __init__(self, profile):
        self.path = Path(profile) / 'automation' / 'home-commission.json'
        self.day = cycle_start(now_beijing()).date().isoformat()
        self.ack_base = None
        self.recheck_until = time.monotonic()+8

    def next_action(self, info):
        if cycle_start(now_beijing()).date().isoformat() != self.day:
            raise NeedUser('受命所跨过凌晨5点，请重新读取今日委托', 'commission_day_changed')
        offers = {'2:' + slot for slot in info['offers']}
        if info['inbox']:
            offers.add('3')
        try:
            state = json.loads(self.path.read_text('utf8'))
        except FileNotFoundError:
            state = {}
        pending = state.get('pending') if state.get('day') == self.day else None
        if pending:
            action = pending['action']
            changed = action not in offers or (action == '3' and info['remaining'] < pending['before'])
            if not changed:
                acknowledged = self.ack_base is not None and info['rewardReplies'] > self.ack_base
                if time.monotonic()<self.recheck_until:
                    return '4'  # Refresh the game list without submitting another claim.
                reason = '领奖已受理，游戏列表尚未更新' if acknowledged else '上次委托领奖结果待确认'
                raise NeedUser(reason+'，保留记录供下次核对', 'commission_reward_uncertain')
            self.ack_base = None
        # Previous versions persisted a fixed daily snapshot in "remaining".
        # Only an unresolved submission needs to survive between visits.
        action = min(offers) if offers else '0'
        next_state = {'day': self.day, 'pending': None}
        if action != '0':
            next_state['pending'] = dict(action=action, before=info['remaining'])
            self.ack_base = info['rewardReplies']
            self.recheck_until = time.monotonic()+8
        if state != next_state:
            save_json(self.path, next_state)
        return action


def open_friend_keys(r, initial):
    from account_bridge import AccountBridge
    from parallel_tasks import Coordinator
    shared = r.backend.shared
    coordinator = getattr(shared, 'coordinator', None)
    route = None
    try:
        if coordinator:
            accounts = coordinator.snapshot()
        else:
            route = AccountBridge(shared, r.check, initial)
            accounts = route.snapshot()
            coordinator = Coordinator(shared, route, r.stop, r.check)
        keys = []
        for account in accounts:
            if not account.runnable or account.reconnecting or account.path == initial.path:
                continue
            backend = coordinator.backend(account, r.config)
            probe = backend.bridge_factory(backend)
            try:
                identity = probe.request('daily_commission_identity', r.check)
            finally:
                probe.close()
            if identity.get('code') == 'ok':
                keys.append(':'.join(str(int(identity[k])) for k in ('uin','role','server')))
            else:
                r.log('受命所未取得已打开账号角色：' + account.name + ' · ' + str(identity.get('code')))
        return keys
    finally:
        if route:
            route.close()

