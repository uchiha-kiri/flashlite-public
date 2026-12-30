"""Recover an interrupted local team dungeon before any new task changes the scene."""
import json
import time
from pathlib import Path
from engine import Halt, save_json


def role(info):
    return tuple(int(info[k]) for k in ('uin','role','server'))


def marker(profile):
    return Path(profile) / 'automation' / 'team-dungeon-return.json'


def remember(profile, info, team_id, allowed):
    path = marker(profile)
    record = dict(role=list(role(info)), team=team_id, members=sorted(map(list, allowed)))
    if path.exists():
        old = json.loads(path.read_text('utf8'))
        if old == record:return
        if (old['team']==record['team'] and old['role']==record['role'] and
                all(member in old['members'] for member in record['members'])):
            return
        if old != dict(record,team=None) or not team_id:
            raise Halt('上次组队副本尚未完成离队确认', 'team_return_pending')
    save_json(path, record)


def recover(runner, profile, bridge=None, retain=False):
    path = marker(profile)
    if not path.exists():
        return
    from group_tasks import GroupTasks
    from native_bridge import NativeBridge
    owned = bridge is None
    if owned:
        bridge = getattr(runner.backend,'bridge_factory',NativeBridge)(runner.backend)
    try:
        record = json.loads(path.read_text('utf8'))
        group = GroupTasks(())
        initial = group.request(bridge,runner,'0')['info']
        if list(role(initial)) != record['role']:
            raise Halt('当前角色与待退队记录不一致','team_return_role')
        runner.report_step('组队副本收尾：等待战斗、领取翻牌奖励并确认离队')
        deadline = time.monotonic() + runner.config.get('battle_timeout',600) + 30
        quiet = None
        sent = False
        saw_reward = False
        while time.monotonic() < deadline:
            runner.check()
            reply = bridge.request('daily_party',runner.check,payload='15')
            if reply.get('code') == 'prepare_busy':
                quiet = None
            elif reply.get('code') != 'ok':
                raise Halt('组队副本收尾未确认：'+str(reply.get('message') or reply.get('code')),'team_return_pending',reply)
            else:
                info = reply['info']
                if list(role(info)) != record['role']:
                    raise Halt('待退队角色发生变化','team_return_role')
                if info['fighting'] or info['reward']:
                    quiet = None
                    if info['reward'] and not saw_reward:
                        runner.log('发现组队副本翻牌奖励，等待返回游戏')
                        saw_reward = True
                elif quiet is None:
                    quiet = time.monotonic()
                elif time.monotonic()-quiet >= 2:
                    if not info['joined']:
                        if json.loads(path.read_text('utf8')) != record:
                            raise Halt('待退队记录已变化','team_return_pending')
                        path.unlink()
                        runner.log('组队副本收尾已确认：奖励窗口已关闭，角色已离队')
                        return
                    creating = (record['team'] is None and info.get('captain') and
                                [list(role(m)) for m in info['members']] == [record['role']])
                    if (not creating and info['id'] != record['team'] or not info['members'] or
                            any(list(role(m)) not in record['members'] for m in info['members'])):
                        raise Halt('当前队伍与记录的本地队伍不符，等待离队后继续','team_return_other_party')
                    if retain:
                        runner.log('组队副本结算已确认，保留本地队伍，下一场前重查各号次数')
                        return
                    if not sent:
                        runner.log('退出已核对的副本队伍 '+info['id'])
                        group.action(bridge,runner,'4:'+info['id'])
                        sent = True
                        quiet = None
                        deadline = min(deadline,time.monotonic()+20)
            runner.wait(.25)
        raise Halt('组队副本奖励／离队超时，保留记录，下轮先重新核对','team_return_pending')
    finally:
        if owned:
            bridge.close()

