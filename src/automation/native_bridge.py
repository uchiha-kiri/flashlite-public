"""One outstanding request to the selected FlashLite account; no OS input."""
import ctypes as C
import json
import time
from ctypes import wintypes as W
from engine import Halt
from winbridge import K, U, bind

bind(U, "PostMessageW", W.BOOL, W.HWND, W.UINT, C.c_size_t, C.c_ssize_t)

class Command(C.Structure):
    _fields_ = [("request", C.c_int32), ("response", C.c_int32), ("cancel", C.c_int32),
                ("version", C.c_uint32), ("operation", C.c_uint32), ("revision", C.c_uint32),
                ("target", C.c_uint64), ("tick", C.c_uint64), ("json", C.c_char * 4096)]

assert C.sizeof(Command) == 4136
OPS = {"read": 1, "open": 2, "auto_sell": 3, "summon": 4, "merge": 5}
OPS.update(daily_read=6, daily_exam=7, daily_illusion=8, daily_potion=9, daily_step=10, daily_stop=11)
OPS["daily_market"] = 12
OPS["daily_traveling"] = 13
OPS.update({"daily_"+name:i for i,name in enumerate(("survival","team","strong","rank","quiz","wanted","answer_0","answer_1","answer_2","answer_3"),14)})
OPS["daily_home"] = 24
OPS["daily_guild"] = 25
OPS["daily_online"] = 26
OPS["daily_sealed"] = 27
OPS["daily_sealed_fight"] = 28
OPS["daily_spacetime"] = 29
OPS["retired_39"] = 39  # Reserved for IPC compatibility.
OPS["daily_worship"] = 40
OPS["daily_worship_roster"] = 41
OPS["daily_worship_team"] = 42
OPS["daily_worship_field"] = 43
OPS["daily_worship_field_roster"] = 44
OPS["daily_worship_field_team"] = 45
OPS.update(daily_world_boss=46, daily_cat_quiz=47, daily_world_boss_page=48, daily_cat_quiz_page=49)
OPS.update(daily_cat_bet_on=50, daily_cat_bet_off=51)
OPS.update(daily_arena=52, daily_arena_roster=53, daily_arena_team=54)
OPS['daily_arena_rank']=55
OPS.update(daily_arena_first=87,daily_arena_first_leader=88)
OPS['daily_activity_rewards']=70
OPS['daily_training_record']=71
OPS['daily_weekend_dharma']=72
OPS['daily_escort_reload']=73
OPS['daily_survival_reload']=83
OPS['daily_sealed_skip']=84
OPS['daily_market_reload']=85
OPS['daily_treasure_reload']=86
OPS['daily_plenty']=74
OPS['daily_spring']=75
OPS.update(daily_commission=76,daily_awake_materials=77,daily_commission_input=78,daily_commission_identity=79,daily_shop=80,daily_skill_books=81,daily_guild_full=82)
OPS.update(daily_party=56,daily_jinchuuriki=57,daily_rebel=58,daily_party_follow=59,daily_jinchuuriki_page=60,daily_rebel_page=61,daily_guild_war=62,daily_guild_beast=63,daily_guild_beast_check=64,daily_escort=65,daily_sage_field=66,daily_sage_arena=67,daily_escort_depart=68,daily_rebel_next_wave=69)
OPS.update({"daily_resource_"+name:i for i,name in enumerate(("ninja","beast","scroll","cave","mine","forge_1","forge_2","forge_3","forge_4"),30)})

CHANNEL_ERRORS={
    'reply_timeout':'等待 Flash 回执超过15秒，操作结果未确认，未重发',
    'request_expired':'指令在主程序队列中等待过久，未发送给游戏',
    'account_epoch_changed':'检测到手动切号或页面操作，已停止本轮',
    'selected_account_changed':'当前选中账号发生变化',
    'context_revision_changed':'当前账号页面环境发生变化',
    'host_context_cancelled':'主程序收到全局停止或环境重置',
    'target_status_changed':'该账号页面或连接状态发生变化',
    'target_not_ready':'该账号尚未就绪、掉线或已离开游戏页',
    'target_reconnecting':'该账号正在重连，未继续发送操作',
    'target_closed':'该账号窗口已关闭',
    'owner_closed':'主窗口已关闭','owner_modal':'主窗口存在本地对话框',
    'user_stop':'已按 F8 停止','request_cancelled':'助手已取消本条指令',
    'request_replaced':'指令通道被另一请求覆盖，已停止',
    'helper_closed':'助手进程已退出','channel_closed':'指令通道已关闭',
    'cancelled_or_timeout':'旧版主程序合并返回取消／超时，请同时更新主程序',
}

def explain_channel_reply(reply,operation):
    code=reply.get('code')
    if code in CHANNEL_ERRORS:
        details=f"{CHANNEL_ERRORS[code]} [{code}]；指令={operation}"
        if 'elapsedMs' in reply:details+=f"；等待={reply['elapsedMs']}ms；已投递={reply.get('dispatched')}"
        reply['message']=details
    return reply

class NativeBridge:
    def __init__(self, backend):
        self.backend = backend
        self.handle = K.OpenFileMappingW(6, False, backend.shared.name + ".Gates")
        self.address = K.MapViewOfFile(self.handle, 6, 0, 0, C.sizeof(Command)) if self.handle else None
        if not self.address:
            if self.handle:
                K.CloseHandle(self.handle)
            raise Halt("主程序尚未支持游戏直接模式，请更新并重启 FlashLite", "native_unavailable")
        self.data = Command.from_address(self.address)
        self.pending = 0
        if self.data.version not in (1,2,3) or getattr(backend.shared,'parallel',False) and self.data.version<2:
            self.close()
            raise Halt("游戏直接通道版本不匹配，请同时更新主程序和助手", "native_version")

    def atomic(self, field, value):
        # This helper and host are x64. Naturally aligned 32-bit stores are
        # atomic and x64 orders preceding stores before the published word.
        # InterlockedExchange is a compiler intrinsic, not a kernel32 export.
        C.c_int32.from_address(self.address + getattr(Command, field).offset).value = value

    def request(self, operation, check, payload=None):
        check()
        ctx = self.backend.shared.read()
        serial = (self.data.request % 0x7ffffffe) + 1
        if payload is not None:
            limit=191 if operation in ("daily_worship_team","daily_worship_field_team") else 127
            if operation not in ("daily_worship_team", "daily_worship_field_team", "daily_arena_team", "daily_party", "daily_party_follow", "daily_commission_input","daily_shop") or not isinstance(payload,str) or not 1<=len(payload)<=limit or any(c not in "0123456789:," for c in payload):
                raise Halt("阵容参数无效", "native_argument")
            self.data.json = payload.encode("ascii")
        elif operation in ("daily_worship_team", "daily_worship_field_team", "daily_arena_team", "daily_party", "daily_party_follow", "daily_commission_input","daily_shop"):
            raise Halt("缺少队伍预设", "native_argument")
        self.data.operation = OPS[operation] | (0x10000 if getattr(self.backend.shared,'parallel',False) else 0)
        self.data.revision = ctx.revision
        self.data.target = ctx.target
        self.data.tick = K.GetTickCount64()
        self.atomic("cancel", 0)
        self.pending = serial
        self.atomic("request", serial)  # Publish only after all fields are ready.
        try:
            if not U.PostMessageW(ctx.owner, 0x8000 + 109, 0, 0):
                raise Halt("无法通知游戏窗口", "native_connection")
            deadline = time.monotonic() + (18 if self.data.version>=3 else 5)
            while self.data.response != serial:
                check()
                if time.monotonic() > deadline:
                    raise Halt("游戏直接通道超时，操作结果不确定，已停止且不会重复发送", "native_timeout")
                time.sleep(.01)
            check()
            try:
                reply = json.loads(bytes(self.data.json).decode("utf-8"))
            except (ValueError, UnicodeError) as exc:
                raise Halt("游戏状态回报无效，已停止", "native_reply") from exc
            if not isinstance(reply, dict):
                raise Halt("游戏状态回报格式不匹配", "native_reply")
            self.pending = 0
            return explain_channel_reply(reply,operation)
        finally:
            if self.pending:
                self.atomic("cancel", self.pending)
                U.PostMessageW(ctx.owner, 0x8000 + 109, 0, 0)
                self.pending = 0

    def close(self):
        if self.address:
            if self.pending:
                self.atomic("cancel", self.pending)
            self.data = None
            K.UnmapViewOfFile(self.address)
            self.address = None
        if self.handle:
            K.CloseHandle(self.handle)
            self.handle = None

