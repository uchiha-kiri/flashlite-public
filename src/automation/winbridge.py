import ctypes as C
from ctypes import wintypes as W
import time
import threading
from engine import Halt
U = C.WinDLL("user32", use_last_error=True)
K = C.WinDLL("kernel32", use_last_error=True)
def bind(dll, name, restype, *args):
    fn = getattr(dll,name); fn.restype = restype; fn.argtypes = args
    return fn
bind(U,"IsWindow",W.BOOL,W.HWND)
bind(U,"IsWindowVisible",W.BOOL,W.HWND)
bind(U,"IsWindowEnabled",W.BOOL,W.HWND)
bind(U,"IsIconic",W.BOOL,W.HWND)
bind(U,"IsChild",W.BOOL,W.HWND,W.HWND)
bind(U,"GetAncestor",W.HWND,W.HWND,W.UINT)
bind(U,"GetForegroundWindow",W.HWND)
bind(U,"WindowFromPoint",W.HWND,W.POINT)
bind(U,"GetClientRect",W.BOOL,W.HWND,C.POINTER(W.RECT))
bind(U,"ClientToScreen",W.BOOL,W.HWND,C.POINTER(W.POINT))
bind(U,"GetWindowThreadProcessId",W.DWORD,W.HWND,C.POINTER(W.DWORD))
bind(U,"GetAsyncKeyState",C.c_short,C.c_int)
bind(U,"GetSystemMetrics",C.c_int,C.c_int)
bind(U,"RegisterHotKey",W.BOOL,W.HWND,C.c_int,W.UINT,W.UINT)
bind(U,"UnregisterHotKey",W.BOOL,W.HWND,C.c_int)
bind(U,"PeekMessageW",W.BOOL,C.POINTER(W.MSG),W.HWND,W.UINT,W.UINT,W.UINT)
bind(K,"GetTickCount64",C.c_uint64)
bind(K,"OpenFileMappingW",W.HANDLE,W.DWORD,W.BOOL,W.LPCWSTR)
bind(K,"MapViewOfFile",C.c_void_p,W.HANDLE,W.DWORD,W.DWORD,W.DWORD,C.c_size_t)
bind(K,"UnmapViewOfFile",W.BOOL,C.c_void_p)
bind(K,"CloseHandle",W.BOOL,W.HANDLE)
class Context(C.Structure):
    _fields_ = [("sequence",C.c_int32),("version",C.c_uint32),
                ("owner",C.c_uint64),("target",C.c_uint64),("tick",C.c_uint64),
                ("owner_pid",C.c_uint32),("target_pid",C.c_uint32),
                ("revision",C.c_uint32),("allowed",C.c_uint32),("zoom",C.c_uint32),
                ("name",C.c_wchar*64),("path",C.c_wchar*260)]

class SharedContext:
    def __init__(self, name):
        self.name = name
        self.handle = K.OpenFileMappingW(4,False,name)
        if not self.handle:
            raise Halt("无法连接 FlashLite，请从「自动化」菜单打开", "connection_lost")
        self.address = K.MapViewOfFile(self.handle,4,0,0,C.sizeof(Context))
        if not self.address:
            K.CloseHandle(self.handle)
            raise Halt("无法读取 FlashLite 账号状态", "connection_lost")

    def read(self):
        for _ in range(20):
            first = C.c_int32.from_address(self.address).value
            if first & 1:
                time.sleep(.001); continue
            ctx = Context.from_buffer_copy(C.string_at(self.address,C.sizeof(Context)))
            last = C.c_int32.from_address(self.address).value
            if ctx.sequence == first == last and not last & 1:
                if ctx.version != 1 or not ctx.tick or K.GetTickCount64()-ctx.tick > 20000:
                    raise Halt("FlashLite 连接已断开或主窗口无响应", "connection_lost")
                return ctx
        raise Halt("账号状态正在变化，请稍后再试", "context_changed")

    def close(self):
        if self.address:
            K.UnmapViewOfFile(self.address); self.address = None
        if self.handle:
            K.CloseHandle(self.handle); self.handle = None

def dpi_aware():
    try:
        bind(U,"SetProcessDpiAwarenessContext",W.BOOL,C.c_void_p)(C.c_void_p(-4))
    except AttributeError:
        C.WinDLL("shcore").SetProcessDpiAwareness(2)

class StopHotkey:
    """Own message queue: Tk must not consume the WM_HOTKEY thread message."""
    def __init__(self, stop):
        self.stop=stop;self.done=threading.Event();self.ready=threading.Event();self.registered=False
        self.thread=threading.Thread(target=self.run,daemon=True)

    def start(self):
        self.thread.start();self.ready.wait(1.)
        if not self.registered:
            self.close();return False
        return True

    def run(self):
        self.registered=bool(U.RegisterHotKey(None,0x4641,0x4000,0x77));self.ready.set()
        if not self.registered:
            return
        try:
            msg=W.MSG()
            while not self.done.wait(.025):
                while U.PeekMessageW(C.byref(msg),None,0x0312,0x0312,1):
                    if msg.wParam==0x4641:
                        self.stop.user_requested=True
                        self.stop.set()
        finally:
            U.UnregisterHotKey(None,0x4641)

    def close(self):
        self.done.set()
        if self.thread.is_alive():
            self.thread.join(.5)

class Backend:
    def __init__(self, shared, config):
        self.shared=shared
        self.context=shared.read()
        self.native_mode=True
        self.login_checked=False

    def prepare_task(self,runner,key):
        from team_return import marker,recover
        import beast_return
        from task_preparation import check_boss_presence
        # Ordinary tasks check the scene in return_to_village. These paths can act earlier.
        if key!='world_boss' and (key=='hub_spring' or marker(self.context.path).exists() or beast_return.marker(self.context.path).exists()):
            waiting=check_boss_presence(runner,key)
            if waiting:return waiting
        beast_return.recover(runner,self.context.path)
        recover(runner,self.context.path)
        if key=="hub_spring":return  # Read stamina and existing bath before moving or dismissing panels.
        from task_preparation import return_to_village, clear_login_windows
        try:
            if not self.login_checked:
                waiting=clear_login_windows(runner,key=key)
                if waiting:return waiting
                self.login_checked=True
            result=return_to_village(runner,key)
            if result is None and key=='team' and not getattr(runner,'group_executor',None):
                # A serial run owns only this character or its one-person party.
                from group_tasks import GroupTasks,identity
                from team_return import remember
                group=GroupTasks(())
                bridge=group.bridge(runner)
                try:
                    info=group.request(bridge,runner,'0')['info']
                    own=identity(info)
                    if not info['joined'] or info['members'] and all(identity(m)==own for m in info['members']):
                        remember(self.context.path,info,info['id'] if info['joined'] else '',{own})
                finally:bridge.close()
            return result
        except Halt as error:
            if key=='escort' and error.code in ('prepare_timeout','login_timeout','native_unavailable','context_changed','prepare_failed'):
                runner.escort_retry_id=runner.config.get('_escort_resume_ids',{}).get(str(self.context.path))
            raise

    def finish_task(self,runner,key):
        from team_return import recover
        recover(runner,self.context.path)
        from task_preparation import finish_task
        return finish_task(runner,key)

    def validate(self):
        ctx=self.shared.read();old=self.context
        if (ctx.target,ctx.target_pid,ctx.revision,ctx.path)!=(old.target,old.target_pid,old.revision,old.path):
            fields=[key for key in ('target','target_pid','revision','path') if getattr(ctx,key)!=getattr(old,key)]
            minimized=bool(U.IsIconic(ctx.owner))
            reason=('账号已切换' if 'path' in fields else
                    '游戏页面或进程发生变化' if 'target' in fields or 'target_pid' in fields else
                    '游戏运行环境已重置（页面／窗口操作）')
            details={'changed_fields':fields,'owner_minimized':minimized,
                     'before':{key:int(getattr(old,key)) for key in ('target','target_pid','revision')},
                     'after':{key:int(getattr(ctx,key)) for key in ('target','target_pid','revision')}}
            raise Halt(reason+"，任务已停止", "context_changed", details)
        # All current workflows use native game objects. Window visibility and
        # foreground focus are irrelevant, including during account rotation.
        if not ctx.allowed or not U.IsWindow(ctx.target) or not U.IsWindow(ctx.owner):
            raise Halt("当前游戏不可操作或已退出", "window_changed")
        if not U.IsWindowEnabled(ctx.owner):
            raise Halt("FlashLite 正在显示本地对话框", "window_changed")
        pid=W.DWORD();U.GetWindowThreadProcessId(ctx.target,C.byref(pid))
        if pid.value!=ctx.target_pid:raise Halt("游戏进程已变化", "window_changed")
        if U.GetAsyncKeyState(0x77)&0x8000:raise Halt("已按 F8 停止", "cancelled")
