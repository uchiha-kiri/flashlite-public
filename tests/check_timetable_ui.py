"""Hidden Tk fixture with isolated settings. Never opens or controls a game."""
import os,sys,tempfile,json,time
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace as S
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
import tkinter as tk
from app import App
from workflows import default_config
from engine import save_json

with tempfile.TemporaryDirectory(prefix='flashlite-timetable-') as temp,patch.dict(os.environ,LOCALAPPDATA=temp):
    base=Path(temp);profile=base/'profiles'/('1'*32);profile.mkdir(parents=True)
    save_json(base/'automation'/'rotation-settings.json',dict(enabled=True,main_path=str(profile),main_name='fixture'))
    save_json(base/'automation'/'resource-schedule.json',dict(enabled=True,tasks=['resource_ninja'],forge_kind=4))
    ctx=S(path=str(profile),owner=0,name='fixture',allowed=1,target=0,revision=1)
    shared=S(name='Local\\FlashLiteMissingTimetableFixture',read=lambda:ctx,close=lambda:None)
    root=tk.Tk();root.withdraw()
    try:
        # Initialization must not dispatch a real-time midnight merchant job before the fixture takes control.
        with patch('timetable_ui.Timetable.tick'):
            a=App(root,shared);root.update_idletasks()
        t=a.timetable
        from tkinter import ttk
        style=ttk.Style(root)
        assert style.theme_use()=='clam'
        for option in ('background','foreground'):
            rules=style.map(t.tree.cget('style'),query_opt=option)
            assert not any(rule[:-1]==('!disabled','!selected') for rule in rules),rules
            assert any('selected' in rule[:-1] for rule in rules),rules
        assert not root.winfo_viewable() and t.managed and t.enabled.get()
        assert a.book.tab(a.book.select(),'text')=='任务课程表'
        assert a.start_button.master.winfo_reqwidth()<=a.start_button.master.winfo_width()
        assert t.clear_button.winfo_height()==t.clear_button.winfo_reqheight()
        assert a.module_button.cget('text')=='模块管理'
        assert t.tree['displaycolumns'][:3]==('enabled','task','state')
        assert len({str(t.tree.tag_configure(tag,'background')) for tag in
                    ('supported','finished','failed','running','compatibility')})==5
        with patch.object(a,'running',True),patch.object(a,'parallel_mode',False,create=True):
            a.refresh_account_labels(S(name='甲'),S(name='乙'))
            assert a.account.get()=='乙' and a.execution_account.get()=='甲'
            a.parallel_mode=True
            with patch.object(a,'parallel_reporter','丙'):
                a.refresh_account_labels(S(name='甲'),S(name='乙'))
                assert a.account.get()=='乙' and '丙' in a.execution_account.get()
        a.refresh_account_labels(ctx,ctx)
        assert a.execution_account.get()=='空闲'
        with patch.object(t,'run_current') as start,patch('timetable_ui.messagebox.askyesno',side_effect=(False,True)) as ask:
            t.clear_button.invoke()
            assert not start.called and not t.reading and ask.call_args.kwargs['default']=='no'
            t.clear_button.invoke()
            start.assert_called_once_with(retry_errors='clear_completed')
            assert not t.reading
        assert t.tree.item('escort_am','tags')==('supported',)
        assert not t.tree.exists('signin')
        assert t.tree.item('online_rewards','tags')==('supported',)
        assert str(t.tree.tag_configure('supported','foreground'))=='#000000'
        assert str(t.tree.tag_configure('pending','foreground'))=='#888888'
        assert len([r for r in t.plan.rows if r['enabled'] and r['task']=='black_market'])==6
        assert next(r for r in t.plan.rows if r['task']=='resource_ninja')['enabled']
        assert not next(r for r in t.plan.rows if r['task']=='resource_scroll')['enabled']
        from datetime import datetime
        from market_potions import BEIJING
        from task_board import Recorder
        stamp=datetime(2026,11,7,12,12,tzinfo=BEIJING)
        second=base/'profiles'/('2'*32)
        weekend=next(r for r in t.plan.rows if r['id']=='weekend_dharma')
        with patch('task_board.now_beijing',return_value=stamp),patch('timetable_ui.now_beijing',return_value=stamp):
            weekend['enabled']=True
            for selected,count,state,note in ((profile,3,'completed','领奖完成'),(second,0,'stopped','等待战斗超时')):
                recorder=Recorder(selected,{})
                recorder.note_weekend([(2,count,3)],{} if count else {'2':note})
                recorder.mark('weekend_dharma',state,note)
            with patch.object(a,'busy',return_value=True):
                for selected,tag,box,name,note in ((profile,'finished','☑','甲','领奖完成'),(second,'failed','☑','乙','等待战斗超时'),(profile,'finished','☑','甲','领奖完成')):
                    t.show_account(selected,name)
                    assert t.tree.item('weekend_dharma','values')[0]==box
                    assert t.tree.item('weekend_dharma','tags')==(tag,)
                    assert t.tree.item('weekend:2','tags')==(tag,)
                    assert name in t.account_step.get() and note in t.account_step.get()
                    assert int(t.progress['value'])==(1 if tag=='finished' else 0)
                    assert int(t.progress['maximum'])==sum(r['enabled'] and r['available'] for r in t.watch_rows())
                    assert t.counts['failed'][1].get()==('异常 1' if tag=='failed' else '异常 0')
                    t.tree.selection_set('weekend_dharma')
                    t.show_selection()
                    assert note in t.selection_note.get()
                t.show_account(base/'new','丙')
                assert t.tree.item('weekend_dharma','tags')==('supported',)
                assert not t.tree.exists('weekend:2')
            weekend['enabled']=False
        from completion_history import FINAL_MESSAGES
        stamp_clear=datetime(2026,11,7,12,15,tzinfo=BEIJING)
        with patch('task_board.now_beijing',return_value=stamp_clear),patch('timetable_ui.now_beijing',return_value=stamp_clear),patch('account_bridge.AccountBridge') as bridge,patch('app.messagebox.showerror') as alert,patch.object(t,'tick'):
            Recorder(second,{}).mark('survival','completed',FINAL_MESSAGES['survival'][0])
            t.show_account(second,'乙')
            assert t.tree.item('survival','tags')==('finished',)
            t.tree.selection_set('survival')
            rows_before=t.tree.get_children()
            bridge.return_value.snapshot.return_value=[S(path=second,name='乙')]
            t.run_current(retry_errors='clear_completed')
            deadline=time.monotonic()+4
            while t.reading and time.monotonic()<deadline:
                root.update();time.sleep(.01)
            assert not alert.called,alert.call_args
            assert '已清理 1 个已打开账号' in a.status.get()
            assert t.tree.get_children()==rows_before and t.tree.selection()==('survival',)
            assert t.tree.item('survival','tags')==('supported',)
            assert not t.tree.exists('weekend:2')
            assert a.save(update_resource_plan=False) and not alert.called
        t.show_account(profile,'甲')
        with patch.object(a,'busy',return_value=True):
            t.enabled.set(False);t.toggle()
            t.enabled.set(True);t.toggle()
            assert any(r['status']=='queued' and r['task']=='resource_ninja' for r in t.plan.records)
        a.request_stop();assert not t.enabled.get()
        assert '日常任务' not in [a.book.tab(x,'text') for x in a.book.tabs()]
        from timetable import Plan
        other=base/'profiles'/('3'*32)
        home=next(r for r in t.plan.rows if r['id']=='home')
        home=dict(home,enabled=True,start='00:00',end='24:00')
        t.plan=Plan([home],stamp);t.merchant_watch.clear()
        with patch('task_board.now_beijing',return_value=stamp),patch('timetable_ui.now_beijing',return_value=stamp),patch('account_bridge.AccountBridge') as bridge,patch.object(a,'start',return_value=True) as start:
            Recorder(profile,{}).mark('home','completed','已领取')
            bridge.return_value.snapshot.return_value=[S(path=profile,name='甲'),S(path=other,name='乙')]
            a.start_button.invoke()
            deadline=time.monotonic()+4
            while not start.called and time.monotonic()<deadline:
                root.update();time.sleep(.01)
            assert start.call_count==1 and not t.enabled.get()
            job=start.call_args.kwargs['schedule_job']
            assert job['task']=='home' and job['manual_scan'] and job['main_path']==str(profile)
            assert not json.loads((profile/'automation/task-board.json').read_text('utf8'))['rows']
            assert [r['key'] for r in json.loads((other/'automation/task-board.json').read_text('utf8'))['rows']]==['home']
        saved=json.loads(t.path.read_text('utf8'));assert not saved['enabled']
        assert a.shared.read().path==str(profile)
        print(json.dumps(dict(passed=True,hidden_ui=True,weekly_table=True,supported_black=True,pending_gray=True,legacy_migration=True,f8_pauses=True)))
    finally:
        if 'a' in locals():
            a.quick_activity.close()
            if a.logger:
                for h in list(a.logger.handlers):h.close();a.logger.removeHandler(h)
        root.destroy()
