from pathlib import Path
import json
import time
from engine import Halt, save_json
from team_return import role


def marker(profile):
    return Path(profile) / 'automation' / 'guild-beast-return.json'


def remember(profile, info, team_id, allowed):
    path = marker(profile)
    record = dict(role=list(role(info)), team=team_id, members=sorted(map(list, allowed)))
    if path.exists():
        old = json.loads(path.read_text('utf8'))
        if old == record:
            return
        if not team_id or old != dict(record, team=None):
            raise Halt('通灵抓捕还有未确认的离队记录', 'beast_return_pending')
    save_json(path, record)


def verify(info, record):
    if list(role(info)) != record['role']:
        raise Halt('通灵待退队角色不一致', 'beast_return_role')
    if not info['joined']:
        return
    members = [list(role(m)) for m in info['members']]
    creating = record['team'] is None and info.get('captain') and members == [record['role']]
    if (not creating and info['id'] != record['team'] or record['role'] not in members or
            any(m not in record['members'] for m in members)):
        raise Halt('队伍已变化，未操作其他队伍', 'beast_return_other_party')


def clear(profile, info):
    path = marker(profile)
    if not path.exists():
        return
    verify(info, json.loads(path.read_text('utf8')))
    if info['joined'] or info['fighting']:
        raise Halt('通灵离队未确认', 'beast_return_pending')
    path.unlink()


def reload_stuck(runner, bridge):
    runner.check()
    runner.log('通灵结算未释放，刷新本账号原区服，保留待退队记录')
    # Operation 83 refreshes this account only and has a host-side 180 s cooldown.
    reply = bridge.request('daily_survival_reload',runner.check)
    if reply.get('code') != 'ok':
        raise Halt('通灵刷新未确认：'+str(reply.get('code')), 'beast_return_pending')
    raise Halt('通灵结算卡住，等待本账号重新上线后复核离队','target_reconnecting')


def recover(runner, profile):
    path = marker(profile)
    if not path.exists():
        return
    from group_tasks import GroupTasks
    from task_preparation import finish_task
    record = json.loads(path.read_text('utf8'))
    group = GroupTasks(())
    bridge = group.bridge(runner)
    try:
        def status():
            info = group.request(bridge,runner,'0')['info']
            verify(info,record)
            return info
        runner.report_step('恢复通灵抓捕：核对战斗、奖励和原队伍')
        info = status()
        deadline = time.monotonic()+runner.config.get('battle_timeout',600)
        while info['fighting']:
            if time.monotonic() >= deadline:
                reload_stuck(runner,bridge)
            runner.wait(1)
            info = status()
        try:
            finish_task(runner,'guild_beast')
        except Halt as error:
            if error.code=='task_cleanup_timeout':
                reload_stuck(runner,bridge)
            raise
        info = status()
        if info['fighting']:
            raise Halt('通灵战斗尚未结束', 'beast_return_pending')
        if info['joined']:
            group.action(bridge,runner,'4:'+info['id'])
            group.wait_info(bridge,runner,lambda x:not x['joined'],'通灵退队未确认')
        clear(profile,status())
        runner.log('通灵抓捕已确认离场、退队')
    finally:
        bridge.close()
