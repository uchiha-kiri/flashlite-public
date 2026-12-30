"""Per-account, explicit game cooldowns retried after a later scheduled market."""
import json
from datetime import datetime
from pathlib import Path
from engine import Halt, save_json
from market_potions import now_beijing

RETRY_TASKS = frozenset(['online_rewards','activity_rewards','hub_plenty'] + ['resource_' + name for name in
                        ('ninja', 'beast', 'scroll', 'cave', 'mine', 'forge')])

class MarketRetry:
    def __init__(self, profile, now=now_beijing):
        self.path = Path(profile) / 'automation' / 'market-retry.json'
        self.now = now
        self.pending = {}
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text('utf8'))
                if data['version'] != 1 or not isinstance(data['pending'], dict):
                    raise ValueError('format')
                for key, item in data['pending'].items():
                    if key not in RETRY_TASKS: continue
                    if datetime.fromisoformat(item['after']).tzinfo is None:
                        raise ValueError('timezone')
                    self.pending[key] = item
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
                raise Halt('日常待重试记录无法读取，未自动重发操作', 'market_retry_record', str(e)) from e

    def save(self):
        save_json(self.path, dict(version=1, pending=self.pending))

    def clear(self, key):
        # Consume before sending: an unknown result must not retain an old retry.
        if key in self.pending:
            del self.pending[key]
            self.save()

    def defer(self, key, reason):
        if key not in RETRY_TASKS: raise ValueError('Unsupported retry task')
        self.pending[key] = dict(after=self.now().isoformat(), reason=str(reason))
        self.save()

    def claim(self, trigger):
        if not isinstance(trigger, dict) or not trigger.get('key'): return []
        try:
            at = datetime.fromisoformat(trigger['at'])
            if at.tzinfo is None or at > self.now(): return []
        except (ValueError, TypeError, KeyError): return []
        keys = [key for key, item in self.pending.items()
                if at > datetime.fromisoformat(item['after']) and item.get('slot') != trigger['key']]
        # Reserve this slot; consume each task only when it actually starts.
        # If F8 interrupts an earlier task, later unstarted ones remain pending.
        if keys:
            for key in keys: self.pending[key]['slot'] = trigger['key']
            self.save()
        return keys
