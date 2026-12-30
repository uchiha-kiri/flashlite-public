import sys,unittest
from pathlib import Path
from datetime import datetime,timedelta
from types import SimpleNamespace as S
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from group_tasks import GroupTasks,KINDS
from engine import Halt,PendingTask
from timetable import Plan,defaults,restore_rows
from market_potions import BEIJING
from workflows import TASKS,ACTIVITY_TASKS,default_config
from parallel_tasks import PARALLEL_TASKS
from native_bridge import OPS

class GuildEventsTests(unittest.TestCase):
    def check_booking(self,infos):
        accounts=[S(id=str(i),name='号'+str(i),runnable=True) for i in range(len(infos))]
        calls=[];runners={};bridges={}
        class Bridge:
            def __init__(self,i):self.i=i
            def request(self,op,check):
                check();calls.append((self.i,op))
                if op=='daily_guild_beast_check':return dict(code='ok',task='guild_beast_check',running=True)
                return dict(code='ok',task='guild_beast_check',running=False,done=True,info=infos[self.i])
        for i,a in enumerate(accounts):
            runners[a.id]=S(check=lambda:None,wait=lambda t:None,report_step=lambda t:None,log=lambda t:None)
            bridges[a.id]=Bridge(i)
        result=GroupTasks(accounts).beast_preflight(dict(members=accounts,arrived=runners),bridges)
        return result,calls
    def test_closed_booking_never_touches_party_or_formation(self):
        result,calls=self.check_booking([dict(open=False,guild='42')])
        self.assertIsInstance(result,PendingTask)
        self.assertIn('当前未开放',result.message)
        self.assertEqual([c[1] for c in calls],['daily_guild_beast_check','daily_step'])
    def test_missing_open_state_is_not_treated_as_closed(self):
        with self.assertRaises(Halt) as result:self.check_booking([dict(guild='42')])
        self.assertEqual(result.exception.code,'guild_booking_error')
    def test_same_guild_ready_and_kind_separate(self):
        result,calls=self.check_booking([dict(open=True,guild='42')]*3)
        self.assertIsNone(result);self.assertEqual(len(calls),6);self.assertEqual(KINDS['guild_beast'],5)
    def test_mixed_guild_never_forms_party(self):
        with self.assertRaises(Halt) as e:self.check_booking([dict(open=True,guild='42'),dict(open=True,guild='43')])
        self.assertEqual(e.exception.code,'guild_mismatch')
    def test_unknown_organization_never_proceeds(self):
        with self.assertRaises(Halt):self.check_booking([dict(open=True)])
    def test_defaults_disabled_parallel_and_customizable(self):
        rows=defaults(TASKS)
        for key in ('guild_war','guild_beast'):
            row=next(r for r in rows if r['id']==key)
            self.assertTrue(row['available']);self.assertFalse(row['enabled']);self.assertEqual(row['mode'],'parallel')
            self.assertIn(key,ACTIVITY_TASKS);self.assertIn(key,PARALLEL_TASKS)
        changed=restore_rows([dict(id='guild_beast',enabled=True,days=[0],start='14:00',end='17:00')],TASKS)
        self.assertEqual(next(r for r in changed if r['id']=='guild_beast')['days'],[0])
        self.assertEqual(default_config()['group_formations']['guild_beast'],1)
        self.assertEqual(OPS["daily_weekend_dharma"],72)
        self.assertEqual(OPS["daily_escort_reload"],73)
        self.assertEqual(len(set(OPS.values())),len(OPS))
    def test_check_interval_does_not_end_active_battle_after_five_minutes(self):
        row=next(r for r in defaults(TASKS) if r['id']=='guild_beast');row['enabled']=True
        before=datetime(2026,11,4,17,54,59,tzinfo=BEIJING)
        job=Plan([row],before).poll(before+timedelta(seconds=1),True)[0]
        self.assertEqual(datetime.fromisoformat(job['until']).strftime('%H:%M'),'18:00')
        self.assertEqual(datetime.fromisoformat(job['execution_until']).strftime('%H:%M'),'23:00')

    def test_due_merchant_is_serviced_before_beast_booking(self):
        rows=defaults(TASKS)
        beast=next(r for r in rows if r['id']=='guild_beast')
        market=next(r for r in rows if r['task']=='black_market')
        war=next(r for r in rows if r['task']=='guild_war')
        for row in (beast,market,war):row.update(enabled=True,days=[6],start='20:05',end='21:00')
        before=datetime(2026,11,22,20,4,59,tzinfo=BEIJING)
        plan=Plan([beast,market,war],before);now=before+timedelta(seconds=1)
        plan.poll(now,True)
        self.assertEqual([job['task'] for job in plan.pending(now)],['guild_war','black_market','guild_beast'])

if __name__=='__main__':unittest.main()
