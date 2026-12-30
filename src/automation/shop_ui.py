from contextlib import closing
from pathlib import Path
import threading
import time
import tkinter as tk
from tkinter import ttk, simpledialog
from shop_orders import LABELS, CURRENCY, rules, catalog, selected, put, remember, open_shop, pages, send

class ShopSettings:
    def __init__(self,app,parent):
        self.app=app
        self.reading=False
        self.profile=None
        self.last_draw=0
        self.frame=parent
        self.account=tk.StringVar()
        ttk.Label(parent,textvariable=self.account).pack(anchor="w")
        shops=ttk.Notebook(parent)
        shops.pack(fill="both",expand=True,pady=5)
        self.tables={}
        self.copper=tk.BooleanVar()
        for k,label in LABELS.items():
            if k==4:
                exchange=ttk.Notebook(shops)
                shops.add(exchange,text="时空间商店")
            notebook=exchange if k in (4,5) else shops
            pane=ttk.Frame(notebook,padding=5)
            notebook.add(pane,text=label)
            bar=ttk.Frame(pane)
            bar.pack(fill="x")
            ttk.Button(bar,text="读取本店商品",command=lambda key=k:self.fetch(key)).pack(side="left")
            if k<6:
                ttk.Button(bar,text="设置数量",command=lambda key=k:self.quantity(key)).pack(side="left",padx=4)
            if k==6:
                ttk.Checkbutton(bar,text="默认购买铜币商品",variable=self.copper,command=self.set_copper).pack(side="left",padx=4)
            ttk.Label(bar,text="按原定刷新时间整份购买" if k>=6 else "日常收尾时处理").pack(side="right")
            cols=["choose","name","price","left"]+([] if k>=6 else ["quantity"])
            table=ttk.Treeview(pane,columns=cols,show="headings",selectmode="browse")
            scroll=ttk.Scrollbar(pane,command=table.yview)
            table.configure(yscrollcommand=scroll.set)
            scroll.pack(side="right",fill="y");table.pack(fill="both",expand=True)
            for col,title,width in zip(cols,["启用","商品","单份价格","上次剩余","每日份数"],[60,200,135,85,100]):
                table.heading(col,text=title)
                table.column(col,width=width,stretch=col=="name")
            self.tables[k]=table
            table.bind("<Button-1>",lambda event,key=k:self.click(key,event))
            table.bind("<space>",lambda event,key=k:self.toggle(key,self.tables[key].focus()))
        self.entries={}

    def current(self):
        return Path(self.app.view_context(self.app.shared.read()).path)

    def tick(self,ctx):
        if not self.frame.winfo_ismapped():return
        profile=Path(ctx.path) if ctx.path else None
        if profile!=self.profile or time.monotonic()-self.last_draw>5:
            self.profile=profile
            self.account.set("当前账号："+ctx.name)
            self.draw()

    def draw(self):
        self.last_draw=time.monotonic()
        if not self.profile:return
        for k,t in self.tables.items():
            settings=rules(self.profile,k)
            rows=catalog(self.profile,k)
            for ident,entry in settings.get('items',{}).items():
                if ident not in rows:
                    rows[ident]=dict(item=entry['item'],name=entry.get('name') or '道具 '+str(entry['item']),price='待读取',left='待读取')
            if k==6:self.copper.set(settings.get("copper",True))
            self.entries[k]=rows
            wanted=set()
            for ident,row in rows.items():
                mark="☑ 固定" if row.get("locked") else ("☑" if selected(k,row,settings) else "☐")
                unit=CURRENCY[k] if k<6 else "铜币" if row.get("copper") else "点券" if row.get("currency") in (11100002,11300003) and not row.get("onlyGold") else "其他币种"
                pack=int(row.get("pack",1))
                name=row["name"]+(f" ×{pack}" if pack>1 else "")
                vals=[mark,name,f"{row['price']} {unit}" if isinstance(row['price'],(int,float)) else row['price'],row["left"]]
                if k<6:vals.append(settings.get("items",{}).get(ident,{}).get("quantity",0) or "全部剩余")
                if t.exists(ident):t.item(ident,values=vals)
                else:t.insert("","end",iid=ident,values=vals)
                wanted.add(ident)
            required=("体力药水（小）",) if k==5 else ("体力药水","体力药水（小）") if k>=6 else ()
            names={v["name"].replace("(","（").replace(")","）").replace("（大）","") for v in rows.values() if v.get("locked")}
            for name in required:
                if name in names:continue
                ident="fixed-"+name
                wanted.add(ident)
                if not t.exists(ident):t.insert("","end",iid=ident,values=("☑ 固定",name,"—","待见到")+(("全部剩余",) if k<6 else ()))
            for ident in t.get_children():
                if ident not in wanted:t.delete(ident)

    def click(self,k,event):
        t=self.tables[k]
        if t.identify_region(event.x,event.y)=="cell" and t.identify_column(event.x)=="#1":
            self.toggle(k,t.identify_row(event.y))

    def edit(self,k,ident,**fields):
        if self.current()!=self.profile:return
        settings=rules(self.profile,k)
        entry=settings.setdefault("items",{}).setdefault(ident,{})
        entry.update(fields,item=self.entries[k][ident]["item"])
        put(self.profile,"shop-orders",k,settings)
        self.draw()

    def toggle(self,k,ident):
        row=self.entries.get(k,{}).get(ident)
        if row and not row.get("locked"):
            self.edit(k,ident,enabled=not selected(k,row,rules(self.profile,k)))
        return "break"

    def quantity(self,k):
        ident=self.tables[k].focus()
        if ident not in self.entries.get(k,{}):return
        original=self.profile
        qty=simpledialog.askinteger("每日份数","输入每日份数，0 表示全部剩余",parent=self.app.root,minvalue=0,maxvalue=2147483647)
        if qty is not None and original==self.profile:self.edit(k,ident,quantity=qty,enabled=True)

    def set_copper(self):
        if self.profile and self.current()==self.profile:
            settings=rules(self.profile,6);settings["copper"]=self.copper.get()
            put(self.profile,"shop-orders",6,settings);self.draw()

    def fetch(self,k):
        from native_bridge import NativeBridge
        from winbridge import Backend
        a=self.app
        if a.busy():
            a.status.set("请在当前任务结束后读取商品");return
        a.resume_selected()
        profile=self.profile
        try:
            backend=Backend(a.shared,a.config)
            backend.validate()
            if Path(backend.context.path)!=profile:raise ValueError("账号切换中，请重试")
        except Exception as error:
            a.status.set(str(error));return
        self.reading=True;a.stop.clear();a.set_running(True)
        a.status.set("正在读取"+LABELS[k])
        def check():
            if a.stop.is_set():raise ValueError("已停止读取")
            backend.validate()
            if Path(backend.shared.read().path)!=profile:raise ValueError("查看账号已变化")
        def work():
            try:
                with closing(NativeBridge(backend)) as bridge:
                    open_shop(bridge,check,k)
                    try:
                        rows=pages(bridge,check,time.sleep,k)
                        check();remember(profile,k,rows)
                    finally:send(bridge,check,3,k)
                msg=f"{LABELS[k]} · 已读取 {len(rows)} 种商品"
            except Exception as error:msg=LABELS[k]+" · "+str(error)
            a.events.put(("shop_list",msg))
        threading.Thread(target=work,daemon=True).start()

    def finished(self,message):
        self.reading=False
        self.app.set_running(False)
        self.app.status.set(message);self.app.log(message);self.draw()

