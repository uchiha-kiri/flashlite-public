import json
import sys
import tempfile
import unittest
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from account_run_log import AccountRunLog
from completion_history import confirmed,remember
from market_potions import BEIJING
from task_board import Recorder,progress_state
from timetable import account_receipt,defaults
from workflows import TASKS

class TimetableCompletionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.a,self.b=[Path(self.temp.name)/'profiles'/(k*32) for k in ('a','b')]
        for p in (self.a,self.b):(p/'automation').mkdir(parents=True)
        self.at=datetime(2026,11,7,16,42,tzinfo=BEIJING)

    def test_another_device_completes_without_local_run(self):
        f=self.a/'automation/game-observation.json'
        f.write_text(json.dumps(dict(day=20261107,tick=int(self.at.timestamp()),mask=8191)))
        expected={'arena','wanted','strong','ninja_exam','home','home_orders','guild','infinite_illusion',
                  'skill_books','online_rewards','rank','spacetime'}
        data=progress_state(self.a,self.at)
        self.assertEqual(set(data['confirmed']),expected)
        for row in defaults(TASKS):
            if row['task'] in expected:self.assertEqual(account_receipt(row,self.at,data)['status'],'completed')
        self.assertFalse(confirmed(self.b,self.at))
        self.assertNotIn('spacetime',confirmed(self.a,self.at+timedelta(minutes=11)))
        overnight=self.at.replace(hour=23,minute=58)
        f.write_text(json.dumps(dict(day=20261107,tick=int(overnight.timestamp()),mask=8191)))
        self.assertEqual(set(confirmed(self.a,overnight+timedelta(minutes=4))),expected-{'rank','spacetime'})
        self.assertFalse(confirmed(self.a,overnight+timedelta(hours=6)))

    def test_remote_wheel_and_full_donation_follow_this_profiles_setting(self):
        folder=self.a/'automation'
        stamp=dict(day=20261107,tick=int(self.at.timestamp()),mask=64)
        (folder/'game-observation.json').write_text(json.dumps(stamp))
        self.assertIn('guild',confirmed(self.a,self.at))
        (folder/'settings.json').write_text(json.dumps(dict(guild_full_donation=True)))
        self.assertNotIn('guild',confirmed(self.a,self.at))
        (folder/'game-observation.json').write_text(json.dumps(dict(stamp,mask=192)))
        self.assertIn('guild',confirmed(self.a,self.at))

    def test_only_fully_claimed_activity_rewards_are_authoritative(self):
        (self.a/'automation/activity-hub-cycle.json').write_text(json.dumps(dict(day=20261107,mask=1<<27)))
        self.assertIn('activity_rewards',progress_state(self.a,self.at)['confirmed'])

    def test_game_receipt_survives_failed_recheck_only_for_original_account_and_day(self):
        with patch('task_board.now_beijing',return_value=self.at):
            r=Recorder(self.a,{});r.mark('quiz','completed','忍者测验奖励已领取，已退出测验')
            r.mark('quiz','stopped','已请求停止')
        row=next(x for x in defaults(TASKS) if x['id']=='quiz')
        data=progress_state(self.a,self.at)
        self.assertEqual(data['records']['quiz']['status'],'stopped')
        self.assertEqual(account_receipt(row,self.at,data)['status'],'completed')
        self.assertFalse(confirmed(self.b,self.at))
        self.assertFalse(confirmed(self.a,self.at+timedelta(days=1)))

    def test_settled_merchant_overrides_followup_error_for_its_account_and_slot(self):
        from timetable import completed_slot,row_progress
        now=self.at.replace(hour=20,minute=20)
        row=next(x for x in defaults(TASKS) if x['id']=='black_market_20')
        job=dict(key='slot20',task='black_market',status='interrupted',source='manual',
                 at=now.replace(minute=5).isoformat(),until=now.replace(hour=23,minute=0).isoformat(),
                 accounts=[dict(profile=str(p),status='failed',message='补查中断') for p in (self.a,self.b)],
                 plan_row=row)
        for profile,status in ((self.a,'settled'),(self.b,'uncertain')):
            receipt={'slot20':{'task':'black_market','status':status,'message':'黑市商人处理完成；后续补查中断'}}
            (profile/'automation/merchant-runs.json').write_text(json.dumps({'records':receipt}))
        self.assertEqual(row_progress(row,job,now,self.a,progress_state(self.a,now))[0],'finished')
        self.assertEqual(row_progress(row,job,now,self.b,progress_state(self.b,now))[0],'failed')
        self.assertEqual(completed_slot(self.a,job,now)['completed_tasks'],['black_market'])
        self.assertIsNone(completed_slot(self.b,job,now))

    def test_final_receipts_survive_later_skip_but_partial_rewards_do_not(self):
        from completion_history import terminal
        for key,detail in {
                'guild':'日常组织已结束：今日已捐 2700000 铜币；今日转盘次数已用尽（本次转盘 16 次并领取奖励）',
                'home':'日常家园完成：一键问好 12 名，已浇水，领取点券 19',
                'spacetime':'时空间挑战赛当前未开放，已跳过',
                'infinite_illusion':'无限幻象本轮确认扫荡 6 次'+''.join(f'；副本{i}：确认2次，剩余0次（2/2）' for i in (1,2,3)),
                'ninja_exam':'忍考扫荡已完成并退出','activity_rewards':'每日活跃度奖励：活跃度 100，已领取 3/3 档，本轮领取 1 档；全部领完'
                }.items():
            self.assertTrue(terminal(key,detail),key)
            remember(self.a,key,detail,self.at)
            self.assertEqual(confirmed(self.a,self.at)[key]['message'],detail)
        self.assertFalse(terminal('ninja_exam','忍考后台扫荡中'))
        self.assertFalse(terminal('guild','日常组织已结束：今日已捐满；组织贡献不足，剩余 2 次未转（本次转盘 1 次并领取奖励）'))
        self.assertFalse(terminal('home','许愿回报超时'))
        self.assertFalse(terminal('infinite_illusion','无限幻象本轮确认扫荡 1 次；副本1：确认1次，剩余1次，扫荡不可用，待检查'))

    def test_wanted_final_delivery_survives_interruption_but_hub_milestone_does_not_finish(self):
        from timetable import row_progress,completed_slot
        row=next(x for x in defaults(TASKS) if x['id']=='wanted')
        f=self.a/'automation/activity-hub-cycle.json'
        f.write_text(json.dumps({'day':20261107,'mask':1<<11}))
        with patch('task_board.now_beijing',return_value=self.at):
            r=Recorder(self.a,{});r.mark('wanted','stopped','轮换已中断')
            self.assertEqual(row_progress(row,None,self.at,self.a,progress_state(self.a,self.at))[0],'failed')
            r.mark('wanted','completed','今日通缉任务已完成并退出，继续下一项')
            r.mark('wanted','stopped','收尾时账号页面变化')
        state=progress_state(self.a,self.at)
        self.assertEqual(row_progress(row,None,self.at,self.a,state)[0],'finished')
        job=dict(task='wanted',plan_row=row,at=self.at.isoformat(),until=(self.at+timedelta(hours=1)).isoformat())
        self.assertEqual(completed_slot(self.a,job,self.at,state)['status'],'finished')

    def test_restore_only_personal_terminal_log_not_followers_or_partial_battles(self):
        path=AccountRunLog(self.a,'同名').path;path.parent.mkdir(parents=True)
        path.write_text('2026-11-07 12:00:00 | a | 组队副本 | 已跟随队长处理；组队副本奖励次数已用完，未购买次数\n'
                        '2026-11-07 12:00:05 | a | 强者降临 | 强者降临普通奖励次数已用完\n'
                        '2026-11-07 12:00:10 | a | 仙界竞技场（自动战斗） | 正在结算并领取奖励\n','utf8')
        self.assertEqual(set(confirmed(self.a,self.at)),{'strong'})
        self.assertFalse(confirmed(self.b,self.at))

    def test_hub_positive_flags_override_user_confirmation_closed_alone_does_not_count(self):
        remember(self.a,'cat_quiz','玩家确认',self.at,'user')
        f=self.a/'automation/activity-hub-cycle.json'
        f.write_text(json.dumps({'day':20261107,'mask':0}))
        self.assertEqual(confirmed(self.a,self.at)['cat_quiz']['source'],'user')
        self.assertNotIn('sage_arena',confirmed(self.a,self.at))
        f.write_text(json.dumps({'day':20261107,'mask':31}))
        self.assertEqual(set(confirmed(self.a,self.at)),{'cat_quiz','sage_arena','team'})
        self.assertEqual(confirmed(self.a,self.at)['cat_quiz']['source'],'hub')
        f.unlink();self.assertEqual(confirmed(self.a,self.at)['sage_arena']['source'],'hub')

    def test_five_am_clears_old_board_and_dashboard_without_clearing_new_calendar_rank(self):
        from task_board import board_day
        before=self.at.replace(hour=4,minute=59);after=before+timedelta(minutes=1)
        old={'tick':before.timestamp(),'status':'completed'}
        state={'day':str(before.date()),'records':{'home':old,'rank':old},'schedule':{'home':dict(old,task='home')}}
        hub=self.a/'automation/activity-hub-cycle.json'
        hub.write_text(json.dumps(dict(day=20261106,mask=1)))
        self.assertIn('team',confirmed(self.a,before))
        self.assertNotIn('team',confirmed(self.a,after))
        self.assertEqual(set(board_day(state,after)['records']),{'rank'})
        self.assertFalse(state['schedule'])
        hub.write_text(json.dumps(dict(day=20261107,mask=1)))
        self.assertNotIn('team',confirmed(self.a,after))
        self.assertIn('team',confirmed(self.a,after.replace(hour=7)))

    def test_stamina_cleanup_restores_green_from_this_game_days_sweep_journal(self):
        file=self.a/'automation/stamina-priorities.json'
        file.write_text(json.dumps({'infinite_illusion':'2026-11-07','skill_books':'2026-11-06'}))
        saved=confirmed(self.a,self.at+timedelta(hours=11))
        self.assertIn('infinite_illusion',saved)
        self.assertNotIn('skill_books',saved)
        self.assertNotIn('infinite_illusion',confirmed(self.a,self.at+timedelta(hours=13)))
    def test_full_game_state_can_finish_survival_and_wanted_beyond_training_milestones(self):
        f=self.a/'automation/activity-hub-cycle.json'
        f.write_text(json.dumps(dict(day=20261107,mask=(1<<9)|(1<<11)|(1<<1))))
        self.assertFalse(confirmed(self.a,self.at))
        f.write_text(json.dumps(dict(day=20261107,mask=(1<<9)|(1<<11)|(1<<24)|(1<<25)|(1<<26))))
        self.assertEqual(set(confirmed(self.a,self.at)),{'wanted','survival','sealed_ninja'})
        self.assertFalse(confirmed(self.b,self.at))

    def test_quiz_milestone_and_legacy_history_cannot_skip_question_or_reward_check(self):
        from completion_history import LEGACY_QUIZ_MILESTONE,FINAL_MESSAGES,FILE_NAME,cycle_start
        from timetable import Plan,completed_slot,slot_record
        row=next(r for r in defaults(TASKS) if r['id']=='quiz')
        row['enabled']=True
        job=Plan([row],self.at).poll(self.at,True,on_enable=True)[0]
        message=FINAL_MESSAGES['quiz'][0]
        job.update(status='finished',accounts=[
            dict(profile=str(profile),status='finished',completed_tasks=['quiz'],tasks={'quiz':value})
            for profile,value in ((self.a,LEGACY_QUIZ_MILESTONE),(self.b,message))])
        (self.a/'automation/activity-hub-cycle.json').write_text(json.dumps(dict(day=20261107,mask=4)))
        before=dict(status='completed',tick=self.at.timestamp(),source='hub',message=LEGACY_QUIZ_MILESTONE)
        for file,fields in ((FILE_NAME,dict(receipt_version=4,cycle=str(cycle_start(self.at).date()))),
                            ('task-board-state.json',dict(schedule={'quiz':before}))):
            (self.a/'automation'/file).write_text(json.dumps(dict(day=str(self.at.date()),records={'quiz':before},**fields)))
        data=progress_state(self.a,self.at)
        self.assertIn('quiz',data['hub_notes'])
        self.assertIsNone(completed_slot(self.a,dict(job,plan_row=row),self.at,data))
        self.assertEqual(completed_slot(self.b,dict(job,plan_row=row),self.at)['status'],'finished')
        self.assertEqual(len(slot_record(row,[job],self.at)['accounts']),1)
        restored=Plan([row],self.at,[job])
        self.assertEqual(restored.poll(self.at,True,on_enable=True)[0]['status'],'queued')

    def test_escort_receipt_per_account_per_day(self):
        rows={r['id']:r for r in defaults(TASKS)}
        remember(self.a,'escort','本时段押镖不可接取，已领取 1 次',self.at)
        self.assertNotIn('escort',confirmed(self.a,self.at))
        remember(self.a,'escort','押镖今日次数已用完，午间和晚间共用每日额度',self.at)
        for key in ('escort_am','escort_pm'):
            self.assertEqual(account_receipt(rows[key],self.at,progress_state(self.a,self.at))['status'],'completed')
        self.assertNotIn('escort',confirmed(self.b,self.at))
        self.assertNotIn('escort',confirmed(self.a,self.at+timedelta(days=1)))
    def test_escort_quota_finishes_both_windows_but_not_war_rounds(self):
        f=self.a/'automation/activity-hub-cycle.json'
        f.write_text(json.dumps({'day':20261107,'mask':(1<<13)|(1<<18)|(1<<21)|(1<<9)|(1<<5)}))
        state=progress_state(self.a,self.at);rows={r['id']:r for r in defaults(TASKS)}
        self.assertEqual(account_receipt(rows['guild_beast'],self.at,state)['status'],'completed')
        self.assertEqual(account_receipt(rows['escort_am'],self.at,state)['status'],'completed')
        self.assertEqual(account_receipt(rows['escort_pm'],self.at,state)['status'],'completed')
        self.assertIn('guild_war',state['hub_notes']);self.assertNotIn('guild_war',state['confirmed'])
        self.assertIn('survival',state['hub_notes']);self.assertNotIn('survival',state['confirmed'])
        self.assertTrue(rows['hub_login']['read_only']);self.assertFalse(rows['hub_login']['available'])
        self.assertEqual(account_receipt(rows['hub_login'],self.at,state)['status'],'completed')
