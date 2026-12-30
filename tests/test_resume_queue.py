import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import Runner, Halt, PendingTask
from workflows import TASKS, default_config
from resume_queue import new_round, prepare_accounts, Checkpoint, read_round, without_checkpoint
from group_tasks import GroupTasks


class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.accounts=[S(id=str(i),path=str(Path(self.tmp.name)/str(i)),name='号'+str(i),runnable=True) for i in range(5)]
        self.config=default_config()
        self.keys=['survival','strong','rank']
        self.config['tasks']={k:{'enabled':k in self.keys} for k in TASKS}
        self.config['_checkpoint']=new_round(self.config,'daily',True,True,self.accounts[0].path)
        prepare_accounts(self.config,self.accounts)

    def runner(self,config=None,index=0):
        config=copy.deepcopy(config or self.config)
        b=S(shared=S(read=lambda:S(path=self.accounts[index].path)),validate=lambda:None,native_mode=True)
        r=Runner(b,None,config,lambda s:None,lambda *a:None)
        r.wait=lambda seconds:None
        return r

    def test_retired_task_in_existing_round_keeps_other_receipts(self):
        from resume_queue import read_round, load, save_json
        directory=self.accounts[0].path/'automation' if isinstance(self.accounts[0].path,Path) else Path(self.accounts[0].path)/'automation'
        for filename in ('continue-round.json','continue-state.json'):
            path=directory/filename
            record=load(path);record['queue'].insert(0,'signin')
            if 'states' in record:record['states']['survival']={'status':'completed'}
            save_json(path,record)
        meta=read_round(directory)
        self.assertEqual(Checkpoint(directory.parent,meta).remaining(),['strong','rank'])

    def test_preparation_precedes_group_and_task(self):
        calls=[];runner=self.runner()
        runner.backend.prepare_task=lambda r,key:calls.append('prepare:'+key)
        runner.group_executor=lambda r,key,fn:(calls.append('group:'+key),fn(r))[1]
        with patch.dict(TASKS,{'survival':('生存演习',lambda r:calls.append('task:survival'))},clear=True):
            runner.run({'survival':{'enabled':True}})
        self.assertEqual(calls,['prepare:survival','group:survival','task:survival'])

    def test_failure_retries_current_then_remaining_never_completed(self):
        calls=[]
        def fail(r):calls.append('strong');raise Halt('failure','test')
        functions={'survival':('生存演习',lambda r:calls.append('survival')),'strong':('强者',fail),'rank':('排位',lambda r:calls.append('rank'))}
        with patch.dict(TASKS,functions,clear=True):
            with self.assertRaises(Halt):self.runner().run(self.config['tasks'])
            saved=Checkpoint(self.accounts[0].path,self.config['_checkpoint'])
            self.assertEqual(saved.remaining(),['strong','rank'])
            self.assertEqual(saved.data['states']['strong']['status'],'stopped')
            config=copy.deepcopy(self.config);config['_continue']=True
            functions['strong']=('强者',lambda r:calls.append('strong'))
            with patch.dict(TASKS,functions,clear=True):self.runner(config).run(config['tasks'])
        self.assertEqual(calls,['survival','strong','strong','rank'])
        self.assertEqual(Checkpoint(self.accounts[0].path,self.config['_checkpoint']).remaining(),[])

    def test_stop_between_tasks_preserves_success_receipt(self):
        runner=self.runner()
        runner.wait=lambda seconds:(_ for _ in ()).throw(Halt('F8','cancelled'))
        with patch.dict(TASKS,{'survival':('生存演习',lambda r:'done'),'strong':('强者',lambda r:'done')},clear=True):
            with self.assertRaises(Halt):runner.run(self.config['tasks'])
        checkpoint=Checkpoint(self.accounts[0].path,self.config['_checkpoint'])
        self.assertEqual(checkpoint.data['states']['survival']['status'],'completed')
        self.assertEqual(checkpoint.remaining(),['strong','rank'])

    def test_pending_and_running_are_not_completion(self):
        checkpoint=Checkpoint(self.accounts[0].path,self.config['_checkpoint'])
        checkpoint.mark('survival','completed');checkpoint.mark('strong','running','等回执');checkpoint.mark('rank','pending','冷却')
        self.assertEqual(Checkpoint(self.accounts[0].path,self.config['_checkpoint']).remaining(),['strong','rank'])

    def test_all_accounts_seeded_before_first_action_and_restart_from_any_tab(self):
        for a in self.accounts:
            meta=read_round(Path(a.path)/'automation')
            self.assertEqual(meta['id'],self.config['_checkpoint']['id'])
            self.assertEqual(Checkpoint(a.path,meta).remaining(),self.keys)

    def test_resume_preserves_original_groups_excludes_new_accounts(self):
        config=copy.deepcopy(self.config);config['_continue']=True
        extra=S(id='new',path=str(Path(self.tmp.name)/'new'),name='新号',runnable=True)
        selected,remaining,groups=prepare_accounts(config,[self.accounts[4],self.accounts[1],extra])
        self.assertEqual([a.id for a in selected],['1','4'])
        self.assertEqual(groups,{'1':0,'4':1})
        g=GroupTasks(selected,remaining,groups)
        self.assertEqual([[a.id for a in group] for group in g.groups],[['1'],['4']])
        self.assertFalse((Path(extra.path)/'automation/continue-state.json').exists())

    def test_finished_account_is_not_waited_on_for_group_task(self):
        class Groups(GroupTasks):
            def lead(self,state,key,function):return [a.id for a in state['members']]
        a=self.accounts[:2]
        groups=Groups(a,task_members={a[0].id:set(),a[1].id:{'team'}})
        runner=S(report_step=lambda text:None,check=lambda:None)
        self.assertEqual(groups.run_group(a[1],runner,'team',None),[a[1].id])

    def test_completed_round_does_not_restart(self):
        for a in self.accounts:
            c=Checkpoint(a.path,self.config['_checkpoint'])
            for key in self.keys:c.mark(key,'completed')
        self.config['_continue']=True
        with self.assertRaises(Halt) as cm:prepare_accounts(self.config,self.accounts)
        self.assertEqual(cm.exception.code,'resume_complete')

    def test_changed_round_not_mixed(self):
        meta=copy.deepcopy(self.config['_checkpoint']);meta['id']='different'
        with self.assertRaises(Halt):Checkpoint(self.accounts[0].path,meta)

    def test_expired_record_cannot_resume_yesterday(self):
        p=Path(self.accounts[0].path)/'automation/continue-round.json'
        data=json.loads(p.read_text('utf8'));data['day']='2000-01-01';p.write_text(json.dumps(data),'utf8')
        with self.assertRaises(Halt) as cm:read_round(p.parent)
        self.assertEqual(cm.exception.code,'resume_expired')

    def test_background_run_does_not_write_manual_checkpoint(self):
        p=Path(self.accounts[0].path)/'automation/continue-state.json';before=p.read_bytes()
        config=without_checkpoint(self.config)
        with patch.dict(TASKS,{'survival':('生存演习',lambda r:'done')},clear=True):self.runner(config).run(config['tasks'])
        self.assertEqual(p.read_bytes(),before)
        self.assertNotIn('_checkpoint',config)

    def test_missing_record_is_not_inferred_from_human_logs(self):
        with self.assertRaises(Halt) as cm:read_round(Path(self.tmp.name)/'unknown')
        self.assertEqual(cm.exception.code,'resume_missing')

    def test_game_button_keeps_single_account_even_with_group_task_selected(self):
        import app
        from unittest.mock import Mock
        a=app.App.__new__(app.App);a.busy=lambda:False;a.save=Mock(return_value=True)
        a.config=default_config();a.config['tasks']['team']['enabled']=True
        a.recent_logs=[];a.stop=Mock();a.profile=Path(self.accounts[0].path)
        a.shared=S(read=lambda:S(path=str(a.profile),allowed=1,name='主号'))
        a.log=Mock();a.record_failure=Mock();a.release_hotkey=Mock();a.set_running=Mock()
        a.states={};a.status=Mock();a.root=Mock();a.timetable_data=lambda:{}
        a.market_enabled=S(get=lambda:False);a.resources_schedule=S(enabled=S(get=lambda:False))
        with patch('app.App.arm_run_view'),patch('app.StopHotkey') as hotkey,patch('app.Backend'),patch('task_board.remaining',return_value=['team','home']):
            hotkey.return_value.start.return_value=True
            self.assertTrue(a.start(quick_task='daily_remaining'))
        self.assertFalse(a.batch_mode);self.assertFalse(a.parallel_mode)
        self.assertEqual([k for k,v in a.active_config['tasks'].items() if v['enabled']],['team','home','activity_rewards','training_record','hub_spring'])
        self.assertTrue(a.active_config['_board_single'])

    def test_ui_resume_restores_old_queue_instead_of_current_checkboxes(self):
        import app
        from unittest.mock import Mock
        a=app.App.__new__(app.App);a.busy=lambda:False;a.save=Mock(return_value=True)
        a.config=default_config();a.config['tasks']['home']['enabled']=True
        a.recent_logs=[];a.stop=Mock();a.profile=Path(self.accounts[0].path)
        a.shared=S(read=lambda:S(path=str(a.profile),allowed=1,name='主号'))
        a.log=Mock();a.record_failure=Mock();a.release_hotkey=Mock();a.set_running=Mock()
        a.states={};a.status=Mock();a.root=Mock()
        a.market_enabled=S(get=lambda:False);a.resources_schedule=S(enabled=S(get=lambda:False))
        with patch('app.App.arm_run_view'),patch('app.StopHotkey') as hotkey,patch('app.Backend'):
            hotkey.return_value.start.return_value=True
            self.assertTrue(a.start(continuation=self.config['_checkpoint']))
        self.assertEqual([k for k,v in a.active_config['tasks'].items() if v['enabled']],self.keys)
        self.assertTrue(a.active_config['_continue']);self.assertTrue(a.parallel_mode)
        self.assertEqual(a.active_config['_checkpoint']['id'],self.config['_checkpoint']['id'])
        self.assertTrue(a.config['tasks']['home']['enabled'])


if __name__=='__main__':unittest.main()
