import sys, unittest, threading, time
from pathlib import Path
from types import SimpleNamespace as S
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from group_tasks import GroupTasks, partition
from engine import Halt, SkippedTask

def accounts(n):return [S(id=str(i),name='号'+str(i+1),runnable=True) for i in range(n)]

class World:
    def __init__(self, members):
        self.lock=threading.RLock();self.members=members;self.teams={};self.invites={};self.following={};self.actions=[];self.formation_fail=False
    def info(self, key):
        team=next((k for k,v in self.teams.items() if key in v),'')
        def role(k):return dict(uin=int(k)+100,role=1,server=310)
        values=self.teams.get(team,[])
        return dict(**role(key),id=team,joined=bool(team),captain=bool(values and values[0]==key),
                    members=[dict(**role(k),state=1) for k in values],invitation=self.invites.get(key),fighting=False)
    def bridge(self,r):
        world=self;key=r.account.id
        class Bridge:
            def close(self):pass
            def request(self,op,check,payload=None):
                check()
                with world.lock:
                    if op=='daily_party':
                        args=payload.split(':');a=args[0];info=world.info(key)
                        if a!='0':world.actions.append((key,a,args[1:]))
                        if a=='5' and world.formation_fail:return dict(code='party_error',message='切换后仍是原阵容',phase='failed')
                        if a=='1':world.teams[str(1000+int(key))]=[key]
                        if a=='2':
                            other=str(int(args[1])-100)
                            world.invites[other]=dict(id=info['id'],uin=info['uin'],role=1,server=310)
                        if a=='3':world.teams[args[1]].append(key)
                        if a=='4':world.teams[args[1]].remove(key)
                        return dict(code='ok',done=True,running=False,info=world.info(key))
                    if op=='daily_party_follow':world.following[key]=int(payload)
                    if op=='daily_stop':world.following[key]=False
                    return dict(code='ok',task='party_follow',running=bool(world.following.get(key,False)),phase='party_wait',info={'kind':world.following.get(key,0)})
        return Bridge()

class FakeRunner:
    def __init__(self,a):
        self.account=a;self.stop=threading.Event();self.config={'group_formations':{'rebel':int(a.id)%6+1}};self.logs=[]
        self.backend=S(bridge_factory=None)
    def check(self):
        if self.stop.is_set():raise Halt('F8','cancelled')
    def wait(self,s):self.check();time.sleep(min(s,.001))
    def report_step(self,s):self.logs.append(s)
    def log(self,s):self.logs.append(s)

class GroupTests(unittest.TestCase):
    def beast_world(self,n=3,task_error=False,cleanup_error=False,leave_stale=False):
        aa=accounts(n);world=World(aa);manager=GroupTasks(aa);manager.bridge=world.bridge
        runners=[FakeRunner(a) for a in aa];cleaned=[]
        import tempfile
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for a in aa:a.path=Path(temp.name)/a.id
        manager.beast_preflight=lambda *_:None
        original_action=manager.action
        def action(bridge,runner,payload):
            if payload.startswith('4:'):
                self.assertEqual(cleaned,[a.id for a in aa])
                if leave_stale:return world.info(runner.account.id)
            return original_action(bridge,runner,payload)
        manager.action=action
        original_wait=manager.wait_info
        def wait_info(bridge,runner,predicate,message):
            if leave_stale and '退出本次' in message:
                self.assertFalse(predicate(world.info(runner.account.id)))
                raise Halt(message,'group_state_timeout')
            return original_wait(bridge,runner,predicate,message)
        manager.wait_info=wait_info
        def finish(r,key):
            self.assertEqual(key,'guild_beast')
            self.assertFalse(any(world.following.values()))
            if n>1:self.assertTrue(all(world.info(a.id)['joined'] for a in aa))
            if cleanup_error:raise Halt('离场失败','task_cleanup_failed')
            cleaned.append(r.account.id)
        def execute(r):
            def battle(_):
                if task_error=='cancel':
                    for rr in runners:rr.stop.set()
                    r.check()
                if task_error:raise Halt('通灵查询失败','native_failed')
                return '通灵结束'
            try:return manager.run(r.account,r,'guild_beast',battle)
            except Halt as error:return error
            finally:manager.finished(r.account)
        with patch('task_preparation.finish_task',side_effect=finish):
            with ThreadPoolExecutor(max_workers=n) as pool:results=list(pool.map(execute,runners))
        return world,cleaned,results
    def test_beast_exits_all_scenes_before_team_and_releases_followers(self):
        world,cleaned,results=self.beast_world()
        self.assertEqual(cleaned,['0','1','2'])
        self.assertFalse(any(world.teams.values()))
        self.assertFalse(any(isinstance(r,Halt) for r in results))
    def test_interrupted_capture_recovers_both_profiles(self):
        import beast_return as br
        world,cleaned,results=self.beast_world(n=2,task_error='cancel')
        self.assertFalse(cleaned)
        self.assertTrue(all(br.marker(a.path).exists() and world.info(a.id)['joined'] for a in world.members))
        for a in reversed(world.members):
            r=FakeRunner(a)
            r.backend.bridge_factory=lambda _:world.bridge(r)
            with patch('task_preparation.finish_task') as finish:
                br.recover(r,a.path)
                br.recover(r,a.path)
                finish.assert_called_once_with(r,'guild_beast')
            self.assertFalse(br.marker(a.path).exists())
            self.assertFalse(world.info(a.id)['joined'])
    def test_interrupted_capture_keeps_changed_party(self):
        import beast_return as br
        world,_,_=self.beast_world(n=2,task_error='cancel')
        a=world.members[0];r=FakeRunner(a)
        r.backend.bridge_factory=lambda _:world.bridge(r)
        world.teams['1000'].append('3')
        with patch('task_preparation.finish_task') as finish,self.assertRaises(Halt) as error:
            br.recover(r,a.path)
        self.assertEqual(error.exception.code,'beast_return_other_party')
        finish.assert_not_called()
        self.assertTrue(br.marker(a.path).exists())
    def test_stuck_capture_reload_keeps_record(self):
        import beast_return as br
        world,_,_=self.beast_world(n=2,task_error='cancel')
        a=world.members[0];r=FakeRunner(a);r.config['battle_timeout']=0
        bridge=world.bridge(r);r.backend.bridge_factory=lambda _:bridge
        with patch.object(bridge,'request',wraps=bridge.request) as request,patch.object(world,'info',return_value=dict(world.info(a.id),fighting=True)),self.assertRaises(Halt) as error:
            br.recover(r,a.path)
        self.assertEqual(error.exception.code,'target_reconnecting')
        self.assertEqual(request.call_args.args[0],'daily_survival_reload')
        self.assertTrue(br.marker(a.path).exists())
    def test_beast_task_failure_still_exits_before_skipping(self):
        world,cleaned,results=self.beast_world(task_error=True)
        self.assertEqual(len(cleaned),3)
        self.assertFalse(any(world.teams.values()))
        self.assertTrue(all(isinstance(r,SkippedTask) for r in results))
    def test_beast_cleanup_failure_blocks_every_member_without_leaving_team(self):
        world,_,results=self.beast_world(cleanup_error=True)
        self.assertTrue(any(world.teams.values()))
        self.assertTrue(all(isinstance(r,Halt) and r.code=='guild_beast_cleanup_failed' for r in results))
    def test_beast_checks_team_departure_instead_of_trusting_ack(self):
        _,_,results=self.beast_world(leave_stale=True)
        self.assertTrue(all(isinstance(r,Halt) and r.code=='guild_beast_cleanup_failed' for r in results))
    def test_solo_beast_also_confirms_scene_exit(self):
        _,cleaned,results=self.beast_world(n=1)
        self.assertEqual(cleaned,['0']);self.assertEqual(results,['通灵结束'])
    def follower_replies(self,replies):
        aa=accounts(2);r=FakeRunner(aa[1]);m=GroupTasks(aa);calls=[]
        class Bridge:
            def request(self,op,check,payload=None):
                check();calls.append((op,payload));return replies.pop(0)
        return m,r,Bridge(),calls
    def test_follower_retries_scene_loading_without_reinviting(self):
        m,r,b,calls=self.follower_replies([{'code':'unavailable'},{'code':'party_not_ready','running':False},{'code':'ok','task':'party_follow','running':True,'info':{'kind':3}}])
        self.assertTrue(m.start_follower(b,r,'jinchuuriki')['running'])
        self.assertEqual(calls,[('daily_party_follow','3')]*3)
        self.assertTrue(any('unavailable' in s for s in r.logs))
    def test_follower_logs_exact_blocker_and_never_retries_uncertain_reply(self):
        for code in ('unrelated_dialog','another_game_auto_running','reply_timeout','already_running'):
            m,r,b,calls=self.follower_replies([dict(code=code,message='具体原因',blockedBy='modal:Example',info={'blockingDialog':{'name':'Example'}})])
            with self.assertRaises(Halt) as caught:m.start_follower(b,r,'jinchuuriki')
            self.assertIn(code,str(caught.exception));self.assertIn('具体原因',str(caught.exception))
            self.assertEqual(len(calls),1);self.assertTrue(any('Example' in s for s in r.logs))
    def test_follower_only_accepts_same_existing_activity(self):
        reply=dict(code='already_running',running=True,task='party_follow',info={'kind':3})
        m,r,b,_=self.follower_replies([reply]);self.assertIs(m.start_follower(b,r,'jinchuuriki'),reply)
        m,r,b,_=self.follower_replies([reply])
        with self.assertRaises(Halt):m.start_follower(b,r,'rebel')
    def run_world(self,n,closed=(),outside=None,formation_fail=False):
        aa=accounts(n);world=World(aa);manager=GroupTasks(aa);manager.bridge=world.bridge
        world.formation_fail=formation_fail
        for i in closed:aa[i].runnable=False;manager.finished(aa[i])
        if outside is not None:world.teams['999']=[str(outside),'99']
        runners=[FakeRunner(a) for a in aa];leaders=[]
        def execute(r):
            try:
                if not r.account.runnable:return None
                def battle(captain):
                    with world.lock:
                        info=world.info(captain.account.id)
                        if len(manager.by_id[captain.account.id])>1 and info['joined']:
                            self.assertTrue(info['captain'])
                            for m in world.teams[info['id']][1:]:self.assertTrue(world.following[m])
                        leaders.append(captain.account.id)
                    time.sleep(.005)
                    return '完成'
                return manager.run(r.account,r,'rebel',battle)
            finally:manager.finished(r.account)
        with ThreadPoolExecutor(max_workers=max(1,n)) as pool:results=list(pool.map(execute,runners))
        return world,leaders,results
    def test_partition_any_count_and_no_fixed_nine_limit(self):
        for n in (0,1,2,3,4,5,8,9,10,13,64,100):
            aa=accounts(n);groups=partition(aa)
            self.assertEqual([a.id for g in groups for a in g],[a.id for a in aa])
            self.assertTrue(all(1<=len(g)<=3 for g in groups))
            self.assertEqual([g[0].id for g in groups],[str(i) for i in range(0,n,3)])
    def test_duplicate_rejected(self):
        aa=accounts(2);aa[1].id=aa[0].id
        with self.assertRaises(Halt):partition(aa)
    def test_thirteen_accounts_invite_only_own_group_and_one_captain(self):
        w,leaders,results=self.run_world(13)
        self.assertEqual(set(leaders),{'0','3','6','9','12'})
        self.assertEqual(len(results),13)
        invites=[(k,str(int(args[0])-100)) for k,op,args in w.actions if op=='2']
        self.assertEqual(set(invites),{(str(i),str(j)) for i in (0,3,6,9) for j in (i+1,i+2)})
        self.assertTrue(all(not t for t in w.teams.values()))
        self.assertFalse(any(w.following.values()))
        formations=[(k,int(args[0])) for k,op,args in w.actions if op=='5']
        self.assertEqual(set(formations),{(str(i),i%6+1) for i in range(13)})
    def test_tail_two(self):
        _,leaders,results=self.run_world(5)
        self.assertEqual(set(leaders),{'0','3'});self.assertEqual(len(results),5)
    def test_formation_failure_still_invites_and_runs_each_group(self):
        w,leaders,results=self.run_world(5,formation_fail=True)
        self.assertEqual(set(leaders),{'0','3'})
        self.assertTrue(all(not isinstance(r,SkippedTask) for r in results))
        self.assertEqual(sum(op=='9' for _,op,_ in w.actions),5)
        self.assertEqual(sum(op=='2' for _,op,_ in w.actions),3)
    def test_unavailable_member_does_not_shift_later_groups(self):
        w,leaders,_=self.run_world(8,closed=(0,4))
        self.assertEqual(set(leaders),{'1','3','6'})
        self.assertEqual({(k,str(int(a[0])-100)) for k,op,a in w.actions if op=='2'},{('1','2'),('3','5'),('6','7')})
    def test_existing_outsider_is_not_kicked_or_invited_and_other_group_runs(self):
        w,leaders,results=self.run_world(6,outside=0)
        self.assertEqual(leaders,['3']);self.assertEqual(w.teams['999'],['0','99'])
        self.assertTrue(all(isinstance(r,SkippedTask) for r in results[:3]))
        self.assertFalse(any(k in ('0','1','2') for k,op,a in w.actions))
    def test_groups_progress_independently(self):
        aa=accounts(10);m=GroupTasks(aa);w=World(aa);m.bridge=w.bridge;barrier=threading.Barrier(4)
        def run(a):
            r=FakeRunner(a)
            try:return m.run(a,r,'rebel',lambda _:barrier.wait(3))
            finally:m.finished(a)
        with ThreadPoolExecutor(max_workers=10) as pool:list(pool.map(run,aa))
        self.assertFalse(barrier.broken)
    def test_f8_releases_waiting_group(self):
        aa=accounts(3);m=GroupTasks(aa);r=FakeRunner(aa[0]);r.stop.set()
        with self.assertRaises(Halt):m.run(aa[0],r,'team',lambda _:self.fail('should not enter'))
    def test_friendship_deduction_allows_next_group_round(self):
        aa=accounts(1);m=GroupTasks(aa);a=aa[0];r=FakeRunner(a)
        m.bridge=lambda _:S(close=lambda:None)
        counts=iter(((5,15,14),(5,15,13),(0,14,13)))
        def query(*_):
            daily,weekly,friendship=next(counts)
            return dict(uin=100,role=1,server=310,joined=False,daily=daily,weekly=weekly,friendship=friendship)
        m.action=query
        with patch.object(GroupTasks,'run_group',return_value='组队副本完成 1 次并领取奖励') as battle:
            self.assertIn('奖励次数已用完',m.run(a,r,'team',lambda _:None))
        self.assertEqual(battle.call_count,2)
    def test_captain_waits_for_member_settlement_before_next_round(self):
        aa=accounts(3);m=GroupTasks(aa);w=World(aa);runners=[FakeRunner(a) for a in aa]
        rounds=[0];settled={'1':0,'2':0};ticks={'1':0,'2':0};started=[]
        def factory(r):
            inner=w.bridge(r);key=r.account.id
            class Bridge:
                def close(self):inner.close()
                def request(self,op,check,payload=None):
                    if op=='daily_strong':
                        self_outer.assertTrue(all(n==rounds[0] for n in settled.values()))
                        rounds[0]+=1;started.append(rounds[0])
                        return dict(code='ok',task='strong',done=True,battles=1)
                    result=inner.request(op,check,payload)
                    if op=='daily_step':
                        ticks[key]+=1
                        if ticks[key]%5==0:settled[key]=rounds[0]
                        result['battles']=settled[key]
                    return result
            return Bridge()
        self_outer=self;m.bridge=factory
        for r in runners:r.backend.bridge_factory=lambda backend,rr=r:factory(rr)
        def run(r):
            def captain(rr):
                b=rr.backend.bridge_factory(rr.backend)
                for _ in range(3):b.request('daily_strong',rr.check)
                b.close();return '三场完成'
            try:return m.run_group(r.account,r,'strong',captain)
            finally:m.finished(r.account)
        with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(run,runners))
        self.assertEqual(started,[1,2,3]);self.assertTrue(all(isinstance(x,str) for x in results))

if __name__=='__main__':unittest.main()
