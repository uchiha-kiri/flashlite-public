"""Host-owned open-account list and acknowledged selection; no OS mouse/focus."""
import ctypes as C
from dataclasses import dataclass
from pathlib import Path
import time
from engine import Halt
from winbridge import K, U
from native_bridge import bind  # also declares PostMessageW

class AccountRecord(C.Structure):
    _fields_=[('target',C.c_uint64),('runnable',C.c_uint32),
              ('id',C.c_wchar*40),('name',C.c_wchar*64),('path',C.c_wchar*260),('connection_stamp',C.c_uint32)]

class AccountsCommand(C.Structure):
    _fields_=[('request',C.c_int32),('response',C.c_int32),('cancel',C.c_int32),
              ('version',C.c_uint32),('operation',C.c_uint32),('revision',C.c_uint32),
              ('target',C.c_uint64),('tick',C.c_uint64),('id',C.c_wchar*40),
              ('expected_epoch',C.c_uint32),('result',C.c_uint32),('epoch',C.c_uint32),
              ('count',C.c_uint32),('selected',C.c_int32),('current_revision',C.c_uint32),
              ('accounts',AccountRecord*64)]

assert AccountRecord.connection_stamp.offset==740
assert C.sizeof(AccountRecord)==744 and C.sizeof(AccountsCommand)==47760

@dataclass(frozen=True)
class Account:
    id: str
    name: str
    path: str
    target: int
    runnable: bool
    connection_stamp: int = 0

    @property
    def reconnecting(self):
        return (self.connection_stamp & 3) in (1,2)

class AccountBridge:
    def __init__(self,shared,check,initial_context=None):
        self.shared,self.check=shared,check
        self.initial_context=initial_context
        self.epoch=0;self.pending=0
        self.handle=K.OpenFileMappingW(6,False,shared.name+'.Accounts')
        self.address=K.MapViewOfFile(self.handle,6,0,0,C.sizeof(AccountsCommand)) if self.handle else None
        if not self.address:
            if self.handle:K.CloseHandle(self.handle)
            raise Halt('主程序未提供账号轮换接口，请同时更新主程序与助手','rotation_unavailable')
        self.data=AccountsCommand.from_address(self.address)
        if self.data.version!=1:
            self.close();raise Halt('账号轮换接口版本不匹配','rotation_unavailable')

    def request(self,operation,account_id=''):
        self.check();ctx=self.initial_context or self.shared.read();data=self.data
        self.initial_context=None
        serial=data.request%0x7ffffffe+1
        data.operation=operation;data.revision=ctx.revision;data.target=ctx.target
        data.tick=K.GetTickCount64();data.id=account_id;data.expected_epoch=self.epoch
        data.cancel=0;self.pending=serial;data.request=serial
        try:
            if not U.PostMessageW(ctx.owner,0x8000+110,0,0):raise Halt('账号轮换通道已关闭','rotation_interrupted')
            deadline=time.monotonic()+18
            while data.response!=serial:
                self.check()
                if time.monotonic()>deadline:raise Halt('切号回执超时，已停止，不继续猜测当前账号','rotation_interrupted')
                time.sleep(.01)
            self.check();reply=AccountsCommand.from_buffer_copy(bytes(data));self.pending=0
            if reply.result==2:return None
            if reply.result!=0:
                reasons={1:'账号或页面校验发生变化',3:'指令通道仍忙',4:'账号通道请求无效或已过期',5:'收到停止请求'}
                raise Halt(reasons.get(reply.result,'账号通道不可用')+'，轮换已停止','rotation_interrupted',
                           dict(result=reply.result,expected_epoch=self.epoch,actual_epoch=reply.epoch))
            if reply.count>64 or not -1<=reply.selected<int(reply.count):
                raise Halt('账号清单无效，轮换已停止','rotation_interrupted')
            if self.epoch and reply.epoch!=self.epoch:raise Halt('已手动切换账号，轮换已停止','rotation_interrupted')
            self.epoch=reply.epoch
            accounts=[Account(a.id,a.name,a.path,a.target,bool(a.runnable),a.connection_stamp) for a in reply.accounts[:reply.count]]
            return accounts,reply.selected
        finally:
            if self.pending:data.cancel=self.pending;self.pending=0

    def snapshot(self):
        result=self.request(1)
        if result is None:raise Halt('账号列表已关闭','rotation_interrupted')
        return result[0]

    def select(self,account):
        result=self.request(2,account.id)
        if result is None:return None
        accounts,selected=result
        if selected<0 or accounts[selected].id!=account.id:
            raise Halt('切号回执与目标账号不一致','rotation_interrupted')
        ctx=self.shared.read()
        if Path(ctx.path)!=Path(account.path) or ctx.target!=accounts[selected].target:
            raise Halt('切号后账号状态再次变化，已停止','rotation_interrupted')
        if accounts[selected].target!=account.target:return None
        return accounts[selected]

    def close(self):
        if self.address:
            if self.pending:self.data.cancel=self.pending
            self.data=None;K.UnmapViewOfFile(self.address);self.address=None
        if self.handle:K.CloseHandle(self.handle);self.handle=None
