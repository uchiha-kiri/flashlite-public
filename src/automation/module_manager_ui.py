"""Modeless module report. Checks are isolated from game actions and the Tk thread."""
import queue,threading,tkinter as tk
from tkinter import ttk,filedialog
from module_update import check,read,GOOD,BASELINE
from module_status import MODULE_TASKS

LABELS={'local_display':'本地适配','unchanged':'内置可用','verified_sidecar':'已验证','compatible_alias':'复用内置',
        'changed':'待适配','manual_review':'需复核','needs_attention':'检查未完成'}
def open_manager(root,path):
    old=getattr(root,'_module_manager',None)
    if old and old.winfo_exists():
        old.deiconify();old.lift();return old
    win=tk.Toplevel(root);root._module_manager=win
    win.title('FlashLite · 模块管理')
    win.geometry('850x560');win.minsize(680,420)
    page=ttk.Frame(win,padding=14);page.pack(fill='both',expand=True)
    bar=ttk.Frame(page);bar.pack(fill='x',pady=(0,9))
    summary=tk.StringVar(win);hint=tk.StringVar(win);detail=tk.StringVar(win)
    ttk.Label(bar,textvariable=summary,font=('Microsoft YaHei UI',10,'bold')).pack(side='left')
    table=ttk.Frame(page)
    table.pack(fill='both',expand=True)
    tree=ttk.Treeview(table,columns=('name','tag','status','filter'),show='headings',selectmode='browse')
    scroll=ttk.Scrollbar(table,orient='vertical',command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right',fill='y');tree.pack(fill='both',expand=True)
    for col,title,w in [('name','模块',235),('tag','游戏资源版本',205),('status','功能状态',116),('filter','弹幕过滤',105)]:
        tree.column(col,width=w,minwidth=90)
        tree.heading(col,text=title,anchor='w')
    def color_rows(event=None):
        bg=root.winfo_rgb(ttk.Style(root).lookup('TFrame','background') or root.cget('background'))
        dark=sum(bg)<3*32768
        tree.tag_configure('pending',background='#4B3B23' if dark else '#FFF1CB',
                           foreground='#FFE08A' if dark else '#744800')
        tree.tag_configure('ok',foreground='#A2E6A4' if dark else '#126336')
        tree.tag_configure('changed',background='#1F455D' if dark else '#E4F2FF',
                           foreground='#8EDCFF' if dark else '#02589F')
    tree.bind('<<ThemeChanged>>',color_rows,add='+')
    color_rows()
    for var in [detail,hint]:
        label=ttk.Label(page,textvariable=var,wraplength=760,justify='left')
        label.pack(fill='x',pady=(8,0))
        label.bind('<Configure>',lambda e:e.widget.configure(wraplength=max(300,e.width-8)))
    rows={};results=queue.Queue()
    def select(event=None):
        row=rows.get(tree.focus(),{})
        if not row:return
        from workflows import TASKS
        tasks='、'.join(TASKS.get(k,(k,))[0] for k in MODULE_TASKS.get(row['module'],()))
        message=row.get('detail') or row.get('status_detail') or row.get('filter_status_detail') or ''
        detail.set('资源指纹 '+row.get('source_sha256','未核实')[:16]+'    '+message+
                   '\n关联功能  '+(tasks or ('通用任务界面' if row['module']=='HudPlugin' else '公共界面或独立功能')))
    tree.bind('<<TreeviewSelect>>',select)
    def render(result=None):
        report=read(path)
        result=result or read(path.with_name('last-check.json'))
        stamp=result.get('checked_at',report.get('checked_at','')).replace('T',' ')[:19]
        summary.set('游戏 '+report.get('version','暂未核实')+'    '+(stamp or '暂无'))
        hint.set(result.get('message','以最近一次完整检查为准。')+'  已加载旧模块的账号请在空闲时刷新游戏。')
        if path.with_name('source-unverified').exists():hint.set('官方资源尚未重新核实，交易任务暂停。联网后请检查更新。')
        if report.get('baseline')!=BASELINE:hint.set('适配报告与本版不匹配，请检查更新。')
        focus=tree.focus()
        if rows:tree.delete(*tree.get_children())
        rows.clear()
        changed={r['module'] for r in report.get('changes',[])}
        for r in sorted(report.get('modules',[]),key=lambda m:(m['status'] in GOOD,m['module'])):
            name=r['module'];rows[name]=r
            color='pending' if r['status'] not in GOOD else 'changed' if name in changed else 'ok'
            tree.insert('','end',iid=name,values=(name,r.get('official_tag','—'),LABELS.get(r['status'],'待核实'),
                      LABELS.get(r.get('filter_status'),'—')),tags=(color,))
        if rows:
            item=focus if focus in rows else next(iter(rows))
            tree.focus(item);tree.selection_set(item);tree.see(item);select()
    def worker(bundle):
        try:results.put(check(path.parents[2],force=True,bundle=bundle))
        except Exception as e:results.put(dict(message='检查失败，目录可能不可写 '+type(e).__name__))
    def poll():
        try:value=results.get_nowait()
        except queue.Empty:
            win.after(200,poll);return
        render(value);button.configure(state='normal');importer.configure(state='normal')
    def choose():
        bundle=filedialog.askopenfilename(parent=win,title='导入 FlashLite 签名模块包',filetypes=[('签名模块包','*.zip')])
        if bundle:start(bundle)
    def start(bundle=None):
        importer.configure(state='disabled')
        button.configure(state='disabled')
        hint.set('正在验证离线签名包…' if bundle else '正在检查官方资源和已签名模块，可继续使用助手…')
        threading.Thread(target=worker,args=(bundle,),daemon=True).start()
        win.after(200,poll)
    button=ttk.Button(bar,text='检查更新',command=start)
    button.pack(side='right')
    importer=ttk.Button(bar,text='导入签名包',command=choose)
    importer.pack(side='right',padx=4)
    ttk.Button(bar,text='刷新列表',command=render).pack(side='right')
    render()
    return win
