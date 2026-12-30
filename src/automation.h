#ifndef FLASHLITE_AUTOMATION_H
#define FLASHLITE_AUTOMATION_H
#include "user_store.h"
#define WM_FL_AUTOMATION_NATIVE (WM_APP+109)
void fl_automation_init(HWND owner,const wchar_t *directory);
void fl_automation_target_validator(int (*validate)(HWND));
void fl_automation_view_tick(HWND target,const FLProfile *profile,int game_page,int zoom);
void fl_automation_tick(HWND target,const FLProfile *profile,int game_page,int zoom);
void fl_automation_cancel(void);
void fl_automation_cancel_target(HWND target);
int fl_automation_opened(void);
int fl_automation_watch_snapshot(wchar_t *json,size_t capacity);
int fl_automation_owns_process(DWORD pid);
void fl_automation_quick_request(HWND target,int action);
void fl_automation_open(void);
void fl_automation_shutdown(void);
void fl_automation_native_pump(void);
int fl_automation_take_reload(HWND target,LONG request);
int fl_automation_native_script(HWND target,LONG request,wchar_t *script,size_t capacity);
void fl_automation_native_reply(HWND target,LONG request,const wchar_t *json);
#endif
