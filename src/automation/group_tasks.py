"""Stable groups of three, native invitations, one captain per group task."""
import threading
import time
import json
from engine import Halt, NeedUser, PendingTask, SkippedTask

GROUP_TASKS = frozenset(('team', 'strong', 'jinchuuriki', 'rebel', 'guild_beast'))
KINDS = dict(team=1, strong=2, jinchuuriki=3, rebel=4, guild_beast=5)

def partition(accounts):
    accounts = tuple(accounts)
    ids = [a.id for a in accounts]
    if len(ids) != len(set(ids)): raise Halt('账号清单重复，未开始分组', 'group_accounts')
    return tuple(accounts[i:i+3] for i in range(0, len(accounts), 3))

def identity(info):
    return tuple(int(info[k]) for k in ('uin', 'role', 'server'))

def apply_formation(runner, key, bridge=None):
    formation=int(runner.config.get('group_formations',{}).get(key,1 if key in ('jinchuuriki','rebel','guild_beast','guild_war') else 0))
    if formation==0:return
    if not 1<=formation<=8:raise Halt('阵容编号必须为1至8','formation_invalid')
    owned=bridge is None
    if owned:
        from native_bridge import NativeBridge
        bridge=getattr(runner.backend,'bridge_factory',NativeBridge)(runner.backend)
    try:
        runner.report_step('切换忍者预设阵容 '+str(formation))
        runner.log('应用预设阵容：'+key+' → '+('小队'+str(formation) if formation<=6 else '勋章队'+str(formation-6)))
        GroupTasks(()).action(bridge,runner,'5:'+str(formation))
    except Halt as error:
        runner.check()  # F8, a closed account, or changed context must still stop.
        native_failure=error.code=='group_native' and isinstance(error.details,dict) and error.details.get('code')=='party_error'
        if not native_failure and error.code not in ('group_timeout','group_unconfirmed'):
            raise
        runner.log('警告：预设阵容切换失败，沿用当前阵容继续：'+str(error))
        # Release only the formation controller's pending listeners/state.
        # This does not leave the party or send another formation switch.
        released=bridge.request('daily_party',runner.check,payload='9')
        if released.get('code')!='ok' or not released.get('done'):
            raise Halt('阵容等待状态未释放，暂不能继续组队','formation_release_failed',released)
        runner.report_step('阵容切换未成功，沿用当前阵容继续')
    finally:
        if owned:bridge.close()

class GroupTasks:
    def __init__(self, accounts, task_members=None, group_ids=None):
        if group_ids is None:self.groups = partition(accounts)
        else:
            partition(accounts) # Validate unique identities.
            buckets={}
            for a in accounts:buckets.setdefault(group_ids[a.id],[]).append(a)
            self.groups=tuple(tuple(v) for v in buckets.values())
        self.by_id = {a.id:g for g in self.groups for a in g}
        # Keep the runner's checkpoint sets intact when this group stops
        # waiting for a participant on an individual task.
        self.task_members={ident:set(GROUP_TASKS if task_members is None else task_members.get(ident,()))
                           for ident in self.by_id}
        self.condition = threading.Condition()
        self.states = {}
        self.departed = set()
        self.quota_retired = {'team':set(),'strong':set()}
        self.team_rounds = {}

    def task_finished(self, account, key):
        if key not in GROUP_TASKS:return
        with self.condition:
            self.task_members[account.id].discard(key)
            self.condition.notify_all()

    def finished(self, account):
        with self.condition:
            self.departed.add(account.id)
            self.condition.notify_all()

    def run(self, account, runner, key, function):
        if key in self.quota_retired:
            runner.check()
            try:
                return self.run_quota_rounds(account, runner, key, function)
            finally:
                with self.condition:
                    self.quota_retired[key].add(account.id)
                    self.condition.notify_all()
        return self.run_group(account,runner,key,function)

    def run_group(self, account, runner, key, function):
        if getattr(runner,'config',{}).get('_continue'):
            bridge=self.bridge(runner)
            try:
                until=time.monotonic()+runner.config.get('battle_timeout',600)
                while self.request(bridge,runner,'0').get('info',{}).get('fighting'):
                    if time.monotonic()>=until:raise Halt('继续组队前等待原战斗结束超时','battle_timeout')
                    runner.report_step('等待上次战斗结束，再协调组队续跑')
                    runner.wait(1)
            finally:bridge.close()
        group = self.by_id[account.id]
        token = (group[0].id, key)
        with self.condition:
            state = self.states.setdefault(token, dict(arrived={},phase='waiting',drained=set(),result='',error=None))
            state['arrived'][account.id] = runner
            self.condition.notify_all()
        runner.report_step('等待本组账号就绪：'+'、'.join(a.name for a in group))
        started = time.monotonic()
        while True:
            runner.check()
            with self.condition:
                live = [a for a in group if (a.runnable or a.id in getattr(self,"recovering_members",())) and a.id not in self.departed and key in self.task_members[a.id]]
                if state['phase']=='waiting' and all(a.id in state['arrived'] for a in live):
                    state['members']=live;state['leader']=live[0].id if live else account.id
                    state['phase']='setup';self.condition.notify_all()
                if state['phase']!='waiting':break
                if time.monotonic()-started>900:
                    state.update(phase='done',result=SkippedTask('本组等待队员超过15分钟，本项跳过'))
                    self.condition.notify_all();break
                self.condition.wait(.15)
        if state['phase']=='done':return state['result']
        if account.id==state['leader']:
            return self.lead(state,key,function)
        return self.follow(state,account,runner,key)

    def run_quota_rounds(self, account, runner, key, function):
        from team_return import recover, remember
        group = self.by_id[account.id]
        team = key=='team'
        label = '组队副本' if team else '强者降临'
        index = 0
        last = None
        bridge = self.bridge(runner)
        try:
            while True:
                runner.check()
                # A fresh game reply for this role, never the captain's count.
                info = self.action(bridge,runner,'16' if team else '17')
                if info.get('strongClosed'):return SkippedTask('强者降临当前未开放')
                if info.get('teamClosed'):
                    recover(runner,account.path,bridge)
                    return SkippedTask('组队副本当前时段未开放，已跳过，继续后续任务')
                weekly = info.get('weekly')
                daily = info.get('daily') if team else weekly
                friendship = info.get('friendship',0) if team else 0
                counts=(daily,weekly,friendship)
                if any(type(n) is not int or n < 0 for n in counts):
                    raise Halt(label+'本账号奖励次数未确认','team_quota_unknown',info)
                quota = min(daily,weekly)
                runner.log(f'本账号{label}本周剩余 {weekly} 次'+(f'，今日 {daily} 次，友情 {friendship} 次' if team else ''))
                if quota and last is not None and not any(current<previous for current,previous in zip(counts,last)):
                    recover(runner,account.path,bridge)
                    return SkippedTask(label+'结算后本账号次数未减少，待复核')
                with self.condition:
                    turn = self.team_rounds.setdefault((key,group[0].id,index),dict(infos={},exited=set()))
                    info['quota']=quota
                    turn['infos'][account.id] = info
                    self.condition.notify_all()
                    until = time.monotonic()+900
                    while 'manager' not in turn:
                        runner.check()
                        live = [a for a in group if a.id not in self.departed|self.quota_retired[key]
                                and (a.runnable or a.id in getattr(self,'recovering_members',()))
                                and key in self.task_members[a.id]]
                        if all(a.id in turn['infos'] for a in live):
                            turn['roles'] = {identity(turn['infos'][a.id]) for a in live}
                            active = [a for a in live if turn['infos'][a.id]['quota']>0]
                            turn['empty'] = {a.id for a in live if a not in active}
                            manager = GroupTasks(active)
                            manager.recovering_members = getattr(self,'recovering_members',())
                            manager.retain_team = team and len(active)>1 and all(turn['infos'][a.id]['quota']>1 for a in active)
                            turn['manager'] = manager
                            self.condition.notify_all()
                            break
                        if time.monotonic()>=until:raise Halt('等待'+label+'次数核对超时','group_timeout')
                        self.condition.wait(.2)
                if not quota:
                    try:
                        if info['joined']:
                            if not info['members'] or any(identity(m) not in turn['roles'] for m in info['members']):
                                raise Halt('次数用完，当前队伍含非本组成员，未改动队伍','group_outside_member')
                            remember(account.path,info,info['id'],turn['roles'])
                            recover(runner,account.path,bridge)
                        return '组队副本奖励次数已用完，未购买次数' if team else '强者降临普通奖励次数已用完'
                    except Exception as error:
                        with self.condition:turn['error']=error
                        raise
                    finally:
                        with self.condition:
                            turn['exited'].add(account.id)
                            self.condition.notify_all()
                with self.condition:
                    while turn['empty']-turn['exited']:
                        runner.check()
                        if time.monotonic()>=until:raise Halt('等待零次数队员退队超时','team_return_pending')
                        self.condition.wait(.2)
                    if turn.get('error'):raise Halt('零次数队员退队尚未确认','team_return_pending')
                manager=turn['manager']
                try:
                    runner.team_one_round=True
                    result=manager.run_group(account,runner,key,function)
                finally:
                    runner.team_one_round=False
                    manager.finished(account)
                if isinstance(result,SkippedTask) or label+'完成 1 次并领取奖励' not in str(result):
                    if not team and quota and result=='强者降临普通奖励次数已用完':
                        last=counts;index+=1;continue
                    if not team and not isinstance(result,SkippedTask):return SkippedTask('本账号强者降临还有剩余次数：'+str(result))
                    return result
                last=counts
                index+=1
        finally:
            bridge.close()

    def bridge(self, runner):
        from native_bridge import NativeBridge
        return getattr(runner.backend,"bridge_factory",NativeBridge)(runner.backend)

    def request(self, bridge, runner, payload):
        response = bridge.request('daily_party',runner.check,payload=payload)
        cleanup_until=time.monotonic()+12
        while response.get('code')=='cleanup_pending':
            runner.report_step(response.get('message') or '清理组队前弹窗')
            if time.monotonic()>=cleanup_until:raise Halt('组队前弹窗未关闭','preflight_timeout',response)
            runner.wait(.25)
            response=bridge.request('daily_party',runner.check,payload=payload)
        if response.get('code')!='ok':
            runner.log('队伍／阵容操作失败回执：'+json.dumps(response,ensure_ascii=False,sort_keys=True))
            raise Halt(response.get('message') or '组队接口不可用','group_native',response)
        return response

    def action(self, bridge, runner, payload):
        response=self.request(bridge,runner,payload)
        deadline=time.monotonic()+(35 if payload in ('16','17') else 18)
        previous=None
        while response.get('running'):
            progress=(response.get('phase'),response.get('formation'))
            if payload.startswith('5:') and progress!=previous:
                runner.log('阵容切换进度：'+json.dumps(dict(phase=progress[0],formation=progress[1]),ensure_ascii=False,sort_keys=True));previous=progress
            if time.monotonic()>deadline:raise Halt('组队回报超时，未重复操作','group_timeout')
            runner.wait(.2);response=self.request(bridge,runner,'0')
        if not response.get('done'):raise Halt(response.get('message') or '组队动作未确认','group_unconfirmed',response)
        if payload.startswith('5:'):runner.log('阵容切换已确认：'+json.dumps(response.get('formation',{}),ensure_ascii=False,sort_keys=True))
        return response['info']

    def wait_info(self, bridge, runner, predicate, message):
        deadline=time.monotonic()+20
        while True:
            info=self.request(bridge,runner,'0')['info']
            if predicate(info):return info
            if time.monotonic()>deadline:raise Halt(message,'group_state_timeout',info)
            runner.wait(.2)

    def start_follower(self, bridge, runner, key):
        # Joining a party also starts the game's scene synchronization. Only
        # retry responses which explicitly say that no task was started.
        deadline=time.monotonic()+12
        previous=None
        while True:
            reply=bridge.request('daily_party_follow',runner.check,payload=str(KINDS[key]))
            same=(reply.get('task')=='party_follow' and
                  reply.get('info',{}).get('kind')==KINDS[key])
            if reply.get('code')=='ok' and reply.get('running') and same:
                runner.report_step('队员自动跟随已启动，等待队长开战')
                return reply
            if reply.get('code')=='already_running' and reply.get('running') and same:
                return reply
            detail=json.dumps({k:reply[k] for k in ('code','task','phase','running','message','blockedBy','info','detail') if k in reply},ensure_ascii=False,sort_keys=True)
            if detail!=previous:
                runner.log('启动队员跟随回执：'+detail[:3000]);previous=detail
            code=reply.get('code','missing_code')
            if code in ('unavailable','party_not_ready') and not reply.get('running') and time.monotonic()<deadline:
                runner.report_step('已入队，等待场景同步后启动自动跟随')
                runner.wait(.25)
                continue
            reason=reply.get('message') or reply.get('blockedBy') or reply.get('detail') or '未收到运行确认'
            raise Halt(runner.account.name+'：队员自动跟随启动失败 ['+str(code)+'] '+str(reason),'group_follower',reply)

    def beast_preflight(self, state, bridges):
        guilds=set()
        for a in state['members']:
            r=state['arrived'][a.id];bridge=bridges[a.id]
            r.report_step('核对组织预约、开放状态与本组组织身份')
            reply=bridge.request('daily_guild_beast_check',r.check)
            owned=reply.get('code')=='ok' and reply.get('task')=='guild_beast_check'
            try:
                deadline=time.monotonic()+20
                while owned and reply.get('running'):
                    if time.monotonic()>deadline:raise Halt('组织抓捕查询超时，未开始组队','guild_booking_timeout')
                    r.wait(.2);reply=bridge.request('daily_step',r.check)
                if not owned or reply.get('code')!='ok' or not reply.get('done') or reply.get('task')!='guild_beast_check':
                    raise Halt('组织抓捕状态未确认：'+str(reply.get('message') or reply.get('code')),'guild_booking_error',reply)
                info=reply.get('info',{});r.log('组织抓捕预约：'+json.dumps(info,ensure_ascii=False,sort_keys=True))
                if info.get('open') is False:
                    return PendingTask(a.name+'的组织抓捕当前未开放；下个预约时点再查')
                if info.get('open') is not True:
                    raise Halt('组织抓捕开放状态未返回，未开始组队','guild_booking_error',reply)
                if not info.get('guild') or info['guild']=='0':raise Halt('组织身份未返回，未开始组队','guild_identity')
                guilds.add(info['guild'])
            finally:
                if owned and reply.get('running') and reply.get('task')=='guild_beast_check':
                    bridge.request('daily_stop',r.check)
        if len(guilds)!=1:raise Halt('本组账号不属于同一组织，未调整阵容或发送邀请','guild_mismatch')
        return None

    def setup(self, state, key, bridges):
        members=state['members'];runners=state['arrived'];lead=members[0];r=runners[lead.id]
        infos={a.id:self.request(bridges[a.id],runners[a.id],'0')['info'] for a in members}
        keys={identity(i) for i in infos.values()}
        if len(keys)!=len(members):raise Halt('多个标签对应同一游戏角色，未重复拉队','group_duplicate_role')
        for a in members:
            info=infos[a.id]
            if info.get('fighting'):raise Halt(a.name+'仍在战斗，本组暂跳过','group_busy')
            if info['joined'] and any(identity(m) not in keys for m in info['members']):
                raise Halt(a.name+'的队伍中有本组之外的玩家，保留原队伍，本组暂跳过','group_outside_member')
        for a in members:
            apply_formation(runners[a.id],key,bridges[a.id])
        # Reuse exactly this local group if the expected captain already leads it.
        info=infos[lead.id]
        reusable=info['joined'] and info['captain'] and all(not x['joined'] or x['id']==info['id'] for x in infos.values())
        if not reusable or len(members)==1:
            for a in reversed(members):
                if infos[a.id]['joined']:
                    self.action(bridges[a.id],runners[a.id],'4:'+infos[a.id]['id'])
                    self.wait_info(bridges[a.id],runners[a.id],lambda x:not x['joined'],'退出旧本地队伍未确认')
            if len(members)>1:
                r.report_step('本组队长创建队伍')
                if key in ('team','guild_beast'):
                    if key=='team':from team_return import remember
                    else:from beast_return import remember
                    remember(lead.path,infos[lead.id],None,keys)
                self.action(bridges[lead.id],r,'1')
        if len(members)==1:
            state['team_id']=''
            if key in ('team','guild_beast'):
                if key=='team':from team_return import remember
                else:from beast_return import remember
                remember(lead.path,infos[lead.id],'',keys)
            return
        info=self.wait_info(bridges[lead.id],r,lambda x:x['joined'] and x['captain'],'建队未确认')
        team_id=info['id'];state['team_id']=team_id;state['identities']=keys
        if key in ('team','guild_beast'):
            if key=='team':from team_return import remember
            else:from beast_return import remember
            for a in members:
                remember(a.path,infos[a.id],team_id,keys)
        for a in members[1:]:
            rr=runners[a.id];current=self.request(bridges[a.id],rr,'0')['info']
            if current['joined'] and current['id']==team_id:continue
            r.report_step('邀请本组账号：'+a.name)
            self.action(bridges[lead.id],r,'2:'+':'.join(map(str,identity(infos[a.id]))))
            leader_key=identity(infos[lead.id])
            self.wait_info(bridges[a.id],rr,lambda x:bool(x.get('invitation')) and x['invitation']['id']==team_id and identity(x['invitation'])==leader_key,'未收到指定队长的邀请')
            self.action(bridges[a.id],rr,'3:'+team_id)
            self.wait_info(bridges[a.id],rr,lambda x:x['joined'] and x['id']==team_id,'接受邀请后入队未确认')
        for a in members:
            self.wait_info(bridges[a.id],runners[a.id],lambda x:x['joined'] and x['id']==team_id and {identity(m) for m in x['members']}==keys and all(m['state']==1 for m in x['members']),'队伍成员／跟随状态未全部就绪')

    def lead(self,state,key,function):
        members=state['members'];runners=state['arrived'];leader=members[0];r=runners[leader.id];bridges={}
        try:
            for a in members:bridges[a.id]=self.bridge(runners[a.id])
            if key=='guild_beast':
                pending=self.beast_preflight(state,bridges)
                if pending:
                    state['result']=pending
                    return pending
            self.setup(state,key,bridges)
            state['setup_done']=True
            for a in members[1:]:
                reply=self.start_follower(bridges[a.id],runners[a.id],key)
                state.setdefault('following',set()).add(a.id)
                state.setdefault('follower_phases',{})[a.id]=reply.get('phase')
                state.setdefault('follower_battles',{})[a.id]=0
            with self.condition:state['phase']='running';self.condition.notify_all()
            r.report_step('全组已就绪，由队长统一开始')
            original_check=r.check
            def check_group():
                original_check()
                if state['error']:raise Halt('本组队员已停止：'+str(state['error']),'group_member_stopped')
            r.check=check_group
            from native_bridge import NativeBridge
            original_factory=getattr(r.backend,"bridge_factory",NativeBridge)
            class CaptainBridge:
                def __init__(self,backend):self.inner=original_factory(backend);self.completed=0;self.counted=False
                def close(self):self.inner.close()
                def request(self,operation,check,payload=None):
                    if operation in ('daily_team','daily_strong'):
                        until=time.monotonic()+40
                        while any(state.get('follower_phases',{}).get(a.id)!='party_wait' or state.get('follower_battles',{}).get(a.id,0)<self.completed for a in members[1:]):
                            check_group()
                            if time.monotonic()>=until:raise Halt('队员奖励／返回尚未完成，本组未开始下一场','group_settlement_timeout')
                            r.report_step('等待本组队员领取奖励并返回');r.wait(.15)
                        self.counted=False
                    response=self.inner.request(operation,check,payload)
                    if not self.counted and response.get('done') and response.get('task') in ('team','strong'):
                        self.completed+=int(response.get('battles',0));self.counted=True
                    return response
            r.backend.bridge_factory=CaptainBridge
            try:state['result']=function(r)
            finally:r.check=original_check;r.backend.bridge_factory=original_factory
        except Exception as error:
            state['error']=error
            r.log('本组流程失败：'+str(error))
        finally:
            with self.condition:state['phase']='finishing';self.condition.notify_all()
            deadline=time.monotonic()+40
            while not r.stop.is_set() and time.monotonic()<deadline:
                with self.condition:
                    if all(a.id in state['drained'] or a.id in self.departed for a in members[1:]):break
                    self.condition.wait(.15)
            # Release only the verified local party, so later individual dailies
            # do not drag other accounts between scenes. Never leave on F8.
            beast_cleanup_failed=False
            if not r.stop.is_set() and key=='guild_beast' and state.get('setup_done'):
                try:
                    if any(a.id not in state['drained'] and a.id not in self.departed for a in members[1:]):
                        raise Halt('队员结算／跟随尚未释放，未提前退出通灵副本','group_settlement_timeout')
                    remaining={a.id:self.request(bridges[a.id],runners[a.id],'0')['info'] for a in members}
                    if any(i.get('fighting') for i in remaining.values()):
                        # Allow a late end event to arrive before refreshing stuck clients.
                        deadline=time.monotonic()+10
                        while any(i.get('fighting') for i in remaining.values()) and time.monotonic()<deadline:
                            r.wait(.5)
                            remaining={a.id:self.request(bridges[a.id],runners[a.id],'0')['info'] for a in members}
                        if state.get('stuck_member') or getattr(state['error'],'code','') in ('battle_timeout','beast_stalled'):
                            from beast_return import reload_stuck
                            for a in members:
                                if remaining[a.id].get('fighting') and (not state.get('stuck_member') or state['stuck_member']==a.id):
                                    try:reload_stuck(runners[a.id],bridges[a.id])
                                    except Halt as exc:r.log(a.name+'：'+str(exc))
                        if any(i.get('fighting') for i in remaining.values()):
                            raise Halt('队员仍在战斗，保留通灵待退队记录','group_battle_pending')
                    # Keep everyone behind the barrier, including on task failure.
                    # Leave the dungeon while the local party still exists; the
                    # captain's exit may synchronize the followers' scenes.
                    from task_preparation import finish_task
                    for a in members:
                        try:finish_task(runners[a.id],key)
                        except Halt as exc:
                            if exc.code=='task_cleanup_timeout':
                                from beast_return import reload_stuck
                                reload_stuck(runners[a.id],bridges[a.id])
                            raise
                except Exception as error:
                    beast_cleanup_failed=True
                    state['cleanup_error']=error
                    r.log('通灵收尾未确认，未放行后续任务：'+str(error))
            if not r.stop.is_set() and key=='team':
                from team_return import recover
                for a in reversed(members):
                    if a.id not in bridges:continue
                    try:
                        retain=(getattr(self,'retain_team',False) and not state['error']
                                and state['result']=='组队副本完成 1 次并领取奖励')
                        recover(runners[a.id],a.path,bridges[a.id],retain=retain)
                    except Exception as error:
                        state['error']=state['error'] or error
                        runners[a.id].log('本账号副本收尾待确认，下次任务前优先恢复：'+str(error))
            elif not r.stop.is_set() and not beast_cleanup_failed and state.get('team_id'):
                try:
                    remaining={a.id:self.request(bridges[a.id],runners[a.id],'0')['info'] for a in members}
                    if any(i.get('fighting') for i in remaining.values()):
                        raise Halt('队员仍在战斗，保留整组队伍，不提前退队','group_battle_pending')
                    for a in reversed(members):
                        rr=runners[a.id];info=remaining[a.id]
                        if info['joined'] and info['id']==state['team_id'] and all(identity(m) in state['identities'] for m in info['members']):
                            rr.log('本组'+('失败' if state['error'] else '完成')+'，退出本次本地队伍')
                            self.action(bridges[a.id],rr,'4:'+state['team_id'])
                            self.wait_info(bridges[a.id],rr,lambda x:not x['joined'],'退出本次本地队伍未确认')
                except Exception as error:
                    if key=='guild_beast':state['cleanup_error']=error
                    r.log('本组任务结束，退队待检查：'+str(error))
            if key=='guild_beast' and not r.stop.is_set() and not state.get('cleanup_error') and state.get('setup_done'):
                from beast_return import clear
                try:
                    for a in members:
                        clear(a.path,self.request(bridges[a.id],runners[a.id],'0')['info'])
                except Exception as exc:state['cleanup_error']=exc
            for bridge in bridges.values():bridge.close()
            with self.condition:state['phase']='done';self.condition.notify_all()
        if state.get('cleanup_error'):
            raise NeedUser('通灵离场／退队未确认：'+str(state['cleanup_error']),'guild_beast_cleanup_failed')
        if state['error']:
            if r.stop.is_set():raise state['error']
            return SkippedTask('本组任务未完成：'+str(state['error'])+'；继续后续日常')
        return state['result']

    def follow(self,state,account,r,key):
        bridge=None
        follow_error=None
        try:
            while state['phase']=='setup':r.wait(.15)
            if account.id in state.get('following',set()):
                bridge=self.bridge(r);r.report_step('已入队，跟随本组队长战斗／领取奖励')
                progress=None
                while state['phase']=='running':
                    response=bridge.request('daily_step',r.check)
                    if key=='guild_beast' and response.get('phase')=='battle':
                        sample=(response.get('battles'),(response.get('info') or {}).get('battleProgress'))
                        if sample!=progress:
                            progress=sample;changed=time.monotonic()
                        elif time.monotonic()-changed>=180:
                            state['stuck_member']=account.id
                            raise Halt('通灵队员战斗阶段和回合连续 180 秒未推进','beast_stalled')
                    else:progress=None
                    state.setdefault('follower_phases',{})[account.id]=response.get('phase')
                    state.setdefault('follower_battles',{})[account.id]=int(response.get('battles',0))
                    if response.get('code')!='ok' or not response.get('running'):
                        raise Halt(response.get('message') or '队员跟随已停止','group_follow',response)
                    r.report_step(response.get('lastAction') or '等待本组队长推进')
                    r.wait(.2)
                # Drain the last reward UI before leaving the group.
                deadline=time.monotonic()+30
                while time.monotonic()<deadline:
                    response=bridge.request('daily_step',r.check)
                    if response.get('phase')=='party_wait' or not response.get('running'):break
                    r.wait(.2)
        except Exception as error:
            state['error']=error
            # Release the follower first; keep the account behind the settlement barrier.
            follow_error=error
        finally:
            if bridge:
                try:
                    current=bridge.request('daily_read',lambda:None)
                    if current.get('task')=='party_follow':bridge.request('daily_stop',lambda:None)
                except Exception:pass
                bridge.close()
            with self.condition:state['drained'].add(account.id);self.condition.notify_all()
        while state['phase']!='done':r.wait(.15)
        if follow_error:raise follow_error
        if state.get('cleanup_error'):
            raise NeedUser('通灵离场／退队未确认：'+str(state['cleanup_error']),'guild_beast_cleanup_failed')
        if state['error']:return SkippedTask('本组任务未完成：'+str(state['error']))
        if isinstance(state['result'],PendingTask):return PendingTask('已跟随队长检查；'+state['result'].message)
        if isinstance(state['result'],SkippedTask):return state['result']
        return '已跟随队长处理；'+str(state['result'] or '完成')
