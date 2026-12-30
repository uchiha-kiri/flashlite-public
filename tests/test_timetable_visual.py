"""Actual Tk controls with isolated plans, no IPC and no game activity."""
from pathlib import Path
import copy
import gc
import sys
import unittest
import tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/automation'))
from timetable_ui import Timetable
from timetable_visual import today, days_text, preview_queue
from timetable import Plan, defaults
from workflows import TASKS
from market_potions import BEIJING

STAMP=datetime(2026,12,26,16,42,tzinfo=BEIJING)


def fixture(parent):
    app=SimpleNamespace(theme_name='leaf',theme_assets=ROOT/'assets',profile=Path('A'),
                        root=parent, busy=lambda: False)
    table=Timetable(app,parent)
    keys=('survival','team','wanted','home','ninja_exam','guild_beast','black_market_17',
          'online_rewards','guild','weekend_dharma','escort_am','rank','arena','worship')
    raw={r['id']:r for r in defaults(TASKS)}
    rows=[dict(raw[k],enabled=k!='arena') for k in keys]
    next(r for r in rows if r['id']=='guild_beast')['start']='16:40'
    table.plan=Plan(rows,STAMP)
    table.view_profile=app.profile
    table.view_name='测试甲'
    table.enabled.set(True)
    table.compatibility_blocked=lambda:{'ninja_exam':'待适配 · DungeonPlugin'}
    table.plan.records=[dict(key='q1',task='home',row_id='home',at=STAMP.isoformat(),
                             until=(STAMP+timedelta(hours=1)).isoformat(),label='日常家园',status='queued'),
                        dict(key='q2',task='rank',row_id='rank',at=(STAMP-timedelta(hours=1)).isoformat(),
                             until=(STAMP-timedelta(minutes=1)).isoformat(),label='排位战',status='queued')]
    table.paint_data={'day':str(STAMP.date()),'records':{
        k:dict(status=status,message=message,tick=STAMP.timestamp())
        for k,status,message in (('survival','completed','奖励已领取'),('team','completed','今日次数已用完'),
                                 ('guild_beast','stopped','未能确认组队'),('wanted','running','第 3 / 5 次 · 追踪目标'),
                                 ('online_rewards','completed','三档已领取'))},
        'weekend':{'rows':[(2,1,3)]}}
    table.render()
    return table


@unittest.skipUnless(sys.platform=='win32','Windows desktop widgets')
class ScheduleVisualTests(unittest.TestCase):
    def setUp(self):
        patcher=patch('timetable_ui.now_beijing',return_value=STAMP)
        patcher.start()
        self.addCleanup(patcher.stop)
        root=self.root=tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        self.addCleanup(root.update_idletasks)
        self.scale=max(1.,root.winfo_fpixels('1i')/96)
        self.style=ttk.Style(root)
        self.style.theme_use('clam')
        self.frame=ttk.Frame(root)
        self.frame.place(x=0,y=0,width=1050,height=655)
        root.geometry('1050x655')
        self.table=fixture(self.frame)
        root.update_idletasks()

    def test_bulk_selection_locked_while_filtered_or_running(self):
        t=self.table
        t.merchant_watch={'black_market'}
        state=(t.plan.rows,t.plan.records,t.merchant_watch)
        original=copy.deepcopy(state)
        with patch.object(t,'safe_save',return_value=True) as save:
            for key,busy,hint in [('failed',False,'全部'),('all',True,'任务结束')]:
                with patch.object(t.app,'busy',return_value=busy):
                    t.visual.filters[key].invoke()
                    t.render()
                    self.assertIn(hint,t.visual.bulk_hint.get())
                    for button in (t.visual.bulk_on,t.visual.bulk_off):
                        self.assertTrue(button.instate(['disabled']))
                        button.invoke()
                    t.select_all(True)
                    t.select_all(False)
                    save.assert_not_called()
                    self.assertEqual((t.plan.rows,t.plan.records,t.merchant_watch),original)
            t.render()
            self.assertTrue(t.visual.bulk_on.instate(['!disabled']))
            self.assertTrue(t.visual.bulk_off.instate(['!disabled']))
            t.visual.bulk_off.invoke()
            save.assert_called_once()
            self.assertFalse(t.merchant_watch)
            self.assertFalse(any(r['enabled'] for r in t.plan.rows))

    def test_switch_retains_selection_and_schedule(self):
        t=self.table
        before=copy.deepcopy((t.plan.rows,t.plan.records))
        t.tree.selection_set('wanted')
        order=t.tree.get_children()
        self.assertTrue(t.visual.watching.get().endswith('17:05'))
        self.assertEqual(t.visual.data[2][0],'通缉任务')
        self.assertEqual(t.visual.data[3][0],'日常家园')
        self.assertEqual(t.plan.records[1]['status'],'queued')
        self.assertIn('weekend:2',t.tree.get_children('weekend_dharma'))
        for w,h in [(1050,655),(700,410)]:
            self.frame.place_configure(width=round(w*self.scale),height=round(h*self.scale))
            self.root.update_idletasks()
            for name in ('classic','simple','leaf'):
                t.apply_theme(name)
                self.root.update_idletasks()
                self.assertEqual(t.visual.theme,name)
                if name!='simple':
                    self.assertIsNotNone(t.visual.art)
                    t.apply_theme(name)
                    canvas=t.visual.canvas
                    self.assertIn(str(t.visual.art),[canvas.itemcget(i,'image')
                                  for i in canvas.find_all() if canvas.type(i)=='image'])
                if w==1050:self.assertEqual(t.tree.xview(),(0.0,1.0))
                self.assertEqual(t.tree.get_children(),order)
                self.assertEqual(t.tree.selection(),('wanted',))
                self.assertEqual(t.tree['displaycolumns'][:3],('enabled','task','state'))
                self.assertEqual('一' in t.tree['displaycolumns'],name=='simple' and w==1050)
                self.assertEqual(t.clear_button.winfo_reqheight(),t.clear_button.winfo_height())
                self.assertGreater(t.tree.winfo_height(),100)
                self.assertEqual(len({str(t.tree.tag_configure(k,'background')) for k in
                                  ('supported','finished','running','failed','compatibility')}),5)
        self.assertEqual((t.plan.rows,t.plan.records),before)

    def test_filters_reattach_same_rows_and_refresh_account(self):
        t=self.table
        order=t.tree.get_children()
        before=copy.deepcopy((t.plan.rows,t.plan.records))
        t.tree.selection_set('ninja_exam')
        for k,keys in [('running',('wanted',)),('compatibility',('ninja_exam',)),
                       ('finished',('survival','team','online_rewards')),('failed',('guild_beast',))]:
            t.visual.filters[k].invoke()
            self.assertEqual(t.tree.get_children(),keys)
            t.render()
            self.assertEqual(t.tree.get_children(),keys)
            self.assertFalse(t.tree.selection())
        t.view_name='测试乙'
        t.view_profile=Path('B')
        t.paint_data={}
        t.render()
        self.assertFalse(t.tree.get_children())
        self.assertFalse(t.tree.exists('weekend:2'))
        self.assertEqual(t.visual.data[2][0],'暂无执行任务')
        t.visual.filters['all'].invoke()
        self.assertEqual(t.tree.get_children(),order)
        self.assertEqual((t.plan.rows,t.plan.records),before)
        self.assertEqual(t.tree.item('wanted','values')[0],'☑')
        self.assertEqual(t.tree.item('arena','values')[0],'☐')

    def test_undispatched_summary_only_considers_this_account(self):
        t=self.table
        t.plan.records[0]['retry_profiles']=['B']
        self.assertEqual(preview_queue(t,STAMP,{},set())[0],'暂无排队任务')
        t.plan.records[0]['retry_profiles']=['A']
        self.assertEqual(preview_queue(t,STAMP,{'home':'inactive'},set())[0],'暂无排队任务')
        t.enabled.set(False)
        t.render()
        self.assertFalse(t.visual.watching.get())
        self.assertEqual(t.visual.data[3][0],'暂无排队任务')
        t.paint_data['records']['wanted']['tick']-=100
        t.render()
        self.assertEqual(t.visual.data[2][0],'暂无执行任务')

    def test_day_and_rollover(self):
        self.assertEqual(days_text([2,5]),'周三、六')
        overnight=dict(days=[4],end='次日05:00')
        self.assertTrue(today(overnight,STAMP.replace(hour=4)))
        self.assertFalse(today(overnight,STAMP.replace(hour=5,minute=0)))


def tearDownModule():
    gc.collect()
