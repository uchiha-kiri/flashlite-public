"""Acknowledged, presentation-only account navigation from the helper."""
import os
import ctypes as C
from ctypes import wintypes as W
from engine import Halt
from winbridge import U, bind
bind(U,'SendMessageTimeoutW',C.c_ssize_t,W.HWND,W.UINT,C.c_size_t,C.c_ssize_t,W.UINT,W.UINT,C.POINTER(C.c_size_t))

def switch_account(owner,direction,keep_task=False):
    result=C.c_size_t()
    # Block reentrancy; abort on a hung host. Never retry an unknown outcome.
    if not U.SendMessageTimeoutW(owner,0x8000+72,7 if keep_task else 6,-1 if direction<0 else 1,3,500,C.byref(result)):
        raise Halt('切号未收到回执，请查看当前账号后再操作','switch_timeout')
    if result.value not in (1,2):
        raise Halt('切号未执行，请确认助手在前台且主窗口没有对话框','switch_rejected')
    return result.value

def begin_run(owner):
    result=C.c_size_t()
    if not U.SendMessageTimeoutW(owner,0x8000+72,9,os.getpid(),3,500,C.byref(result)) or result.value!=1:
        raise Halt('主窗口未确认任务切号保护，请确认主程序和助手均已更新','switch_rejected')

def finish_browsing(owner):
    result=C.c_size_t()
    return bool(U.SendMessageTimeoutW(owner,0x8000+72,8,os.getpid(),3,500,C.byref(result)) and result.value==1)
