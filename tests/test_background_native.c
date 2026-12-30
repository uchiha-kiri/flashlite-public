/* Exercise production IPC on hidden/minimized Win32 fixture windows.
   No game, visible windows, mouse input or foreground activation. */
#include "../src/automation.c"
#include <assert.h>
#include <string.h>
static LONG serial;
static void operation_request(HWND target, uint32_t operation, const wchar_t *expected){
    LONG request=++serial;
    native->operation=operation;native->revision=context->revision;
    native->target=(UINT_PTR)target;native->tick=GetTickCount64();
    native->cancel=0;native->request=request;
    fl_automation_native_pump();
    assert(native_pending==request);
    wchar_t script[2048];assert(fl_automation_native_script(target,request,script,2048));
    assert(wcsstr(script,expected));
    fl_automation_native_reply(target,request,L"{\"code\":\"ok\",\"done\":true}");
    assert(native->response==request&&!native_pending&&strstr(native->json,"true"));
}
static void purchase_request(HWND target){operation_request(target,12,L"begin_market");}
int main(void){
    HWND previous=GetForegroundWindow();
    HWND window=CreateWindowExW(0,L"STATIC",L"background fixture",WS_POPUP|WS_MINIMIZE,
        0,0,900,650,NULL,NULL,GetModuleHandleW(NULL),NULL);
    HWND a=CreateWindowExW(0,L"STATIC",L"account A",WS_CHILD,0,0,800,500,window,NULL,NULL,NULL);
    HWND b=CreateWindowExW(0,L"STATIC",L"account B",WS_CHILD,0,0,800,500,window,NULL,NULL,NULL);
    assert(window&&a&&b&&IsIconic(window)&&!IsWindowVisible(window));
    fl_automation_init(window,L".");assert(context&&native&&account_channel);
    assert(DuplicateHandle(GetCurrentProcess(),GetCurrentProcess(),GetCurrentProcess(),&helper,0,FALSE,DUPLICATE_SAME_ACCESS));
    helper_pid=GetCurrentProcessId();assert(fl_automation_owns_process(helper_pid));
    wchar_t watch_json[16384];assert(watch_status);
    watch_status->pid=helper_pid;watch_status->state=2;watch_status->tick=GetTickCount64();strcpy(watch_status->json,"[]");
    assert(fl_automation_watch_snapshot(watch_json,16384)==2&&!wcscmp(watch_json,L"[]"));
    watch_status->state=3;assert(fl_automation_watch_snapshot(watch_json,16384)==3);
    watch_status->state=1;assert(fl_automation_watch_snapshot(watch_json,16384)==1);
    watch_status->sequence=1;assert(fl_automation_watch_snapshot(watch_json,16384)==4);watch_status->sequence=2;
    watch_status->tick=GetTickCount64()-16000;assert(fl_automation_watch_snapshot(watch_json,16384)==4);
    watch_status->tick=GetTickCount64();watch_status->pid++;assert(fl_automation_watch_snapshot(watch_json,16384)==4);
    watch_status->pid=helper_pid;watch_status->state=2;
    FLProfile profile={0};wcscpy(profile.id,L"fixture");wcscpy(profile.path,L"fixture");
    fl_automation_tick(a,&profile,1,100);assert(context->allowed);purchase_request(a);
    /* The visible tab can change after a serial request has been dispatched. */
    LONG tab_request=++serial;
    native->operation=12;native->revision=context->revision;native->target=(UINT_PTR)a;
    native->tick=GetTickCount64();native->request=tab_request;fl_automation_native_pump();
    wchar_t tab_script[2048];assert(fl_automation_native_script(a,tab_request,tab_script,2048));
    fl_automation_view_tick(b,&profile,1,100);
    assert(view_context->target==(UINT_PTR)b&&context->target==(UINT_PTR)a);
    fl_automation_native_reply(a,tab_request,L"{\"code\":\"ok\"}");
    assert(native->response==tab_request&&strstr(native->json,"ok"));
    fl_automation_tick(b,&profile,1,100);fl_automation_view_tick(a,&profile,1,100);
    purchase_request(b);assert(view_context->target==(UINT_PTR)a);
    fl_automation_tick(a,&profile,1,100);
    operation_request(a,70,L"begin_activity_rewards");
    operation_request(a,71,L"begin_training_record");
    operation_request(a,74,L"begin_plenty");
    operation_request(a,75,L"begin_spring");
    operation_request(a,76,L"begin_commission");
    operation_request(a,77,L"begin_awake_materials");
    strcpy(native->json,"1:99:1:310");
    operation_request(a,78,L"commission_input_1:99:1:310");
    operation_request(a,79,L"commission_identity");
    assert(quick&&sizeof(*quick)==40&&quick->version==1);
    fl_automation_quick_request(a,1);
    LONG quick_id=quick->request;assert(quick_id>0&&quick->action==1&&quick->target==(UINT_PTR)a&&quick->revision==context->revision);
    fl_automation_quick_request(a,1);assert(quick->request==quick_id);
    fl_automation_quick_request(b,2);assert(quick->request==quick_id);
    fl_automation_quick_request(a,2);assert(quick->request!=quick_id&&quick->action==2);
    quick->response=quick->request;fl_automation_quick_request(a,3);
    assert(quick->action==3&&quick->target==(UINT_PTR)a);
    uint32_t revision=context->revision,epoch=account_epoch;
    /* Native requests and in-flight replies survive both minimize and hide. */
    ShowWindow(window,SW_HIDE);fl_automation_tick(a,&profile,1,100);
    assert(context->allowed&&context->revision==revision&&account_epoch==epoch);purchase_request(a);
    fl_automation_tick(b,&profile,1,100);assert(context->allowed&&context->revision!=revision);purchase_request(b);
    account_channel->request=1;account_channel->operation=FL_ACCOUNTS_SELECT;
    account_channel->target=context->target;account_channel->revision=context->revision;
    account_channel->tick=GetTickCount64();account_channel->expected_epoch=epoch;
    int operation=0;wchar_t id[40];assert(fl_automation_accounts_begin(&operation,id));
    assert(operation==FL_ACCOUNTS_SELECT);fl_automation_accounts_end(FL_ACCOUNTS_OK,NULL,0,-1);
    /* Presentation-only Tab changes selection, not bound account epoch. */
    account_channel->request=2;account_channel->operation=FL_ACCOUNTS_LIST;
    account_channel->target=(UINT_PTR)a;account_channel->revision=revision;
    assert(fl_automation_accounts_begin(&operation,id));
    fl_automation_accounts_end(FL_ACCOUNTS_OK,NULL,0,-1);
    account_channel->request=3;account_channel->operation=FL_ACCOUNTS_SELECT;
    assert(!fl_automation_accounts_begin(&operation,id));assert(account_channel->result==FL_ACCOUNTS_CHANGED);
    account_channel->request=4;account_channel->operation=FL_ACCOUNTS_LIST;account_channel->expected_epoch=0;
    assert(!fl_automation_accounts_begin(&operation,id));assert(account_channel->result==FL_ACCOUNTS_CHANGED);
    account_channel->expected_epoch=epoch;
    fl_automation_accounts_interrupt();account_channel->request=5;
    assert(!fl_automation_accounts_begin(&operation,id));assert(account_channel->result==FL_ACCOUNTS_CHANGED);
    EnableWindow(window,FALSE);fl_automation_tick(b,&profile,1,100);assert(!context->allowed);
    EnableWindow(window,TRUE);fl_automation_tick(b,&profile,0,100);assert(!context->allowed);
    fl_automation_tick(b,&profile,1,100);revision=context->revision;
    fl_automation_cancel();assert(context->revision!=revision);
    assert(quick->request==quick->response);
    DestroyWindow(b);fl_automation_tick(b,&profile,1,100);assert(!context->allowed);
    assert(!IsWindowVisible(window)&&GetForegroundWindow()==previous);
    fl_automation_shutdown();assert(fl_automation_watch_snapshot(watch_json,16384)==0);DestroyWindow(window);
    puts("{\"hidden_native_purchase\":true,\"minimized_native_purchase\":true,\"hidden_account_route\":true,\"no_focus_change\":true,\"stop_and_offline_guards\":true,\"passed\":true}");
    return 0;
}
