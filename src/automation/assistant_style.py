"""Presentation layer for the live assistant.

Keep one Notebook (including the ShopSettings sub-notebooks) and all original
buttons alive. Navigation and appearance changes never read a game channel.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from types import SimpleNamespace
from theme_store import THEMES, NAMES, read_theme, write_theme


# The table owns its Schedule.* styles. The matching shell styles below also
# cover secondary pages, the read-only log, and auxiliary dialogs.
PALETTES = {
    "leaf": dict(bg="#f6f2e9", paper="#fffef9", text="#242c38", muted="#645f57", edge="#d7ccbd",
                 primary="#db531a", hot="#ff812f", onhot="#192332", action="#1863a9",
                 hover="#ffead3", rail="#222734", rail_text="#faf6ed", rail_dim="#c1c8d5",
                 rail_edge="#444a56", selected="#ffdab1", disabled="#918a7f",
                 stop="#ffd3cb", good="#166b4b", fail="#af3528"),
    "simple": dict(bg="#ffffff", paper="#ffffff", text="#1c293c", muted="#52617a", edge="#d7dfeb",
                   primary="#2664dc", hot="#2866df", onhot="white", action="#205ad2",
                   hover="#edf4ff", rail="#ffffff", rail_text="#19283c", rail_dim="#51617a",
                   rail_edge="#d7dfeb", selected="#daeaff", disabled="#76859b",
                   stop="#bf3540", good="#087955", fail="#b83241"),
    "classic": dict(bg="#15273a", paper="#102031", text="#f3f0e7", muted="#bdd1df", edge="#536979",
                    primary="#ffda75", hot="#c85413", onhot="#fffae8", action="#8edcff",
                    hover="#203e56", rail="#182e42", rail_text="#fff2c5", rail_dim="#dcc399",
                    rail_edge="#a28a55", selected="#234e6b", disabled="#92a0a8",
                    stop="#ffede2", good="#a2e6a4", fail="#ffb0aa"),
}
UI = "Microsoft YaHei UI"
BOLD = (UI, 10, "bold")
PAGES = {
    "任务课程表": "calendar", "自动购买": "bag", "队伍设置": "team",
    "活动": "star", "账号进度": "chart", "运行设置": "settings", "日志": "file",
}


def ornament(root, style, ctl, scale, *, primary=False):
    """Scalable enamel button edges in the same ttk state machine."""
    cache=vars(root).setdefault("_assistant_buttons",{})
    name="Assistant." + ("orange" if primary else "blue")
    if name not in cache:
        radius=max(8,round(10*scale))
        width,height=2*radius+3,2*radius+1
        def enamel(hot, cold, top, bottom):
            image=tk.PhotoImage(master=root,width=width,height=height)
            for y in range(height):
                distance=min(y,height-1-y)
                inset=int((radius-distance)*.77)
                image.put(top if y<=radius else bottom,to=(inset,y,width-inset,y+1))
                if distance>=2:
                    image.put("#17202d",to=(inset+2,y,width-inset-2,y+1))
                if distance>=3:
                    shade=hot if y<radius else cold
                    image.put(shade,to=(inset+4,y,width-inset-4,y+1))
            return image
        idle=enamel("#cc581a","#a3370d","#e1be7a","#a88646") if primary else enamel("#11688a","#0b476e","#dfbc77","#a88646")
        active=enamel("#db6f1a","#b6470f","#ffdf87","#deb369") if primary else enamel("#167fa3","#115883","#ffe5a1","#dab876")
        disabled=enamel("#26384a","#233446","#617483","#44535e")
        cache[name]=(idle,active,disabled)
        style.element_create(name,"image",idle,("disabled", disabled),("active", active),
                             border=(radius,radius), padding=(1,1),sticky="nsew")
    style.layout(ctl,[(name,{"sticky":"nswe","children":style.layout("TButton")[0][1]["children"]})])
    style.configure(ctl,padding=(round(14*scale),5),focuscolor="#ffecb5")


def apply_styles(root, name, scale):
    p = SimpleNamespace(**PALETTES[name])
    style = ttk.Style(root)
    if style.theme_use() != "clam":
        style.theme_use("clam")
    root.configure(background=p.bg)
    base_font = (UI, 10)
    style.configure(".", background=p.bg, foreground=p.text, font=base_font,
                    bordercolor=p.edge, lightcolor=p.bg, darkcolor=p.bg,
                    selectbackground=p.selected, selectforeground=p.text, focuscolor=p.primary,
                    fieldbackground=p.paper, troughcolor=p.bg, insertcolor=p.text, arrowcolor=p.text)
    style.map(".", background=[("disabled", p.bg), ("active", p.hover)],
              foreground=[("disabled", p.disabled)])
    style.configure("TFrame", background=p.bg)
    style.configure("TLabelframe", background=p.bg, borderwidth=1, relief="solid")
    style.configure("TLabelframe.Label", foreground=p.text, background=p.bg, font=BOLD)
    style.configure("TLabel", background=p.bg, foreground=p.text, font=base_font)
    style.configure("Hint.TLabel", background=p.bg, foreground=p.muted, font=(UI, 9))
    style.configure("Highlight.TLabel", background=p.bg, foreground=p.action)
    style.configure("TSeparator", background=p.edge)
    for ctl in ("TRadiobutton", "TCheckbutton"):
        style.configure(ctl, background=p.bg, foreground=p.text, indicatorbackground=p.paper,
                        indicatorforeground=p.text, indicatormargin=4, padding=2)
        style.map(ctl, background=[("active", p.hover)], indicatorbackground=[
            ("disabled", p.bg), ("selected", p.selected),
            ("active", p.hover)])
    for ctl in ("TEntry", "TCombobox", "TSpinbox"):
        style.configure(ctl, background=p.paper, foreground=p.text, fieldbackground=p.paper,
                        arrowcolor=p.text, padding=4)
        style.map(ctl, fieldbackground=[("readonly", p.paper), ("disabled", p.bg)],
                  foreground=[("disabled", p.disabled), ("readonly", p.text)],
                  selectbackground=[("readonly", p.selected)], selectforeground=[("readonly", p.text)],
                  background=[("active", p.hover)])
    for ctl in ("Horizontal.TScrollbar", "Vertical.TScrollbar"):
        style.configure(ctl, background=p.edge, troughcolor=p.bg, gripcount=0, arrowcolor=p.muted,
                        arrowsize=round(13*scale))
        style.map(ctl, background=[("pressed", p.disabled), ("active", p.disabled)])
    style.configure("Treeview", font=(UI, 9), rowheight=round(29*scale), foreground=p.text,
                    background=p.paper, fieldbackground=p.paper, borderwidth=0)
    style.map("Treeview", foreground=[("selected", p.text)], background=[("selected", p.selected)])
    style.configure("Treeview.Heading", background=p.hover, foreground=p.muted,
                    font=(UI, 9, "bold"), padding=(3,5), relief="flat")
    style.map("Treeview.Heading", background=[("active", p.selected)])
    style.configure("TNotebook", background=p.bg, borderwidth=0, tabmargins=(0,0,0,0))
    style.configure("TNotebook.Tab", font=(UI,9), background=p.bg, foreground=p.muted, padding=(9,6))
    style.map("TNotebook.Tab", foreground=[("selected", p.primary)],
              background=[("selected", p.paper), ("active", p.hover)])
    # Suppress just the top-level tabs. The underlying selected page, native
    # events and focus model stay intact across theme and layout changes.
    style.layout("Pages.TNotebook.Tab", [])
    style.configure("Pages.TNotebook", borderwidth=0, padding=0, tabmargins=0)
    style.configure("Rail.TFrame", background=p.rail)
    for ctl, color in (("Account", p.rail_text), ("Caption", p.rail_dim), ("Run", p.rail_text)):
        style.configure(ctl+".TLabel", background=p.rail, foreground=color,
                        font=(UI, 10, "bold") if ctl=="Account" else (UI, 9))
    style.configure("Notice.TLabel", background=p.bg, foreground=p.action, font=(UI,9))
    classic = name == "classic"
    def button(ctl, bg, fg, edge, over, *, strong=False, rail=False):
        if ctl not in ("TButton","Rail.TMenubutton"):
            style.layout(ctl,style.layout("TButton"))
        border = "#bba269" if classic and strong else edge
        style.configure(ctl, foreground=fg, background=bg, bordercolor=border, lightcolor=bg,
                        darkcolor=bg, focuscolor=fg, font=(UI,9,"bold") if strong else (UI,9),
                        relief="solid", padding=(7,5), borderwidth=1, anchor="center")
        disabled_bg = p.rail if rail else p.bg
        colors = [("disabled", disabled_bg), ("pressed", over), ("active", over)]
        subdued = "#939aa7" if rail and name!="simple" else p.disabled
        style.map(ctl, background=colors, darkcolor=colors, lightcolor=colors,
                  foreground=[("disabled", subdued), ("!disabled", fg)],
                  bordercolor=[("disabled", edge), ("active", p.primary), ("!disabled", border)])
    button("TButton", p.paper, p.text, p.edge, p.hover)
    hover = p.hover if name=="simple" else "#36465b"
    button("Rail.TButton", p.rail, p.rail_text, p.rail_edge, hover, rail=True)
    button("Rail.TMenubutton", p.rail, p.rail_text, p.rail_edge, hover, rail=True)
    style.configure("Rail.TMenubutton", arrowcolor=p.rail_text, arrowsize=5, arrowpadding=(1,2,6,2))
    button("Arrow.TButton", p.rail, p.rail_text, p.rail, hover, rail=True)
    style.configure("Arrow.TButton", padding=(2,1), relief="flat", font=(UI,11,"bold"))
    button("Stop.TButton", "#0b5880" if classic else p.rail, p.stop, p.rail_edge, hover, rail=True)
    button("Execute.TButton", p.hot, p.onhot, p.rail_edge,
           {"leaf":"#ff9851","classic":"#d56b27","simple":"#1b55bd"}[name], strong=True, rail=True)
    style.configure("Execute.TButton", padding=(10,5))
    button("Module.TButton", "#0b5880" if classic else p.rail, p.rail_text, p.rail_edge, hover, rail=True)
    button("Save.TButton", p.paper, p.text, p.edge, p.hover, strong=True)
    if classic:
        for ctl in ("Stop.TButton","Execute.TButton","Rail.TButton","Module.TButton","Save.TButton"):
            ornament(root,style,ctl,scale,primary=ctl=="Execute.TButton")
    root.option_add("*TCombobox*Listbox.background", p.paper)
    root.option_add("*TCombobox*Listbox.foreground", p.text)
    root.option_add("*TCombobox*Listbox.selectBackground", p.selected)
    root.option_add("*TCombobox*Listbox.selectForeground", p.text)
    return p


def glyph(c, icon, left, top, size, color):
    """Small line icons drawn at native resolution, even on scaled screens."""
    scale = size / 24
    pen = max(1, round(1.6*scale))
    def coords(points):
        return [left+round(x*scale) if i%2==0 else top+round(x*scale) for i,x in enumerate(points)]
    def line(*a):
        c.create_line(*coords(a), fill=color, width=pen, joinstyle="round", capstyle="round")
    def circle(*a):
        c.create_oval(*coords(a), outline=color, width=pen)
    if icon=="calendar":
        line(2,5,22,5,22,21,2,21,2,5)
        line(2,10,22,10)
        for x in (7,17):
            line(x,2,x,7)
        for x in (6,11,16):
            line(x,14,x+1,14)
            line(x,18,x+1,18)
    elif icon=="bag":
        line(3,21,5,8,19,8,21,21,3,21)
        c.create_arc(*coords([8,3,16,13]), start=0, extent=180, outline=color, width=pen, style="arc")
    elif icon=="team":
        circle(4,4,11,11)
        line(2,20,2,17,5,14,11,14,14,17,14,20)
        line(15,4,18,5,19,8,17,11,15,11)
        line(16,14,19,15,21,17,21,20)
    elif icon=="star":
        line(12,2,15,8,23,9,17,14,18,22,12,18,6,22,7,14,1,9,9,8,12,2)
    elif icon=="settings":
        for x,y in ((7,5),(16,12),(9,19)):
            line(2,y,x-2,y)
            line(x+2,y,22,y)
            circle(x-2,y-2,x+2,y+2)
    elif icon=="chart":
        line(3,3,3,21,22,21)
        for x,y in ((8,12),(14,6),(20,10)):
            line(x,18,x,y)
    elif icon=="file":
        line(4,2,20,2,20,22,4,22,4,2)
        for y in (7,12,17):line(8,y,16,y)
    elif icon=="bolt":
        c.create_polygon(*coords([14,1,2,14,11,14,9,23,22,9,13,9]), fill=color)
    else:
        c.create_polygon(*coords([1,1,9,3,12,7,16,3,23,1,21,9,17,12,21,16,23,23,
                                  15,21,12,17,8,21,1,23,3,15,7,12,3,8]), fill=color)
        c.create_oval(*coords([10,10,14,14]), fill=c.cget("background"), outline="")

class Navigation(tk.Canvas):
    def __init__(self, parent, shell):
        super().__init__(parent, highlightthickness=0, bd=0, takefocus=1, width=1, height=1)
        self.shell = shell
        self.hover = None
        self.targets = []
        self.bind("<Configure>", self.draw)
        self.bind("<Button-1>", self.select)
        self.bind("<Motion>", self.motion)
        self.bind("<Leave>", self.motion)
        for seq in ("<FocusIn>", "<FocusOut>"):
            self.bind(seq, self.draw)
        for seq in ("<Left>", "<Up>"):
            self.bind(seq, lambda e:self.step(-1))
        for seq in ("<Right>", "<Down>"):
            self.bind(seq, lambda e:self.step(1))

    def index_at(self, e):
        for i,(x,y,w,h) in enumerate(self.targets):
            if x<=e.x<x+w and y<=e.y<y+h:return i
        return None

    def motion(self, e):
        index = None if str(e.type) == "8" else self.index_at(e)
        if index != self.hover:
            self.hover = index
            self.configure(cursor="hand2" if index is not None else "")
            self.draw()

    def select(self, e):
        index = self.index_at(e)
        if index is not None:
            self.focus_set()
            self.shell.book.select(index)

    def step(self, offset):
        book = self.shell.book
        book.select((book.index("current")+offset)%len(book.tabs()))
        return "break"

    def draw(self, event=None):
        s = self.shell
        if not s.ready:return
        self.delete("all")
        p, name, side, px = s.p, s.name, s.side, s.px
        classic = name=="classic"
        self.targets=[]
        tabs = s.book.tabs()
        title = s.book.select()
        w, h = self.winfo_width(), self.winfo_height()
        if min(w,h)<8 or not tabs:return
        if side and classic:
            self.create_rectangle(0,0,w-1,h-1, fill="#362117", outline="#967448", width=2)
            self.create_rectangle(4,4,w-5,h-5, outline="#ae9363")
        row_height = min(px(48), (h-px(16))//len(tabs))
        for i,tab in enumerate(tabs):
            label = s.book.tab(tab,"text")
            active = title==tab
            hot = self.hover==i
            if side:
                x,y = px(9), px(9)+i*row_height
                bw,bh=w-2*x,row_height-px(5)
            else:
                left, right = w*i//len(tabs), w*(i+1)//len(tabs)
                x,y = left+1,px(4)
                bw,bh=right-left-2,h-2*y
            cy=y+bh//2
            self.targets.append((x,y,bw,bh))
            ink = p.rail_text
            if classic:
                if active:
                    x-=px(4) if side else 0
                    bw+=px(8) if side else 0
                    fill,ink,trim="#9c2f18","#fff1bf","#ffda75"
                else:
                    fill,ink,trim=("#fff2cc" if hot else "#f4e4be"),"#684626","#b08a51"
                self.create_rectangle(x,y,x+bw,y+bh,fill=fill,outline="#6b4829")
                self.create_rectangle(x+1,y+1,x+bw-1,y+bh-1,outline=trim,width=2)
                self.create_rectangle(x+3,y+3,x+bw-3,y+bh-3,outline="#b94027" if active else "#ffefd1")
            elif name=="leaf" and active:
                ink = p.onhot
                d = px(6)
                self.create_polygon(x,y,x+bw,y,x+bw-d,cy-d,x+bw,cy,
                                     x+bw-d,cy+d,x+bw,y+bh,x,y+bh,fill=p.hot)
            elif name=="simple":
                if active or hot:
                    ink=p.primary
                    if hot:self.create_rectangle(x,y,x+bw,y+bh,fill=p.hover,outline="")
                    if active:self.create_line(x+4,y+bh+2,x+bw-4,y+bh+2,fill=p.hot,width=px(3))
                else:ink=p.muted
            elif hot:
                self.create_rectangle(x,y,x+bw,y+bh,fill="#353e50",outline="")
            # The combobox popdown can be focused without a Python widget.
            if active and str(self.tk.call("focus")) == self._w:
                self.create_rectangle(x+4,y+4,x+bw-4,y+bh-4,dash=(2,3),outline=ink)
            size=px(17)
            draw_icon = side or bw >= px(96)
            if draw_icon:
                offset=px(17) if side else max(px(4),(bw-px(14*len(label))-px(25))//2)
                if classic and active and side:offset+=px(4)
                glyph(self,PAGES.get(label,"file"),x+offset,cy-size//2,size,ink)
            fam = "KaiTi" if classic else UI
            font = (fam, 12 if classic and side else 10 if side else 9,
                    "bold" if active or classic else "normal")
            self.create_text(x+offset+size+px(10 if side else 6) if draw_icon else x+bw//2,
                             cy, anchor="w" if draw_icon else "center", text=label, fill=ink, font=font)
            if active and side and not classic:
                self.create_text(x+bw-px(19),cy,text="»",fill=ink,font=("Segoe UI",14,"bold"))


class AssistantShell:
    """One presentation controller. No account configuration lives here."""
    def __init__(self, app, scale, width):
        self.app, self.root, self.scale = app, app.root, scale
        self.px = lambda n: round(n*scale)
        self.ready = False
        self.layout_key = None
        self.name = app.theme_name = read_theme()
        self.p = apply_styles(self.root, self.name, scale)
        self.top = ttk.Frame(self.root, style="Rail.TFrame", padding=(12,6))
        self.top.pack(fill="x")
        self.brand = tk.Canvas(self.top,width=self.px(132),height=self.px(36),highlightthickness=0)
        self.top.columnconfigure(2,weight=1)
        self.run = ttk.Label(self.top, textvariable=app.execution_account, width=1, style="Run.TLabel",
                             anchor="w")
        self.run_title = ttk.Label(self.top,text="执行账号",style="Caption.TLabel")
        self.theme_value = tk.StringVar(value=NAMES[self.name])
        self.picker = ttk.Menubutton(self.top,textvariable=self.theme_value,style="Rail.TMenubutton")
        self.menu = tk.Menu(self.picker, tearoff=0, font=(UI,10))
        self.picker.configure(menu=self.menu)
        for key in THEMES:
            self.menu.add_radiobutton(label=NAMES[key],value=NAMES[key],variable=self.theme_value,
                                      command=lambda k=key:self.choose(k))
        app.start_button=ttk.Button(self.top,text="执行课程表（全部账号）",style="Execute.TButton",
                                    command=lambda:app.timetable.run_current())
        app.pause_button=ttk.Button(self.top,text="本项结束后暂停",style="Rail.TButton",
                                    command=app.pause_daily,state="disabled")
        app.continue_button=ttk.Button(self.top,text="继续任务",style="Rail.TButton",command=app.continue_tasks)
        app.editable.append(app.continue_button)
        app.stop_button=ttk.Button(self.top,text="停止 F8",style="Stop.TButton",command=app.request_stop,state="disabled")
        self.brand.grid(row=0,column=0,sticky="w",padx=(0,5))
        self.run_title.grid(row=0,column=1,sticky="w",padx=(0,5))
        self.run.grid(row=0,column=2,sticky="ew",padx=(0,5))
        for col,widget in enumerate((self.picker,app.start_button,app.pause_button,app.continue_button,app.stop_button),3):
            widget.grid(row=0,column=col,padx=(6,0))
        self.bottom=ttk.Frame(self.root,padding=(12,5,12,8))
        self.bottom.pack(side="bottom",fill="x")
        app.probe_button=ttk.Button(self.bottom,text="只读取游戏状态",command=lambda:app.start(probe=True))
        app.probe_button.pack(side="left",padx=(0,9))
        self.save=ttk.Button(self.bottom,text="保存设置",style="Save.TButton",command=app.save)
        self.save.pack(side="right",padx=(6,0))
        self.status=ttk.Label(self.bottom,textvariable=app.status,style="Notice.TLabel",width=1,anchor="w",
                              cursor="hand2")
        self.status.pack(side="left",fill="x",expand=True,padx=(0,8))
        self.status.bind("<Button-1>",lambda e:messagebox.showinfo("当前进度",app.status.get(),parent=self.root))
        self.body=ttk.Frame(self.root)
        self.body.pack(fill="both",expand=True)
        self.body.grid_propagate(False)
        self.body.columnconfigure(1,weight=1)
        self.body.rowconfigure(1,weight=1)
        self.rail=ttk.Frame(self.body,style="Rail.TFrame")
        self.rail.grid_propagate(False)
        self.nav=Navigation(self.rail,self)
        self.account=ttk.Frame(self.rail,style="Rail.TFrame")
        self.account.columnconfigure(1,weight=1)
        self.account.grid_propagate(False)
        self.avatar=None
        try:
            self.avatar=tk.PhotoImage(master=self.root,file=str(app.theme_assets/"automation"/"avatar.png"))
        except tk.TclError:pass
        if self.avatar:
            self.picture=ttk.Label(self.account,image=self.avatar,style="Caption.TLabel")
        self.who=ttk.Label(self.account,text="查看账号",style="Caption.TLabel")
        self.user=ttk.Label(self.account,textvariable=app.account,width=1,style="Account.TLabel",anchor="w")
        self.switch=ttk.Frame(self.account,style="Rail.TFrame")
        self.switch.columnconfigure(1,weight=1)
        for col,direction,arrow in ((0,-1,"‹"),(2,1,"›")):
            ttk.Button(self.switch,text=arrow,width=2,style="Arrow.TButton",
                       command=lambda d=direction:app.switch_account_direction(d)).grid(row=0,column=col)
        self.tab_text=ttk.Label(self.switch,text="Tab 切换",style="Caption.TLabel",anchor="center")
        self.tab_text.grid(row=0,column=1,sticky="ew")
        app.module_button=ttk.Button(self.rail,text="模块管理",style="Module.TButton",command=app.open_module_manager)
        self.recent=tk.Canvas(self.rail,highlightthickness=0,bd=0,height=self.px(106),width=1,cursor="hand2")
        self.recent.bind("<Button-1>",lambda e:self.book.select(self.progress_tab))
        self.recent.bind("<Configure>",lambda e:self.draw_recent())
        self.book=ttk.Notebook(self.body,style="Pages.TNotebook")
        self.book.grid(row=1,column=1,sticky="nsew",padx=(7,7),pady=(5,0))
        self.book.bind("<<NotebookTabChanged>>",self.nav.draw,add="+")
        self.width=width

    def finish(self, progress_tab, canvases):
        self.progress_tab=progress_tab
        self.canvases=tuple(canvases.values())
        self.ready=True
        self.restyled()
        self.root.bind("<Configure>", self.resized, add="+")
        self.root.after(1000,self.check_theme)

    def resized(self,e):
        if e.widget is self.root and e.width>2:
            self.width=e.width
            self.arrange(e.width,e.height)

    def choose(self,name):
        if name==self.name:return
        if not write_theme(name):
            self.theme_value.set(NAMES[self.name])
            messagebox.showerror("主题未保存","无法写入个人主题设置，已保留原主题。",parent=self.root)
            return
        self.apply(name)

    def check_theme(self):
        try:
            name=read_theme()
            if name!=self.name:self.apply(name)
            if self.side:self.draw_recent()
        finally:
            self.root.after(1000,self.check_theme)

    def apply(self,name):
        if name not in THEMES or self.name==name:return
        self.name=self.app.theme_name=name
        self.theme_value.set(NAMES[name])
        self.p=apply_styles(self.root,name,self.scale)
        self.app.timetable.apply_theme(name)
        self.restyled()

    def restyled(self):
        p=self.p
        c=self.brand
        c.configure(background=p.rail)
        c.delete("all")
        glyph(c,"bolt" if self.name=="simple" else "shuriken",self.px(2),self.px(5),self.px(25),p.hot if self.name!="classic" else p.primary)
        c.create_text(self.px(34),self.px(17),text="FlashLite",fill=p.rail_text,anchor="w",
                      font=("Segoe UI",15,"bold","italic" if self.name=="classic" else "roman"))
        self.nav.configure(background=p.rail)
        self.recent.configure(background=p.rail)
        for canvas in self.canvases:canvas.configure(background=p.bg)
        self.app.logbox.configure(background=p.paper, foreground=p.text, selectbackground=p.selected,
                                  selectforeground=p.text, relief="flat", padx=10,pady=8)
        self.arrange(self.width,self.root.winfo_height(),force=True)
        self.nav.draw()
        self.draw_recent()

    def draw_recent(self):
        if not self.ready or not self.side:return
        c=self.recent
        p=self.p
        w,h=c.winfo_width(),c.winfo_height()
        tree=self.app.parallel_tree
        ids=tree.get_children()
        names=[tree.item(i,"values")[0] for i in ids[:3]]
        key=(w,h,self.name,tuple(names),len(ids),self.app.account.get())
        if key==getattr(self,"recent_key",None):return
        self.recent_key=key
        c.delete("all")
        c.create_line(0,0,w,0,fill=p.rail_edge)
        px=self.px
        c.create_text(px(4),px(16),anchor="w",font=(UI,9),fill=p.rail_dim,
                      text="账号进度"+(f"    {len(ids)}" if ids else ""))
        if not ids:
            c.create_text(px(4),px(42),anchor="w",font=(UI,9),fill=p.rail_dim,text="暂无并行记录")
        for i,account in enumerate(names):
            y=px(40+24*i)
            current=account==self.app.account.get()
            ink=p.hot if current and self.name=="leaf" else p.rail_text
            c.create_oval(px(4),y-px(3),px(10),y+px(3),fill=ink,outline="")
            c.create_text(px(18),y,text=account[:9]+("…" if len(account)>9 else ""),
                          fill=ink,anchor="w",font=(UI,9,"bold" if current else "normal"))
            if current and len(account)<=6:
                c.create_text(w-px(4),y,text="查看中",anchor="e",fill=ink,font=(UI,8))

    def arrange(self,w,h,force=False):
        px=self.px
        side=self.name!="simple" and w>=px(935)
        compact=w<px(950)
        recent=side and (h<=2 or h>=px(670))
        key=side,compact,recent
        if key==self.layout_key and not force:return
        self.layout_key=key
        self.side=side
        self.brand.configure(width=px(30 if compact else 132))
        self.body.columnconfigure(0,minsize=px(178) if side else 0)
        self.run_title.configure(text="执行" if compact else "执行账号")
        self.top.configure(padding=(8 if compact else 12,6))
        self.rail.grid_forget()
        for child in (self.account,self.nav,self.recent,self.app.module_button):child.grid_forget()
        for n in range(4):
            self.rail.rowconfigure(n,weight=0)
            self.rail.columnconfigure(n,weight=0,minsize=0)
        if side:
            self.rail.configure(width=px(178),height=1)
            self.rail.grid(row=1,column=0,sticky="nsew")
            self.rail.columnconfigure(0,weight=1)
            self.rail.rowconfigure(1,weight=1)
            self.account.configure(height=px(94),width=1)
            self.account.grid(row=0,column=0,sticky="ew",padx=px(12),pady=(px(12),px(5)))
            if self.avatar:self.picture.grid(row=0,column=0,rowspan=2,padx=(0,px(7)))
            self.tab_text.configure(text="Tab 切换")
            self.who.configure(text="查看账号")
            self.who.grid(row=0,column=1,sticky="sw")
            self.user.grid(row=1,column=1,sticky="new")
            self.switch.grid(row=2,column=0,columnspan=2,sticky="ew",pady=(px(6),0))
            self.nav.grid(row=1,column=0,sticky="nsew",padx=px(5))
            if recent:self.recent.grid(row=2,column=0,sticky="ew",padx=px(13),pady=(6,2))
            self.app.module_button.grid(row=3,column=0,sticky="ew",padx=px(12),pady=px(11))
        else:
            self.rail.configure(height=px(47),width=1)
            self.rail.grid(row=0,column=0,columnspan=2,sticky="ew")
            self.rail.columnconfigure(1,weight=1)
            self.rail.rowconfigure(0,weight=1)
            self.rail.columnconfigure(0,minsize=px(244 if compact else 286))
            self.account.configure(height=px(42),width=px(201 if compact else 244))
            self.account.grid(row=0,column=0,sticky="ew",padx=(px(9),px(6)))
            if self.avatar:self.picture.grid_forget()
            self.tab_text.configure(text="Tab")
            self.who.configure(text="查看" if compact else "查看账号")
            self.who.grid(row=0,column=0,sticky="w",padx=(0,3))
            self.user.grid(row=0,column=1,sticky="ew")
            self.switch.grid(row=0,column=2,columnspan=1,sticky="ew",padx=0,pady=0)
            self.nav.grid(row=0,column=1,sticky="nsew")
            self.app.module_button.grid(row=0,column=2,padx=px(9))
        self.nav.draw()
