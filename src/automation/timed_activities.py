"""Timed activity page previews and question choice; no desktop mouse input."""
import random
import threading
import time
from tkinter import ttk, messagebox


def choose_cat_answer(info, database, matcher):
    options=info.get('options')
    if not isinstance(options,list) or not 2 <= len(options) <= 4 or not all(isinstance(x,str) for x in options):
        raise ValueError('喵问答选项数据不完整')
    excluded=info.get('excluded',[])
    if not isinstance(excluded,list) or any(type(x) is not int or not 0 <= x < len(options) for x in excluded):
        raise ValueError('喵问答排除选项无效')
    allowed=[x for x in range(len(options)) if x not in excluded]
    if not allowed:raise ValueError('喵问答没有可选择的答案')
    # A text-only database cannot identify an image attached to the question.
    choice=None if info.get('hasImage') else matcher(info.get('question',''),options,database)
    if choice in allowed:return choice,'题库匹配'
    return random.choice(allowed),'随机选择未排除选项（无可靠题库答案）'


def open_activity_page(bridge, mode, check, wait=time.sleep, clock=time.monotonic):
    if mode not in ('world_boss','cat_quiz','jinchuuriki','rebel'):raise ValueError('未知活动')
    limit=clock()+45
    state=bridge.request('daily_'+mode+'_page',check)
    while True:
        check()
        if state.get('code')!='ok':raise ValueError(state.get('message') or state.get('code') or '活动入口未加载，请更新并刷新游戏')
        if state.get('task')!=mode:raise ValueError('活动测试任务已变化')
        if state.get('done'):return state.get('message') or '活动页面已打开'
        if not state.get('running'):raise ValueError(state.get('message') or '活动页面未能打开')
        if clock()>=limit:raise ValueError('等待活动页面超时，游戏可能尚未开放此入口')
        wait(.2)
        state=bridge.request('daily_step',check)


class ActivityPages:
    def __init__(self, app, parent, row):
        self.app=app;self.reading=False
        panel=ttk.LabelFrame(parent,text='活动页面测试',padding=8)
        panel.grid(row=row,column=0,columnspan=2,sticky='ew',pady=(10,0))
        for i,(mode,title) in enumerate((('world_boss','九尾入侵'),('cat_quiz','喵问答'),('jinchuuriki','拯救人柱力'),('rebel','叛忍再临'))):
            button=ttk.Button(panel,text='打开'+title+'（测试）',command=lambda key=mode:self.open(key))
            button.grid(row=i//2,column=i%2,sticky='w',padx=(0,8));app.editable.append(button)
        ttk.Label(panel,text='只打开当前账号的原生页面，不报名、不战斗、不作答。未开放时显示游戏原提示。',wraplength=700,style='Hint.TLabel').grid(row=2,column=0,columnspan=2,sticky='w',pady=(5,0))
        bet=ttk.Checkbutton(panel,text='自动喵问答：支持当前得票最多者（每期一次，最多 10 万铜币）',variable=app.cat_bet)
        bet.grid(row=3,column=0,columnspan=2,sticky='w',pady=(8,0));app.editable.append(bet)

    def open(self,mode):
        a=self.app
        if a.busy() or not a.profile:return
        from engine import Halt
        from native_bridge import NativeBridge
        from winbridge import Backend,StopHotkey
        try:
            backend=Backend(a.shared,a.config);backend.validate()
            a.stop.clear();a.stop.reason='已停止活动页面测试';a.stop.code='cancelled'
            a.stop.user_requested=False
            a.hotkey=StopHotkey(a.stop)
        except Exception as error:
            messagebox.showerror('无法打开活动',str(error),parent=a.root);return
        self.reading=True;a.set_running(True);a.status.set('正在打开活动页面，保留游戏原有开放条件…')
        def check():
            if a.stop.is_set():raise Halt(getattr(a.stop,'reason','已停止'),'cancelled')
            backend.validate()
        def work():
            bridge=None;ok=False
            try:
                bridge=NativeBridge(backend)
                result=open_activity_page(bridge,mode,check)
                ok=True
            except Exception as error:result=str(error)
            finally:
                if bridge:
                    try:
                        now=a.shared.read();before=backend.context
                        if (now.target,now.revision,now.path)==(before.target,before.revision,before.path):
                            state=bridge.request('daily_read',lambda:None)
                            if state.get('task')==mode and state.get('info',{}).get('preview'):
                                bridge.request('daily_stop',lambda:None)
                    except Exception:pass
                    bridge.close()
            a.events.put(('activity_page_result',mode,ok,result))
        threading.Thread(target=work,daemon=True).start()

    def finished(self,mode,ok,result):
        a=self.app;self.reading=False;a.release_hotkey();a.set_running(False)
        a.log(('活动页面测试：' if ok else '活动页面测试未完成：')+result)
        a.status.set(result)
