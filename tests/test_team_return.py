import sys, tempfile, threading, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import Halt
from group_tasks import GroupTasks
from team_return import remember,recover,marker,role
from test_group_tasks import accounts,World,FakeRunner

class TeamReturnTests(unittest.TestCase):
    def test_restart_drains_reward_then_leaves_and_waits_for_membership(self):
        with tempfile.TemporaryDirectory() as path:
            info=dict(uin=5,role=1,server=310,joined=True,id='123',fighting=False,reward=False)
            info['members']=[dict(uin=5,role=1,server=310)]
            remember(path,info,'123',[role(info)])
            r=FakeRunner(accounts(1)[0]); now=[0]; ops=[]; sequence=iter(['battle','reward','reward','quiet','quiet','joined','left','left','left'])
            def wait(seconds):now[0]+=2
            r.wait=wait
            class B:
                def request(self,op,check,payload):
                    ops.append(payload);check()
                    if payload=='15':
                        phase=next(sequence)
                        info.update(fighting=phase=='battle',reward=phase=='reward',joined=phase!='left')
                    return dict(code='ok',done=True,info=info)
            r.stop.set()
            with self.assertRaises(Halt):recover(r,path,B())
            self.assertTrue(marker(path).exists())
            r.stop.clear()
            with patch('team_return.time',SimpleNamespace(monotonic=lambda:now[0])):
                recover(r,path,B())
            self.assertFalse(marker(path).exists())
            self.assertEqual(ops.count('4:123'),1)
            self.assertGreaterEqual(ops.index('4:123'),5)

    def test_different_daily_quotas_promote_remaining_player(self):
        self.simulate({'0':1,'1':2},[('0','1'),('1',)])

    def test_zero_weekly_leaves_existing_local_party_before_others_start(self):
        self.simulate({'0':3,'1':1},[('1',)],zero_week=True)

    def test_local_team_reused_while_both_players_have_more(self):
        self.simulate({'0':2,'1':3},[('0','1'),('0','1'),('1',)],invites=1)

    def test_strong_uses_each_members_weekly_count_after_every_fight(self):
        self.simulate({'0':1,'1':3},[('0','1'),('1',),('1',)],task='strong')
        self.simulate({'0':0,'1':0},[],task='strong')

    def simulate(self,quotas,expected,zero_week=False,invites=None,task='team'):
        with tempfile.TemporaryDirectory() as tmp:
            aa=accounts(2); world=World(aa); manager=GroupTasks(aa)
            battles=[]
            if zero_week:world.teams['123']=['0','1']
            for a in aa:a.path=str(Path(tmp)/a.id)
            runners=[FakeRunner(a) for a in aa]
            def factory(r):
                inner=world.bridge(r);key=r.account.id
                class B:
                    def close(self):pass
                    def request(self,op,check,payload=None):
                        reply=inner.request(op,check,payload)
                        if op=='daily_party' and payload=='16':
                            reply['info'].update(daily=quotas[key],weekly=0 if zero_week and key=='0' else 5)
                        if op=='daily_party' and payload=='17':reply['info']['weekly']=quotas[key]
                        if op=='daily_party' and payload=='15':reply['info']['reward']=False
                        return reply
                return B()
            manager.bridge=factory
            for r in runners:r.backend.bridge_factory=lambda _,r=r:factory(r)
            def run(r):
                def fight(cap):
                    with world.lock:
                        info=world.info(cap.account.id)
                        members=list(world.teams[info['id']]) if info['joined'] else [cap.account.id]
                        battles.append(tuple(members))
                        for k in members:
                            self.assertGreater(quotas[k],0)
                            quotas[k]-=1
                    return ('组队副本' if task=='team' else '强者降临')+'完成 1 次并领取奖励'
                try:return manager.run(r.account,r,task,fight)
                finally:manager.finished(r.account)
            with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(run,runners))
            self.assertEqual(battles,expected)
            if invites is not None:self.assertEqual(sum(op=='2' for _,op,_ in world.actions),invites)
            self.assertTrue(all('次数已用完' in s for s in results))
            self.assertFalse(any(marker(a.path).exists() for a in aa))

