"""Half-hour resource rounds; coalesce missed ticks and never overlap tasks."""
import copy
import json
import time
from datetime import datetime
from tkinter import ttk, BooleanVar, StringVar, messagebox
from workflows import RESOURCE_TASKS
from engine import save_json

INTERVAL = 30 * 60
FORGES = ('芭蕉扇', '七星剑', '红葫芦', '幌金绳')

class HalfHourPlan:
    def __init__(self, wall, clock, next_at=None):
        try:remaining=max(0.,min(INTERVAL,float(next_at)-wall)) if next_at else INTERVAL
        except (TypeError,ValueError):remaining=INTERVAL
        self.deadline=clock+remaining
        self.next_at=wall+remaining
    def due(self, clock):return clock>=self.deadline
    def claim(self, wall, clock):
        self.deadline=clock+INTERVAL;self.next_at=wall+INTERVAL
    def remaining(self, clock):return max(0,int(self.deadline-clock))

def select_resources(config, selection, forge_kind):
    if forge_kind not in (1,2,3,4):raise ValueError('请选择有效的宝具类型')
    config['forge_kind']=forge_kind
    config['tasks']={key:dict(value,enabled=key in RESOURCE_TASKS and key in selection)
                     for key,value in config['tasks'].items()}
    # Old per-profile settings may not contain the new keys.
    for key in RESOURCE_TASKS:config['tasks'][key]={'enabled':key in selection}
    return config

class ResourceSchedule:
    def __init__(self, app, settings):
        self.app=app;self.path=None;self.plan=None;self.last_tick=0.;self.preferences={}
        panel=ttk.LabelFrame(settings,text='定时资源（所有已打开账号）',padding=10)
        panel.grid(row=14,column=0,columnspan=3,sticky='ew',pady=(14,0))
        self.enabled=BooleanVar(value=False);self.forge=StringVar(value=FORGES[3]);self.status=StringVar(value='未启用')
        toggle=ttk.Checkbutton(panel,text='每 30 分钟检查勾选的资源项目',variable=self.enabled,command=self.toggle)
        toggle.pack(anchor='w');app.editable.append(toggle)
        row=ttk.Frame(panel);row.pack(anchor='w',pady=5)
        ttk.Label(row,text='普通打造：').pack(side='left')
        combo=ttk.Combobox(row,textvariable=self.forge,values=FORGES,state='readonly',width=12)
        combo.pack(side='left');app.editable.append(combo)
        button=ttk.Button(row,text='立即检查全部账号',command=lambda:app.start(group='resources'))
        button.pack(side='left',padx=12);app.editable.append(button)
        ttk.Label(panel,text='在「任务课程表」勾选要巡检的资源，默认每半小时检查一次。\n只抽免费宝箱／免费探险；打造用现有铜币和生铁。收矿后保持原忍者续挖。',wraplength=720,style='Hint.TLabel').pack(anchor='w')
        ttk.Label(panel,textvariable=self.status,style='Highlight.TLabel',wraplength=720).pack(anchor='w',pady=(5,0))
    def load(self):
        self.forge.set(FORGES[int(self.app.config.get('forge_kind',4))-1] if self.app.config.get('forge_kind',4) in (1,2,3,4) else FORGES[3])
        if self.path is not None:return
        self.path=self.app.market_owner/'automation'/'resource-schedule.json'
        try:self.preferences=json.loads(self.path.read_text('utf8'))
        except (OSError,ValueError):self.preferences={}
        if not isinstance(self.preferences,dict):self.preferences={}
        self.enabled.set(bool(self.preferences.get('enabled',False)))
        self.plan=HalfHourPlan(time.time(),time.monotonic(),self.preferences.get('next_at'))
        self.render()
    def forge_kind(self):return FORGES.index(self.forge.get())+1
    def save_selection(self, config):
        if self.path is None:return
        proposed=copy.deepcopy(self.preferences)
        proposed.update(version=1,enabled=self.enabled.get(),tasks=[key for key in RESOURCE_TASKS if config['tasks'].get(key,{}).get('enabled')],forge_kind=config['forge_kind'],next_at=self.plan.next_at)
        save_json(self.path,proposed);self.preferences=proposed;self.render()
    def toggle(self):
        if getattr(getattr(self.app,'timetable',None),'managed',False):
            self.enabled.set(False);self.status.set('请到任务课程表勾选对应资源');return
        if self.path is None:self.enabled.set(False);return
        if self.enabled.get() and not any(self.app.states[k][0].get() for k in RESOURCE_TASKS):
            self.enabled.set(False);messagebox.showinfo('尚未启用','请先在任务课程表勾选要定时检查的资源。',parent=self.app.root);return
        old=copy.deepcopy(self.preferences)
        self.plan.claim(time.time(),time.monotonic())
        if not self.app.save():self.enabled.set(bool(old.get('enabled',False)));return
        if self.enabled.get():
            self.app.market_main_path=self.app.profile;self.app.market_main_name=self.app.profile_name
            try:self.app.save_market_preferences()
            except OSError as error:self.app.log('主账号记录未能保存，下次开启请重新选择主账号：'+str(error))
        self.app.log('资源定时巡检已'+('启用：每 30 分钟检查所有已打开账号' if self.enabled.get() else '关闭'))
    def apply(self, config):
        selection=set(self.preferences.get('tasks',()))
        for key in ('hub_spring','online_rewards'):
            if config['tasks'].get(key,{}).get('enabled'):selection.add(key)
        return select_resources(config,selection,int(self.preferences.get('forge_kind',4)))
    def render(self):
        if not self.plan:return
        if not self.enabled.get():self.status.set('定时检查未启用');return
        remain=self.plan.remaining(time.monotonic())
        when='已到点，等待当前任务结束' if not remain else f'{remain//60} 分 {remain%60:02d} 秒后检查'
        self.status.set('主账号：'+self.app.market_main_name+'；'+when)
    def tick(self, ctx):
        if getattr(getattr(self.app,'timetable',None),'managed',False):return
        clock=time.monotonic()
        if not self.plan or clock-self.last_tick<1:return
        self.last_tick=clock;self.render()
        if not self.enabled.get() or not self.plan.due(clock) or self.app.busy():return
        if not ctx.allowed or not ctx.path:return
        # Claim and persist before starting; failure/stop cannot cause a tight
        # retry loop. Offline time is coalesced into one round, never replayed.
        self.plan.claim(time.time(),clock)
        proposed=dict(self.preferences,next_at=self.plan.next_at)
        try:save_json(self.path,proposed)
        except OSError as error:
            self.enabled.set(False);self.app.log('定时资源记录无法保存，已暂停：'+str(error));return
        self.preferences=proposed
        if not self.preferences.get('tasks'):self.app.log('没有勾选资源项目，本轮跳过');return
        self.app.log('定时资源巡检到点：轮换所有已打开账号')
        self.app.start(group='resources',resource_scheduled=True)
    def finished(self, result):
        if not self.path:return
        self.plan.claim(time.time(),time.monotonic())
        proposed=dict(self.preferences,next_at=self.plan.next_at,last_result=result,last_at=datetime.now().isoformat())
        try:save_json(self.path,proposed);self.preferences=proposed
        except OSError as error:self.app.log('资源巡检结束记录未能保存：'+str(error))
        self.render()
