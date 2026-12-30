"""Weekly table and dispatcher, using the existing native account runner."""
import copy,json,time,threading
from pathlib import Path
from datetime import datetime,timedelta
import tkinter as tk
from tkinter import ttk,messagebox
from timetable import Plan,defaults,restore_rows,validate,DAYS,MERCHANT_TASKS,effective_rows,slot_record,result_state,row_progress
from market_potions import now_beijing
from engine import save_json
from module_status import WAITING,read_compatibility,waiting
from workflows import TASKS
from timetable_visual import ScheduleVisual,BADGES,days_text,today,preview_queue

class Timetable:
    def __init__(self,app,parent):
        self.app=app;self.path=None;self.plan=None;self.managed=False;self.active=None;self.last_tick=0;self.main_path=None
        self.merchant_watch=set();self.merchant_paused=False
        self.reading=False;self.manual_keys=set();self.manual_main=None
        self._rendered_rows={}
        self.batch_rows={};self.storage_retry=0
        self.view_profile=None;self.view_name="";self.paint_stamp=None;self.paint_data={}
        self.enabled=tk.BooleanVar(value=False);self.message=tk.StringVar(value='连接账号后载入课程表')
        scale=max(1.,parent.winfo_fpixels('1i')/96)
        self.visual=ScheduleVisual(self,parent,scale)
        frame=ttk.Frame(parent)
        columns=('enabled','task','hub',*DAYS,'time','mode','state','repeat','note')
        self.tree=ttk.Treeview(frame,style='Schedule.Treeview',columns=columns,show='tree headings',
                               displaycolumns=('enabled','task','state','note','hub','repeat','time','mode'),
                               selectmode='browse',height=14)
        self.tree.column('#0',width=round(23*scale),minwidth=round(23*scale),stretch=False)
        sizes={'enabled':('启用',48),'task':('任务',160),'state':('当前状态',76),'note':('进度与回执',180),
               'hub':('日常锻炼',73),'time':('计划时间',151),'mode':('多账号',60),'repeat':('执行日',82)}
        for key in columns:
            title,size=sizes.get(key,(key,23))
            flexible=key in ('task','note')
            minimum={'task':105,'note':85}.get(key,size)
            self.tree.heading(key,text=title,anchor='w' if flexible else 'center')
            self.tree.column(key,width=round(size*scale),minwidth=round(minimum*scale),
                             anchor='w' if flexible else 'center',stretch=flexible)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=self.tree.yview)
        scroll.pack(side='right',fill='y')
        horizontal=ttk.Scrollbar(frame,orient='horizontal',command=self.tree.xview)
        horizontal.pack(side='bottom',fill='x')
        self.tree.configure(yscrollcommand=scroll.set,xscrollcommand=horizontal.set)
        self.tree.pack(fill='both',expand=True)
        self.tree.bind('<ButtonRelease-1>',self.clicked)
        self.tree.bind('<Double-1>',self.edit)
        self.tree.bind('<Button-3>',self.trigger_one)
        self.tree.bind('<<TreeviewSelect>>',self.show_selection)
        self.selection_note=tk.StringVar()
        self.show_selection()
        detail=ttk.Label(parent,textvariable=self.selection_note,style='Schedule.Note.TLabel')
        detail.bind('<Configure>',lambda e:detail.configure(wraplength=max(300,e.width-4)))
        bar=ttk.Frame(parent)
        ttk.Button(bar,text='修改选中任务时间',command=self.edit).pack(side='left')
        ttk.Button(bar,text='清理并重试本项异常',command=self.retry_selected).pack(side='left',padx=5)
        ttk.Label(bar,textvariable=self.visual.bulk_hint,style='Schedule.Note.TLabel').pack(side='left',padx=6)
        self.clear_button=ttk.Button(bar,text='清理已完成记录…',command=self.confirm_clear_completed)
        self.clear_button.pack(side='right')
        message=ttk.Label(parent,textvariable=self.message,style='Schedule.Message.TLabel')
        # Reserve space for controls and notices before sizing the scrollable table.
        message.pack(side='bottom',fill='x')
        bar.pack(side='bottom',fill='x',pady=(2,4))
        detail.pack(side='bottom',fill='x',pady=(4,2))
        frame.pack(fill='both',expand=True)
        message.bind('<Configure>',lambda e:message.configure(wraplength=max(300,e.width-4)))

        self.apply_theme(getattr(app,'theme_name','leaf'))

    def apply_theme(self,name):
        self.visual.apply(name)

    def confirm_clear_completed(self):
        if self.app.busy() or not self.plan or not self.managed:
            self.app.status.set('请等课程表载入且当前任务结束后再清理')
            return
        self.reading=True
        try:
            confirmed=messagebox.askyesno('清理已完成记录',
                '确定清理所有已打开账号的任务完成记录吗？\n\n'
                '已完成的任务可能会再次执行。购买和挑战次数记录会保留。\n此操作无法撤销。',
                icon='warning',default='no',parent=self.app.root)
        finally:
            self.reading=False
        if confirmed:self.run_current(retry_errors='clear_completed')

    def show_selection(self,event=None):
        selected=self.tree.selection()
        entry=self._rendered_rows.get(selected[0]) if selected else None
        if entry:
            values=entry[0]
            note=values[1]+'  ·  '+values[-1]
        else:
            note='单击查看完整状态，双击修改时间，右键单独执行一次。执行课程表会开启勾选时点的商人监视。'
        if self.selection_note.get()!=note:self.selection_note.set(note)

    def update_progress(self,counts,finished,total):
        text=f'今日进度 · 完成 {finished} / {total}'
        if self.progress_text.get()!=text:
            self.progress_text.set(text)
            self.progress.configure(maximum=max(1,total),value=finished)
        for key,(title,var) in self.counts.items():
            label=f'{title} {counts[key]}'
            if var.get()!=label:var.set(label)

    def load(self):
        if self.path:return
        a=self.app;self.path=a.market_owner/'automation'/'timetable.json'
        try:saved=json.loads(self.path.read_text('utf8'))
        except (OSError,ValueError):saved={}
        if not isinstance(saved,dict):saved={}
        self.merchant_paused=bool(saved.get('merchant_paused',False))
        rows=restore_rows(saved.get('rows',[]),TASKS,migrate_modes=saved.get('version') in (None,1,2))
        self.merchant_watch=set(saved.get('merchant_watch',[]))&(MERCHANT_TASKS|{r['id'] for r in rows if r['task'] in MERCHANT_TASKS})
        enabled=bool(saved.get('enabled',False))
        if not self.path.exists():
            # Adopt the previous schedules rather than creating two timers.
            for row in rows:
                if row['task'] in ('black_market','traveling_market'):row['enabled']=a.market_enabled.get()
                if row['task'].startswith('resource_'):row['enabled']=a.resources_schedule.enabled.get() and row['task'] in a.resources_schedule.preferences.get('tasks',[])
            enabled=any(r['enabled'] for r in rows if r['task'] not in ('hub_spring','spacetime_potion'))
            from workflows import DAILY_TASKS
            for row in rows:
                if row['task'] in DAILY_TASKS:
                    row['enabled'] |= bool(a.config['tasks'].get(row['task'],{}).get('enabled'))
        self.enabled.set(enabled);self.plan=Plan(rows,now_beijing(),saved.get('records',[]))
        if enabled:
            self.plan.resume_cat_window(now_beijing())
            self.plan.poll(now_beijing(),True,self.active_merchants(),on_enable=True)
        self.plan.initial_checks(now_beijing(),self.active_merchants(),enabled)
        self.main_path=Path(saved.get('main_path') or a.market_main_path or a.profile)
        from rotation import profile_root
        if profile_root(self.main_path)!=a.market_owner:self.main_path=a.profile
        self.safe_save()
        self.managed=True
        a.clear_market_queue('定时购买已由任务课程表接管')
        a.market_next.set('已由任务课程表统一调度，请到课程表修改')
        a.resources_schedule.status.set('已由任务课程表统一调度；打造种类仍在这里设置')
        self.render()
    def persist(self):
        save_json(self.path,dict(version=3,daily_source='timetable',enabled=self.enabled.get(),main_path=str(self.main_path),rows=self.plan.rows,records=self.plan.records,
                                 merchant_watch=sorted(self.merchant_watch),merchant_paused=self.merchant_paused))
    def safe_save(self):
        try:
            self.persist();self.storage_retry=0;return True
        except OSError as error:
            if getattr(self.app,'merchant_priority',None):self.app.merchant_priority.clear()
            self.storage_retry=time.monotonic()+5
            self.message.set('课程表记录保存失败，保留启用设置，5 秒后重试：'+str(error));self.app.log(self.message.get());return False
    def arm_merchants(self,keys):
        keys=set(keys)&MERCHANT_TASKS
        if not keys or not self.plan:return
        self.merchant_watch.update(keys);self.merchant_paused=False
        if not self.enabled.get():self.main_path=self.app.profile
        # No catch-up or second timer: future slots use the same Plan receipts.
        if self.safe_save():
            self.app.log('已开启后续定时监视：'+'、'.join(TASKS[k][0] for k in sorted(keys))+'；本轮结束／单项失败后继续监视，F8 暂停')
        self.render()
    def watch_rows(self):
        return effective_rows(self.plan.rows,self.enabled.get(),self.merchant_watch,self.merchant_paused) if self.plan else []
    def active_merchants(self):
        return self.merchant_watch if not self.merchant_paused else set()
    def run_current(self,retry_errors=False):
        from account_bridge import AccountBridge
        from engine import Halt
        a=self.app
        if not self.managed or not self.plan or not a.profile:
            a.status.set('请先打开游戏账号，等课程表载入后再执行');return
        if a.busy() or not a.save(update_resource_plan=False):return
        try:ctx=a.shared.read()
        except Halt as error:a.status.set(str(error));return
        if not ctx.path or Path(ctx.path)!=a.profile:
            a.status.set('当前账号正在切换，请稍后再试');return
        self.reading=True;a.stop.clear()
        a.set_running(True);a.status.set('正在读取已打开账号，核对课程表完成记录…')
        def check():
            if a.stop.is_set():raise Halt('已取消本次课程表')
        def read_accounts():
            try:
                route=AccountBridge(a.shared,check,ctx)
                try:accounts=[(account.name,str(account.path)) for account in route.snapshot()]
                finally:route.close()
                error=''
            except Exception as exc:accounts=[];error=str(exc)
            a.events.put(('timetable_scan',ctx.path,accounts,error,retry_errors))
        try:threading.Thread(target=read_accounts,daemon=True).start()
        except Exception as error:self.scanned(ctx.path,[],str(error),retry_errors)

    def scanned(self,main_path,accounts,error,retry_errors=False):
        self.reading=False;self.app.set_running(False)
        if self.app.stop.is_set():return
        try:
            if error:raise ValueError(error)
            if retry_errors=='clear_completed':
                from completion_reset import clear_completed,clear_plan
                from task_board import publish
                now=now_beijing()
                for _,profile in accounts:clear_completed(profile,now)
                clear_plan(self.plan,[p for _,p in accounts])
                if not self.safe_save():return
                for _,profile in accounts:publish(profile,table=self.app.timetable_data())
                self.paint_stamp=None;self.paint_data={}
                note=f'已清理 {len(accounts)} 个已打开账号的完成缓存；点击执行课程表重新核对。购买／挑战次数记录仍保留。'
                self.app.status.set(note);self.app.log(note);self.show_account(self.view_profile,self.view_name);self.render();return
            if retry_errors:
                jobs=self.plan.retry_all_failed(now_beijing(),accounts)
                if jobs:
                    if not self.safe_save():return
                    self.manual_keys.update(job['key'] for job in jobs)
                    self.manual_main=main_path
                    self.last_tick=0
                count=sum(len(job['retry_profiles']) for job in jobs)
                note=f'已排队重试 {len(jobs)} 项，涉及 {count} 条账号任务' if jobs else '已打开账号在当前执行时段没有可重试的异常'
                self.app.status.set(note);self.app.log(note);self.render();return
            keys,complete,total=self.plan.queue_current(now_beijing(),accounts)
            checked={r['id'] for r in self.plan.rows if r['enabled'] and r['task'] in MERCHANT_TASKS}
            self.merchant_watch=(self.merchant_watch&MERCHANT_TASKS)|checked
            if checked:
                self.merchant_paused=False
                if not self.enabled.get():self.main_path=Path(main_path)
            if not self.safe_save():return
            if checked:self.app.log('执行课程表已开启勾选时点的后续商人监视：'+', '.join(sorted(checked)))
            self.manual_keys=keys;self.manual_main=main_path
            from task_board import publish
            for _,profile in accounts:publish(profile,table=self.app.timetable_data())
            note=f'课程表本轮 · {len(accounts)} 个账号，当前时段 {total} 项，已有记录 {complete} 项，待执行 {len(keys)} 项'
            if total>complete+len(keys):note+=f'，执行中或需检查 {total-complete-len(keys)} 项'
            if not total:note+='；请检查任务勾选、星期和开放时间'
            self.last_tick=0
        except (ValueError,OSError) as exc:note='无法执行课程表：'+str(exc)
        self.app.status.set(note);self.app.log(note);self.render()

    def pause_round(self):
        if self.batch_rows:self.app.daily_pause.set()
        for job in self.plan.records:
            if job['key'] in self.manual_keys and job['status']=='queued' and job['task'] not in MERCHANT_TASKS:
                job.update(status='cancelled',message='本轮已暂停，点击继续任务可重新核对')
                job.setdefault('dispatched',False)
        self.manual_keys.intersection_update(j['key'] for j in self.plan.records if j['task'] in MERCHANT_TASKS);self.safe_save()
        self.app.status.set('本项结束后暂停本轮课程表，定时监视按原设置运行')
    def trigger_one(self,event):
        if not self.plan or self.tree.identify_region(event.x,event.y) not in ('tree','cell'):return
        item=self.tree.identify_row(event.y)
        if not item:return
        if item.startswith('weekend:'):
            self.message.set('子项仅显示进度，请右键「周末福利」重新检查未完成项目');return 'break'
        row=next((r for r in self.plan.rows if r['id']==item),None)
        if not row:return 'break'
        self.tree.selection_set(item)
        app=self.app
        if app.busy() or self.active or not self.view_profile:
            self.message.set('请先连接账号并等待当前任务结束');return 'break'
        from timetable import single_job
        profile=self.view_profile
        try:
            blocked=self.compatibility_blocked()
            if row['task'] in blocked:raise ValueError(str(blocked[row['task']]))
            job=single_job(row,profile,now_beijing())
            scope=('当前账号「'+self.view_name+'」' if job['single_profile'] else '所有已打开账号，将按现有组队规则执行')
            self.reading=True
            try:
                yes=messagebox.askyesno('单独执行一次',f'是否立即触发「{row["label"]}」？\n范围：{scope}\n仅执行这一项，不改变勾选或定时计划。',parent=app.root,default='no')
            finally:self.reading=False
            if not yes:return 'break'
            ctx=app.view_context(app.shared.read())
            if app.busy() or self.active or not ctx.path or Path(ctx.path)!=profile or self.view_profile!=profile or not ctx.allowed:
                raise ValueError('账号已切换、未就绪或有任务启动，请重新选择')
            if not app.save():return 'break'
            job=single_job(row,profile,now_beijing())
            if not app.start(schedule_job=job):raise ValueError('未能启动，请查看助手日志')
            app.log('手动单次执行：'+row['label']+' · '+scope)
        except Exception as error:
            self.message.set(str(error))
            messagebox.showinfo('未启动',str(error),parent=app.root)
        return 'break'

    def retry_selected(self):
        if not self.plan or not self.view_profile or self.app.busy():return
        selected=self.tree.selection()
        row=next((r for r in self.plan.rows if selected and r['id']==selected[0]),None)
        if not row or not row['available'] or row.get('read_only'):
            self.app.status.set('请先选中要重试的任务行');return
        now=now_beijing()
        phase,_,_=self.paint_row(row,slot_record(row,self.plan.records,now),now)
        try:job=self.plan.retry_failed(row,self.view_profile,now,phase in ('failed','interrupted'))
        except ValueError as error:self.app.status.set(str(error));return
        self.manual_keys.add(job['key']);self.manual_main=self.app.profile
        if self.safe_save():
            self.app.log(row['label']+'：异常账号已排队重试')
            self.last_tick=0;self.render();self.tick(self.app.shared.read())
    def toggle(self):
        if not self.plan:self.enabled.set(False);return
        self.plan.cursor=now_beijing()
        self.merchant_paused=not self.enabled.get()
        if self.enabled.get():
            self.main_path=self.app.profile
            self.plan.resume_cat_window(self.plan.cursor)
            due=self.plan.poll(self.plan.cursor,True,self.active_merchants(),on_enable=True)
            self.plan.initial_checks(self.plan.cursor,self.active_merchants())
            self.app.log(f'课程表已启用：检查当前时段，新增 {len(due)} 项待执行任务')
        else:self.plan.cancel_pending('课程表已暂停')
        if self.safe_save() and self.enabled.get():
            self.last_tick=0
            self.tick(self.app.shared.read())
        self.render()
    def pause(self,reason):
        if not self.plan:return
        if getattr(self.app,'merchant_priority',None):self.app.merchant_priority.clear()
        self.manual_keys.clear();self.enabled.set(False);self.merchant_paused=True;self.plan.cancel_pending(reason);self.safe_save();self.render()
    def clicked(self,event):
        if self.tree.identify_column(event.x)!='#1':return
        item=self.tree.identify_row(event.y)
        if not item or item.startswith('weekend:') or not self.plan or self.app.busy():return
        row=next(r for r in self.plan.rows if r['id']==item)
        if row.get('read_only'):self.message.set('这一行只同步日常锻炼的完成状态');return
        if not row['available']:self.message.set('该任务尚待接入，当前不能自动执行');return
        if row['task'] in self.merchant_watch:
            self.merchant_watch.discard(row['task']);row['enabled']=False
            self.app.log('已关闭独立商人监视：'+row['label']+'；其余课程表时点仍按总开关和各行设置')
        else:row['enabled']=not row['enabled']
        if not row['enabled']:self.merchant_watch.discard(row['id'])
        for job in self.plan.records:
            if job['row_id']==row['id'] and job['status']=='queued' and not row['enabled'] and row['task'] not in self.active_merchants():
                job.update(status='cancelled',message='该行已取消勾选')
                job.setdefault('dispatched',False)
        if self.enabled.get():self.plan.initial_checks(now_beijing(),self.active_merchants())
        self.plan.cursor=now_beijing();self.safe_save();self.render()
    def bulk_lock_reason(self):
        # Merchant monitoring and queued receipts span rows, including hidden ones.
        if getattr(getattr(self,'visual',None),'filter','all')!='all':return '切回「全部」可批量勾选'
        if getattr(self,'app',None) and self.app.busy():return '任务结束后可批量勾选'
        return ''
    def select_all(self,enabled):
        if not self.plan or self.bulk_lock_reason():return
        for row in self.plan.rows:
            row['enabled']=enabled and row['available']
        if not enabled:
            self.merchant_watch.clear()
            # A dispatched or interrupted slot keeps its receipt. Jobs that
            # never started can be queued again if the user reselects them.
            self.plan.records=[r for r in self.plan.records if r['status']!='queued' or r.get('accounts') or r.get('not_before')]
            self.plan.cancel_pending('已取消全选')
        elif self.enabled.get():
            self.plan.poll(now_beijing(),True,self.active_merchants(),on_enable=True)
            self.plan.initial_checks(now_beijing(),self.active_merchants())
        if self.safe_save():
            self.last_tick=0
            self.render()
    def edit(self,event=None):
        if event is not None and self.tree.identify_column(event.x) in ('#0','#1'):return
        selected=self.tree.selection()
        if not selected or selected[0].startswith('weekend:') or not self.plan or self.app.busy():return
        row=next(r for r in self.plan.rows if r['id']==selected[0])
        if row.get('read_only'):return
        draft=copy.deepcopy(row)
        dialog=tk.Toplevel(self.app.root);dialog.configure(bg=ttk.Style(dialog).lookup('TFrame','background'));dialog.title('计划时间 · '+row['label']);dialog.transient(self.app.root);dialog.grab_set()
        ttk.Label(dialog,text='游戏开放：'+row['opening'],wraplength=520).pack(padx=16,pady=12)
        scheduled=tk.BooleanVar(value=draft['enabled'])
        ttk.Checkbutton(dialog,text='后续时段启用',variable=scheduled,state='normal' if draft['available'] else 'disabled').pack(anchor='w',padx=16)
        week=ttk.Frame(dialog);week.pack(padx=16)
        days=[tk.BooleanVar(value=i in row['days']) for i in range(7)]
        for i,var in enumerate(days):ttk.Checkbutton(week,text='周'+DAYS[i],variable=var).pack(side='left')
        values={}
        mode=tk.StringVar(value='并行' if row.get('mode')=='parallel' else '依次')
        line=ttk.Frame(dialog);line.pack(fill='x',padx=16,pady=6)
        ttk.Label(line,text='多账号执行方式').pack(side='left')
        ttk.Combobox(line,textvariable=mode,values=('依次','并行'),state='readonly',width=9).pack(side='right')
        for key,label in (('start','开始时间 HH:mm'),('end','截止时间，可填24:00／次日08:00'),('interval','重复间隔（分钟；0为一次）')):
            line=ttk.Frame(dialog);line.pack(fill='x',padx=16,pady=6);ttk.Label(line,text=label).pack(side='left')
            var=tk.StringVar(value=str(row[key]));values[key]=var;ttk.Entry(line,textvariable=var,width=9).pack(side='right')
        def commit():
            try:
                draft.update(enabled=scheduled.get(),days=[i for i,v in enumerate(days) if v.get()],start=values['start'].get().strip(),end=values['end'].get().strip(),interval=int(values['interval'].get()),mode='parallel' if mode.get()=='并行' else 'serial')
                validate(draft)
            except ValueError as error:messagebox.showerror('时间无效',str(error),parent=dialog);return
            if not draft['enabled']:self.merchant_watch.discard(row['id'])
            row.update(draft);self.plan.cancel_pending('课程表已修改，旧排队任务取消');self.plan.cursor=now_beijing()
            if self.safe_save():dialog.destroy();self.render()
        ttk.Button(dialog,text='保存',command=commit).pack(pady=12)
    def show_account(self,path,name):
        """Follow the host's selected tab even while another account is running."""
        profile=Path(path) if path else None
        changed=profile!=self.view_profile
        if changed:self.paint_stamp=None;self.paint_data={}
        self.view_profile,self.view_name=profile,name
        if profile:
            from completion_history import FILE_NAME
            now=now_beijing()
            overnight=now.hour<5
            stamp=[now.date(),overnight,now.hour,now.minute]
            for name in ('task-board-state.json',FILE_NAME,'sealed-progress.json','game-observation.json','settings.json','activity-hub-cycle.json','activity-hub-progress.json','merchant-runs.json'):
                try:
                    info=(profile/'automation'/name).stat()
                    stamp.append((info.st_mtime_ns,info.st_size))
                except OSError:stamp.append(None)
            if self.paint_stamp!=stamp:
                from task_board import progress_state
                self.paint_data=progress_state(profile,now)
                self.paint_stamp=stamp;changed=True
        if changed and self.plan:self.render()

    def render_weekend(self,now,account):
        names=('','忍者拼图','追击忍者','寻找真卷轴','忍の宝箱','福禄丸送礼','骰子手气王','达摩挑战')
        day_data=self.paint_data if self.paint_data.get('day')==str(now.date()) else {}
        weekend=day_data.get('weekend',{})
        rows=weekend.get('rows',account.get('weekend',[]))
        errors=weekend.get('errors',account.get('weekend_errors',{}))
        children=set(self.tree.get_children('weekend_dharma'))
        for i,n,m in rows:
            key=f'weekend:{i}';error=errors.get(str(i))
            title=names[i] if 0<i<len(names) else f'活动 {i}'
            text=f'{n}/{m}'+(' · '+error if error else '')
            tag='failed' if error else 'finished' if m>0 and n>=m else 'supported'
            values=('',title,'',*('' for _ in DAYS),'','',BADGES.get(tag,''),'',text)
            if key in children:children.remove(key)
            cached=self._rendered_rows.get(key)
            if cached==(values,tag):continue
            if cached is None:self.tree.insert('weekend_dharma','end',iid=key,values=values,tags=(tag,))
            else:self.tree.item(key,values=values,tags=(tag,))
            self._rendered_rows[key]=(values,tag)
        for key in children:
            self.tree.delete(key);self._rendered_rows.pop(key,None)

    def paint_row(self,row,record,now):
        return row_progress(row,record,now,self.view_profile,self.paint_data)

    def render(self):
        if not self.plan:return
        blocked=self.compatibility_blocked()
        rows=self.watch_rows()
        now=now_beijing()
        current=self.paint_data.get('current',{}) if self.paint_data.get('day')==str(now.date()) else {}
        note=(self.view_name+' · '+str(current.get('label',''))+' · '+str(current.get('message',''))) if current else (self.view_name+' · 今天还没有运行记录')
        if self.account_step.get()!=note:self.account_step.set(note)
        counts=dict(finished=0,waiting=0,running=0,failed=0,compatibility=0)
        today_done=today_total=0
        categories={}
        seen=set()
        live=None
        for row in rows:
            row_id=row['id']
            record=slot_record(row,self.plan.records,now)
            phase,detail,account=self.paint_row(row,record,now)
            if phase!='finished' and record and record.get('status')=='queued' and str(self.view_profile) in record.get('retry_profiles',[]):
                phase,detail='',record['message'] if record.get('compatibility_retries') else '异常已清理，等待重试'
            elif (phase in ('failed','interrupted') and row['task'] in ('worship','worship_field')
                  and self.view_profile==self.app.profile and '所选队伍的 4 人斗祭阵容' in str(detail)):
                from worship_teams import selected_team
                try:selected_team(self.app.config,row['task'])
                except (ValueError,TypeError,AttributeError):pass
                else:phase,detail='','阵容已配置，可重试'
            if phase not in ('finished','running') and row['task'] in blocked:
                phase,detail='compatibility',blocked[row['task']]
            elif phase=='pending' and waiting(detail):
                from timetable import account_receipt
                wait=account.get('compatibility_wait') or {}
                tick=max(wait.get('tick',0),account_receipt(row,now,self.paint_data).get('tick',0))
                report=getattr(self,'compatibility_report',None)
                if report and report.recovered(detail,tick,wait.get('revision')):
                    detail='模块已更新，待核对游戏进度'
                else:phase='compatibility'
            status=detail or ('等待计划 · 尚无本账号完成记录' if row['enabled'] else '未勾选')
            if row.get('read_only'):status=detail if phase=='finished' else '只读 · 等待日常锻炼完成记录'
            elif not row['available']:status='待接入'
            elif phase=='running':status=detail or '执行中'
            elif phase=='finished':status=detail or '本时段已完成'
            elif phase=='pending':status=('忍战监视 · ' if row['task']=='guild_war' else '待处理 · ')+detail
            elif phase=='failed':status='异常 · '+status
            note=self.paint_data.get('hub_notes',{}).get(row['task']) if self.paint_data.get('day')==str(now.date()) and now.weekday() in row['days'] else ''
            if note and phase!='finished':
                status=(status+' · ' if phase else '')+note+'；任务收尾待核对'
            text=row['start']+'–'+row['end']+(f" / {row['interval']}分" if row['interval'] else '')
            observed=self.paint_data.get('hub_observed',{}) if self.paint_data.get('day')==str(now.date()) and now.weekday() in row['days'] else {}
            hub='指标达成' if note and phase!='finished' else '已达成' if row_id in observed or row['task'] in observed else ''
            values=('☑' if row['enabled'] else '☐',row['label'],hub,*('●' if i in row['days'] else '' for i in range(7)),text,'并行' if row.get('mode')=='parallel' else '依次',status)
            if row.get('read_only'):values=('',*values[1:-2],'只读',status)
            tag=('finished' if row.get('read_only') and phase=='finished' else 'pending' if not row['available'] else 'failed' if phase in ('failed','interrupted')
                 else phase if phase in ('running','finished','compatibility') else 'supported')
            if note and tag=='supported' and not row.get('read_only'):
                tag='milestone'
            if phase=='pending' and row.get('interval') and row['task'].startswith('resource_'):
                from timetable import account_receipt
                receipt=account_receipt(row,now,self.paint_data)
                if (receipt.get('status')=='resource_cooldown' and detail and detail==receipt.get('message')
                        and detail.startswith(('宝箱检查完成，本轮免费抽取','洞穴免费探险尚在冷却，已跳过','所选宝具打造尚在冷却，已跳过'))):
                    tag='milestone'
                    values=(*values[:-1],'本时段已巡检 · '+detail)
            badge=BADGES[tag]
            if not row['enabled'] and tag in ('supported','milestone'):badge='未启用'
            if row.get('read_only') and tag!='finished':badge='只读'
            values=(*values[:-1],badge,days_text(row['days']),values[-1])
            categories[row_id]=None
            if row['enabled'] and row['available'] and not row.get('read_only'):
                kind=tag if tag in counts else 'waiting'
                categories[row_id]=kind
                counts[kind]+=1
                if today(row,now):
                    today_total+=1
                    today_done+=int(tag=='finished')
            if tag in ('running','finished'):seen.add(row_id)
            if tag=='running' and (not live or row['task']==current.get('key')):
                live=(row['label'],status)
            tags=(tag,)
            previous=self._rendered_rows.get(row_id)
            if previous!=(values,tags):
                if previous is None:self.tree.insert('','end',iid=row_id,values=values,tags=tags,open=row_id=='weekend_dharma')
                else:self.tree.item(row_id,values=values,tags=tags)
                self._rendered_rows[row_id]=(values,tags)
            if row_id=='weekend_dharma':self.render_weekend(now,account)
        active=self.active_merchants()
        labels={r['label'] for r in rows if r['task'] in active or r['id'] in active}
        watching='；商人独立监视：'+'、'.join(sorted(labels)) if labels else ''
        from merchant_status import next_merchants
        merchants=next_merchants(rows,now)
        upcoming=''.join('；'+r['label']+' '+r['time'] for r in merchants)
        if hasattr(self,'visual'):
            counts['all']=len(categories)
            self.update_progress(counts,today_done,today_total)
            if not live:
                last_name=current.get('label')
                caption=('最近 · '+str(last_name)) if last_name else self.view_name or '等待连接账号'
                live=('暂无执行任务',caption)
                if (current.get('status')=='running' and isinstance(current.get('tick'),(int,float))
                    and 0<=now.timestamp()-current['tick']<90):
                    live=(current.get('label') or '执行中',current.get('message') or '')
            upcoming_job=preview_queue(self,now,blocked,seen)
            watch=next(('黑市监视中 · '+m['time'] for m in merchants if m['label']=='下次黑市'),'')
            if not watch and merchants:watch='行脚监视中 · '+merchants[0]['time']
            self.visual.update(categories,(today_done,today_total,live,upcoming_job,watch))
            self.show_selection()
        message=(self.view_name+' · ' if self.view_name else '')+('课程表运行中' if self.enabled.get() else '课程表已暂停')+watching+upcoming+'；到点商人优先在任务结束后执行。'
        if not getattr(self,'storage_retry',0) and self.message.get()!=message:self.message.set(message)
    def reconcile_queued(self,accounts,observed):
        from timetable import completed_slot
        if not accounts or not self.plan:return
        rows={r['id']:r for r in self.plan.rows}
        changed=0
        for job in self.plan.records:
            if job.get('key') in getattr(self,'batch_rows',{}):continue
            row=rows.get(job['row_id'])
            if (not row or row['task']!=job['task'] or job['status']!='queued' or
                    not datetime.fromisoformat(job['at'])<=observed<datetime.fromisoformat(job['until'])):continue
            if set(job.get('manual_profiles',()))-{path for _,path in accounts}:continue
            results=[]
            for name,path in accounts:
                receipt=completed_slot(path,dict(job,plan_row=row))
                if not receipt or job['task'] in receipt.get('quiz_deferred',[]):break
                results.append(dict(receipt,name=name))
            else:
                old=[a for a in job.get('accounts',[]) if a.get('profile') not in {r['profile'] for r in results}]
                job.update(accounts=old+results,status='finished',message='复用各账号本时段执行记录')
                job['status']=result_state(job);changed+=1
                self.retry_after_market(job,results)
        if changed:
            self.safe_save();self.render()
            self.app.log(f'课程表：{changed} 项已有全部账号本时段记录，未再次启动')
    def retry_after_market(self,job,reports):
        if job['task']!='black_market' or self.app.stop.is_set():return
        from merchant_priority import Receipt
        seen=set(job.get('error_recheck_profiles',[]))
        accounts=[]
        for result in reports:
            path=result.get('profile')
            if not path or path in seen:continue
            try:stored=Receipt(path,job).read().get(job['key'],{})
            except (OSError,ValueError) as error:
                self.app.log('黑市补查暂未核实本账号购买回执：'+str(error));continue
            if stored.get('status') not in ('finished','settled') and job['task'] not in result.get('completed_tasks',[]):continue
            accounts.append((result.get('name',''),path))
            seen.add(path)
        if accounts:
            jobs=self.plan.retry_all_failed(now_beijing(),accounts,market_key=job['key'])
            job['error_recheck_profiles']=sorted(seen)
            if jobs:
                self.app.log(f'黑市后异常补跑：{len(jobs)} 项，按账号核对现有进度')
                self.last_tick=0

    def compatibility_blocked(self):
        path=getattr(self.app,'compatibility_path',None)
        if not isinstance(path,Path):return {}
        try:
            stat=path.stat()
            stamp=(path,stat.st_mtime_ns,stat.st_size)
        except OSError:stamp=None
        if not hasattr(self,'compatibility_report') or stamp!=getattr(self,'compatibility_cache',None):
            self.compatibility_report=read_compatibility(path)
            self.compatibility_cache=stamp
            self.compatibility_scan=None
        return self.compatibility_report.blocked

    def tick(self,ctx):
        if hasattr(self,'visual'):self.visual.sync_bulk()
        view=self.app.view_context(ctx) if hasattr(self.app,'view_context') else ctx
        if (Path(view.path) if view.path else None)!=self.view_profile or time.monotonic()-self.last_tick>=1:
            self.show_account(view.path,view.name)
        if not self.plan or not self.managed or time.monotonic()-self.last_tick<1:return
        self.last_tick=time.monotonic();now=now_beijing()
        if getattr(self,'storage_retry',0) and (time.monotonic()<self.storage_retry or not self.safe_save()):return
        due=self.plan.poll(now,self.enabled.get(),self.active_merchants())
        blocked=self.compatibility_blocked()
        scan=(id(self.plan),self.enabled.get(),frozenset(self.manual_keys))
        if getattr(self,'compatibility_scan',None)!=scan and getattr(self,'compatibility_report',None):
            restored=self.plan.retry_compatibility(now,self.compatibility_report,self.enabled.get(),self.manual_keys,self.app.log)
            self.compatibility_scan=scan
            if restored:
                self.app.log('模块已更新，按账号复查：'+'、'.join(j['label'] for j in restored))
                due.extend(restored)
        pending=self.plan.pending(now)
        if due and not self.safe_save():return
        active=self.active_merchants()
        pending=[job for job in pending if self.enabled.get() or job['key'] in self.manual_keys or job['task'] in active or job['row_id'] in active or job.get('retry_market_key') and active]
        pending=[job for job in pending if job['task'] not in blocked]
        # A short pause before resuming an accepted order is still part of escorting.
        # Starting another task here could move the account away before that retry.
        if any(job['task']=='escort' and job['status']=='queued' and job.get('escort_resume_ids')
               and job['task'] not in blocked
               and (self.enabled.get() or job['key'] in self.manual_keys) for job in self.plan.records):
            pending=[job for job in pending if job['task']=='escort']
        for job in due:
            if job['task'] in MERCHANT_TASKS:
                readiness='等待当前任务结束' if self.app.busy() else '等待账号恢复' if not(ctx.allowed and ctx.path) else '可执行'
                self.app.log(f'商人时点已入队：{job["label"]} {job["at"]} · {readiness}')
        if getattr(self.app,'merchant_priority',None):
            from timetable import WINDOW_PRIORITY_ACTIVITIES
            self.app.merchant_priority.publish([] if any(j['task'] in WINDOW_PRIORITY_ACTIVITIES for j in pending) else pending)
        if getattr(self,'batch_rows',None):
            from workflows import ACTIVITY_TASKS
            if any(j['task'] in ACTIVITY_TASKS for j in pending):
                self.batch_yield=True
        if pending and not self.app.busy() and ctx.allowed and ctx.path:
            from timetable import daily_batch
            jobs=daily_batch(pending)
            if getattr(self,'batch_yield',False):
                from workflows import ACTIVITY_TASKS
                activity=next((j for j in pending if j['task'] in ACTIVITY_TASKS),None)
                if activity and pending[0]['task'] not in MERCHANT_TASKS:
                    pending=[activity];jobs=[]
                self.batch_yield=False
            if len(jobs)>1:
                rows={row['id']:row for row in self.plan.rows}
                self.batch_yield=False
                self.batch_rows={j['key']:j for j in jobs}
                self.active=jobs[0]
                batch=[dict(j,plan_row=rows[j['row_id']]) for j in jobs]
                main=self.manual_main if jobs[0]['key'] in self.manual_keys else self.main_path
                request=dict(batch[0],daily_batch=batch,mode='parallel',main_path=str(main))
                self.app.log(f'各账号独立推进 {len(jobs)} 项课程表日常')
                if not self.app.start(schedule_job=request):
                    self.batch_rows={};self.active=None
                    jobs[0].update(status='failed',dispatched=False,message='未能启动，请查看日志');self.safe_save()
                self.render();return
            job=pending[0];job.update(status='running',message='执行中',dispatched=True);self.active=job
            if job.get('manual_profiles'):job['dispatch_profiles']=list(job['manual_profiles'])
            if not self.safe_save():
                job.update(status='queued',dispatched=False,message='待记录恢复后执行');self.active=None;return
            self.app.log('课程表到点：'+job['label'])
            row=next((r for r in self.plan.rows if r['id']==job['row_id'] and r['task']==job['task']),None)
            main=self.manual_main if job['key'] in self.manual_keys else self.main_path
            if not self.app.start(schedule_job=dict(job,plan_row=row,main_path=str(main))):
                job.update(status='failed',dispatched=False,message='未能启动，请查看日志');self.active=None;self.safe_save()
        self.render()
    def batch_account(self,key,profile,report,ticket=None):
        # Acknowledge durable intent before this account can send a game action.
        try:
            job=self.batch_rows.get(key)
            if not job:return
            if report is None:
                if getattr(self,'storage_retry',0):return
                if self.app.stop.is_set() or self.app.daily_pause.is_set() or (self.batch_yield and job['status']=='queued') or job['status'] not in ('queued','running'):return
                job.update(status='running',dispatched=True,message='各账号独立执行中')
                paths=job.setdefault('dispatch_profiles',[])
                if profile not in paths:paths.append(profile)
            else:
                job['accounts']=[a for a in job.get('accounts',[]) if a.get('profile')!=profile]+[report]
            saved=self.safe_save()
            if ticket is not None:
                ticket['ok']=saved
                if not saved and profile in paths:
                    paths.remove(profile)
                    if not paths:job.update(status='queued',dispatched=False)
        finally:
            if ticket is not None:ticket['event'].set()

    def finished(self,result):
        if (getattr(self.app,'schedule_job',None) or {}).get('single_run'):
            self.paint_stamp=None
            self.show_account(self.view_profile,self.view_name)
            self.render()
            return
        if getattr(self,'batch_rows',None):
            outcome=getattr(self.app,'batch_outcome',None) or {}
            for key,job in self.batch_rows.items():
                reported=outcome.get('row_results',{}).get(key,[])
                if reported:
                    self.active=job
                    self.finish_row(result,reported)
                    if len(reported)<len(outcome.get('accounts',())) and not self.app.stop.is_set():
                        job.update(status='cancelled' if self.app.daily_pause.is_set() else 'queued',
                                   message='部分账号尚未启动，保留本轮已执行记录')
                        held=set(job.get('manual_hold_profiles',()))
                        held.update(a['profile'] for a in reported if a.get('status')=='failed')
                        job['manual_hold_profiles']=sorted(held)
                elif job['status']=='running':
                    job.update(status='interrupted',message='执行中断，保留各账号回执')
                elif not outcome and not self.app.stop.is_set():
                    job.update(status='failed',dispatched=False,message=result)
            self.batch_rows={};self.active=None;self.safe_save()
            if self.app.stop.is_set() and getattr(self.app.stop,'user_requested',False):self.pause('已手动停止，课程表暂停')
            self.render();return
        self.finish_row(result)

    def finish_row(self,result,batch_accounts=None):
        stopped=self.app.stop.is_set()
        user_stopped=stopped and getattr(self.app.stop,'user_requested',False)
        if self.active:
            accounts=batch_accounts if batch_accounts is not None else (getattr(self.app,'batch_outcome',None) or {}).get('accounts',[])
            incomplete=[a for a in accounts if a.get('status') not in ('finished','pending')]
            state='cancelled' if user_stopped else 'interrupted' if stopped else 'failed' if incomplete or not accounts else 'finished'
            waiting=[a for a in accounts if a.get('status')=='waiting_connection' or a.get('not_ready')]
            if self.active['task'] in MERCHANT_TASKS and waiting and not self.app.stop.is_set():
                now=now_beijing()
                if now<datetime.fromisoformat(self.active['until']):
                    state='queued'
                    self.active['not_before']=(now+timedelta(seconds=30)).isoformat()
                    result='等待恢复后补买：'+'、'.join(a['name'] for a in waiting)+'；30秒后检查，已处理账号不重买'
                    self.app.log(result)
                else:
                    state='expired';result='本时段库存窗口已结束，停止旧时段补买，等待下一刷新时段'
            reported={a.get('profile') for a in accounts}
            old=[a for a in self.active.get('accounts',[]) if a.get('profile') not in reported]
            report=getattr(self.app,'run_compatibility',None)
            if report:report.record_waits(self.active['task'],accounts,now_beijing())
            self.active.update(status=state,message=result,accounts=old+accounts)
            if self.active['task'].startswith('resource_') and not user_stopped and not self.active.get('resource_roster_retried'):
                targets=[a['profile'] for a in accounts if a.get('profile') and a.get('resource_roster_retry')]
                retry_at=now_beijing()+timedelta(seconds=10)
                if targets and retry_at<datetime.fromisoformat(self.active['until']):
                    self.active.update(status='queued',dispatched=False,resource_roster_retried=True,
                                       retry_profiles=targets,manual_hold_profiles=[],not_before=retry_at.isoformat(),
                                       message='通道内账号清单有变化，本次未启动，10 秒后重新核对')
                    self.app.log(self.active['message'])
            if self.active['task'] in ('sage_field','sage_arena') and not self.app.stop.is_set():
                retry_at=now_beijing()+timedelta(seconds=20)
                counts=self.active.setdefault('sage_entry_retries',{})
                targets=[a['profile'] for a in accounts if a.get('profile') and
                         (a.get('sage_entry_retry') or a.get('not_ready') and a['profile'] in counts)
                         and counts.get(a['profile'],0)<2]
                if targets and retry_at<datetime.fromisoformat(self.active['until']):
                    for profile in targets:counts[profile]=counts.get(profile,0)+1
                    self.active.update(status='queued',dispatched=False,retry_profiles=targets,manual_hold_profiles=[],
                                       not_before=retry_at.isoformat(),message='仙界页面变化，20 秒后重查报名及场景')
                    self.app.log(self.active['message'])
            boss_wait=[a['profile'] for a in accounts if a.get('profile') and
                       self.active['task'] in (*a.get('boss_deferred',()),*a.get('activity_deferred',()))]
            if boss_wait and not self.app.stop.is_set():
                retry_at=now_beijing()+timedelta(seconds=30)
                if retry_at<datetime.fromisoformat(self.active['until']):
                    self.active.update(status='queued',dispatched=False,retry_profiles=boss_wait,not_before=retry_at.isoformat(),message='活动场内账号待离场后补做')
            if self.active['task']=='escort' and not self.app.stop.is_set():
                now=now_beijing()
                retry_at=now+timedelta(seconds=45)
                counts=self.active.setdefault('escort_retries',{})
                for a in accounts:
                    if a.get('not_ready') and a.get('profile') in self.active.get('escort_resume_ids',{}):
                        a['escort_retry_id']=self.active['escort_resume_ids'][a['profile']]
                resume={a['profile']:a['escort_retry_id'] for a in accounts if a.get('profile')
                        and type(a.get('escort_retry_id')) is int and 0<a['escort_retry_id']<=2147483647
                        and counts.get(a['profile'],0)<3}
                if resume and retry_at<datetime.fromisoformat(self.active['until']):
                    for profile in resume:counts[profile]=counts.get(profile,0)+1
                    self.active.update(status='queued',dispatched=False,escort_resume_ids=resume,
                                       retry_profiles=sorted(resume),manual_hold_profiles=[],not_before=retry_at.isoformat(),
                                       message='等待账号恢复，45 秒后核对已接镖单')
                    self.app.log(self.active['message'])
            if (not self.app.stop.is_set() and self.active['task'].startswith('resource_') and
                    any(self.active['task'] in a.get('quiz_deferred',[]) for a in accounts)):
                now=now_beijing()
                if now<datetime.fromisoformat(self.active['until']):
                    self.active.update(status='queued',retry_after_quiz=True,not_before=(now+timedelta(seconds=60)).isoformat(),message='喵问答进行中，待离场补查')
            self.active['status']=result_state(self.active)
            self.retry_after_market(self.active,accounts)
            if self.active['task']=='weekend_dharma' and (self.enabled.get() or self.active['key'] in self.manual_keys) and not self.app.stop.is_set():
                self.queue_scroll(accounts)
            if stopped and not user_stopped:
                self.app.log('仅中断当前课程表项目「'+self.active['label']+'」，保留后续队列：'+result)
            self.active=None
            self.safe_save()
        if user_stopped and batch_accounts is None:self.pause('已手动停止，课程表暂停')
        self.render()
    def queue_scroll(self,accounts):
        now=now_beijing()
        date=now.date().isoformat()
        ids=[a['weekend_scroll_account'] for a in accounts if a.get('weekend_scroll_account')]
        if not ids or now.hour<5 or not any(r['id']==self.active['row_id'] and r['enabled'] for r in self.plan.rows):
            return
        # One group run per qualifying account/day. A later query of the
        # weekend panel determines actual drops, even after interruption.
        prefix=f'{date}/weekend-scroll/'
        seen={account for r in self.plan.records if r['key'].startswith(prefix)
              for account in r.get('weekend_scroll_accounts',[])}
        ids=[account for account in ids if account not in seen]
        if not ids:return
        job=dict(self.active,key=prefix+','.join(sorted(ids)),task='team',label='寻找真卷轴 · 组队副本',
                 mode='parallel',status='queued',message='等候组队',weekend_scroll_accounts=ids,accounts=[],
                 at=now.isoformat())
        self.plan.records.append(job)
        if self.active['key'] in self.manual_keys:self.manual_keys.add(job['key'])
