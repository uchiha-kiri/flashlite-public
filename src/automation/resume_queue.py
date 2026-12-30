"""Explicit manual-round checkpoints; never infer completion from log text."""
import copy
import json
import uuid
from pathlib import Path
from engine import Halt, save_json
from market_potions import now_beijing
from daily_native import RETIRED_TASKS


def stamp():
    return now_beijing().isoformat()


def load(path):
    try:
        return json.loads(Path(path).read_text('utf8'))
    except (OSError, ValueError) as e:
        raise Halt('没有可用的继续记录；请先使用本版本开始一轮任务', 'resume_missing') from e


def discard_retired(data):
    if isinstance(data,dict) and isinstance(data.get('queue'),list):
        data['queue']=[key for key in data['queue'] if key not in RETIRED_TASKS]
        if data.get('current') in RETIRED_TASKS:data['current']=None
        if isinstance(data.get('states'),dict):
            for key in RETIRED_TASKS:data['states'].pop(key,None)
    return data


def read_round(directory):
    data = discard_retired(load(Path(directory)/'continue-round.json'))
    from workflows import TASKS
    if (not isinstance(data, dict) or data.get('version') != 1 or
            not isinstance(data.get('id'), str) or not isinstance(data.get('accounts'), list) or
            not data['accounts'] or not isinstance(data.get('queue'), list) or
            not data['queue'] or any(not isinstance(k,str) or k not in TASKS for k in data['queue']) or
            type(data.get('batch')) is not bool or type(data.get('parallel')) is not bool or
            data.get('group') not in ('daily','activities','resources') or
            not isinstance(data.get('main_path'),str) or
            any(not isinstance(a,dict) or not isinstance(a.get('path'),str) or
                not isinstance(a.get('id'),str) or type(a.get('group')) is not int
                for a in data['accounts'])):
        raise Halt('继续记录格式不完整，请开始新一轮任务', 'resume_invalid')
    if data.get('day') != str(now_beijing().date()):
        raise Halt('上次任务不是今天的；请开始新一轮，重新检查今日任务', 'resume_expired')
    return data


def new_round(config, group, batch, parallel, main):
    from workflows import TASKS
    return dict(version=1, id=uuid.uuid4().hex, day=str(now_beijing().date()),
                group=group, batch=batch, parallel=parallel, main_path=str(main),
                queue=[k for k in TASKS if config['tasks'].get(k, {}).get('enabled')])


class Checkpoint:
    def __init__(self, profile, round_info):
        self.path = Path(profile)/'automation/continue-state.json'
        self.data = discard_retired(load(self.path))
        if (not isinstance(self.data, dict) or self.data.get('id') != round_info['id'] or
                self.data.get('profile') != str(Path(profile)) or
                self.data.get('queue') != round_info['queue'] or
                not isinstance(self.data.get('states'), dict)):
            raise Halt('该账号的继续记录已变更，未混用其他轮次', 'resume_changed')

    def remaining(self):
        return [k for k in self.data['queue'] if self.data['states'].get(k, {}).get('status') != 'completed']

    def mark(self, key, status, message=''):
        if key not in self.data['queue']:
            return  # Scheduled follow-ups are not part of this manual round.
        self.data['current'] = key
        self.data['updated'] = stamp()
        self.data['states'][key] = dict(status=status, message=str(message), at=self.data['updated'])
        save_json(self.path, self.data)


def prepare_accounts(config, accounts):
    """Snapshot the entire round before any account acts, including queued accounts."""
    meta = config.get('_checkpoint')
    if not meta:
        return list(accounts), None, None
    accounts = list(accounts)
    continuing = config.get('_continue', False)
    if not continuing:
        meta['accounts'] = [dict(id=a.id, path=str(Path(a.path)), name=a.name, group=i//3)
                            for i, a in enumerate(accounts)]
        for a in accounts:
            save_json(Path(a.path)/'automation/continue-state.json',
                      dict(version=1, id=meta['id'], profile=str(Path(a.path)), day=meta['day'],
                           queue=meta['queue'], states={}, current=None, updated=stamp()))
        # A copy on every participant lets the user resume from any of its tabs.
        for a in accounts:
            save_json(Path(a.path)/'automation/continue-round.json', meta)
    by_path = {str(Path(a.path)): a for a in accounts}
    selected = [by_path[r['path']] for r in meta['accounts'] if r['path'] in by_path]
    remaining={}
    for a in selected:
        checkpoint=Checkpoint(a.path,meta)
        if config.get('_manual_daily'):
            from task_board import scheduled_daily_receipts
            receipts=scheduled_daily_receipts(a.path,checkpoint.remaining(),now_beijing())
            for key,r in receipts.items():
                checkpoint.data['states'][key]=dict(status='completed',at=stamp(),source='timetable',
                    message='本轮复用课程表记录：'+r.get('message','本时段已检查'))
            if receipts:save_json(checkpoint.path,checkpoint.data)
        remaining[a.id]=set(checkpoint.remaining())
    group_ids = {by_path[r['path']].id: r['group'] for r in meta['accounts'] if r['path'] in by_path}
    if continuing and not any(remaining.values()):
        raise Halt('已打开的原参与账号没有待继续任务；已完成的不会重跑', 'resume_complete')
    return selected, remaining, group_ids


def configure_runner(runner):
    meta = runner.config.get('_checkpoint')
    if meta:
        runner.checkpoint = Checkpoint(runner.backend.shared.read().path, meta)


def without_checkpoint(config):
    config = copy.deepcopy(config)
    config.pop('_checkpoint', None)
    config.pop('_continue', None)
    return config
