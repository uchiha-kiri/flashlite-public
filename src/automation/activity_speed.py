"""Temporary per-account speed; never writes profile preferences."""
import ctypes as C
from ctypes import wintypes as W
from contextlib import contextmanager
from winbridge import U,bind
from engine import Halt

bind(U,'SendMessageTimeoutW',C.c_ssize_t,W.HWND,W.UINT,C.c_size_t,C.c_ssize_t,W.UINT,W.UINT,C.POINTER(C.c_size_t))

def control(target,operation,value=0):
    result=C.c_size_t()
    if not U.SendMessageTimeoutW(target,0x8000+71,operation,value,2,2000,C.byref(result)) or result.value not in (50,100,500,1000,2000):
        raise Halt('当前账号倍速控制未确认，请更新并重启主程序','activity_speed')
    return result.value

@contextmanager
def escort_speed(r,send=control):
    r.check();initial=r.backend.shared.read();previous=send(initial.target,25)
    send(initial.target,26,2000)
    try:
        r.log('押镖临时开启20倍速；原倍速 '+str(previous/100)+'×')
        yield
    finally:
        try:
            current=r.backend.shared.read()
            if (current.target,current.path)==(initial.target,initial.path) and send(initial.target,25)==2000:
                send(initial.target,26,previous);r.log('押镖结束，恢复原倍速 '+str(previous/100)+'×')
        except Exception as error:r.log('押镖倍速恢复待检查：'+str(error))


class ChaseTravelSpeed:
    """One temporary change per map route. Do not fight manual speed changes."""
    def __init__(self, runner, initial, send=control):
        self.runner, self.initial, self.send = runner, initial, send
        self.traveling = False
        self.previous = None

    def update(self, traveling):
        if traveling == self.traveling:
            return
        self.traveling = traveling
        try:
            current = self.runner.backend.shared.read()
            if (current.target, current.path) != (self.initial.target, self.initial.path):
                if self.previous is not None:
                    self.runner.log("追击账号已切换，未改动其他账号的倍速")
                return
            target = self.initial.target
            if traveling:
                if current.revision != self.initial.revision:
                    return
                speed = self.send(target, 25)
                if speed < 500:
                    self.previous = speed
                    self.previous = self.send(target, 26, 500)
                    self.runner.log("追击跨图临时开启 5 倍速")
            elif self.previous is not None and self.send(target, 25) == 500:
                self.send(target, 26, self.previous)
                self.runner.log(f"追击赶路结束，恢复原倍速 {self.previous / 100:g}×")
        except Exception as error:
            self.runner.log(("追击倍速切换未确认，继续寻路" if traveling else "追击倍速恢复待检查") + "：" + str(error))
        finally:
            if not traveling:
                self.previous = None
