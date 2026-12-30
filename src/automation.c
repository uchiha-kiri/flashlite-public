#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include "automation.h"
#include "automation_accounts.h"
#include "shell.h"
#include <stdint.h>
#include <stdio.h>
#include <wchar.h>

/* Read-only, seqlocked helper context; no browser URLs or credentials. */
typedef struct {
    volatile LONG sequence;uint32_t version;
    uint64_t owner,target,tick;
    uint32_t owner_pid,target_pid,revision,allowed,zoom;
    wchar_t name[64],path[MAX_PATH];
} AutomationContext;
_Static_assert(sizeof(AutomationContext)==704,"automation IPC layout");
static AutomationContext *context,*view_context;
static HANDLE view_mapping;
static HANDLE mapping,helper;
static HWND owner;
static DWORD helper_pid;
static wchar_t directory[MAX_PATH],mapping_name[128];
typedef struct {
    volatile LONG request,response;uint32_t version,action,revision,result;
    uint64_t target,tick;
} QuickCommand;
_Static_assert(sizeof(QuickCommand)==40,"quick activity IPC layout");
static QuickCommand *quick;
static HANDLE quick_mapping;
typedef struct {volatile LONG sequence;uint32_t version,pid,state;uint64_t tick;char json[16384];} WatchStatus;
_Static_assert(sizeof(WatchStatus)==16408,"watch IPC layout");
static WatchStatus *watch_status;
static HANDLE watch_mapping;
typedef struct {
    volatile LONG request,response,cancel;uint32_t version,operation,revision;
    uint64_t target,tick;char json[4096];
} NativeCommand;
_Static_assert(sizeof(NativeCommand)==4136,"native gates IPC layout");
static NativeCommand *native;
static HANDLE native_mapping;
static LONG native_seen,native_pending;
static uint32_t native_revision,native_operation;
static wchar_t native_argument[192];
static HWND native_target;
static ULONGLONG native_started;
static int native_dispatched;
#define NATIVE_REPLY_TIMEOUT_MS 15000
static int native_background;
static int (*validate_background_target)(HWND);
void fl_automation_target_validator(int (*validate)(HWND)){validate_background_target=validate;}
static FLAutomationAccounts *account_channel;
static HANDLE account_mapping;
static LONG account_seen,account_pending;
static uint32_t account_epoch=1;
void fl_automation_accounts_interrupt(void){if(++account_epoch==0)account_epoch=1;}
void fl_automation_accounts_end(int result,const FLAutomationAccount *accounts,int count,int selected){
    if(!account_channel||!account_pending)return;
    if(count<0||count>FL_PROFILE_MAX){result=FL_ACCOUNTS_INVALID;count=0;}
    account_channel->result=result;account_channel->epoch=account_epoch;
    account_channel->count=count;account_channel->selected=selected;
    account_channel->current_revision=context?context->revision:0;
    ZeroMemory(account_channel->accounts,sizeof(account_channel->accounts));
    if(count&&accounts)CopyMemory(account_channel->accounts,accounts,count*sizeof(*accounts));
    InterlockedExchange(&account_channel->response,account_pending);account_pending=0;
}
int fl_automation_accounts_begin(int *operation,wchar_t *id){
    if(!account_channel||!context)return 0;
    LONG request=InterlockedCompareExchange(&account_channel->request,0,0);
    if(request<=0||request==account_seen)return 0;
    account_seen=account_pending=request;
    int error=FL_ACCOUNTS_OK;
    if(account_channel->cancel==request||(GetAsyncKeyState(VK_F8)&0x8000))error=FL_ACCOUNTS_CANCELLED;
    else if(!helper||WaitForSingleObject(helper,0)!=WAIT_TIMEOUT||GetTickCount64()-account_channel->tick>NATIVE_REPLY_TIMEOUT_MS)error=FL_ACCOUNTS_INVALID;
    else if((account_channel->expected_epoch&&account_channel->expected_epoch!=account_epoch)||
            ((account_channel->operation!=FL_ACCOUNTS_LIST||!account_channel->expected_epoch)&&
             (account_channel->target!=context->target||account_channel->revision!=context->revision)))error=FL_ACCOUNTS_CHANGED;
    else if(native_pending)error=FL_ACCOUNTS_BUSY;
    else if(account_channel->version!=1||account_channel->id[39]||
            (account_channel->operation!=FL_ACCOUNTS_LIST&&account_channel->operation!=FL_ACCOUNTS_SELECT))error=FL_ACCOUNTS_INVALID;
    if(error){fl_automation_accounts_end(error,NULL,0,-1);return 0;}
    *operation=account_channel->operation;lstrcpynW(id,account_channel->id,40);return 1;
}
static void native_finish(const char *json){
    if(!native||!native_pending)return;
    snprintf(native->json,sizeof(native->json),"%s",json);
    InterlockedExchange(&native->response,native_pending);native_pending=0;
}
static const char *native_invalid_reason(void){
    if(!context||!native||!native_pending)return "channel_closed";
    if(!IsWindow(owner))return "owner_closed";
    if(GetAsyncKeyState(VK_F8)&0x8000)return "user_stop";
    if(InterlockedCompareExchange(&native->cancel,0,0)==native_pending)return "request_cancelled";
    if(InterlockedCompareExchange(&native->request,0,0)!=native_pending)return "request_replaced";
    if(!IsWindowEnabled(owner))return "owner_modal";
    if(!IsWindow(native_target))return "target_closed";
    if(native_background){
        if(native_revision!=account_epoch)return "account_epoch_changed";
        if(!validate_background_target||!validate_background_target(native_target))return "target_not_ready";
    }else{
        if(context->target!=(UINT_PTR)native_target)return "selected_account_changed";
        if(context->revision!=native_revision)return "context_revision_changed";
        if(!context->allowed)return "target_not_ready";
    }
    /* We are executing on the host UI thread now. An old periodic context
       timestamp after a slow callback is not proof of an account change. */
    return NULL;
}
static void native_fail(const char *code){
    char result[640];
    snprintf(result,sizeof(result),"{\"code\":\"%s\",\"request\":%ld,\"operation\":%u,\"target\":%I64u,\"elapsedMs\":%I64u,\"dispatched\":%s,\"expectedEpoch\":%u,\"currentEpoch\":%u}",
        code,native_pending,native_operation,(unsigned long long)(UINT_PTR)native_target,
        (unsigned long long)(GetTickCount64()-native_started),native_dispatched?"true":"false",native_revision,account_epoch);
    native_finish(result);
}
void fl_automation_native_pump(void){
    if(!native)return;
    if(native_pending){
        const char *reason=native_invalid_reason();
        if(reason)native_fail(reason);
        else if(GetTickCount64()-native_started>NATIVE_REPLY_TIMEOUT_MS)native_fail("reply_timeout");
    }
    LONG id=InterlockedCompareExchange(&native->request,0,0);
    if(id<=0||id==native_seen||native_pending)return;
    native_seen=native_pending=id;native_target=(HWND)(UINT_PTR)native->target;
    native_revision=native->revision;native_operation=native->operation;native_started=GetTickCount64();native_dispatched=0;
    native_background=(native_operation&0x10000)!=0;native_operation&=~0x10000u;
    const char *reason=native_invalid_reason();
    if(!helper||WaitForSingleObject(helper,0)!=WAIT_TIMEOUT)reason="helper_closed";
    else if(GetTickCount64()-native->tick>NATIVE_REPLY_TIMEOUT_MS)reason="request_expired";
    else if(native_operation<1||native_operation>86)reason="invalid_operation";
    if(reason){native_fail(reason);return;}
    native_argument[0]=0;
    if((native_operation==42||native_operation==45||native_operation==54||native_operation==56||native_operation==59||native_operation==78||native_operation==80)){
        size_t i=0;
        size_t limit=native_operation==42||native_operation==45?191:127;
        for(;i<limit&&native->json[i];i++){
            unsigned char ch=(unsigned char)native->json[i];
            if(!((ch>='0'&&ch<='9')||ch==':'||ch==',')){native_finish("{\"code\":\"invalid_team\"}");return;}
            native_argument[i]=(wchar_t)ch;
        }
        native_argument[i]=0;
        if(!i||native->json[i]){native_finish("{\"code\":\"invalid_team\"}");return;}
    }
    if(!PostMessageW(native_target,WM_FL_CONTROL,FL_CONTROL_NATIVE_GATES,(LPARAM)id))native_finish("{\"code\":\"window_closed\"}");
}
int fl_automation_take_reload(HWND target,LONG request){
    if((native_operation!=73&&native_operation!=83&&native_operation!=85&&native_operation!=86)||request!=native_pending||target!=native_target)return 0;
    if(native_dispatched)return -1;
    const char *reason=native_invalid_reason();
    if(reason){native_fail(reason);return -1;}
    native_dispatched=1;return native_operation==86?4:native_operation==85?3:native_operation==83?2:1;
}
int fl_automation_native_script(HWND target,LONG request,wchar_t *script,size_t capacity){
    /* Late WM_FL_CONTROL from an expired request belongs to that request,
       never cancel the newer request (possibly for another account). */
    if(request!=native_pending||target!=native_target||native_dispatched||native_operation==73||native_operation==83||native_operation==85||native_operation==86)return 0;
    const char *reason=native_invalid_reason();if(reason){native_fail(reason);return 0;}
    static const wchar_t *ops[]={L"",L"read",L"open",L"auto_sell",L"summon",L"merge",L"read",L"begin_exam",L"begin_illusion",L"begin_potion",L"step",L"stop",L"begin_market",L"begin_traveling",L"begin_survival",L"begin_team",L"begin_strong",L"begin_rank",L"begin_quiz",L"begin_wanted",L"answer_0",L"answer_1",L"answer_2",L"answer_3",L"begin_home",L"begin_guild",L"begin_online",L"begin_sealed",L"sealed_fight",L"begin_spacetime",L"begin_resource_ninja",L"begin_resource_beast",L"begin_resource_scroll",L"begin_resource_cave",L"begin_resource_mine",L"begin_resource_forge_1",L"begin_resource_forge_2",L"begin_resource_forge_3",L"begin_resource_forge_4",L"retired_39",L"begin_worship",L"worship_roster",L"worship_team_",L"begin_worship_field",L"worship_field_roster",L"worship_field_team_",L"begin_world_boss",L"begin_cat_quiz",L"begin_world_boss_page",L"begin_cat_quiz_page",L"cat_bet_on",L"cat_bet_off",L"begin_arena",L"arena_roster",L"arena_team_",L"begin_arena_rank",L"party_",L"begin_jinchuuriki",L"begin_rebel",L"begin_party_follow_",L"begin_jinchuuriki_page",L"begin_rebel_page",L"begin_guild_war",L"begin_guild_beast",L"begin_guild_beast_check",L"begin_escort",L"begin_sage_field",L"begin_sage_arena",L"escort_depart",L"rebel_next_wave",L"begin_activity_rewards",L"begin_training_record",L"begin_weekend_dharma",L"",L"begin_plenty",L"begin_spring",L"begin_commission",L"begin_awake_materials",L"commission_input_",L"commission_identity",L"shop_",L"begin_skill_books",L"begin_guild_full",L"",L"sealed_skip",L"",L"",L"",L""};
    const wchar_t *callback=native_operation>=6?L"__flashliteDailyV1":L"__flashliteGatesV1";
    int has_arg=native_operation==42||native_operation==45||native_operation==54||native_operation==56||native_operation==59||native_operation==78||native_operation==80;
    int n=_snwprintf(script,capacity-1,
        L"(function(){var r={code:'unavailable'},hits=[],cb='%ls';function scan(w,d){if(d>4)return;try{var a=w.document.querySelectorAll('object,embed');for(var i=0;i<a.length;i++)if(typeof a[i][cb]==='function')hits.push(a[i]);for(var j=0;j<w.frames.length&&j<16;j++)scan(w.frames[j],d+1);}catch(e){}}"
        L"try{scan(window,0);if(hits.length===1)r=hits[0][cb]('%llu-%ld','%ls%ls');else if(hits.length>1)r={code:'ambiguous_movie'};}catch(e){r={code:'bridge_error',detail:String(e).slice(0,200)};}console.log('FLASHLITE_GATES %ld '+JSON.stringify(r));})();",
        callback,(unsigned long long)(UINT_PTR)mapping,request,ops[native_operation],has_arg?native_argument:L"",request);
    if(n<=0||(size_t)n>=capacity-1){native_fail("script_too_large");return 0;}
    native_dispatched=1;return 1;
}
void fl_automation_native_reply(HWND target,LONG request,const wchar_t *json){
    if(request!=native_pending||target!=native_target)return;
    const char *reason=native_invalid_reason();if(reason){native_fail(reason);return;}
    char encoded[4096];int n=WideCharToMultiByte(CP_UTF8,0,json,-1,encoded,sizeof(encoded),NULL,NULL);
    native_finish(n>0?encoded:"{\"code\":\"oversized_reply\"}");
}
int fl_automation_opened(void){return helper!=NULL;}
int fl_automation_watch_snapshot(wchar_t *json,size_t capacity){
    if(!json||capacity<3)return 4;wcscpy(json,L"[]");
    if(!helper||WaitForSingleObject(helper,0)!=WAIT_TIMEOUT)return 0;
    if(!watch_status)return 4;
    WatchStatus copy;int stable=0;
    for(int i=0;i<3;i++){
        LONG seq=watch_status->sequence;if(seq&1)continue;
        MemoryBarrier();CopyMemory(&copy,watch_status,sizeof(copy));MemoryBarrier();
        if(seq==watch_status->sequence){stable=1;break;}
    }
    ULONGLONG now=GetTickCount64();
    if(!stable||copy.version!=1||copy.pid!=helper_pid||!copy.tick||copy.tick>now||now-copy.tick>15000||copy.state<1||copy.state>3)return 4;
    copy.json[sizeof(copy.json)-1]=0;
    if(!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,copy.json,-1,json,(int)capacity))wcscpy(json,L"[]");
    return (int)copy.state;
}
int fl_automation_owns_process(DWORD pid){
    return pid&&pid==helper_pid&&helper&&WaitForSingleObject(helper,0)==WAIT_TIMEOUT;
}
void fl_automation_init(HWND window,const wchar_t *dir){
    owner=window;lstrcpynW(directory,dir,MAX_PATH);
    _snwprintf(mapping_name,127,L"Local\\FlashLiteAutomation.%lu.%llu",GetCurrentProcessId(),GetTickCount64());
    mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(AutomationContext),mapping_name);
    if(mapping)context=MapViewOfFile(mapping,FILE_MAP_WRITE,0,0,sizeof(AutomationContext));
    if(context){ZeroMemory(context,sizeof(*context));context->version=1;context->owner=(UINT_PTR)owner;context->owner_pid=GetCurrentProcessId();}
    wchar_t native_name[160];
    _snwprintf(native_name,159,L"%ls.View",mapping_name);
    view_mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(AutomationContext),native_name);
    if(view_mapping)view_context=MapViewOfFile(view_mapping,FILE_MAP_WRITE,0,0,sizeof(AutomationContext));
    if(view_context){ZeroMemory(view_context,sizeof(*view_context));view_context->version=1;view_context->owner=(UINT_PTR)owner;view_context->owner_pid=GetCurrentProcessId();}
    _snwprintf(native_name,159,L"%ls.Gates",mapping_name);
    native_mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(NativeCommand),native_name);
    if(native_mapping)native=MapViewOfFile(native_mapping,FILE_MAP_WRITE,0,0,sizeof(NativeCommand));
    if(native){ZeroMemory(native,sizeof(*native));native->version=3;}
    _snwprintf(native_name,159,L"%ls.Accounts",mapping_name);
    account_mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(FLAutomationAccounts),native_name);
    if(account_mapping)account_channel=MapViewOfFile(account_mapping,FILE_MAP_WRITE,0,0,sizeof(FLAutomationAccounts));
    if(account_channel){ZeroMemory(account_channel,sizeof(*account_channel));account_channel->version=1;}
    _snwprintf(native_name,159,L"%ls.Quick",mapping_name);
    quick_mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(QuickCommand),native_name);
    if(quick_mapping)quick=MapViewOfFile(quick_mapping,FILE_MAP_WRITE,0,0,sizeof(QuickCommand));
    if(quick){ZeroMemory(quick,sizeof(*quick));quick->version=1;}
    _snwprintf(native_name,159,L"%ls.Watch",mapping_name);
    watch_mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(WatchStatus),native_name);
    if(watch_mapping)watch_status=MapViewOfFile(watch_mapping,FILE_MAP_WRITE,0,0,sizeof(WatchStatus));
    if(watch_status){ZeroMemory(watch_status,sizeof(*watch_status));watch_status->version=1;}
}
void fl_automation_cancel(void){
    if(context){InterlockedIncrement(&context->sequence);context->revision++;InterlockedIncrement(&context->sequence);}
    if(native_pending)native_fail("host_context_cancelled");
    if(quick)InterlockedExchange(&quick->response,quick->request);
}
void fl_automation_cancel_target(HWND target){
    if(context&&context->target==(UINT_PTR)target){InterlockedIncrement(&context->sequence);context->revision++;InterlockedIncrement(&context->sequence);}
    if(native_pending&&native_target==target)native_fail("target_status_changed");
}
static void publish_context(AutomationContext *ctx,HWND target,const FLProfile *profile,int game_page,int zoom){
    if(!ctx)return;
    InterlockedIncrement(&ctx->sequence);
    DWORD pid=0;if(target)GetWindowThreadProcessId(target,&pid);
    if(ctx->target!=(UINT_PTR)target)ctx->revision++;
    ctx->target=(UINT_PTR)target;ctx->target_pid=pid;ctx->tick=GetTickCount64();ctx->zoom=zoom;
    /* Native game-object calls need a live account, not a visible window.
       Hiding/minimizing must not cancel a queued or in-flight purchase. */
    ctx->allowed=game_page&&IsWindow(target)&&IsWindow(owner)&&IsWindowEnabled(owner);
    if(profile){lstrcpynW(ctx->name,profile->name,64);lstrcpynW(ctx->path,profile->path,MAX_PATH);}else{ctx->name[0]=0;ctx->path[0]=0;}
    InterlockedIncrement(&ctx->sequence);
}
void fl_automation_view_tick(HWND target,const FLProfile *profile,int game_page,int zoom){
    publish_context(view_context,target,profile,game_page,zoom);
}
void fl_automation_tick(HWND target,const FLProfile *profile,int game_page,int zoom){
    if(helper&&WaitForSingleObject(helper,0)!=WAIT_TIMEOUT){CloseHandle(helper);helper=NULL;helper_pid=0;}
    publish_context(context,target,profile,game_page,zoom);
    fl_automation_native_pump();
}
#ifndef FL_RECORDER_ONLY
static BOOL CALLBACK show_helper(HWND window,LPARAM unused){
    (void)unused;DWORD pid=0;GetWindowThreadProcessId(window,&pid);
    if(pid==helper_pid&&IsWindowVisible(window)&&!GetWindow(window,GW_OWNER)){ShowWindowAsync(window,SW_RESTORE);SetForegroundWindow(window);return FALSE;}return TRUE;
}
void fl_automation_open(void){
    if(helper&&WaitForSingleObject(helper,0)==WAIT_TIMEOUT){AllowSetForegroundWindow(helper_pid);EnumWindows(show_helper,0);return;}
    if(!context||!context->allowed){MessageBoxW(owner,L"请先进入当前账号的火影 OL 游戏页面，再打开日常任务。",L"FlashLite 日常任务",MB_OK);return;}
    wchar_t executable[MAX_PATH],command[1024];
    _snwprintf(executable,MAX_PATH-1,L"%ls\\runtime\\automation\\FlashLiteAutomation.exe",directory);
    _snwprintf(command,1023,L"\"%ls\" --context \"%ls\"",executable,mapping_name);
    if(watch_status){ZeroMemory(watch_status,sizeof(*watch_status));watch_status->version=1;}
    STARTUPINFOW startup={sizeof(startup)};PROCESS_INFORMATION process={0};
    if(!CreateProcessW(executable,command,NULL,NULL,FALSE,CREATE_NO_WINDOW,NULL,directory,&startup,&process)){
        wchar_t message[200];_snwprintf(message,199,L"日常助手启动失败（%lu）。请检查 runtime\\automation 文件夹是否完整。",GetLastError());
        MessageBoxW(owner,message,L"FlashLite 日常任务",MB_OK|MB_ICONERROR);return;
    }
    if(helper)CloseHandle(helper);helper=process.hProcess;helper_pid=process.dwProcessId;CloseHandle(process.hThread);
    AllowSetForegroundWindow(helper_pid);
}
#endif
void fl_automation_shutdown(void){
    if(view_context){UnmapViewOfFile(view_context);view_context=NULL;}if(view_mapping){CloseHandle(view_mapping);view_mapping=NULL;}
    if(watch_status){UnmapViewOfFile(watch_status);watch_status=NULL;}if(watch_mapping){CloseHandle(watch_mapping);watch_mapping=NULL;}
    if(quick){UnmapViewOfFile(quick);quick=NULL;}if(quick_mapping){CloseHandle(quick_mapping);quick_mapping=NULL;}
    fl_automation_accounts_end(FL_ACCOUNTS_CLOSED,NULL,0,-1);
    if(account_channel){UnmapViewOfFile(account_channel);account_channel=NULL;}if(account_mapping){CloseHandle(account_mapping);account_mapping=NULL;}
    native_finish("{\"code\":\"closed\"}");if(native){UnmapViewOfFile(native);native=NULL;}if(native_mapping){CloseHandle(native_mapping);native_mapping=NULL;}
    if(context){InterlockedIncrement(&context->sequence);context->allowed=0;context->tick=0;context->revision++;InterlockedIncrement(&context->sequence);UnmapViewOfFile(context);context=NULL;}
    if(mapping){CloseHandle(mapping);mapping=NULL;}if(helper){CloseHandle(helper);helper=NULL;}
}
void fl_automation_quick_request(HWND target,int action){
#ifdef FL_RECORDER_ONLY
    (void)target;(void)action;
#else
    if(!quick||!context||!context->allowed||target!=(HWND)(UINT_PTR)context->target||
       (action!=1&&action!=2&&action!=3)||(GetAsyncKeyState(VK_F8)&0x8000))return;
    ULONGLONG now=GetTickCount64();
    if(action!=2&&quick->request!=quick->response&&now-quick->tick<15000)return;
    if(!helper||WaitForSingleObject(helper,0)!=WAIT_TIMEOUT){if(action==2)return;fl_automation_open();}
    if(!helper||WaitForSingleObject(helper,0)!=WAIT_TIMEOUT)return;
    LONG id=quick->request>=0x7ffffffe?1:quick->request+1;
    quick->action=action;quick->revision=context->revision;quick->target=context->target;quick->tick=now;quick->result=0;
    InterlockedExchange(&quick->request,id);
#endif
}
