from __future__ import annotations
import argparse
import copy
import ctypes as C
from ctypes import wintypes as W
from datetime import datetime
from collections import deque
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import queue
import sys
if __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "--local-exchange":
    try:
        from local_exchange import run_mapping
        assets = Path(sys.executable).resolve().parents[2] / "assets" / "native-daily"
        raise SystemExit(run_mapping(int(sys.argv[2]), assets))
    except Exception:
        raise SystemExit(2)
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
import traceback
from engine import Halt, Runner, save_json
from daily_progress import DailyProgress
from account_run_log import AccountRunLog,log_directory
from worship_teams import WorshipTeams
from timed_activities import ActivityPages
from account_bridge import AccountBridge
from rotation import AccountRotation, slot_expired, profile_root
from diagnostics import error_label, latest_report, write_report
from workflows import TASKS, DAILY_TASKS, ACTIVITY_TASKS, default_config, select_task_group
from daily_native import queue_uses_only_native, drop_retired_settings
from timed_resources import ResourceSchedule
from market_potions import MarketPlan, now_beijing, day_slots, next_slot, planned_record, merchant_task
from winbridge import SharedContext, Backend, U, StopHotkey, dpi_aware
from quick_activity import QuickActivity
from helper_account_switch import switch_account,finish_browsing,begin_run
from monitor_status import MonitorStatus
from timetable_ui import Timetable
from merchant_priority import MerchantPriority
from assistant_style import AssistantShell

def application_root(entry):
    for folder in entry.resolve().parents:
        if (folder / "FlashLite.ini").is_file():
            return folder
    return entry.resolve().parents[2]

BASE = application_root(Path(sys.executable if getattr(sys, "frozen", False) else __file__))
RESOURCES = BASE / "assets" / "automation"

class App:
    compatibility_path = BASE / 'assets/native-daily/compatibility.json'

    def __init__(self, root, shared):
        self.root, self.shared = root, shared
        self.view_shared=None;self.browsing=False
        self.quick_activity=QuickActivity(shared)
        self.monitor_status=MonitorStatus(shared)
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.daily_pause = threading.Event()
        self.merchant_priority = MerchantPriority()
        self.worker = None
        self.armed = False
        self.running = False
        self.hotkey = None
        self.profile = None
        self.owner_hwnd = 0
        self.config = default_config()
        self.active_config = {}
        self.logger = None
        self.recent_logs = deque(maxlen=60)
        self.last_diagnostic = None
        self.states = {}
        self.editable = []
        self.run_results = {}
        self.market_plan = None
        self.market_state = {"handled":[], "records":[]}
        self.market_last_poll = 0.
        self.market_owner = None
        self.market_initialized = False
        self.market_main_path = None
        self.market_main_name = ""
        self.pending_markets = queue.Queue()
        self.batch_mode = False
        self.batch_label = ""
        root.title("FlashLite · 日常助手")
        scale=max(1.,root.winfo_fpixels('1i')/96)
        width=min(round(1200*scale),root.winfo_screenwidth()-32)
        height=min(round(780*scale),root.winfo_screenheight()-94)
        root.geometry(f"{width}x{height}")
        root.minsize(min(round(855*scale),width),min(round(620*scale),height))
        try:
            root.iconbitmap(str(BASE/"assets"/"helper.ico"))
        except tk.TclError:
            pass
        self.account = tk.StringVar(value="连接中…")
        self.execution_account = tk.StringVar(value="空闲")
        self.parallel_reporter = ""
        self.status = tk.StringVar(value="就绪。执行课程表会核对所有已打开账号，F8 可停止任务和监视。")
        self.theme_assets=BASE/"assets"
        self.shell=AssistantShell(self,scale,width)
        book=self.shell.book
        bar=self.shell.bottom
        activities = ttk.Frame(book,padding=12); settings = ttk.Frame(book,padding=12); logs = ttk.Frame(book,padding=8)
        book.add(activities,text="活动"); book.add(settings,text="运行设置"); book.add(logs,text="日志")
        tab_canvases={}
        def scrollable(tab):
            canvas=tk.Canvas(tab,highlightthickness=0)
            scroll=ttk.Scrollbar(tab,orient="vertical",command=canvas.yview)
            scroll.pack(side="right",fill="y");canvas.pack(side="left",fill="both",expand=True)
            canvas.configure(yscrollcommand=scroll.set)
            content=ttk.Frame(canvas);item=canvas.create_window(0,0,window=content,anchor="nw")
            content.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
            canvas.bind("<Configure>",lambda e:canvas.itemconfigure(item,width=e.width))
            tab_canvases[str(tab)]=canvas
            return content
        team_tab=ttk.Frame(book,padding=(12,6))
        teams=scrollable(team_tab)
        teams.columnconfigure(1,weight=1)
        activities,settings=scrollable(activities),scrollable(settings)
        def task_wheel(event):
            canvas=tab_canvases.get(book.select())
            if canvas is not None and event.delta:
                canvas.yview_scroll(-1 if event.delta>0 else 1,"units")
        root.bind("<MouseWheel>",task_wheel,add="+")
        self.book, self.logs_tab = book, logs
        self.states={key:(tk.BooleanVar(),tk.StringVar(value="未运行")) for key in TASKS}
        activities.columnconfigure(1,weight=1)
        ttk.Label(activities,text="不常用活动单独开始，F8 停止。").grid(row=0,column=0,columnspan=2,sticky="w")
        for row,key in enumerate(ACTIVITY_TASKS,1):
            enable,state=self.states[key]
            cb=ttk.Checkbutton(activities,text=TASKS[key][0],variable=enable)
            cb.grid(row=row,column=0,sticky="w",pady=2)
            ttk.Label(activities,textvariable=state,style="Highlight.TLabel",wraplength=440).grid(row=row,column=1,sticky="ew",padx=(12,0))
            self.editable.append(cb)
        self.arena_teams = WorshipTeams(self,teams,0,"arena")
        ttk.Button(settings,text='前往竞技场队伍设置',command=lambda:book.select(team_tab)).grid(row=15,column=0,sticky='w',pady=6)
        self.parallel_daily=tk.BooleanVar(value=True)
        progress_tab=ttk.Frame(book,padding=8)
        book.insert(1,progress_tab,text='账号进度')
        progress_bar=ttk.Frame(progress_tab)
        progress_bar.pack(fill='x',pady=(0,6))
        ttk.Label(progress_bar,text='并行任务 · 各账号最近一次进度',style='Hint.TLabel').pack(side='left')
        ttk.Button(progress_bar,text='打开各账号运行日志',command=self.open_account_logs).pack(side='right')
        self.parallel_tree=ttk.Treeview(progress_tab,columns=('name','task','state'),show='headings',
                                        style='Schedule.Treeview',selectmode='browse',height=14)
        for key,label,size in (('name','账号',150),('task','当前任务',210),('state','执行进度',390)):
            self.parallel_tree.heading(key,text=label)
            self.parallel_tree.column(key,width=round(size*scale))
        scroll=ttk.Scrollbar(progress_tab,command=self.parallel_tree.yview)
        scroll.pack(side='right',fill='y')
        self.parallel_tree.configure(yscrollcommand=scroll.set)
        self.parallel_tree.pack(fill='both',expand=True)
        self.cat_bet = tk.BooleanVar(value=True)
        ttk.Separator(activities).grid(row=len(ACTIVITY_TASKS)+1,column=0,columnspan=2,sticky="ew",pady=(8,6))
        activity_start=ttk.Button(activities,text="开始活动（3 秒后）",command=lambda:self.start(group="activities"))
        activity_start.grid(row=len(ACTIVITY_TASKS)+3,column=0,columnspan=2,sticky="w",pady=(12,0));self.editable.append(activity_start)
        self.activity_pages = ActivityPages(self,activities,len(ACTIVITY_TASKS)+4)
        ttk.Button(activities,text="前往斗祭和组队阵容设置",command=lambda:book.select(team_tab)).grid(row=len(ACTIVITY_TASKS)+5,column=0,columnspan=2,sticky="w",pady=(12,0))
        self.worship_teams = WorshipTeams(self,teams,1)
        self.worship_field_teams = WorshipTeams(self,teams,2,"worship_field")
        group_panel=ttk.LabelFrame(teams,text='本机账号组队与忍者阵容',padding=8)
        group_panel.grid(row=3,column=0,columnspan=2,sticky='ew',pady=10)
        ttk.Label(group_panel,text='按已打开账号顺序每3个一组：1带2/3、4带5/6……；尾组2人照常组队，单人按活动要求处理。',wraplength=720).grid(row=0,column=0,columnspan=2,sticky='w')
        self.group_formations={}
        for row,(key,label) in enumerate((('jinchuuriki','拯救人柱力'),('rebel','叛忍再临'),('team','组队副本'),('strong','强者降临'),('guild_beast','组织通灵兽抓捕'),('guild_war','忍界大战')),1):
            var=tk.StringVar(value='小队1' if row<=2 else '保持当前')
            self.group_formations[key]=var
            ttk.Label(group_panel,text=label).grid(row=row,column=0,sticky='w',pady=3)
            combo=ttk.Combobox(group_panel,textvariable=var,state='readonly',values=('保持当前','小队1','小队2','小队3','小队4','小队5','小队6','勋章队1','勋章队2'),width=12)
            combo.grid(row=row,column=1,sticky='w');self.editable.append(combo)
        timetable_tab=ttk.Frame(book,padding=(8,6))
        book.insert(0,timetable_tab,text='任务课程表')
        book.select(timetable_tab)
        self.timetable=Timetable(self,timetable_tab)
        from shop_ui import ShopSettings
        shops=ttk.Frame(book,padding=8);book.insert(1,shops,text="自动购买")
        self.shop_settings=ShopSettings(self,shops)
        book.insert(2,team_tab,text="队伍设置")
        ttk.Label(settings,text="运行节奏（真实时间，不随游戏倍速变化）",font=("Microsoft YaHei UI",11,"bold")).grid(row=0,column=0,columnspan=3,sticky="w",pady=8)
        self.options = {"guild_full_donation":tk.BooleanVar(value=False)}
        donate=ttk.Checkbutton(settings,text="组织捐献：每天捐满铜币",variable=self.options["guild_full_donation"])
        donate.grid(row=7,column=0,columnspan=3,sticky="w");self.editable.append(donate)
        ttk.Label(settings,text="默认先用现有贡献转盘；贡献不足时，按当日剩余额度和铜币余额捐献。").grid(row=8,column=0,columnspan=3,sticky="w")
        for row,(key,label,low,high,step) in enumerate([
            ("escort_wait_seconds","押镖接取后在组织等待（秒）",0,300,1),
            ("gates_interval","八门操作间隔（秒）",.1,3,.05),
            ("step_timeout","八门状态等待上限（秒）",10,120,5),
            ("battle_timeout","每场战斗上限（秒）",60,600,30),
            ("total_minutes","其他任务总时长上限（分钟）",1,180,5)],1):
            var = tk.DoubleVar() if key == "gates_interval" else tk.IntVar()
            self.options[key] = var
            ttk.Label(settings,text=label).grid(row=row,column=0,sticky="w",pady=6)
            widget = ttk.Spinbox(settings,from_=low,to=high,increment=step,textvariable=var,width=9)
            widget.grid(row=row,column=1,sticky="w",padx=20); self.editable.append(widget)
        ttk.Label(settings,text="诊断仅记录游戏状态、任务阶段和等待条件，保存在本机。",wraplength=730).grid(row=6,column=0,columnspan=3,sticky="w",pady=14)
        ttk.Label(settings,text="忍者测验每次读取游戏剩余题目与领奖状态，本地完成记录不作为跳过依据。",wraplength=740).grid(row=11,column=0,columnspan=3,sticky="w")
        ttk.Label(settings,text="押镖临时启用20倍速，结束恢复。优先免费 SS，再用已有押运许可证接 SS，无证接免费 S。\n测验有题就继续答，奖励已领取则退出。停止后不会自动继续。",wraplength=740).grid(row=12,column=0,columnspan=3,sticky="w")
        self.build_market_settings(settings)
        self.resources_schedule=ResourceSchedule(self,settings)
        from account_settings_ui import AccountSettingsTransfer
        self.settings_transfer=AccountSettingsTransfer(self,bar,settings)
        logtools=ttk.Frame(logs);logtools.pack(side="top",fill="x",pady=(0,8))
        ttk.Button(logtools,text="查看最近诊断",command=self.open_diagnostic).pack(side="left")
        ttk.Button(logtools,text="打开日志文件夹",command=self.open_logs).pack(side="left",padx=8)
        ttk.Button(logtools,text='各账号运行日志',command=self.open_account_logs).pack(side='left',padx=8)
        ttk.Label(logtools,text="错误原因 · 游戏状态 · 当前阶段 · 等待条件",style="Hint.TLabel").pack(side="left")
        self.logbox = tk.Text(logs,wrap="word",font=("Consolas",10),state="disabled")
        self.logbox.pack(side="left",fill="both",expand=True)
        scroll=ttk.Scrollbar(logs,command=self.logbox.yview);scroll.pack(side="right",fill="y")
        self.logbox.configure(yscrollcommand=scroll.set)
        self.shell.finish(progress_tab,tab_canvases)
        root.protocol("WM_DELETE_WINDOW",self.close)
        root.bind("<F8>",lambda e:self.request_stop())
        self.tab_held=False
        self.install_tab_priority()
        root.bind('<FocusOut>',lambda e:setattr(self,'tab_held',False),add='+')
        self.poll()

    def open_module_manager(self):
        from module_manager_ui import open_manager
        open_manager(self.root,self.compatibility_path)

    def refresh_account_labels(self,ctx,view):
        # Tab browsing only changes the view channel. Parallel workers report
        # independently, so label their latest update instead of claiming focus.
        if self.armed or self.running:
            if getattr(self,'parallel_mode',False):
                job=getattr(self,'schedule_job',None) or {}
                if job.get('single_profile'):
                    execution=self.parallel_reporter or self.profile_name
                else:
                    execution='并行 · 最近更新 '+self.parallel_reporter if self.parallel_reporter else '并行 · 查看账号进度'
            else:
                execution=self.batch_label.removesuffix(' · ') or ctx.name
        else:
            execution='空闲'
        if self.account.get()!=view.name:self.account.set(view.name)
        if self.execution_account.get()!=execution:self.execution_account.set(execution)

    def install_tab_priority(self):
        # A toplevel binding runs AFTER the widget/class binding. Text, tree and
        # combobox classes can consume Tab first, so use an explicit first tag.
        self.tab_tag='FlashLiteAccountTab:'+str(self.root)
        self.root.bind_class(self.tab_tag,'<KeyPress-Tab>',self.switch_account_tab)
        self.root.bind_class(self.tab_tag,'<KeyRelease-Tab>',lambda e:setattr(self,'tab_held',False))
        self.root.bind('<Map>',lambda e:self.tag_tab_widget(e.widget),add='+')
        self.tag_tab_widget(self.root)

    def tag_tab_widget(self,widget):
        # Separate settings dialogs keep their normal keyboard navigation.
        if not isinstance(widget,tk.Misc) or widget.winfo_toplevel()!=self.root:return
        tags=widget.bindtags()
        widget.bindtags((self.tab_tag,)+tuple(tag for tag in tags if tag!=self.tab_tag))
        for child in widget.winfo_children():self.tag_tab_widget(child)

    def switch_account_tab(self,event):
        # Settings/popups retain normal keyboard navigation; Alt/Ctrl/Shift+Tab
        # retain their usual meaning. Never focus/raise the game from the helper.
        # On Windows Tk Mod1 (0x8) is NumLock, NOT Alt (Mod2/0x20000).
        if event.widget.winfo_toplevel()!=self.root or event.state&(0x0001|0x0004|0x0010|0x20000):return
        if not self.tab_held:
            self.tab_held=True
            self.switch_account_direction(1)
        return 'break'

    def switch_account_direction(self,direction):
        try:
            ctx=self.shared.read()
            keep_task=self.busy()
            if keep_task:
                if self.view_shared is None:self.view_shared=SharedContext(self.shared.name+'.View')
                # A timeout can follow a successful navigation. Keep the task
                # pinned until its worker finishes even if the reply was lost.
                self.browsing=True
            result=switch_account(ctx.owner,direction,keep_task)
            if not keep_task:self.browsing=False
            selected=self.view_context(self.shared.read())
            if result==1:self.timetable.show_account(selected.path,selected.name)
            message='已切换到'+selected.name if result==1 else '没有其他已打开的账号'
            if not keep_task:self.status.set(message)
            if getattr(self,'logger',None):self.logger.info('助手切号 direction=%s result=%s %s',direction,result,message)
        except Halt as error:
            self.status.set(str(error))
            if getattr(self,'logger',None):self.logger.warning('助手切号失败：%s',error)

    def view_context(self,task_context):
        if self.browsing and self.view_shared:
            try:return self.view_shared.read()
            except Halt:pass
        return task_context

    def resume_selected(self):
        if self.browsing and not self.busy() and finish_browsing(self.owner_hwnd):
            self.browsing=False

    def busy(self):
        return self.armed or self.running or any(getattr(self,key,None) and getattr(self,key).reading for key in ("worship_teams","worship_field_teams","arena_teams","activity_pages","timetable","shop_settings","settings_transfer"))

    def load_profile(self,ctx):
        self.owner_hwnd=ctx.owner
        self.profile=Path(ctx.path)
        self.profile_name=ctx.name
        self.last_diagnostic=None
        self.recent_logs.clear()
        self.data=self.profile/"automation";self.data.mkdir(exist_ok=True)
        self.config=default_config()
        try:
            stored=json.loads((self.data/"settings.json").read_text(encoding="utf-8"))
            if not isinstance(stored,dict):raise ValueError('账号设置格式无效')
            if stored.get('version',2)==2 and stored.get('escort_wait_seconds')==15:
                stored.pop('escort_wait_seconds')  # Move the saved legacy default to the new default.
            for key in self.config:
                if key!='version' and key in stored:
                    self.config[key]=stored[key]
            drop_retired_settings(self.config)
            self.config["tasks"].setdefault("hub_spring",{"enabled":True})
        except (OSError,ValueError):
            pass
        for key,(enable,state) in self.states.items():
            task=self.config.get("tasks",{}).get(key,{})
            enable.set(key in ('activity_rewards','training_record') or bool(task.get("enabled",False)))
            state.set("未运行")
        for key,var in self.options.items():
            var.set(self.config[key])
        # User requested this permission checked by default for each opening.
        self.account.set(ctx.name)
        if self.logger:
            for handler in list(self.logger.handlers):
                handler.close();self.logger.removeHandler(handler)
        self.logger=logging.getLogger("FlashLiteAutomation");self.logger.setLevel(logging.INFO)
        handler=RotatingFileHandler(str(self.data/"automation.log"),maxBytes=2*1024*1024,backupCount=3,encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"));self.logger.addHandler(handler)
        self.log("已连接账号；不会自动开始任务")
        self.load_market_plan()
        self.resources_schedule.load()
        self.timetable.load()
        self.worship_teams.load()
        self.worship_field_teams.load()
        self.arena_teams.load()
        self.cat_bet.set(bool(self.config.get('cat_bet',True)))
        self.parallel_daily.set(bool(self.config.get('parallel_daily',True)))
        labels=('保持当前','小队1','小队2','小队3','小队4','小队5','小队6','勋章队1','勋章队2')
        for key,var in self.group_formations.items():
            index=self.config.get('group_formations',{}).get(key,1 if key in ('jinchuuriki','rebel','guild_beast','guild_war') else 0)
            var.set(labels[index] if type(index)==int and 0<=index<len(labels) else labels[0])

    def build_market_settings(self, settings):
        panel=ttk.LabelFrame(settings,text="商人定时购买（北京时间）",padding=10)
        panel.grid(row=13,column=0,columnspan=3,sticky="ew",pady=(14,0))
        self.market_enabled=tk.BooleanVar(value=False)
        self.market_next=tk.StringVar(value="尚未连接账号")
        self.market_recent=tk.StringVar(value="暂无到点记录")
        toggle=ttk.Checkbutton(panel,text="刷新后 5 分钟轮购所有已打开账号（黑市＋行脚商人）",
                               variable=self.market_enabled,command=self.market_toggle)
        toggle.pack(anchor="w");self.editable.append(toggle)
        slots=day_slots(now_beijing())
        for merchant,label in (("black_market","黑市"),("traveling","行脚商人")):
            times="／".join(slot.at.strftime("%H:%M") for slot in slots if slot.merchant==merchant)
            ttk.Label(panel,text=label+"："+times,style="Hint.TLabel").pack(anchor="w",pady=(3,0))
        ttk.Label(panel,text="药水仅用点券，每件最多 80；黑市另买所有铜币商品。助手保持打开；日常忙碌时排队，当前账号完成后轮购并回主账号。",
                  style="Hint.TLabel",wraplength=720).pack(anchor="w",pady=(3,6))
        ttk.Label(panel,text="最小化、老板键隐藏或被其他窗口遮挡时仍会轮购，不弹回窗口、不抢焦点。F8 停止本轮；关闭助手或退出软件后不再监视。",
                  style="Hint.TLabel",wraplength=720).pack(anchor="w",pady=(0,6))
        ttk.Label(panel,textvariable=self.market_next,style="Highlight.TLabel",wraplength=720).pack(anchor="w")
        ttk.Label(panel,textvariable=self.market_recent,wraplength=720).pack(anchor="w",pady=(3,0))

    def load_market_plan(self):
        if self.market_initialized:
            self.render_market_plan(now_beijing());return
        self.market_initialized=True
        self.market_owner=profile_root(self.profile)
        self.market_preferences=self.market_owner/'automation'/'rotation-settings.json'
        legacy=self.config.get('market_potions',{})
        enabled=bool(legacy.get('enabled',False)) if isinstance(legacy,dict) else False
        self.market_main_path=self.profile;self.market_main_name=self.profile_name
        try:
            prefs=json.loads(self.market_preferences.read_text('utf8'))
            enabled=bool(prefs.get('enabled',False));main=Path(prefs.get('main_path',''))
            if profile_root(main)==self.market_owner:
                self.market_main_path=main;self.market_main_name=str(prefs.get('main_name','主账号'))
        except (OSError,ValueError,TypeError):pass
        self.market_enabled.set(enabled)
        if not self.market_preferences.exists():
            try:self.save_market_preferences()
            except OSError as e:self.log('商人计划设置未能保存：'+str(e))
        self.market_state={"handled":[],"records":[]}
        try:
            stored=json.loads((self.market_owner/'automation'/'market-batch-state.json').read_text('utf8'))
            if isinstance(stored,dict):
                if isinstance(stored.get('handled'),list):self.market_state['handled']=stored['handled'][-64:]
                if isinstance(stored.get('records'),list):self.market_state['records']=[r for r in stored['records'][-32:] if isinstance(r,dict)]
        except (OSError,ValueError):pass
        self.market_plan=MarketPlan(now_beijing(),self.market_state['handled']);self.market_last_poll=0.
        self.render_market_plan(now_beijing())

    def save_market_preferences(self):
        save_json(self.market_preferences,{'version':1,'enabled':bool(self.market_enabled.get()),
            'main_path':str(self.market_main_path),'main_name':self.market_main_name})

    def market_toggle(self):
        if getattr(getattr(self,'timetable',None),'managed',False):
            self.market_enabled.set(False);self.market_next.set('请到任务课程表勾选黑市／行脚商人');return
        if not self.profile or self.busy():return
        enabled=bool(self.market_enabled.get())
        old=(self.market_main_path,self.market_main_name)
        if enabled:self.market_main_path=self.profile;self.market_main_name=self.profile_name
        try:self.save_market_preferences()
        except OSError as e:
            self.market_main_path,self.market_main_name=old;self.market_enabled.set(not enabled)
            messagebox.showerror('无法保存商人计划',str(e),parent=self.root);return
        if not enabled:self.clear_market_queue('定时购买已关闭')
        self.market_plan=MarketPlan(now_beijing(),self.market_plan.handled if self.market_plan else ())
        self.render_market_plan(now_beijing())
        self.log('所有已打开账号的商人轮购'+('已启用，主账号：'+self.market_main_name if enabled else '已关闭'))

    def save_market_state(self):
        if self.market_owner:
            save_json(self.market_owner/'automation'/'market-batch-state.json',self.market_state)

    def complete_market_slot(self,slot,results):
        failed=sum(r.get('status') in ('failed','stopped') for r in results)
        summary=f"本轮 {len(results)} 个账号，{failed} 个待检查"
        for record in self.market_state['records']:
            if record.get('slot')==slot.key:
                record.update(status='finished' if not failed else 'stopped',message=summary,accounts=results)
                record.pop('purchased',None)
        try:self.save_market_state()
        except OSError as e:self.log('商人轮购记录保存失败：'+str(e))
        self.log(slot.label+'：'+summary)

    def clear_market_queue(self,reason):
        while True:
            try:slot=self.pending_markets.get_nowait()
            except queue.Empty:break
            self.complete_market_slot(slot,[{'status':'stopped','message':reason}])

    def render_market_plan(self, now):
        following=next_slot(now)
        self.market_next.set(("主账号："+self.market_main_name+"；下一计划：" if self.market_enabled.get() else "计划未启用；下一个时点：")+
                             f"{following.at:%m-%d} {following.label}（北京时间）")
        latest=self.market_state["records"][-1] if self.market_state["records"] else None
        self.market_recent.set(("最近记录："+str(latest.get("scheduled_at",""))+" "+str(latest.get("merchant",""))+
                               "，"+str(latest.get("message","已记录"))) if latest else "暂无到点记录")

    def market_tick(self, ctx):
        if getattr(getattr(self,'timetable',None),'managed',False):return
        if not self.market_plan or not self.profile:return
        clock=time.monotonic()
        if clock-self.market_last_poll<1.:return
        self.market_last_poll=clock;now=now_beijing()
        due=self.market_plan.poll(now,bool(self.market_enabled.get()))
        for slot in due:
            record=planned_record(slot,now)
            record.update(status='queued',message='等待当前账号结束后轮购' if self.busy() else '准备轮购所有已打开账号')
            self.market_state['records']=(self.market_state['records']+[record])[-32:]
            self.log(slot.label+'：'+record['message'])
        if due:
            self.market_state['handled']=sorted(self.market_plan.handled)
            try:
                self.save_market_state()
                for slot in due:self.pending_markets.put(slot)
            except OSError as e:
                for record in self.market_state['records']:
                    if record.get('slot') in {slot.key for slot in due}:record.update(status='stopped',message='到点记录无法保存，未启动购买')
                self.log('到点记录无法保存，未启动购买：'+str(e))
        if not self.busy() and self.market_enabled.get():
            try:slot=self.pending_markets.get_nowait()
            except queue.Empty:slot=None
            if slot is not None:
                if slot_expired(slot):self.complete_market_slot(slot,[{'status':'stopped','message':'已到下次刷新，旧时点不补购'}])
                elif not self.start(market_slot=slot):self.complete_market_slot(slot,[{'status':'stopped','message':'本轮未能启动，请查看日志'}])
        self.render_market_plan(now)

    def read_settings(self):
        config=dict(self.config)
        config["tasks"]={}
        for key,(enable,_) in self.states.items():
            config["tasks"][key]={"enabled":enable.get()}
        if self.timetable.managed:
            selected={row['task'] for row in self.timetable.plan.rows if row['enabled']}
            for key in DAILY_TASKS:config['tasks'][key]={'enabled':key in selected}
        for key,var in self.options.items():
            config[key]=var.get()
        limits={"gates_interval":(.1,3),"step_timeout":(10,120),"battle_timeout":(60,600),"total_minutes":(1,180)}
        for key,(low,high) in limits.items():
            if not low <= config[key] <= high:
                raise ValueError("运行节奏参数超出允许范围")
        config['parallel_daily']=self.parallel_daily.get()
        config.pop("skip_completed_daily", None)  # Retire the old local-date skip rule.
        config['forge_kind']=self.resources_schedule.forge_kind()
        config['worship_teams']=self.worship_teams.settings()
        config['worship_field_teams']=self.worship_field_teams.settings()
        config['arena_teams']=self.arena_teams.settings()
        config['cat_bet']=self.cat_bet.get()
        labels=('保持当前','小队1','小队2','小队3','小队4','小队5','小队6','勋章队1','勋章队2')
        config['group_formations']={key:labels.index(var.get()) for key,var in self.group_formations.items()}
        return config

    def save(self,update_resource_plan=True):
        if self.busy():
            return False
        try:
            if not self.profile:
                raise Halt("尚未连接账号")
            self.config=self.read_settings()
            stored=self.config
            save_json(self.data/"settings.json",stored)
            if update_resource_plan:self.resources_schedule.save_selection(self.config)
            if self.timetable.plan:self.timetable.render()
            self.status.set("设置已保存在当前账号目录")
            return True
        except Exception as e:
            messagebox.showerror("无法保存",str(e),parent=self.root);return False

    def log(self,message,persist=True):
        self.recent_logs.append(str(message))
        if self.logger and persist:
            self.logger.info(message)
        self.events.put(("log",str(message)))

    def open_logs(self):
        if self.profile:
            os.startfile(str(self.data))

    def open_account_logs(self):
        if self.profile:
            try:
                folder=log_directory(self.profile);folder.mkdir(parents=True,exist_ok=True);os.startfile(str(folder))
            except OSError as error:self.status.set('无法打开账号日志：'+str(error))

    def open_diagnostic(self):
        report=self.last_diagnostic or (latest_report(self.data) if self.profile else None)
        if report:
            try:
                os.startfile(str(report))
            except OSError as e:
                self.status.set("无法打开诊断报告："+str(e))
        else:
            self.status.set("当前账号还没有诊断报告；遇到错误或运行中断时会自动生成。")

    def record_failure(self,error,runner=None,trace=None):
        if not self.profile:
            return
        details=runner.diagnostic(error) if runner else {
            "code":getattr(error,"code","internal_error"),"exception":type(error).__name__,
            "reason":str(error),"step":"启动校验","task":None,"target":None}
        details["recent_logs"]=list(self.recent_logs)
        if trace:
            details["traceback"]=trace
        self.log("诊断："+error_label(details["code"])+"；步骤："+details["step"])
        if details.get("target"):
            self.log("本步骤目标："+details["target"]["label"])
        try:
            # Use only an already-validated game frame; never recapture after failure.
            self.last_diagnostic=write_report(self.data,details,runner.last_frame if runner else None,
                                              RESOURCES,False)
            self.log("诊断报告："+str(self.last_diagnostic))
            self.log("在「日志 → 查看最近诊断」查看原因、游戏状态与等待条件。")
        except Exception as e:
            # A reporting failure must not hide the original exception or strand the UI.
            self.log("诊断报告未能保存："+str(e))

    def set_running(self,value):
        for widget in self.editable+[self.start_button,self.probe_button]:
            widget.configure(state="disabled" if value else "readonly" if isinstance(widget,ttk.Combobox) else "normal")
        self.stop_button.configure(state="normal" if value else "disabled")
        if getattr(self,'pause_button',None):
            can_pause = value and (self.armed or self.running) and self.active_config.get('_manual_daily') and not self.daily_pause.is_set()
            manual_row = value and self.timetable.active and self.timetable.active['key'] in self.timetable.manual_keys
            self.pause_button.configure(state='normal' if can_pause or manual_row else 'disabled')

    def pause_daily(self):
        timetable=getattr(self,'timetable',None)
        if timetable and isinstance(timetable,Timetable) and timetable.active and timetable.active['key'] in timetable.manual_keys:
            timetable.pause_round();self.pause_button.configure(state='disabled');return
        if not self.busy() or not self.active_config.get('_manual_daily'):return
        self.daily_pause.set()
        self.pause_button.configure(state='disabled')
        self.status.set('已请求暂停：各账号完成当前任务后暂停本轮日常；黑市监视继续')
        self.log(self.status.get())

    def continue_tasks(self):
        if self.busy():return
        if self.timetable.plan and any(r.get('manual_scan') and datetime.fromisoformat(r['until'])>now_beijing() for r in self.timetable.plan.records):
            self.timetable.run_current();return
        try:
            from resume_queue import read_round
            saved=read_round(self.data)
            from resume_queue import Checkpoint
            if not any(Checkpoint(a['path'],saved).remaining() for a in saved['accounts']):
                self.status.set('上次任务已全部完成，无需继续');return
        except Exception as error:
            self.status.set(str(error));self.log(str(error));return
        self.start(group=saved['group'],continuation=saved)

    def start(self,probe=False,market_slot=None,group="daily",resource_scheduled=False,quick_task=None,schedule_job=None,continuation=None):
        if self.busy() or (schedule_job is None and market_slot is None and not resource_scheduled and not self.save()):
            return False
        self.schedule_job=schedule_job
        self.batch_mode=not probe and (schedule_job is not None or group in ("daily","resources") or market_slot is not None)
        self.parallel_mode=not probe and (schedule_job.get('mode')=='parallel' if schedule_job else
            group=='daily' and market_slot is None and self.config.get('parallel_daily',True))
        self.resource_round=group=="resources" and not probe and schedule_job is None
        self.batch_outcome=None
        self.active_config=copy.deepcopy(self.config)
        from module_status import read_compatibility
        self.run_compatibility=read_compatibility(self.compatibility_path)
        self.active_config['_compatibility_blocked']=dict(self.run_compatibility.blocked)
        self.active_config['_module_report_path']=str(self.compatibility_path)
        self.active_config['_single_run']=bool((schedule_job or {}).get('single_run'))
        plan=getattr(getattr(self,"timetable",None),"plan",None)
        self.active_config["_stamina_tasks"]=[row["task"] for row in plan.rows if row.get("enabled") and row["task"] in ("skill_books","infinite_illusion")] if plan and not self.active_config['_single_run'] else []
        self.active_config['_recover_schedule_daily']=bool(schedule_job and schedule_job.get('task') in DAILY_TASKS and schedule_job.get('task') not in ('black_market','traveling_market'))
        self.active_config['_manual_daily']=not probe and schedule_job is None and market_slot is None and not resource_scheduled and group=='daily' and quick_task!='arena_rank'
        if self.active_config['_manual_daily'] or schedule_job and schedule_job.get('daily_batch'):
            if not hasattr(self,'daily_pause'):self.daily_pause=threading.Event()
            self.daily_pause.clear()
        self.active_config.pop('_sealed_retry_claimed',None)
        from sealed_progress import scheduled_market_trigger
        self.active_config['_sealed_market_trigger']=None if (schedule_job or {}).get('single_run') else scheduled_market_trigger(schedule_job,market_slot)
        self.active_config['_merchant_job']=schedule_job if schedule_job and schedule_job.get('task') in ('black_market','traveling_market') else None
        self.active_market_slot=market_slot
        if schedule_job is not None:
            self.active_config['_escort_resume_ids']=schedule_job.get('escort_resume_ids',{})
            if schedule_job.get('plan_row'):
                self.active_config['_timetable_row']={k:schedule_job[k] for k in ('row_id','task','at','until')}
                self.active_config['_timetable_row']['interval']=schedule_job['plan_row'].get('interval',0)
            self.active_config['tasks']={key:{'enabled':key==schedule_job['task']} for key in TASKS}
        elif quick_task=='daily_remaining':
            from task_board import remaining
            pending=remaining(self.profile,self.config,self.timetable_data())
            from task_board import plan
            if pending and any(row['key']=='hub_spring' and row['ready'] for row in plan(self.config,self.timetable_data())):
                pending=list(pending)+['hub_spring']
            self.active_config['tasks']={k:{'enabled':k in pending} for k in TASKS}
            self.active_config['_board_single']=True
            self.active_config['_board_table']=self.timetable_data()
        elif quick_task=='arena_rank':
            for key,settings in self.active_config['tasks'].items():settings['enabled']=key==quick_task
        elif market_slot is not None:
            selected_task=merchant_task(market_slot.merchant)
            for key, settings in self.active_config["tasks"].items():
                settings["enabled"] = key == selected_task
        elif resource_scheduled:
            self.resources_schedule.apply(self.active_config)
        elif not probe:
            select_task_group(self.active_config,group)
        if not probe and not continuation and market_slot is None and not resource_scheduled and schedule_job is None and group=='daily' and quick_task!='arena_rank':
            if any(v.get('enabled') for v in self.active_config['tasks'].values()):
                for reward in ('activity_rewards','training_record'):
                    self.active_config['tasks'][reward]={'enabled':True}
        if continuation:
            self.active_config['tasks']={key:{'enabled':key in continuation['queue']} for key in TASKS}
            self.batch_mode=continuation['batch'];self.parallel_mode=continuation['parallel']
        from group_tasks import GROUP_TASKS
        if not probe and any(self.active_config['tasks'].get(k,{}).get('enabled') for k in GROUP_TASKS):
            self.batch_mode=True;self.parallel_mode=True
        if quick_task=='daily_remaining':self.batch_mode=False;self.parallel_mode=False
        self.last_diagnostic=None
        self.recent_logs.clear()
        try:
            if self.parallel_mode:
                from parallel_tasks import PARALLEL_TASKS
                incompatible=[TASKS[k][0] for k,v in self.active_config['tasks'].items() if v.get('enabled') and k not in PARALLEL_TASKS]
                if incompatible:raise Halt('组队并行请单独运行；本轮请取消：'+'、'.join(incompatible))
            if not probe and not any(t["enabled"] for t in self.active_config["tasks"].values()):
                raise Halt("请至少勾选一个任务")
            self.stop.clear()
            self.stop.user_requested=False
            self.stop.reason="已按 F8 停止"
            self.stop.code="cancelled"
            self.hotkey=StopHotkey(self.stop)
            if not self.hotkey.start():
                raise Halt("F8 被其他程序占用；请先停止键鼠录制／重放，再试")
            # Arm the game-window shortcut before taking the worker's account snapshot.
            self.arm_run_view()
            ctx=self.shared.read()
            self.batch_start_context=ctx
            recoverable_start=False
            if not ctx.allowed and self.active_config.get('_manual_daily') and ctx.target:
                startup_route=AccountBridge(self.shared,lambda:None,ctx)
                try:recoverable_start=any(a.reconnecting and a.target==ctx.target and Path(a.path)==self.profile for a in startup_route.snapshot())
                finally:startup_route.close()
            if schedule_job is None and market_slot is None and not resource_scheduled and (Path(ctx.path)!=self.profile or not ctx.allowed and not recoverable_start):
                raise Halt("当前账号不可运行，请重新进入游戏页面")
            self.batch_main_path=Path(schedule_job['main_path']) if schedule_job else self.market_main_path if market_slot or resource_scheduled else Path(ctx.path)
            if schedule_job is None and market_slot is None and not resource_scheduled and self.batch_mode:
                self.market_main_path=Path(ctx.path);self.market_main_name=ctx.name
                if self.market_enabled.get() or self.resources_schedule.enabled.get():self.save_market_preferences()
            if continuation:self.batch_main_path=Path(continuation['main_path'])
            if not probe and schedule_job is None and market_slot is None and not resource_scheduled:
                from resume_queue import new_round
                self.active_config['_checkpoint']=copy.deepcopy(continuation) if continuation else new_round(self.active_config,group,self.batch_mode,self.parallel_mode,self.batch_main_path)
                self.active_config['_continue']=bool(continuation)
            self.backend=Backend(self.shared,self.active_config)
            self.log("全部使用游戏内部接口；不截图、不移动鼠标，也不抢占前台焦点")
        except Exception as e:
            self.release_hotkey();self.record_failure(e)
            if schedule_job is None and market_slot is None and not resource_scheduled:messagebox.showinfo("未开始",str(e),parent=self.root)
            return False
        if not probe and schedule_job is None and market_slot is None and not resource_scheduled and group=='daily' and getattr(self,'timetable',None):
            self.timetable.arm_merchants(k for k,v in self.active_config['tasks'].items() if v.get('enabled'))
        self.armed=True;self.set_running(True)
        self.run_results={k:"等待" for k,t in self.active_config["tasks"].items() if t["enabled"]}
        for key,(_,state) in self.states.items():
            state.set(self.run_results.get(key,"未选择"))
        if getattr(self,'parallel_tree',None):self.parallel_tree.delete(*self.parallel_tree.get_children())
        self.status.set("3 秒后从各账号断点继续；已完成项跳过，F8 停止" if continuation else "3 秒后并行运行已打开账号；F8 停止全部" if self.parallel_mode else "3 秒后开始轮换已打开账号；F8 停止整轮" if self.batch_mode else "3 秒后开始；F8 随时停止")
        # Native tasks do not need the game to be in the foreground. Keep the
        # assistant visible so its live task status remains readable.
        self.root.after(3000,lambda:self.launch_worker(probe))
        return True

    def launch_worker(self,probe):
        if self.stop.is_set():
            self.armed=False;self.finish("已取消启动");return
        # Keep busy true until the worker thread has actually started.
        self.running=True
        self.worker=threading.Thread(target=self.work,args=(probe,),daemon=True)
        self.worker.start();self.armed=False

    def timetable_data(self):
        return {'daily_source':'timetable','rows':self.timetable.plan.rows,'records':self.timetable.plan.records} if self.timetable.plan else {}

    def quick_arena(self,action):
        if action==3:
            if self.busy():
                self.status.set('已有任务运行，请先停止后再自动完成当前账号日常');return False
            from task_board import remaining
            if not remaining(self.profile,self.config,self.timetable_data()):
                self.status.set('当前账号没有可立即执行的未完成任务');return True
            return self.start(group='daily',quick_task='daily_remaining')
        if action==2:
            if self.busy() and getattr(self,'active_config',{}).get('tasks',{}).get('arena_rank',{}).get('enabled'):
                self.request_stop('已通过游戏按钮暂停冲六道','cancelled');return True
            return False
        if self.busy():
            self.log('冲六道未启动：助手已有任务运行，请先停止当前任务。');return False
        return self.start(group='activities',quick_task='arena_rank')

    def work(self,probe):
        if self.batch_mode:
            self.work_batch();return
        route=None;runner=None;timeline=AccountRunLog(self.profile,self.profile_name,self.log)
        timeline.start('只读检查' if probe else '单账号活动',[TASKS[k][0] for k in TASKS if self.active_config['tasks'].get(k,{}).get('enabled')])
        def step(key,state):
            timeline.progress(TASKS[key][0],state);self.events.put(('progress',key,state))
        result=""
        try:
            if not probe and self.active_config.get('_checkpoint'):
                from resume_queue import prepare_accounts
                from types import SimpleNamespace
                prepare_accounts(self.active_config,[SimpleNamespace(id=self.profile.name,path=str(self.profile),name=self.profile_name)])
            chosen={k for k,v in self.active_config['tasks'].items() if v.get('enabled')}
            single_sage=not probe and bool(chosen) and chosen<={'sage_arena','sage_field'}
            backend=self.backend
            if single_sage or self.active_config.get('_manual_daily') or 'black_market' in chosen:
                def check_route():
                    if self.stop.is_set():raise Halt('本轮已停止','cancelled')
                route=AccountBridge(self.shared,check_route,self.batch_start_context)
                account=next((a for a in route.snapshot() if Path(a.path)==self.profile and a.target==self.batch_start_context.target),None)
                if not account:raise Halt('原账号已关闭，无法启动任务','recovery_account_changed')
                if single_sage:
                    from parallel_tasks import Coordinator
                    backend=Coordinator(self.shared,route,self.stop,check_route).backend(account,self.active_config)
            runner=Runner(backend,RESOURCES,self.active_config,self.log,
                          step,self.stop,
                          daily_progress=None if probe else DailyProgress(self.data,self.log))
            runner.merchant_priority=getattr(self,'merchant_priority',None)
            runner.daily_pause=getattr(self,'daily_pause',None) if self.active_config.get('_manual_daily') else None
            if route:
                from session_recovery import DailyConnection
                runner.market_connection_recovery=DailyConnection(account,route.snapshot)
                if self.active_config.get('_manual_daily'):runner.connection_recovery=runner.market_connection_recovery
            if probe:
                from native_bridge import NativeBridge
                bridge=NativeBridge(self.backend)
                try:
                    for operation in ("read","daily_read"):
                        runner.check();self.log(operation+"："+str(bridge.request(operation,runner.check)))
                finally:bridge.close()
                result="游戏状态读取结束，未执行任务"
                timeline.finish('检查结束',result,runner)
            else:
                runner.run(self.active_config["tasks"]);result=runner.completion_message()
                timeline.finish('本轮完成',result,runner)
        except Halt as e:
            timeline.finish('本轮暂停' if e.code=='daily_paused' else '本轮停止',str(e)+' ['+e.code+']',runner)
            result=str(e);self.log(result)
            if e.code!='daily_paused':self.record_failure(e,runner)
        except Exception as e:
            timeline.finish('本轮异常',str(e),runner)
            result="助手错误："+str(e);self.log(result);self.log(traceback.format_exc())
            self.record_failure(e,runner,traceback.format_exc())
        finally:
            if route:route.close()
            self.events.put(("done",result))

    def work_batch(self):
        if getattr(self,'parallel_mode',False):
            self.work_parallel();return
        route=None;rotation=None;active_slot=self.active_market_slot;finished_slots=set()
        def check():
            if self.stop.is_set():raise Halt(getattr(self.stop,'reason','已停止'),getattr(self.stop,'code','cancelled'))
        def next_market():
            nonlocal active_slot
            try:active_slot=self.pending_markets.get_nowait()
            except queue.Empty:return None
            return active_slot
        def slot_done(slot,results):
            nonlocal active_slot
            finished_slots.add(slot.key);self.events.put(('market_done',slot,results));active_slot=None
        def progress(account,index,total,message):
            self.events.put(('account',account.name,index,total,message))
        from parallel_tasks import account_config
        def execute(account,slot,pending=None):
            timeline=AccountRunLog(account.path,account.name,self.log)
            check()
            # Share queue selection, never another tab's bets, forging, donations or presets.
            config=account_config(self.active_config,account,self.profile)
            if slot is None and config.get('_continue'):
                from resume_queue import Checkpoint
                allowed={a['path'] for a in config['_checkpoint']['accounts']}
                if str(Path(account.path)) not in allowed:
                    return {'status':'skipped','message':'非上轮参与账号，本次未自动加入','tasks':{}}
                if not Checkpoint(account.path,config['_checkpoint']).remaining():
                    return {'status':'finished','message':'上次已完成，本次跳过','tasks':{}}

            job=getattr(self,'schedule_job',None)
            if job and pending is None and now_beijing()>=datetime.fromisoformat(job['until']):
                timeline.finish('本轮跳过','课程表执行窗口已结束')
                return {'status':'expired','message':'课程表执行窗口已结束，本账号跳过','tasks':{}}
            config['_defer_exam']=slot is None and pending is None
            config['_exam_sweep_resume'] = bool(pending and 'ninja_exam' in pending)
            if pending:
                for key,settings in config['tasks'].items():settings['enabled']=key in pending
            if slot:
                for key,settings in config['tasks'].items():settings['enabled']=key==merchant_task(slot.merchant)
            if slot:
                from resume_queue import without_checkpoint
                config=without_checkpoint(config)
            if slot or pending:
                from sealed_progress import scheduled_market_trigger
                config['_sealed_market_trigger']=scheduled_market_trigger(slot=slot) if slot else None
            timeline.start('忍考收尾' if pending else '定时购买' if slot else '依次执行',[TASKS[k][0] for k in TASKS if config['tasks'].get(k,{}).get('enabled')])
            data=Path(account.path)/'automation';data.mkdir(parents=True,exist_ok=True)
            if Path(account.path)!=self.profile:
                # Retain the serial runner's validation of character-specific ninja IDs.
                from worship_teams import load_arena_teams
                config['arena_teams']=load_arena_teams(data)
            logger=self.logger if Path(account.path)==self.profile else logging.getLogger('FlashLiteRotation.'+account.id)
            handler=None
            if logger is not self.logger:
                logger.setLevel(logging.INFO);logger.propagate=False
                handler=RotatingFileHandler(str(data/'automation.log'),maxBytes=2*1024*1024,backupCount=3,encoding='utf8')
                handler.setFormatter(logging.Formatter('%(asctime)s %(message)s'));logger.addHandler(handler)
            local_logs=deque(maxlen=60);results={};runner=None;diagnostic=None
            if pending:
                try:results.update(json.loads((data/'last-run.json').read_text('utf8')).get('tasks',{}))
                except (OSError,ValueError,TypeError):pass
            def log(message):
                local_logs.append(str(message));logger.info(message);self.log('['+account.name+'] '+str(message),persist=False)
            def step(key,state):
                timeline.progress(TASKS[key][0],state)
                results[key]=state;self.events.put(('progress',key,state))
            try:
                backend=Backend(self.shared,config)
                if Path(backend.context.path)!=Path(account.path):raise Halt('切号期间账号发生变化','rotation_interrupted')
                runner=Runner(backend,RESOURCES,config,log,step,self.stop,daily_progress=DailyProgress(data,log))
                runner.merchant_priority=getattr(self,'merchant_priority',None)
                runner.daily_pause=getattr(self,'daily_pause',None) if config.get('_manual_daily') else None
                from session_recovery import DailyConnection
                runner.market_connection_recovery=DailyConnection(account,route.snapshot)
                if (config.get('_manual_daily') or config.get('_recover_schedule_daily')) and not slot:
                    runner.connection_recovery=runner.market_connection_recovery
                original_check=runner.check
                def task_check():
                    original_check()
                    if slot and slot_expired(slot):raise Halt('已到下一刷新周期，旧购买时点已停止','market_expired')
                runner.check=task_check
                runner.run(config['tasks'])
                deferred=getattr(runner,'deferred_tasks',[])
                failures=getattr(runner,'failed_tasks',{})
                outcome={'status':'failed' if failures else 'pending' if deferred else 'finished','message':'忍考后台扫荡中，等待收尾' if deferred else runner.completion_message(),'tasks':results,'pending':deferred,'waiting_tasks':runner.pending_tasks,'failed_tasks':failures}
                outcome['profile']=str(account.path)
                outcome['completed_tasks']=sorted(getattr(runner,'completed_tasks',()))
                outcome['skipped_tasks']=sorted(getattr(runner,'skipped_tasks',()))
                outcome['quiz_deferred']=sorted(getattr(runner,'quiz_deferred',()))
                outcome['boss_deferred']=sorted(getattr(runner,'boss_deferred',()))
                if hasattr(runner,'weekend_snapshot'):outcome['weekend']=runner.weekend_snapshot;outcome['weekend_errors']=getattr(runner,'weekend_errors',{})
                timeline.finish('等待收尾' if deferred else '本轮完成',outcome['message'],runner)
            except Exception as error:
                paused=getattr(error,'code','')=='daily_paused'
                timeline.finish('本轮暂停' if paused else '等待恢复补买' if getattr(error,'merchant_retryable',False) else '本轮停止' if self.stop.is_set() else '本轮异常',str(error)+' ['+getattr(error,'code',type(error).__name__)+']',runner)
                log(str(error));details=runner.diagnostic(error) if runner else {'code':getattr(error,'code','internal_error'),'reason':str(error),'step':'切号校验','task':None}
                details['recent_logs']=list(local_logs)
                try:
                    if not paused:
                        diagnostic=write_report(data,details,None,RESOURCES,False);self.last_diagnostic=diagnostic
                        log('诊断报告：'+str(diagnostic))
                except Exception as report_error:log('诊断未能保存：'+str(report_error))
                outcome={'status':'paused' if getattr(error,'code','')=='daily_paused' else 'waiting_connection' if getattr(error,'merchant_retryable',False) else 'failed','message':str(error),'tasks':results}
                if runner and getattr(runner,'escort_retry_id',None):outcome['escort_retry_id']=runner.escort_retry_id
                if runner and getattr(runner,'sage_entry_retry',False):outcome['sage_entry_retry']=True
                save_json(data/'last-run.json',{'at':datetime.now().isoformat(),'result':str(error),'tasks':results,'diagnostic':str(diagnostic) if diagnostic else None})
                check()
                # Host epoch detects manual tab/navigation changes separately
                # from one account losing connection. Never switch after a
                # manual intervention or after an uncertain route handshake.
                if getattr(error,'code','')=='rotation_interrupted':raise
                route.snapshot()
            finally:
                if handler:logger.removeHandler(handler);handler.close()
            save_json(data/'last-run.json',{'at':datetime.now().isoformat(),'result':outcome['message'],'tasks':results,'diagnostic':str(diagnostic) if diagnostic else None})
            return outcome
        try:
            route=AccountBridge(self.shared,check,self.batch_start_context)
            if self.active_config.get('_checkpoint'):
                from resume_queue import prepare_accounts
                prepare_accounts(self.active_config,route.snapshot())
            rotation_job=getattr(self,'schedule_job',None)
            from timetable import completed_slot
            recover=self.active_config.get('_manual_daily') or self.active_config.get('_recover_schedule_daily')
            rotation=AccountRotation(route,check,execute,progress,next_market,slot_done,resume=lambda a,t:execute(a,None,t),recover_daily=recover,retry_offline=bool(rotation_job and rotation_job.get('task') in ('black_market','traveling_market')),prior_result=(lambda a:completed_slot(a.path,rotation_job)) if rotation_job else None)
            results=rotation.run(self.batch_main_path,self.active_market_slot)
            failed=sum(r['status']=='failed' for r in results);skipped=sum(r['status'] in ('skipped','expired') for r in results)
            result=f'轮换完成：{len(results)} 个账号，{skipped} 个跳过，{failed} 个待检查'
            if any(r['status']=='paused' for r in results):result+='；本轮日常已暂停，定时监视保留'
            if any(r['status']=='waiting_connection' for r in results):result+='；有账号等待恢复后补买'
            if rotation.returned:result+='；已回到主账号'
            else:result+='；主账号已关闭，未自动打开'
            self.batch_outcome={'at':datetime.now().isoformat(),'result':result,'accounts':results,'returned_to_main':rotation.returned}
            self.publish_timetable_accounts(route)
        except Exception as error:
            result='整轮已停止：'+str(error);self.log(result)
            self.batch_outcome={'at':datetime.now().isoformat(),'result':result,'accounts':rotation.results if rotation else [],'returned_to_main':False}
            if active_slot and active_slot.key not in finished_slots:slot_done(active_slot,[{'status':'stopped','message':str(error)}])
            # Manual stop/context changes also cancel queued shopping; no late
            # switch or purchase after the user has taken control.
            self.stop.set()
        finally:
            if route:route.close()
            self.events.put(('done',result))

    def request_stop(self,reason="已请求停止",code="cancelled",user=True):
        if user and code=="cancelled":
            self.stop.user_requested=True
            if getattr(self,'timetable',None):self.timetable.pause(reason)
        if not self.stop.is_set():
            self.stop.reason=reason;self.stop.code=code
        self.stop.set();self.status.set("正在停止；不会继续下一个动作")

    def publish_timetable_accounts(self,route):
        if self.stop.is_set() or not getattr(self,'timetable',None):return
        try:accounts=route.snapshot()
        except Halt:return
        self.events.put(('timetable_accounts',[(a.name,str(a.path)) for a in accounts],now_beijing()))

    def work_parallel(self):
        from parallel_tasks import run_parallel
        route=None;self.resources_path=RESOURCES
        def check():
            if self.stop.is_set():raise Halt(getattr(self.stop,'reason','已停止'),getattr(self.stop,'code','cancelled'))
        try:
            route=AccountBridge(self.shared,check,self.batch_start_context)
            results,returned=run_parallel(self,route,check)
            self.publish_timetable_accounts(route)
            failed=sum(r['status']=='failed' for r in results)
            result=f'并行结束：{len(results)} 个账号，{failed} 个待检查'+('；已回到主账号' if returned else '')
            if any(r['status']=='paused' for r in results):result+='；本轮日常已暂停，定时监视保留'
            if any(r['status']=='waiting_connection' for r in results):result+='；有账号等待恢复后补买'
            self.batch_outcome=dict(at=datetime.now().isoformat(),result=result,accounts=results,returned_to_main=returned,parallel=True)
            if self.schedule_job and self.schedule_job.get('daily_batch'):
                self.batch_outcome['row_results']={job['key']:[r['rows'][job['key']] for r in results if job['key'] in r.get('rows',{})] for job in self.schedule_job['daily_batch']}
        except Exception as error:
            result='并行任务已停止：'+str(error);self.log(result);self.stop.set()
        finally:
            if route:route.close()
            self.events.put(('done',result))

    def arm_run_view(self):
        owner=self.shared.read().owner
        if self.view_shared is None:self.view_shared=SharedContext(self.shared.name+'.View')
        self.browsing=True
        self.run_view_owner=owner
        begin_run(owner)

    def release_hotkey(self):
        owner=getattr(self,'run_view_owner',None)
        if owner:
            if finish_browsing(owner):self.browsing=False
            self.run_view_owner=None
        if self.hotkey:
            self.hotkey.close();self.hotkey=None

    def finish(self,result):
        self.running=False;self.armed=False
        self.batch_label=self.parallel_reporter=""
        self.execution_account.set("空闲")
        if getattr(self,'timetable',None):self.timetable.finished(result)
        self.schedule_job=None
        if getattr(self,'resource_round',False) or self.stop.is_set():self.resources_schedule.finished(result)
        self.resource_round=False
        if self.batch_mode:
            self.release_hotkey();self.set_running(False);self.status.set(result);self.log(result)
            slot=getattr(self,'active_market_slot',None)
            if slot and any(r.get('slot')==slot.key and r.get('status')=='queued' for r in self.market_state['records']):
                self.complete_market_slot(slot,[{'status':'stopped','message':result}])
            self.active_market_slot=None;self.batch_mode=False
            if self.batch_outcome is not None:
                try:save_json(self.data/'batch-last-run.json',self.batch_outcome)
                except OSError as e:self.log('轮换报告保存失败：'+str(e))
            if self.stop.is_set():self.clear_market_queue('整轮已停止，不继续购买')
            return
        self.release_hotkey();self.set_running(False);self.status.set(result)
        slot=getattr(self,"active_market_slot",None)
        if slot is not None:
            for record in self.market_state["records"]:
                if record.get("slot")==slot.key:
                    record.update(status="finished" if result=="队列完成" else "stopped",
                                  message=self.run_results.get(merchant_task(slot.merchant),result) if result=="队列完成" else result)
                    record.pop("purchased",None)
            try:save_json(self.data/"market-state.json",self.market_state)
            except OSError as e:self.log("黑市结果保存失败："+str(e))
        self.active_market_slot=None
        if self.profile:
            try:
                save_json(self.data/"last-run.json",{"at":datetime.now().isoformat(),"result":result,"tasks":self.run_results,
                          "diagnostic":str(self.last_diagnostic.relative_to(self.data)) if self.last_diagnostic else None})
            except OSError as e:
                self.log("运行结果未能保存："+str(e))
        # Do not steal focus from the game or another app after stopping.
        self.log(result)
        if self.stop.is_set():self.clear_market_queue('已停止，不继续购买')

    def poll(self):
        # Workers wait for acknowledgements from this Tk callback. Keep the
        # event pump alive even when one event or background check fails.
        running=True
        try:
            running=self._poll_once()
        except Exception:
            self.log('助手轮询异常，保留后续事件处理：\n'+traceback.format_exc())
            raise
        finally:
            if running:self.root.after(150,self.poll)

    def _poll_once(self):
        try:
            while True:
                event=self.events.get_nowait()
                if event[0]=='batch_account':
                    self.timetable.batch_account(*event[1:])
                elif event[0]=='timetable_accounts':
                    self.timetable.reconcile_queued(event[1],event[2])
                elif event[0]=='timetable_scan':
                    self.timetable.scanned(*event[1:])
                elif event[0]=="log":
                    self.logbox.configure(state="normal");self.logbox.insert("end",datetime.now().strftime("%H:%M:%S ")+event[1]+"\n")
                    if int(self.logbox.index("end-1c").split(".")[0])>1200:
                        self.logbox.delete("1.0","201.0")
                    self.logbox.see("end");self.logbox.configure(state="disabled")
                elif event[0]=="progress":
                    self.states[event[1]][1].set(event[2]);self.run_results[event[1]]=event[2]
                    self.status.set(self.batch_label+TASKS[event[1]][0]+"："+event[2])
                elif event[0]=='parallel_progress':
                    ident,name,key,state=event[1:];values=(name,TASKS[key][0],state)
                    self.parallel_reporter=name
                    if self.parallel_tree.exists(ident):self.parallel_tree.item(ident,values=values)
                    else:self.parallel_tree.insert('','end',iid=ident,values=values)
                    self.states[key][1].set('并行 · '+name+'：'+state)
                    self.status.set('并行 · '+name+' · '+TASKS[key][0]+'：'+state)
                elif event[0]=="account":
                    name,index,total,message=event[1:]
                    self.batch_label=(f"{index}/{total} · {name} · " if total else name+' · ')
                    self.status.set(self.batch_label+message)
                    self.run_results={}
                    for _,state in self.states.values():state.set('等待' if total else '未运行')
                elif event[0]=="shop_list":self.shop_settings.finished(event[1])
                elif event[0]=='settings_transfer':self.settings_transfer.finished(*event[1:])
                elif event[0]=="market_done":self.complete_market_slot(event[1],event[2])
                elif event[0]=="worship_capture":getattr(self,event[1]+"_teams").captured(*event[2:])
                elif event[0]=="activity_page_result":self.activity_pages.finished(*event[1:])
                elif event[0]=="done":
                    # Only re-enable after the worker's finally block has returned.
                    self.root.after(100,lambda result=event[1]:self.finish(result))
        except queue.Empty:
            pass
        try:
            self.resume_selected()
            ctx=self.shared.read()
            if not self.busy() and ctx.path and Path(ctx.path)!=self.profile:
                self.load_profile(ctx)
            if ctx.path and time.monotonic()-getattr(self,'board_poll',0)>3:
                from task_board import publish
                try:publish(ctx.path,self.config if Path(ctx.path)==self.profile else None,self.timetable_data())
                except OSError as error:self.log('游戏任务列表更新失败：'+str(error))
                self.board_poll=time.monotonic()
            view=self.view_context(ctx)
            self.refresh_account_labels(ctx,view)
            self.shop_settings.tick(view)
            self.quick_activity.poll(ctx,self.quick_arena)
            try:self.timetable.tick(ctx)
            except OSError as error:self.log('课程表读写失败，本次暂停调度：'+str(error))
            self.market_tick(ctx)
            self.resources_schedule.tick(ctx)
            self.monitor_status.poll(self)
        except Halt as e:
            if self.market_plan:self.market_plan.poll(now_beijing(),False)
            if self.busy():
                self.request_stop(str(e),e.code,user=False)
            self.status.set(str(e))
            if self.owner_hwnd and not U.IsWindow(self.owner_hwnd) and not self.busy():
                self.close();return False
        return True

    def close(self):
        if self.busy():
            self.request_stop('正在关闭助手','helper_closed',user=False);self.root.after(200,self.close);return
        self.resume_selected()
        if self.view_shared:self.view_shared.close()
        self.save(update_resource_plan=False);self.release_hotkey();self.quick_activity.close();self.monitor_status.close();self.shared.close();self.root.destroy()

def selfcheck(output):
    """Offline native helper check: no UI, capture or input."""
    database=json.loads((RESOURCES/"quiz_db.json").read_text(encoding="utf-8-sig"))
    if not database:raise RuntimeError("Missing quiz answers")
    from native_bridge import OPS
    from module_update import PINS, BASELINE,read
    from module_manager_ui import open_manager
    report=read(BASE/'assets/native-daily/compatibility.json')
    if report.get('baseline')!=BASELINE or set(r['path'] for r in report['modules'])!=set(PINS):
        raise RuntimeError('Module report is incompatible with helper')
    tcl_version=tk.Tcl().eval("info patchlevel")
    Path(output).write_text(json.dumps({"ok":True,"module_count":len(PINS),"mode":"native-only","operations":len(OPS),"questions":len(database),"tcl":tcl_version,"account_rotation":True,"account_channel_bytes":47760,"schedule_scope":"opened_accounts","resource_interval_seconds":1800,"resource_default_forge":default_config()['forge_kind']}),encoding="utf-8")

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--context");parser.add_argument("--selfcheck")
    parser.add_argument("--index-assets");parser.add_argument("--index-report")
    parser.add_argument("--import-modules",type=Path)
    parser.add_argument("--check-modules", choices=("auto","force"))
    args=parser.parse_args()
    if args.check_modules or args.import_modules:
        from module_update import check
        result=check(BASE,args.check_modules=='force',bundle=args.import_modules)
        raise SystemExit(0 if result['ok'] else 2)
    if args.index_assets:
        from local_asset_index import build_index
        try:
            result={"ok":True,**build_index(args.index_assets)}
        except Exception as exc:
            result={"ok":False,"error":str(exc)}
        if args.index_report:
            output=Path(args.index_report);output.parent.mkdir(parents=True,exist_ok=True)
            output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
        raise SystemExit(0 if result["ok"] else 1)
    if args.selfcheck:
        try:
            selfcheck(args.selfcheck)
        except Exception:
            Path(args.selfcheck).write_text(traceback.format_exc(),encoding="utf-8")
            raise SystemExit(1)
        return
    dpi_aware();root=tk.Tk()
    try:
        if not args.context:
            raise Halt("请从 FlashLite → 自动化 → 日常任务 打开")
        shared=SharedContext(args.context);App(root,shared)
    except Exception as e:
        messagebox.showerror("FlashLite 日常任务",str(e),parent=root);root.destroy();return
    root.mainloop()

if __name__=="__main__":
    main()
