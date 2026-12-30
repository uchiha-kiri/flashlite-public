"""View-only timetable decorations. Filtering never edits Plan or task reservations."""
from pathlib import Path
from tkinter import ttk, font as tkfont
import tkinter as tk
import copy

from timetable import DAYS, minute

FONT = "Microsoft YaHei UI"
THEMES = {
    # Background, text, secondary, accent, heading bg, border, banner bg,
    # banner text, banner accent, selected row. Independent tree state colors.
    'leaf': ('#f6f2e9','#222834','#675d54','#bb410b','#f1ebdf','#decfb8','#ffe2aa',
             '#242732','#c84006','#274561', {
        'supported':('#000000','#fffef9'),'pending':('#888888','#fffef9'),
        'milestone':('#40536c','#f1f2f0'),'running':('#135999','#e3f2ff'),
        'finished':('#126343','#e1f5e8'),'failed':('#a33028','#ffe5e1'),
        'compatibility':('#8b510b','#ffefc9')}),
    'simple': ('#ffffff','#172841','#53657d','#205cdc','#f4f7fb','#dce5ef','#eff5ff',
               '#1a2b45','#215bd1','#205abe',{
        'supported':('#000000','#ffffff'),'pending':('#888888','#ffffff'),
        'milestone':('#4e6179','#f4f7fc'),'running':('#1b57ad','#dfecff'),
        'finished':('#126544','#e7f8ee'),'failed':('#b43144','#ffeaeb'),
        'compatibility':('#90560b','#fff0cb')}),
    'classic': ('#152638','#f6e6c4','#c2d2dd','#ffdb79','#233b52','#9e8351','#14283c',
                '#ffe18c','#ffcd5c','#215985',{
        'supported':('#f4efdf','#142434'),'pending':('#96a3b0','#142434'),
        'milestone':('#cbdbea','#20354b'),'running':('#91e1ff','#1a425d'),
        'finished':('#a8efa5','#183c34'),'failed':('#ffb1a7','#512933'),
        'compatibility':('#ffe08a','#4b3b23')})
}
FILTERS = (('all','全部'),('finished','已完成'),('running','执行中'),('waiting','待执行'),
           ('compatibility','待适配'),('failed','异常'))
BADGES = dict(finished='已完成', running='执行中', failed='异常', compatibility='待适配',
              pending='待接入', supported='待执行', milestone='待复核')


def days_text(days):
    if len(days)==7:return '每天'
    if list(days)==list(range(5)):return '工作日'
    if list(days)==[5,6]:return '周末'
    return '周'+('、' if len(days)<=3 else '').join(DAYS[d] for d in sorted(days)) if days else '—'


def today(row,now):
    if now.weekday() in row['days']:return True
    return ((now.weekday()-1)%7 in row['days'] and row['end'].startswith('次日')
            and now.hour*60+now.minute < minute(row['end'],True)-1440)


def preview_queue(table,now,blocked,seen):
    """Use the scheduler's priority on *copies*. pending() may expire jobs."""
    draft=copy.copy(table.plan)
    draft.records=[dict(j) for j in table.plan.records if j.get('status')=='queued']
    profile=str(table.view_profile)
    if not draft.records or not table.view_profile:return ('暂无排队任务','')
    enabled=table.enabled.get()
    watched=table.active_merchants()
    try:queue=draft.pending(now)
    except (TypeError,KeyError,ValueError):return ('队列待核对','')
    if any(j['task']=='escort' and j['status']=='queued' and j.get('escort_resume_ids')
           and j['task'] not in blocked and (enabled or j['key'] in table.manual_keys) for j in draft.records):
        queue=[j for j in queue if j['task']=='escort']
    for j in queue:
        if j['task'] in blocked or j['row_id'] in seen:continue
        if not (enabled or j['key'] in table.manual_keys or j['task'] in watched
                or j['row_id'] in watched or j.get('retry_market_key') and watched):continue
        if profile in (j.get('manual_hold_profiles') or ()):continue
        if any(j.get(k) and profile not in j[k] for k in
               ('dispatch_profiles','manual_profiles','retry_profiles')):continue
        if any(a.get('profile')==profile and (j['task'] in (a.get('completed_tasks') or ())
                or a.get('status')=='running') for a in j.get('accounts',())):continue
        return (j['label'], '预计顺序，限时活动优先')
    return ('暂无排队任务','')


class ScheduleVisual:
    def __init__(self, table, parent, scale):
        self.table=table
        self.scale=scale
        self.base=Path(getattr(table.app,'theme_assets',Path(__file__).resolve().parents[2]/'assets'))
        self.theme=None
        self.header=ttk.Frame(parent)
        self.header.pack(fill='x')
        ttk.Label(self.header,text='任务课程表',style='Schedule.Title.TLabel').pack(side='left',padx=(0,10))
        ttk.Checkbutton(self.header,text='启用定时课程表',variable=table.enabled,command=table.toggle).pack(side='left')
        self.bulk_off=ttk.Button(self.header,text='取消全选',width=8,command=lambda:table.select_all(False))
        self.bulk_off.pack(side='right')
        self.bulk_on=ttk.Button(self.header,text='全选',width=5,command=lambda:table.select_all(True))
        self.bulk_on.pack(side='right',padx=4)
        self.bulk_default='全账号共用勾选和时间 · 北京时间'
        self.bulk_hint=tk.StringVar(parent,value=self.bulk_default)
        self.bulk_reason=''
        ttk.Button(self.header,text='清理全部异常并重试',
                   command=lambda:table.run_current(retry_errors=True)).pack(side='right',padx=3)
        self.canvas=tk.Canvas(parent,highlightthickness=0,width=1,height=self.px(90),bd=0)
        self.canvas.pack(fill='x',pady=(self.px(7),0))
        self.canvas.bind('<Configure>',self.redraw)
        self.fonts={}
        self.art=None
        self.compact=False
        self.last=None
        self.data=(0,0,('等待连接',''),('暂无排队任务',''),'')
        self.group=ttk.Frame(parent)
        self.group.pack(fill='x',pady=self.px(4))
        self.filter='all'
        self.categories={}
        self.visible=None
        self.no_rows=None
        self.filters={}
        self.watching=tk.StringVar(parent)
        table.progress_text=tk.StringVar(parent,value='已勾选任务 · 完成 0 / 0')
        table.progress=ttk.Progressbar(self.canvas,mode='determinate',maximum=1,
                                       style='Schedule.Horizontal.TProgressbar')
        table.counts={}
        for key,label in FILTERS:
            var=tk.StringVar(parent,value=label+' 0')
            table.counts[key]=(label,var)
            b=tk.Button(self.group, textvariable=var,relief='flat',overrelief='flat',borderwidth=0,
                        cursor='hand2',highlightthickness=0,padx=self.px(8),pady=self.px(4),
                        font=(FONT,9,'bold'),command=lambda k=key:self.select(k))
            b.pack(side='left',padx=(0,self.px(3)))
            self.filters[key]=b
        self.watch_label=ttk.Label(self.group,textvariable=self.watching,style='Schedule.Watch.TLabel',
                                   anchor='e',width=1)
        self.watch_label.pack(side='right',fill='x',expand=True,padx=(3,6))
        table.account_step=tk.StringVar(parent,value='等待连接账号')
        parent.bind('<Configure>',self.resized,add='+')

    def px(self,n):return round(n*self.scale)

    def resized(self,event):
        small=event.height<self.px(492)
        if small!=self.compact:
            self.compact=small
            self.banner_height()
            ttk.Style(self.canvas).configure('Schedule.Treeview',rowheight=self.px(26 if small else 33))
        self.update_columns(event.width)

    def banner_height(self):
        h=self.px(56 if self.compact else 90)
        self.canvas.configure(height=min(h,self.art.height()) if self.art is not None else h)

    def update_columns(self,width):
        if self.theme is None:return
        full=self.theme=='simple' and width>=self.px(860)
        cols=('enabled','task','state','note','hub',*(DAYS if full else ('repeat',)),'time','mode')
        if getattr(self,'columns',None)!=cols:
            tree=self.table.tree
            # Tk reuses stretched column widths after switching between 7 days
            # and the compact day label. Rebalance only when switching layouts.
            tree.configure(displaycolumns=cols)
            self.columns=cols
            for col,base in (('task',160),('note',180)):
                tree.column(col,width=self.px(base))

    def apply(self,name):
        self.theme=name if name in THEMES else 'leaf'
        t=self.table
        bg,fg,soft,accent,head,border,paper,ink,hot,selected,tags=THEMES[self.theme]
        classic=self.theme=='classic'
        style=ttk.Style(self.canvas)
        title_font=('KaiTi',16,'bold') if self.theme!='simple' else (FONT,14,'bold')
        style.configure('Schedule.Title.TLabel',font=title_font,foreground=accent if classic else fg,background=bg)
        style.configure('Schedule.Watch.TLabel',font=(FONT,9,'bold'),background=bg,
                        foreground=accent if classic else '#12704d')
        style.configure('Schedule.Note.TLabel',foreground=soft,background=bg,font=(FONT,9))
        style.configure('Schedule.Message.TLabel',foreground='#95d7ff' if classic else '#285887',
                        background=bg,font=(FONT,9))
        style.configure('Schedule.Treeview',font=(FONT,9),rowheight=self.px(26 if self.compact else 33),
                        foreground=fg,background=tags['supported'][1],fieldbackground=tags['supported'][1],
                        borderwidth=1,bordercolor=border,lightcolor=border,darkcolor=border)
        style.map('Schedule.Treeview',background=[('selected',selected)],foreground=[('selected','#ffffff')])
        style.configure('Schedule.Treeview.Heading',font=(FONT,9,'bold'),background=head,
                        foreground=accent if classic else soft,relief='flat',padding=(0,self.px(4)),
                        bordercolor=border,lightcolor=head,darkcolor=head)
        style.map('Schedule.Treeview.Heading',background=[('active',head)],foreground=[('active',accent)])
        style.configure('Schedule.Horizontal.TProgressbar',background=hot,lightcolor=hot,darkcolor=hot,
                        troughcolor=border,bordercolor=border,borderwidth=0,thickness=self.px(6))
        for tag,(color,fill) in tags.items():
            t.tree.tag_configure(tag,foreground=color,background=fill)
        self.canvas.configure(bg=paper)
        self.last=None
        self.art=None
        if self.theme!='simple':
            suffix='@2x' if self.scale>=1.40 else ''
            try:
                path=self.base/'themes'/(self.theme+'-banner'+suffix+'.png')
                self.art=tk.PhotoImage(master=self.canvas,file=str(path))
            except (OSError,tk.TclError):
                pass  # Missing optional decoration must leave the schedule usable.
        self.banner_height()
        self.update_columns(self.canvas.master.winfo_width())
        self.color_filters()
        self.redraw()

    def color_filters(self):
        bg,fg,soft,accent,head,border,paper,ink,hot,selected,tags=THEMES[self.theme]
        for key,button in self.filters.items():
            chosen=key==self.filter
            color=tags[key][0] if key in tags else soft
            button.configure(bg=selected if chosen else bg,fg='#fff' if chosen else color,
                             activebackground=selected,activeforeground='#fff',highlightbackground=bg)

    def sync_bulk(self):
        reason=self.table.bulk_lock_reason()
        if reason==self.bulk_reason:return
        self.bulk_reason=reason
        self.bulk_hint.set(reason or self.bulk_default)
        for button in (self.bulk_on,self.bulk_off):
            button.state(['disabled'] if reason else ['!disabled'])

    def select(self,key):
        self.filter=key
        self.sync_bulk()
        self.color_filters()
        self.show_matches()

    def show_matches(self):
        t=self.table
        ids=tuple(k for k,v in self.categories.items() if self.filter=='all' or v==self.filter)
        if self.visible==ids:return
        self.visible=ids
        if ids or self.filter=='all':
            if self.no_rows:self.no_rows.place_forget()
        else:
            if self.no_rows is None:
                self.no_rows=ttk.Label(t.tree,text='当前账号没有匹配的任务',style='Schedule.Note.TLabel',padding=6)
            self.no_rows.place(relx=.5,rely=.58,anchor='center')
        selected=t.tree.selection()
        if selected and selected[0] not in ids and not (
              selected[0].startswith('weekend:') and 'weekend_dharma' in ids):
            t.tree.selection_remove(*selected)
            t.tree.focus('')
        # Reparent the same items, retaining checks, weekend children and scroll position.
        t.tree.set_children('',*ids)
        if not t.tree.selection():t.tree.yview_moveto(0)
        t.show_selection()

    def update(self,categories,summary):
        self.categories=categories
        self.sync_bulk()
        self.show_matches()
        if self.data!=summary:
            self.data=summary
            self.watching.set(summary[-1])
            self.redraw()

    def font(self,size,bold=False,family=FONT):
        key=(size,bold,family)
        if key not in self.fonts:
            self.fonts[key]=tkfont.Font(self.canvas,family=family,size=-self.px(size),
                                        weight='bold' if bold else 'normal')
        return self.fonts[key]

    def text(self,x,y,text,font,width,color):
        text=' '.join(str(text).split())[:160]
        if width<=self.px(10):return
        if font.measure(text)>width:
            start,end=0,len(text)
            while start<end:
                mid=(start+end+1)//2
                if font.measure(text[:mid]+'…')<=width:start=mid
                else:end=mid-1
            text=text[:start]+'…'
        self.canvas.create_text(round(x),round(y),text=text,font=font,fill=color,anchor='w')

    def redraw(self,event=None):
        c=self.canvas
        if self.theme is None:return
        w,h=(event.width,event.height) if event is not None else (c.winfo_width(),c.winfo_height())
        if min(w,h)<12:return
        key=(self.theme,w,h,self.data,self.compact)
        if self.last==key:return
        self.last=key
        bg,fg,soft,accent,head,border,paper,ink,hot,selected,tags=THEMES[self.theme]
        classic=self.theme=='classic'
        c.delete('all')
        end=w
        if self.art is not None and w>self.px(580):
            art_width=min(round(self.art.width()*.263),max(0,w-self.px(503)))
            offset=round(self.art.width()*.263)-art_width
            c.create_image(w+offset,h//2,image=self.art,anchor='e')
            end=w-art_width
        c.create_rectangle(0,0,w-1,h-1,outline=border)
        if classic:c.create_rectangle(3,3,w-4,h-4,outline='#796543')
        pad=self.px(15)
        first=min(self.px(182),round(end*.27))
        second=first+round((end-first)*.53)
        completed,total,current,upcoming,_=self.data
        small=self.compact or h<self.px(68)
        stat=f'{completed} / {total}'
        tone='#cae0ef' if classic else '#614b32' if self.theme=='leaf' else soft
        if small:
            self.text(pad,h*.34,'今日  '+stat,self.font(14,True),first-2*pad,ink)
        else:
            self.text(pad,h*.22,'今日进度',self.font(13),first-2*pad,tone)
            self.text(pad,h*.52,stat,self.font(23,True,'Segoe UI'),first-2*pad,ink)
        c.create_window(pad,round(h*.78),anchor='w',window=self.table.progress,
                        width=max(1,first-2*pad),height=max(10,self.px(9)))
        for section,x,right,(label,note) in (('当前任务',first,second,current),('队列下一项',second,end,upcoming)):
            c.create_line(x,int(h*.21),x,int(h*.79),fill=border)
            length=right-x-2*pad
            self.text(x+pad,h*(.29 if small else .22),section,self.font(12,True),
                      length,'#89e8ff' if classic else '#97350d' if self.theme=='leaf' else hot)
            self.text(x+pad,h*(.69 if small else .51),label,
                      self.font(16 if small else 19,True,FONT if self.theme=='simple' else 'KaiTi'),length,ink)
            if not small:self.text(x+pad,h*.80,note,self.font(12),length,tone)
