"""Historical per-account receipts, never an eligibility or queue-skip decision."""
from __future__ import annotations
from datetime import datetime
import json
from pathlib import Path
import re
from engine import save_json
from market_potions import BEIJING, now_beijing

# Other tasks can be intentionally partial or merely report a click. Only
# quiz currently proves its final reward/exit sequence before returning.
VERIFIED = {'quiz': '已点击领取并退出'}
SKIPPED = '今日已完成，已跳过'


class DailyProgress:
    def __init__(self, directory, log=lambda message: None, now=now_beijing):
        self.directory = Path(directory)
        self.path = self.directory / 'daily-progress.json'
        self.log, self.now = log, now
        self.records = {}
        exists = self.path.exists()
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            if data.get('version') == 1 and isinstance(data.get('records'), dict):
                self.records = data['records']
        except (OSError, ValueError, AttributeError):
            pass
        if not exists:
            self._import_quiz_receipt()

    def stamp(self):
        return self.now().astimezone(BEIJING)

    def completed_today(self, key):
        record = self.records.get(key)
        if key not in VERIFIED or not isinstance(record, dict):
            return False
        try:
            start = datetime.fromisoformat(record['started_at']).astimezone(BEIJING)
            end = datetime.fromisoformat(record['completed_at']).astimezone(BEIJING)
            today = self.stamp().date()
            return (record.get('result') == VERIFIED[key] and start.date() == end.date() == today
                    and start <= end <= self.stamp())
        except (KeyError, TypeError, ValueError):
            return False

    def complete(self, key, result, started):
        if key == 'quiz' and result == '忍者测验奖励已领取，已退出测验':
            result = VERIFIED['quiz']
        if key not in VERIFIED or result != VERIFIED[key]:
            return
        self.records[key] = {'result': result, 'started_at': started.isoformat(),
                             'completed_at': self.stamp().isoformat()}
        self._save()

    def _save(self):
        try:
            save_json(self.path, {'version': 1, 'records': self.records})
        except OSError as error:
            # Don't turn a successfully finished game task into queue failure.
            self.log('历史完成记录未能保存；不影响重新读取游戏状态：' + str(error))

    def _import_quiz_receipt(self):
        # Older last-run.json is overwritten on every attempt. Recover only
        # this profile's exact, verified success log, never a missing entry,
        # an attempted click, a diagnostic summary, or a generic "完成".
        pattern = re.compile(r'^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d{3} 已点击领取并退出：忍者测验$')
        latest = None
        for suffix in ('', '.1', '.2', '.3'):
            try:
                with (self.directory / ('automation.log' + suffix)).open('rb') as stream:
                    stream.seek(0, 2)
                    stream.seek(max(0, stream.tell() - 2 * 1024 * 1024))
                    lines = stream.read().decode('utf-8', errors='replace').splitlines()
            except OSError:
                continue
            for line in lines:
                match = pattern.fullmatch(line)
                if not match:
                    continue
                try:
                    # Legacy logs use the machine's local timezone.
                    at = datetime.strptime(match[1], '%Y-%m-%d %H:%M:%S').astimezone(BEIJING)
                except ValueError:
                    continue
                if at.date() == self.stamp().date() and at <= self.stamp() and (latest is None or at > latest):
                    latest = at
        if latest is not None:
            self.records['quiz'] = {'result': VERIFIED['quiz'], 'started_at': latest.isoformat(),
                                    'completed_at': latest.isoformat(), 'source': 'verified_legacy_log'}
            self.log('已从本账号日志恢复忍者测验历史记录（不用于跳过任务）')
        self._save()
