"""Offline checks for compatibility waits, stamina ordering and targeted recovery."""
import json
import sys
import tempfile
from datetime import datetime,timedelta
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import NeedUser,PendingTask,Runner
from market_potions import BEIJING
from module_status import Compatibility
from module_trust import BASELINE
from timetable import Plan,completed_slot,defaults,result_state,row_progress
from workflows import TASKS,run_ninja_exam,run_skill_books,stamina_tail

NOW=datetime(2026,12,26,11,20,tzinfo=BEIJING)
WAIT='待适配 · com.tencent.morefun.naruto.plugin.dungeon.view.reward::SimpleDungeonRewardsWindow'


def report(status='verified_sidecar',source='new',when=NOW,module='DungeonPlugin',baseline=BASELINE):
    return Compatibility(dict(baseline=baseline,checked_at=when.isoformat(),modules=[
        dict(module=module,source_sha256=source,status=status,baked_sha256='baked')]))


class StaminaTests(unittest.TestCase):
    def runner(self,blocked=None):
        return SimpleNamespace(config={'_compatibility_blocked':blocked or {},
            '_stamina_tasks':['infinite_illusion','skill_books']},check=Mock(),log=Mock())

    def test_shared_windows_and_bath(self):
        block=report('changed').blocked
        self.assertTrue({'team','hub_plenty','skill_books','infinite_illusion','ninja_exam'}<=set(block))
        self.assertNotIn('hub_spring',block)
        with patch('workflows.stamina_task') as spend,patch('workflows.run_native_daily',return_value='done') as start:
            stamina_tail(self.runner(block))
            spend.assert_not_called()
            self.assertEqual([c.args[1] for c in start.call_args_list],['spring'])

    def test_preserve_stamina_without_blocking_exam_or_spring(self):
        r=self.runner(report('manual_review',module='InfiniteIdolPlugin').blocked)
        with patch('workflows.stamina_task') as spend,patch('workflows.run_native_daily',return_value='done') as start:
            self.assertIsInstance(run_skill_books(r),PendingTask)
            self.assertEqual(run_ninja_exam(r),'done')
            self.assertEqual(stamina_tail(r),'done')
            spend.assert_not_called()
            self.assertEqual([c.args[1] for c in start.call_args_list],['exam','spring'])

    def test_runtime_wait_does_not_move_to_exam(self):
        error=NeedUser('old','native_daily_error',{'code':'bridge_error','message':'module_not_patched:IdolMainView'})
        backend=SimpleNamespace(validate=Mock())
        runner=Runner(backend,None,self.runner().config,Mock(),Mock())
        runner.wait=Mock()
        with patch('workflows.stamina_task',side_effect=error) as spend,patch('workflows.run_native_daily',return_value='done') as start:
            runner.run({k:{'enabled':True} for k in ('infinite_illusion','skill_books','ninja_exam','hub_spring')})
        self.assertEqual(spend.call_count,1)
        self.assertEqual(runner.pending_tasks,['infinite_illusion','skill_books'])
        self.assertEqual(runner.completed_tasks,{'ninja_exam','hub_spring'})
        self.assertEqual([c.args[1] for c in start.call_args_list],['exam','spring'])

    def test_nested_failure_and_ambiguous_reply(self):
        r=self.runner()
        error=NeedUser('old','native_daily_error',{'code':'bridge_error','message':'module_not_patched:IdolMainView'})
        with patch('workflows.stamina_task',side_effect=error),patch('workflows.run_native_daily',return_value='done') as start:
            run_ninja_exam(r)
            self.assertEqual([c.args[1] for c in start.call_args_list],['exam'])
        with patch('workflows.stamina_task',side_effect=NeedUser('unknown','timeout')):
            with self.assertRaises(NeedUser):run_ninja_exam(self.runner())

    def test_independent_runners_only_consult_their_own_account(self):
        with tempfile.TemporaryDirectory() as root,patch('market_potions.now_beijing',return_value=NOW),\
                patch('workflows.stamina_task',return_value='done') as spend,\
                patch('workflows.run_native_daily',return_value='done') as start:
            profile=Path(root)/'A'
            (profile/'automation').mkdir(parents=True)
            row=dict(tick=NOW.timestamp(),message=WAIT,status='pending')
            (profile/'automation/task-board-state.json').write_text(json.dumps(dict(records={'infinite_illusion':row})))
            runner=self.runner()
            runner.board=SimpleNamespace(profile=profile)
            run_ninja_exam(runner)
            spend.assert_not_called()
            other=self.runner()
            other.board=SimpleNamespace(profile=Path(root)/'B')
            run_ninja_exam(other)
        self.assertEqual([c.args[1] for c in spend.call_args_list],['infinite_illusion','skill_books'])
        self.assertEqual([c.args[1] for c in start.call_args_list],['exam','awake_materials','exam'])

    def test_one_shot_has_no_prerequisite_or_materials(self):
        r=self.runner()
        r.config['_single_run']=True
        with patch('workflows.stamina_task',return_value='done') as spend,patch('workflows.run_native_daily',return_value='done') as start:
            run_skill_books(r)
            run_ninja_exam(r)
            stamina_tail(r)
        self.assertEqual([c.args[1] for c in spend.call_args_list],['skill_books'])
        self.assertEqual([c.args[1] for c in start.call_args_list],['exam','spring'])


class CompatibilityRetryTests(unittest.TestCase):
    def prepare(self,key='infinite_illusion'):
        self.row=next(dict(r,enabled=True) for r in defaults(TASKS) if r['id']==key)
        self.task=self.row['task']
        self.plan=Plan([self.row],NOW)
        self.job=self.plan.poll(NOW,True,on_enable=True,daily_round=True)[0]
        self.first=dict(profile='A',status='finished',waiting_tasks=[self.task],tasks={self.task:WAIT})
        self.job.update(status='pending',accounts=[
            self.first,dict(profile='B',status='finished',completed_tasks=[self.task]),
            dict(self.first,profile='C',status='failed'),dict(self.first,profile='D')],manual_hold_profiles=['D'])
        self.old=NOW-timedelta(minutes=5)
        self.data=dict(day=str(NOW.date()),records={self.task:dict(status='pending',message=WAIT,tick=self.old.timestamp())})

    def retry(self,snapshot,enabled=True):
        with patch('task_board.progress_state',return_value=self.data):
            return self.plan.retry_compatibility(NOW,snapshot,enabled)

    def test_recover_legacy_wait_for_only_the_matching_account(self):
        self.prepare()
        self.assertFalse(self.retry(report(),False))
        self.assertEqual(self.retry(report()),[self.job])
        self.assertEqual(self.job['retry_profiles'],['A'])
        query=dict(self.job,plan_row=self.row)
        self.assertIsNone(completed_slot('A',query,NOW,self.data))
        for other in ('B','C','D','new'):
            self.assertIsNotNone(completed_slot(other,query,NOW,{}))
        self.job.update(status='pending')
        self.plan=Plan([self.row],NOW,self.plan.records)
        self.assertFalse(self.retry(report()))

    def test_timestamp_alone_cannot_requeue_a_new_wait(self):
        self.prepare()
        report(when=self.old).record_waits(self.task,[self.first],self.old)
        self.assertFalse(self.retry(report()))
        self.assertFalse(self.retry(report(module='ExamPlugin')))
        self.assertFalse(self.retry(report(source='old',when=self.old)))
        self.assertTrue(self.retry(report(source='replacement')))

    def test_changed_status_or_baseline_reopens_verified_dependency(self):
        for status,baseline in [('changed',BASELINE),('verified_sidecar','other')]:
            self.prepare()
            report(status,baseline=baseline).record_waits(self.task,[self.first],self.old)
            self.assertTrue(self.retry(report()))

    def test_unknown_failed_expired_edited_and_completed_are_never_replayed(self):
        self.prepare()
        for snapshot in (report('needs_attention'),report('manual_review'),report(source=''),report(baseline='')):
            self.assertFalse(self.retry(snapshot))
        self.job['status']='interrupted'
        self.assertFalse(self.retry(report()))
        self.job['status']='pending'
        self.data['records'][self.task]['status']='completed'
        self.assertFalse(self.retry(report()))
        self.data['records'][self.task]['status']='stopped'
        self.assertFalse(self.retry(report()))
        self.data['records'][self.task]['status']='pending'
        self.row['enabled']=False
        self.assertFalse(self.retry(report()))
        self.row.update(enabled=True,end='10:00')
        self.assertFalse(self.retry(report()))
        self.job.update(until=self.old.isoformat())
        self.assertFalse(self.retry(report()))

    def test_never_reopen_transactions(self):
        for key in ('black_market_11','spacetime_potion','guild'):
            self.prepare(key)
            self.assertFalse(self.retry(report()))

    def test_short_runtime_class_and_unrecognized_module(self):
        self.assertTrue(report().recovered('待适配 · SimpleDungeonRewardsWindow',NOW.timestamp()-1))
        self.assertFalse(report().recovered('待适配 · SomeOtherWindow',NOW.timestamp()-1))

    def test_timetable_reacts_once_to_new_report_while_another_job_is_running(self):
        from timetable_ui import Timetable
        self.prepare()
        with tempfile.TemporaryDirectory() as root,patch('timetable_ui.now_beijing',return_value=NOW),\
                patch('task_board.progress_state',return_value=self.data):
            ctx=SimpleNamespace(path='A',name='A',allowed=True)
            path=Path(root)/'compatibility.json'
            table=Timetable.__new__(Timetable)
            table.app=SimpleNamespace(compatibility_path=path,busy=lambda:True,log=Mock())
            table.managed=True
            table.plan=self.plan
            table.view_profile=Path('A')
            table.show_account=table.render=Mock()
            table.enabled=SimpleNamespace(get=lambda:True)
            table.active_merchants=lambda:set()
            table.manual_keys=set()
            table.safe_save=Mock(return_value=True)
            table.last_tick=0
            table.tick(ctx)
            self.assertEqual(self.job['status'],'pending')
            path.write_text(json.dumps(dict(baseline=BASELINE,checked_at=NOW.isoformat(),
                modules=[dict(module='DungeonPlugin',source_sha256='new',status='verified_sidecar')])))
            table.last_tick=0
            table.tick(ctx)
            self.assertEqual(self.job['retry_profiles'],['A'])
            table.last_tick=0
            table.tick(ctx)
            table.safe_save.assert_called_once()

    def test_stale_helper_baseline_cannot_reopen_a_wait(self):
        self.prepare()
        wrong=report(baseline='previous-helper')
        self.assertFalse(wrong.recovered(WAIT,self.old.timestamp()))
        with patch('task_board.progress_state') as read:
            self.assertFalse(self.plan.retry_compatibility(NOW,wrong,True))
            read.assert_not_called()
        self.assertIn(self.task,report('changed',baseline='previous-helper').blocked)
        self.assertTrue(self.retry(report()))

    def test_legacy_wait_is_not_a_finished_task_or_receipt(self):
        self.prepare()
        old=dict(profile='A',status='finished',tasks={self.task:WAIT})
        self.job.update(status='finished',accounts=[old])
        self.assertEqual(result_state(self.job),'pending')
        self.assertEqual(row_progress(self.row,self.job,NOW,'A',{})[:2],('pending',WAIT))
        old.update(completed_tasks=[self.task])
        self.data['records'][self.task]['status']='completed'
        self.assertEqual(row_progress(self.row,self.job,NOW,'A',self.data)[:2],('pending',WAIT))
        self.assertEqual(completed_slot('A',dict(self.job,plan_row=self.row),NOW,self.data)['status'],'pending')
        self.assertFalse(self.retry(report()))

    def test_unreadable_profile_does_not_block_verified_sibling(self):
        self.prepare()
        self.job['accounts'].append(dict(self.first,profile='E'))
        log=Mock()
        def read(profile,now):
            if profile=='A':raise PermissionError('locked')
            return self.data
        with patch('task_board.progress_state',side_effect=read):
            self.assertEqual(self.plan.retry_compatibility(NOW,report(),True,log=log),[self.job])
            self.assertEqual(self.job['retry_profiles'],['E'])
            query=dict(self.job,plan_row=self.row)
            self.assertIsNotNone(completed_slot('A',query,NOW))
            self.assertIsNone(completed_slot('E',query,NOW))
        log.assert_called_once()
        self.assertIn('locked',log.call_args.args[0])
        self.assertIn('A',log.call_args.args[0])

    def test_purchase_module_manual_review(self):
        self.assertEqual(set(report('manual_review',source=None,module='RankingStorePlugin').blocked),
                         {'black_market','traveling_market'})
        self.assertFalse(report('needs_attention',source=None,module='RankingStorePlugin').blocked)


class PollRecoveryTests(unittest.TestCase):
    def helper(self):
        import app,queue
        helper=app.App.__new__(app.App)
        helper.root=Mock()
        helper.log=Mock()
        helper.events=queue.Queue()
        helper.resume_selected=Mock()
        helper.shared=SimpleNamespace(read=lambda:SimpleNamespace(path=''))
        helper.busy=lambda:False
        helper.view_context=lambda ctx:ctx
        helper.refresh_account_labels=Mock()
        helper.shop_settings=Mock()
        helper.quick_activity=Mock()
        helper.timetable=Mock()
        helper.market_tick=Mock()
        helper.resources_schedule=Mock()
        helper.monitor_status=Mock()
        return helper

    def test_unknown_poll_exception_is_logged_and_next_ticket_still_runs(self):
        helper=self.helper()
        helper.timetable.tick.side_effect=[RuntimeError('test failure'),None]
        with self.assertRaisesRegex(RuntimeError,'test failure'):helper.poll()
        self.assertIn('RuntimeError: test failure',helper.log.call_args.args[0])
        helper.root.after.assert_called_once_with(150,helper.poll)
        helper.events.put(('batch_account','slot','B',None,{'test':True}))
        helper.root.after.call_args.args[1]()
        helper.timetable.batch_account.assert_called_once_with('slot','B',None,{'test':True})
        helper.monitor_status.poll.assert_called_once_with(helper)

    def test_read_error_keeps_other_monitors_running(self):
        helper=self.helper()
        helper.timetable.tick.side_effect=PermissionError('locked')
        helper.poll()
        self.assertIn('locked',helper.log.call_args.args[0])
        helper.market_tick.assert_called_once()
        helper.resources_schedule.tick.assert_called_once()
        helper.monitor_status.poll.assert_called_once_with(helper)
        helper.root.after.assert_called_once_with(150,helper.poll)

    def test_closed_assistant_does_not_reschedule(self):
        from engine import Halt
        helper=self.helper()
        helper.market_plan=None
        helper.status=Mock()
        helper.owner_hwnd=1
        helper.close=Mock()
        helper.resume_selected.side_effect=Halt('closed')
        with patch('app.U.IsWindow',return_value=False):helper.poll()
        helper.close.assert_called_once()
        helper.root.after.assert_not_called()
