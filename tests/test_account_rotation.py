from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from datetime import datetime
import tempfile,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import Halt
from rotation import AccountRotation,MerchantReceipt,slot_expired,profile_root
from market_potions import BEIJING,day_slots,MarketPlan

class Route:
    def __init__(self,accounts):self.accounts=list(accounts);self.switches=[];self.interrupted=False
    def snapshot(self):
        if self.interrupted:raise Halt('manual switch','rotation_interrupted')
        return list(self.accounts)
    def select(self,account):
        self.snapshot();self.switches.append(account.name)
        return next((a for a in self.accounts if a.id==account.id),None)

class RotationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.accounts=[NS(id=n,name=n,path=str(Path(self.temp.name)/n),target=i+1,runnable=True) for i,n in enumerate('ABC')]
        self.route=Route(self.accounts);self.calls=[]
        self.slot=day_slots(datetime(2026,11,1,8,tzinfo=BEIJING))[0]
    def execute(self,a,slot):self.calls.append((a.name,bool(slot)));return {'status':'finished','message':'done'}
    def runner(self,execute=None,**kwargs):return AccountRotation(self.route,lambda:None,execute or self.execute,**kwargs)
    def test_circular_order_snapshot_only_and_return_main(self):
        def run(a,s):
            if a.name=='B':self.route.accounts.append(NS(id='D',name='D',path='D',runnable=True))
            return self.execute(a,s)
        r=self.runner(run);r.run(self.accounts[1].path)
        self.assertEqual(self.calls,[('B',False),('C',False),('A',False)])
        self.assertEqual(self.route.switches,['B','C','A','B']);self.assertTrue(r.returned)
    def test_closed_and_offline_accounts_are_skipped(self):
        self.accounts[1].runnable=False
        def run(a,s):
            self.route.accounts=[x for x in self.route.accounts if x.id!='C']
            return self.execute(a,s)
        results=self.runner(run).run(self.accounts[0].path)
        self.assertEqual([r['status'] for r in results],['finished','skipped','skipped'])
        self.assertEqual(self.calls,[('A',False)])
    def test_failed_account_does_not_repeat_or_block_later_accounts(self):
        def run(a,s):self.calls.append(a.name);return {'status':'failed' if a.name=='B' else 'finished'}
        self.runner(run).run(self.accounts[0].path);self.assertEqual(self.calls,list('ABC'))
    def test_manual_intervention_stops_without_forcing_return(self):
        def run(a,s):self.route.interrupted=True;return self.execute(a,s)
        with self.assertRaises(Halt):self.runner(run).run(self.accounts[0].path)
        self.assertEqual(self.route.switches,['A'])
    def test_stop_after_first_account_does_not_select_next_or_restore(self):
        stop=[False]
        def check():
            if stop[0]:raise Halt('F8','cancelled')
        def run(a,s):stop[0]=True;return self.execute(a,s)
        with self.assertRaises(Halt):AccountRotation(self.route,check,run).run(self.accounts[1].path)
        self.assertEqual(self.route.switches,['B'])
    @patch('rotation.slot_expired',return_value=False)
    def test_due_shopping_waits_for_account_boundary_and_returns_main(self,_):
        pending=[self.slot];done=[]
        r=self.runner(next_slot=lambda:pending.pop(0) if pending else None,slot_done=lambda s,rows:done.append(rows))
        r.run(self.accounts[0].path)
        self.assertEqual(self.calls,[('A',False),('A',True),('B',True),('C',True),('B',False),('C',False)])
        self.assertEqual(self.route.switches,['A','A','B','C','A','B','C','A'])
        self.assertEqual(len(done[0]),3)
    @patch('rotation.slot_expired',return_value=False)
    def test_per_account_receipts_prevent_duplicate_slot_purchases(self,_):
        self.runner().run(self.accounts[0].path,self.slot)
        self.runner().run(self.accounts[0].path,self.slot)
        self.assertEqual(self.calls,[('A',True),('B',True),('C',True)])
        self.assertTrue(all(MerchantReceipt(Path(a.path)/'automation').read()['handled']==[self.slot.key] for a in self.accounts))
    @patch('rotation.slot_expired',return_value=False)
    def test_uncertain_purchase_is_reserved_and_never_retried(self,_):
        def fail(a,s):raise Halt('uncertain','native_timeout')
        with self.assertRaises(Halt):self.runner(fail).run(self.accounts[0].path,self.slot)
        self.assertFalse(MerchantReceipt(Path(self.accounts[0].path)/'automation').reserve(self.slot))
    def test_expiry_is_next_actual_refresh_not_next_delayed_run(self):
        self.assertFalse(slot_expired(self.slot,datetime(2026,11,1,10,59,59,tzinfo=BEIJING)))
        self.assertTrue(slot_expired(self.slot,datetime(2026,11,1,11,0,tzinfo=BEIJING)))
    def test_busy_schedule_queues_even_while_selected_account_is_offline(self):
        import app,queue
        a=app.App.__new__(app.App);a.profile=Path(self.accounts[0].path)
        a.market_plan=MarketPlan(datetime(2026,11,1,8,4,59,tzinfo=BEIJING));a.market_last_poll=0
        a.market_enabled=NS(get=lambda:True);a.market_state={'records':[],'handled':[]};a.pending_markets=queue.Queue()
        a.busy=lambda:True;a.log=lambda s:None;a.save_market_state=lambda:None;a.render_market_plan=lambda n:None
        with patch('app.now_beijing',return_value=datetime(2026,11,1,8,5,tzinfo=BEIJING)):
            a.market_tick(NS(path=self.accounts[2].path,allowed=0))
        self.assertEqual(a.pending_markets.get_nowait().key,self.slot.key)
        self.assertEqual(a.market_state['records'][0]['status'],'queued')
    def test_schedule_owner_does_not_follow_manual_profile_switches(self):
        import app
        a=app.App.__new__(app.App);a.market_initialized=True;a.market_owner=Path('A');a.market_main_path=Path('A')
        a.profile=Path('B');a.render_market_plan=lambda n:None
        a.load_market_plan();self.assertEqual(a.market_owner,Path('A'));self.assertEqual(a.market_main_path,Path('A'))
    def test_global_preferences_use_existing_private_data_root(self):
        root=Path(self.temp.name)
        self.assertEqual(profile_root(root),root)
        self.assertEqual(profile_root(root/'profiles'/('a'*32)),root)
        self.assertNotEqual(profile_root(root/'profiles'/'wrong-name'),root)
    def test_schedule_save_failure_does_not_publish_purchase_job(self):
        import app,queue
        a=app.App.__new__(app.App);a.profile=Path(self.accounts[0].path)
        a.market_plan=MarketPlan(datetime(2026,11,1,8,4,59,tzinfo=BEIJING));a.market_last_poll=0
        a.market_enabled=NS(get=lambda:True);a.market_state={'records':[],'handled':[]};a.pending_markets=queue.Queue()
        a.busy=lambda:True;a.log=lambda s:None;a.render_market_plan=lambda n:None
        def fail():raise OSError('disk full')
        a.save_market_state=fail
        with patch('app.now_beijing',return_value=datetime(2026,11,1,8,5,tzinfo=BEIJING)):
            a.market_tick(NS(path=self.accounts[2].path,allowed=0))
        self.assertTrue(a.pending_markets.empty())
        self.assertEqual(a.market_state['records'][0]['status'],'stopped')
    def test_serial_worker_uses_only_each_profiles_settings_including_exam_resume(self):
        import app,queue,threading,logging
        from engine import save_json
        from workflows import default_config
        helper=app.App.__new__(app.App)
        helper.profile=Path(self.accounts[0].path)
        helper.active_config=default_config()
        helper.active_config.update(cat_bet=True,forge_kind=1,group_formations={'guild_war':8},guild_full_donation=True)
        helper.active_config['tasks']={k:{'enabled':True} for k in ('cat_quiz','resource_forge','guild_war','ninja_exam')}
        local=dict(cat_bet=False,forge_kind=2,group_formations={'guild_war':3},guild_full_donation=False)
        save_json(Path(self.accounts[1].path)/'automation/settings.json',local)
        # C has no settings. It must inherit application defaults only.
        helper.shared=NS(read=lambda:NS(path=str(Path(self.temp.name)/self.route.switches[-1])))
        helper.stop=threading.Event();helper.events=queue.Queue();helper.pending_markets=queue.Queue()
        helper.active_market_slot=None;helper.batch_main_path=helper.profile;helper.batch_start_context=None
        helper.logger=logging.getLogger('serial-config-test');helper.log=lambda *args,**kw:None
        helper.last_diagnostic=None
        self.route.close=lambda:None
        seen=[]
        class FakeRunner:
            def __init__(self,backend,resources,config,*args,**kwargs):
                self.name=Path(backend.context.path).name
                self.config=config;self.pending_tasks=[];self.check=lambda:None
                self.deferred_tasks=['ninja_exam'] if self.name=='B' and config['_defer_exam'] else []
            def completion_message(self):return 'done'
            def run(self,tasks):
                c=self.config
                seen.append((self.name,c['cat_bet'],c['forge_kind'],c['group_formations']['guild_war'],
                             c['guild_full_donation'],c['_defer_exam'],c['_exam_sweep_resume'],
                             [key for key,row in tasks.items() if row['enabled']]))
        with patch('app.AccountBridge',return_value=self.route),patch('app.Runner',FakeRunner),patch(
                'app.Backend',side_effect=lambda shared,cfg:NS(context=shared.read())):
            helper.work_batch()
        selected=list(helper.active_config['tasks'])
        self.assertEqual(seen,[('A',True,1,8,True,True,False,selected),
                               ('B',False,2,3,False,True,False,selected),
                               ('C',True,4,1,False,True,False,selected),
                               ('B',False,2,3,False,False,True,['ninja_exam'])])
        self.assertTrue(all(r['status']=='finished' for r in helper.batch_outcome['accounts']))
        self.assertEqual(helper.active_config['group_formations'],{'guild_war':8})
        self.assertTrue(all(t['enabled'] for t in helper.active_config['tasks'].values()))

    def test_app_worker_uses_same_tasks_but_separate_account_results(self):
        import app,queue,threading,logging,json
        from workflows import default_config
        helper=app.App.__new__(app.App);ctx=[NS(path=self.accounts[0].path)]
        helper.shared=NS(read=lambda:ctx[0]);helper.profile=Path(self.accounts[0].path)
        helper.stop=threading.Event();helper.events=queue.Queue();helper.pending_markets=queue.Queue()
        helper.active_market_slot=None;helper.batch_main_path=helper.profile;helper.batch_start_context=None
        helper.active_config=default_config();helper.active_config['tasks']['wanted']['enabled']=True
        helper.logger=logging.getLogger('rotation-test');helper.log=lambda *args,**kw:None
        helper.last_diagnostic=None
        original_select=self.route.select
        def choose(a):
            value=original_select(a)
            if value:ctx[0]=NS(path=a.path)
            return value
        self.route.select=choose;self.route.close=lambda:None
        calls=[]
        class FakeRunner:
            def __init__(self,backend,resources,config,log,progress,stop,**kwargs):
                self.path=backend.context.path;self.progress=progress;self.log=log;self.check=lambda:None
                self.pending_tasks=[]
            def completion_message(self):return '本次任务队列完成'
            def run(self,tasks):
                calls.append((Path(self.path).name,[k for k,v in tasks.items() if v['enabled']]))
                self.progress('wanted','进行中');self.log('fixture work')
                if self.path.endswith('B'):raise Halt('fixture timeout','native_timeout')
                self.progress('wanted','完成')
            def diagnostic(self,error):return {'code':error.code,'reason':str(error),'step':'fixture','task':'wanted'}
        with patch('app.AccountBridge',side_effect=lambda *args:self.route),patch('app.Backend',side_effect=lambda shared,cfg:NS(context=shared.read())),patch('app.Runner',FakeRunner),patch('app.write_report',side_effect=lambda data,*args:Path(data)/'fixture-report.html'):
            helper.work_batch()
        self.assertEqual(calls,[(name,['wanted','hub_spring']) for name in ('A','B','C')])
        self.assertTrue(helper.batch_outcome['returned_to_main'])
        self.assertEqual([r['status'] for r in helper.batch_outcome['accounts']],['finished','failed','finished'])
        for a in self.accounts:
            record=json.loads((Path(a.path)/'automation'/'last-run.json').read_text('utf8'))
            self.assertEqual(record['result'],'fixture timeout' if a.name=='B' else '本次任务队列完成')

if __name__=='__main__':unittest.main()
