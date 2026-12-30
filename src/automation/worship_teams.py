"""Two per-account arena formations; capture reads the loaded game model only."""
import copy
import json
from contextlib import closing
from pathlib import Path
import threading
import tkinter as tk
from tkinter import ttk, messagebox


def load_arena_teams(data):
    """Never reuse another account's ninja sequence IDs during daily rotation."""
    empty = {'selected': 0, 'teams': [None, None]}
    try:
        settings = json.loads((Path(data)/'settings.json').read_text(encoding='utf-8-sig'))
        teams = settings.get('arena_teams', empty)
        selected_team({'arena_teams': teams}, 'arena')
        return copy.deepcopy(teams)
    except (OSError, ValueError, TypeError, AttributeError):
        return empty


def selected_team(config, mode="worship", index=None):
    if mode not in ("worship", "worship_field", "arena"): raise ValueError("未知队伍类型")
    settings = config.get(mode+"_teams", {})
    if index is None:index = settings.get('selected', 0)
    teams = settings.get('teams', [None, None])
    if not isinstance(teams,list) or len(teams) not in ((2,) if mode=='arena' else (2,3)) or type(index) is not int or not 0<=index<len(teams):
        raise ValueError('斗祭队伍设置无效，请重新保存')
    team = teams[index]
    if not isinstance(team, list) or len(team) != 4:
        raise ValueError('请先在「队伍设置」保存所选队伍的 4 人竞技场阵容' if mode=='arena' else '请先在「队伍设置」保存所选队伍的 4 人斗祭阵容')
    sequences, locations = set(), set()
    encoded = []
    for ninja in team:
        seq, loc = ninja.get('sequence'), ninja.get('location')
        if type(seq) is not int or not 0 <= seq <= 0xffffffff or type(loc) is not int or not 0 <= loc <= 8:
            raise ValueError('斗祭队伍包含无效忍者或站位，请重新保存')
        if seq in sequences or loc in locations:
            raise ValueError('斗祭队伍忍者或站位重复，请重新保存')
        sequences.add(seq); locations.add(loc); encoded.append(f'{seq}:{loc}')
    if mode=='arena' and 0 not in sequences: raise ValueError('竞技场队伍需要主角')
    return ','.join(encoded)

def formation_plan(config,mode):
    first=selected_team(config,mode)
    if mode=='arena':return first
    settings=config[mode+'_teams']
    start=settings.get('selected',0)
    parts=['']*start+[first]
    for i in range(start+1,len(settings['teams'])):
        parts.append(selected_team(config,mode,i) if settings['teams'][i] is not None else '')
    if start==1 and settings['teams'][0] is not None:
        parts[0]=selected_team(config,mode,0)
        parts.insert(0,'2')  # Starting slot; retain slot 1 for the revival phase.
    return ',,'.join(parts).rstrip(',')


class WorshipTeams:
    def __init__(self, app, parent, row, mode="worship"):
        self.app = app
        self.mode = mode
        self.title = "竞技场（休闲）" if mode=="arena" else "斗祭战场" if mode == "worship_field" else "斗祭竞技场"
        self.count = 2 if mode=='arena' else 3
        self.teams = [None]*self.count
        self.selected = tk.IntVar(value=0)
        self.reading = False
        panel = ttk.LabelFrame(parent, text=self.title+' · 队伍预设', padding=8)
        panel.grid(row=row, column=0, columnspan=2, sticky='ew', pady=(12, 0))
        panel.columnconfigure(1, weight=1)
        self.labels = []
        for i in range(self.count):
            radio = ttk.Radiobutton(panel, text=f'{"使用" if mode=="arena" else "首发"}队伍 {i+1}', variable=self.selected, value=i,
                                    command=lambda: app.save(update_resource_plan=False) if app.profile else None)
            radio.grid(row=i, column=0, sticky='w', pady=4)
            label = tk.StringVar(value='尚未保存')
            self.labels.append(label)
            ttk.Label(panel, textvariable=label, wraplength=440).grid(row=i, column=1, sticky='w', padx=8)
            button = ttk.Button(panel, text='读取当前竞技场阵容' if mode=='arena' else '读取当前斗祭阵容', command=lambda slot=i: self.capture(slot))
            button.grid(row=i, column=2, padx=4)
            app.editable.extend((radio, button))
        ttk.Label(panel, text=('在普通竞技场页面摆好 4 人阵容后读取；忍者和站位按账号保存，技能沿用游戏当前设置。\n自动降低为任意阵容胜利 1 场；无损机会用完后奖励减半。只打休闲模式，领完任务奖励即停。' if mode=='arena' else '在游戏斗祭页面摆好 4 人阵容后读取；忍者、站位按账号分别保存。\n默认一队首发。一队败后上二队；二队败后优先复活整套一队，可反复复活。凑不齐一队才用三队，三队败后用剩余忍者补阵。'),
                  style='Hint.TLabel', wraplength=720).grid(row=self.count, column=0, columnspan=3, sticky='w', pady=(6, 0))

    def load(self):
        data = self.app.config.get(self.mode+'_teams', {})
        teams = data.get('teams', [None, None])
        self.teams = (copy.deepcopy(teams)+[None]*self.count)[:self.count] if isinstance(teams,list) else [None]*self.count
        selected=data.get('selected',0)
        self.selected.set(selected if type(selected) is int and 0<=selected<self.count else 0)
        self.render()

    def settings(self):
        return {'selected': self.selected.get(), 'teams': copy.deepcopy(self.teams)}

    def render(self):
        for label, team in zip(self.labels, self.teams):
            label.set(' / '.join(str(n.get('name', n.get('sequence'))) for n in team) if isinstance(team, list) and team else '尚未保存')

    def capture(self, slot):
        a = self.app
        if a.busy() or not a.profile:
            return
        profile = a.profile
        if self.teams[slot] and not messagebox.askyesno('覆盖队伍', f'用当前{self.title}阵容覆盖队伍 {slot+1}？', parent=a.root):
            return
        # The confirmation dialog runs a nested Tk loop; a scheduled task may have started.
        if a.busy():
            return
        from native_bridge import NativeBridge
        from winbridge import Backend
        a.log(f'读取{self.title}阵容 · 队伍 {slot+1} · 开始')
        try:
            backend = Backend(a.shared, a.config)
            backend.validate()
            if profile != a.profile or Path(backend.context.path) != profile:
                raise ValueError('正在切换账号，请稍后重试')
        except Exception as error:
            self.read_failed(slot, error)
            return
        a.stop.clear()
        def check():
            if a.stop.is_set():
                raise ValueError('已停止读取阵容')
            backend.validate()

        def work():
            try:
                with closing(NativeBridge(backend)) as bridge:
                    reply = bridge.request('daily_'+self.mode+'_roster', check)
                check()
                if reply.get('code') != 'ok':
                    raise ValueError(reply.get('message') or f'请打开游戏的{self.title}布阵页面，再读取阵容')
                team = reply.get('team')
                selected_team({self.mode+'_teams': {'selected': 0, 'teams': [team, None]}},self.mode)
                result = team
            except Exception as error:
                result = str(error)
            a.events.put(('worship_capture', self.mode, slot, backend.context, result))
        self.reading = True
        try:
            a.set_running(True)
            a.status.set(f'正在读取{self.title}阵容 · 队伍 {slot+1}…')
            threading.Thread(target=work, daemon=True).start()
        except Exception as error:
            self.captured(slot, backend.context, str(error))

    def read_failed(self, slot, error):
        message = f'读取{self.title}阵容 · 队伍 {slot+1} 未保存：{error}'
        self.app.status.set(message)
        self.app.log(message)

    def captured(self, slot, original, result):
        a = self.app
        self.reading = False
        a.set_running(False)
        try:
            if isinstance(result, str):
                raise ValueError(result)
            if a.stop.is_set():
                raise ValueError('已停止读取阵容')
            now = a.shared.read()
            if Path(now.path) != a.profile or (now.path, now.target, now.revision) != (original.path, original.target, original.revision):
                raise ValueError('读取时账号或页面已变化，未保存阵容')
            previous, selected = self.teams[slot], self.selected.get()
            self.teams[slot] = result
            if self.mode=='arena' or not self.teams[selected]:self.selected.set(slot)
            try:
                if not a.save(update_resource_plan=False):
                    raise ValueError('写入当前账号设置失败')
            except Exception:
                self.teams[slot] = previous
                self.selected.set(selected)
                a.config[self.mode+'_teams'] = self.settings()
                raise
            self.render()
            message = f'{self.title}阵容 · 队伍 {slot+1} 已保存到当前账号'
            a.status.set(message)
            a.log(message)
        except Exception as error:
            self.read_failed(slot, error)
