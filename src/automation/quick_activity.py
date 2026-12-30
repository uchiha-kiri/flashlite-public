"""Explicit in-game button requests bound to the selected account/revision."""
import ctypes as C
from winbridge import K

class QuickCommand(C.Structure):
    _fields_=[('request',C.c_int32),('response',C.c_int32),('version',C.c_uint32),
              ('action',C.c_uint32),('revision',C.c_uint32),('result',C.c_uint32),
              ('target',C.c_uint64),('tick',C.c_uint64)]

assert C.sizeof(QuickCommand)==40

def consume(data,ctx,now,execute):
    if data.request<=0 or data.request==data.response:return
    request=QuickCommand.from_buffer_copy(bytes(data));data.response=request.request
    if request.version!=1 or request.action not in (1,2,3) or not ctx.allowed or \
       request.target!=ctx.target or request.revision!=ctx.revision or not 0<=now-request.tick<15000:
        data.result=2;return
    data.result=1 if execute(request.action) else 3

class QuickActivity:
    def __init__(self,shared):
        self.handle=K.OpenFileMappingW(6,False,shared.name+'.Quick')
        self.address=K.MapViewOfFile(self.handle,6,0,0,C.sizeof(QuickCommand)) if self.handle else None
        self.data=QuickCommand.from_address(self.address) if self.address else None
    def poll(self,ctx,execute):
        if self.data is not None:consume(self.data,ctx,K.GetTickCount64(),execute)
    def close(self):
        self.data=None
        if self.address:K.UnmapViewOfFile(self.address);self.address=None
        if self.handle:K.CloseHandle(self.handle);self.handle=None
