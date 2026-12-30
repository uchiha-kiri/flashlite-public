"""First-win rotation runs only from the game UI, even with older profiles."""
from datetime import timedelta
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/automation'))
from account_settings_transfer import clean_settings, clean_schedule
from completion_history import confirmed, terminal, FILE_NAME
from daily_native import NATIVE_TASKS, run_native_daily
from engine import NeedUser, save_json
from market_potions import now_beijing
from module_status import MODULE_TASKS
from native_bridge import OPS
from parallel_tasks import account_config
from resume_queue import Checkpoint, new_round, prepare_accounts, read_round
from task_board import board_day
from timetable import defaults, Plan, restore_rows, single_job
from workflows import TASKS, DAILY_TASKS, ACTIVITY_TASKS, PARALLEL_TASKS, default_config


class FirstWinTests(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.profile=Path(folder.name)
        self.account=SimpleNamespace(path=str(self.profile), id="A", name="A")
        self.directory=self.profile/'automation'
        self.directory.mkdir()
        self.now=now_beijing()
        self.legacy=dict(id='arena_first',task='arena_first',enabled=True,available=True)

    def test_not_offered_to_daily_activities_or_single_run(self):
        for tasks in (TASKS,DAILY_TASKS,ACTIVITY_TASKS,PARALLEL_TASKS,NATIVE_TASKS,
                      default_config()['tasks'],MODULE_TASKS['ArenaPlugin'],MODULE_TASKS['PrewarPlugin']):
            self.assertNotIn('arena_first',tasks)
        self.assertNotIn('arena_first_leader',default_config())
        self.assertIn('arena',DAILY_TASKS)
        self.assertIn('arena_rank',ACTIVITY_TASKS)
        self.assertNotIn('arena_first',{row['task'] for row in defaults(TASKS)})
        with self.assertRaises(ValueError):single_job(self.legacy,self.profile,self.now)

    def test_old_queued_and_retry_jobs_never_start(self):
        rows=restore_rows([self.legacy],TASKS)
        self.assertNotIn('arena_first',{row['task'] for row in rows})
        job=dict(task='arena_first',row_id='arena_first',label='首胜',key='first',
                 at=self.now.isoformat(),until=(self.now+timedelta(hours=1)).isoformat(),
                 status='queued',message='')
        other=dict(job,task='arena',row_id='arena',key='ordinary')
        plan=Plan(rows,self.now,[job,dict(job,key='retry',status='failed'),other])
        self.assertEqual([r['key'] for r in plan.records],['ordinary'])
        self.assertEqual([r['task'] for r in plan.pending(self.now)],['arena'])

    def test_settings_import_parallel_and_manual_round_forget_old_preferences(self):
        old=default_config()
        old['arena_first_leader']=True
        old['tasks']={'arena_first':{'enabled':True},'arena':{'enabled':True}}
        save_json(self.directory/'settings.json',old)
        for config in (clean_settings(old),account_config(old,self.account,self.profile),
                       account_config(old,self.account,self.profile/'other')):
            self.assertNotIn('arena_first',config['tasks'])
            self.assertNotIn('arena_first_leader',config)
            self.assertTrue(config['tasks']['arena']['enabled'])
        self.assertNotIn('arena_first',{r['task'] for r in clean_schedule(dict(rows=[self.legacy]))['rows']})
        self.assertEqual(new_round(old,'daily',True,True,self.profile)['queue'],['arena'])

    def test_resume_skips_legacy_rotation_but_keeps_other_progress(self):
        cfg=default_config()
        meta=cfg['_checkpoint']=new_round(cfg,'daily',True,True,self.profile)
        meta['queue']=['rank','arena']
        prepare_accounts(cfg,[self.account])
        # Simulate files saved before the standalone button existed.
        meta['queue'].insert(1,'arena_first')
        save_json(self.directory/'continue-round.json',meta)
        path=self.directory/'continue-state.json'
        state=json.loads(path.read_text('utf8'))
        state.update(queue=meta['queue'],current='arena_first',states=dict(
            rank=dict(status='completed'),arena_first=dict(status='pending')))
        save_json(path,state)
        resumed=read_round(self.directory)
        self.assertEqual(resumed['queue'],['rank','arena'])
        checkpoint=Checkpoint(self.profile,resumed)
        self.assertEqual(checkpoint.remaining(),['arena'])
        self.assertIsNone(checkpoint.data['current'])
        self.assertNotIn('arena_first',checkpoint.data['states'])

    def test_old_receipts_do_not_mark_ordinary_arena_complete(self):
        note='竞技场首胜已核对完成，原阵容已确认'
        self.assertFalse(terminal('arena_first',note))
        self.assertFalse(terminal('arena',note))
        old=dict(status='completed',tick=self.now.timestamp(),message=note)
        state=board_day(dict(day=str(self.now.date()),current=dict(key='arena_first'),
                       records={'arena_first':old},schedule={'arena_first':old}),self.now)
        self.assertNotIn('current',state)
        self.assertFalse(state['records'])
        self.assertFalse(state['schedule'])
        confirmed(self.profile,self.now,{})
        path=self.directory/FILE_NAME
        data=json.loads(path.read_text('utf8'))
        data['records']['arena_first']=old
        save_json(path,data)
        self.assertNotIn('arena_first',confirmed(self.profile,self.now,{'arena_first':note}))

    def test_old_operation_ids_are_reserved_and_never_dispatched(self):
        self.assertEqual((OPS['daily_arena_first'],OPS['daily_arena_first_leader']),(87,88))
        for op in ('arena_first','arena_first_leader'):
            with self.assertRaises(NeedUser) as caught:
                run_native_daily(None,op,lambda _:self.fail("legacy operation reached bridge"))
            self.assertEqual(caught.exception.code,'retired_task')
