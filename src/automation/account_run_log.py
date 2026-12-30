"""Readable per-account timeline, flushed after every event (no game data dump)."""
import hashlib
import re
import threading
import uuid
from pathlib import Path
from market_potions import now_beijing
from rotation import profile_root

_lock=threading.RLock()

def safe_name(value):
    name=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',str(value)).strip(' .')[:70] or '未命名账号'
    if re.fullmatch(r'(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?',name):name='_'+name
    return name

def log_directory(profile):return profile_root(profile)/'automation'/'账号日志'

class AccountRunLog:
    def __init__(self,profile,name,warn=lambda text:None):
        profile=Path(profile);name=safe_name(name)
        identity=hashlib.sha256(str(profile.resolve()).casefold().encode('utf8')).hexdigest()[:10]
        self.path=log_directory(profile)/(name+'_'+identity)/(name+'.log')
        self.run=uuid.uuid4().hex[:8];self.warn=warn;self.warned=False;self.last=None
    def write(self,task,message):
        # One physical line per event, including exception messages.
        clean=lambda s:' '.join(str(s).split())[:4000]
        line=f'{now_beijing():%Y-%m-%d %H:%M:%S} | {self.run} | {clean(task)} | {clean(message)}\n'
        try:
            with _lock:
                self.path.parent.mkdir(parents=True,exist_ok=True)
                if self.path.exists() and self.path.stat().st_size>5*1024*1024:
                    for i in (3,2,1):
                        old=self.path.with_name(self.path.name+f'.{i}')
                        if old.exists():
                            if i==3:old.unlink()
                            else:old.replace(self.path.with_name(self.path.name+f'.{i+1}'))
                    self.path.replace(self.path.with_name(self.path.name+'.1'))
                with self.path.open('a',encoding='utf-8') as file:
                    file.write(line);file.flush()
        except OSError as error:
            if not self.warned:self.warned=True;self.warn('账号日志保存失败：'+str(error))
    def start(self,mode,tasks):
        self.write('开始运行',mode+'；计划：'+'、'.join(tasks))
    def progress(self,task,state):
        if self.last==(task,state):return
        self.last=(task,state);self.write(task,state)
    def finish(self,result,reason,runner=None):
        task=getattr(runner,'task',None) or (self.last[0] if self.last else '启动')
        step=getattr(runner,'step',None) or (self.last[1] if self.last else '尚未执行')
        self.write(result,f'{reason}；最后任务：{task}；最后阶段：{step}')
