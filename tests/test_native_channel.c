/* Production channel regression: no game, visible window or OS input. */
#include "../src/automation.c"
#include <assert.h>
#include <string.h>
static HWND a,b;static LONG sequence;
static int valid(HWND target){return target==a||target==b;}
static LONG begin(HWND target){
    native->operation=0x10000|6;native->revision=account_epoch;
    native->target=(UINT_PTR)target;native->tick=GetTickCount64();native->cancel=0;
    native->request=++sequence;fl_automation_native_pump();assert(native_pending==sequence);return sequence;
}
int main(void){
    HWND previous=GetForegroundWindow();
    HWND window=CreateWindowExW(0,L"STATIC",L"",WS_POPUP,0,0,0,0,NULL,NULL,NULL,NULL);
    a=CreateWindowExW(0,L"STATIC",L"",WS_CHILD,0,0,0,0,window,NULL,NULL,NULL);
    b=CreateWindowExW(0,L"STATIC",L"",WS_CHILD,0,0,0,0,window,NULL,NULL,NULL);
    fl_automation_init(window,L".");fl_automation_target_validator(valid);
    helper=CreateEventW(NULL,TRUE,FALSE,NULL);
    FLProfile profile={0};fl_automation_tick(a,&profile,1,100);
    wchar_t script[2048];LONG id=begin(a);
    assert(fl_automation_native_script(a,id,script,2048));
    assert(!fl_automation_native_script(a,id,script,2048)); /* never twice */
    native_started-=6000;context->tick-=6000;fl_automation_native_pump();
    assert(native_pending==id); /* formerly 4s timeout / 2.5s context expiry */
    fl_automation_native_reply(a,id,L"{\"code\":\"ok\"}");assert(native->response==id);
    LONG old=begin(a);assert(fl_automation_native_script(a,old,script,2048));
    native_started-=16000;fl_automation_native_pump();
    assert(!native_pending&&strstr(native->json,"reply_timeout")&&strstr(native->json,"\"dispatched\":true"));
    id=begin(b);
    assert(!fl_automation_native_script(a,old,script,2048));assert(native_pending==id);
    fl_automation_native_reply(a,old,L"{\"code\":\"late\"}");assert(native_pending==id);
    fl_automation_cancel_target(a);assert(native_pending==id); /* A cannot stop B */
    assert(fl_automation_native_script(b,id,script,2048));
    fl_automation_native_reply(b,id,L"{\"code\":\"ok\"}");assert(native->response==id);
    id=begin(b);fl_automation_cancel_target(b);assert(!native_pending&&strstr(native->json,"target_status_changed"));
    id=begin(a);fl_automation_accounts_interrupt();fl_automation_native_pump();
    assert(!native_pending&&strstr(native->json,"account_epoch_changed"));
    id=begin(a);native->cancel=id;fl_automation_native_pump();
    assert(!native_pending&&strstr(native->json,"request_cancelled"));
    assert(!IsWindowVisible(window)&&GetForegroundWindow()==previous);
    fl_automation_shutdown();DestroyWindow(window);
    puts("{\"passed\":true,\"slow_callback_accepted\":true,\"timeout_detailed\":true,\"late_request_isolated\":true,\"single_dispatch\":true,\"cross_account_cancel_isolated\":true,\"manual_stop_preserved\":true}");
    return 0;
}
