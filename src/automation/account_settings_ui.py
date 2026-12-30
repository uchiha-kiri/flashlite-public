"""Nonblocking, live-identity-bound settings import/export."""
import copy
import json
import re
import threading
from contextlib import closing
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog
from account_settings_transfer import bundle, identity, install, read_bundle
from engine import save_json

def require_selected(task, visible):
    # The task channel may remain pinned while the visible account changes.
    # Its revision is independent of the presentation channel's revision.
    if (task.path,task.target,task.target_pid) != (visible.path,visible.target,visible.target_pid):
        raise ValueError('当前显示账号与任务通道尚未对齐，未加载／导出设置')

def release_task_route(app):
    from helper_account_switch import finish_browsing
    if app.busy():raise ValueError('任务仍在运行，不能迁移设置')
    ctx = app.shared.read()
    # A main-window shortcut can pin the host without setting app.browsing.
    # Require an acknowledgement instead of trusting the helper's local flag.
    if not finish_browsing(ctx.owner):raise ValueError('主程序未确认当前账号，请更新主程序后重试')
    app.browsing = False
    return app.shared.read()

class AccountSettingsTransfer:
    def __init__(self, app, bar, settings):
        self.app = app
        self.reading = False
        self.view = None
        self.include_schedule = tk.BooleanVar(value=False)
        for title, mode in (('导出账号设置','export'),('加载账号设置','import')):
            button = ttk.Button(bar,text=title,command=lambda m=mode:self.start(m))
            button.pack(side='right',padx=3)
            app.editable.append(button)
        panel = ttk.LabelFrame(settings,text='账号设置迁移',padding=8)
        panel.grid(row=16,column=0,columnspan=3,sticky='ew',pady=10)
        ttk.Checkbutton(panel,text='加载时同时替换共用课程表和商人监视设置（影响所有已打开账号）',variable=self.include_schedule).pack(anchor='w')
        ttk.Label(panel,text='底部加载／导出按钮：队伍、商品选择和运行设置按游戏角色 ID 与区服核对。\n导出含共用课程表；默认加载只覆盖当前账号。不会迁移登录信息、完成记录或购买回执。',wraplength=720).pack(anchor='w',pady=4)

    def start(self, mode):
        a = self.app
        if a.busy():
            a.status.set('请在当前任务结束或停止后加载／导出账号设置');return
        try:
            ctx = release_task_route(a)
            if not ctx.path:raise ValueError('请先进入游戏角色')
            from winbridge import SharedContext
            self.view = SharedContext(a.shared.name+'.View')
            require_selected(ctx,self.view.read())
            if Path(ctx.path) != a.profile:a.load_profile(ctx)
            if not a.save(update_resource_plan=False):
                self.release();return
            from winbridge import Backend
            backend = Backend(a.shared,a.config)
            backend.validate()
            require_selected(ctx,backend.context)
            require_selected(backend.context,self.view.read())
            self.reading = True
            a.stop.clear();a.set_running(True)
            if mode == 'export':
                name = re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',ctx.name).strip(' .') or '账号'
                filename = filedialog.asksaveasfilename(parent=a.root,title='导出当前账号设置',initialfile=name+'-FlashLite设置.json',defaultextension='.json',filetypes=[('FlashLite 账号设置','*.json')])
            else:
                filename = filedialog.askopenfilename(parent=a.root,title='加载当前账号设置（须角色 ID 和区服相同）',filetypes=[('FlashLite 账号设置','*.json')])
            if not filename:
                self.release();return
            backend.validate()
            require_selected(backend.context,self.view.read())
            a.log('账号设置迁移开始：'+mode+'；文件='+filename+'；当前标签='+ctx.name)
            config = copy.deepcopy(a.config)
            t = a.timetable
            schedule = copy.deepcopy(dict(rows=t.plan.rows,enabled=t.enabled.get(),merchant_watch=sorted(t.merchant_watch),merchant_paused=t.merchant_paused))
            include_schedule = self.include_schedule.get()
            def check():
                if a.stop.is_set():raise ValueError('已停止设置迁移')
                backend.validate()
                require_selected(backend.context,self.view.read())
            def work():
                try:
                    from native_bridge import NativeBridge
                    with closing(NativeBridge(backend)) as bridge:
                        who = bridge.request('daily_commission_identity',check)
                    check()
                    if who.get('code')!='ok':raise ValueError('读取当前游戏角色 ID 失败：'+str(who.get('message') or who.get('code')))
                    who = identity(who)
                    if mode == 'export':
                        path = Path(ctx.path)/'automation'/'shop-orders.json'
                        shops = json.loads(path.read_text('utf-8-sig')) if path.exists() else {}
                        catalog = Path(ctx.path)/'automation'/'shop-catalog.json'
                        catalogs = json.loads(catalog.read_text('utf-8-sig')) if catalog.exists() else {}
                        for key, rules in shops.items():
                            for item, rule in rules.get('items',{}).items():
                                name = catalogs.get(key,{}).get(item,{}).get('name')
                                if name:rule['name'] = name
                        data = bundle(who,ctx.name,config,shops,schedule)
                    else:data = read_bundle(filename,who)
                    check();result = (who,data)
                except Exception as error:result = str(error)
                a.events.put(('settings_transfer',mode,filename,backend,result,include_schedule))
            a.status.set('正在核对当前角色 ID 与区服…')
            threading.Thread(target=work,daemon=True).start()
        except Exception as error:
            self.release();a.status.set('账号设置迁移失败：'+str(error))

    def release(self):
        if getattr(self,'view',None):
            self.view.close();self.view=None
        self.reading = False
        self.app.set_running(False)

    def finished(self, mode, filename, backend, result, include_schedule):
        a = self.app
        try:
            if isinstance(result,str):raise ValueError(result)
            if a.stop.is_set():raise ValueError('已停止设置迁移')
            backend.validate()
            if getattr(self,'view',None):require_selected(backend.context,self.view.read())
            who, data = result
            profile = Path(backend.context.path)
            if profile != a.profile:raise ValueError('账号已切换，未应用设置')
            if mode == 'export':
                save_json(Path(filename),data)
                message = '账号设置已导出：'+filename
            else:
                t = a.timetable
                current = dict(version=3,daily_source='timetable',main_path=str(t.main_path),records=copy.deepcopy(t.plan.records))
                backup = install(profile,data,who,t.path if include_schedule else None,current)
                if include_schedule:
                    from timetable import Plan
                    from market_potions import now_beijing
                    options = data['schedule']
                    t.plan = Plan(options['rows'],now_beijing(),current['records'])
                    t.enabled.set(options['enabled']);t.merchant_watch=set(options['merchant_watch']);t.merchant_paused=options['merchant_paused']
                    t.last_tick=0
                    a.clear_market_queue('加载共用课程表，清理旧待执行时点')
                a.load_profile(backend.context)
                a.shop_settings.profile=profile;a.shop_settings.draw()
                t.render()
                message = '账号设置已加载；'+('共用课程表和监视设置已同步；' if include_schedule else '共用课程表未改动；')+'原设置备份：'+str(backup)
            a.log(message);a.status.set(message)
        except Exception as error:
            message = '账号设置迁移失败：'+str(error)
            a.log(message);a.status.set(message)
        finally:self.release()
