#ifndef FLASHLITE_BATTLE_BACKGROUND_H
#define FLASHLITE_BATTLE_BACKGROUND_H
#include <windows.h>
#include "include/capi/cef_request_context_handler_capi.h"

/* Account-local opt-in; no system proxy or certificate changes. */
void fl_battle_bg_init(const wchar_t *app_dir,const wchar_t *profile_dir,
                     void (*free_string)(cef_string_userfree_t),int isolated_test);
int fl_battle_bg_set_enabled(int enabled);
int fl_battle_bg_enabled(void);
int fl_battle_bg_hits(void);
void fl_battle_bg_close(void);
int fl_battle_bg_match(const wchar_t *url,int allow_loopback);
struct _cef_resource_request_handler_t *CEF_CALLBACK fl_battle_bg_request(
    cef_request_context_handler_t *self,cef_browser_t *browser,cef_frame_t *frame,
    cef_request_t *request,int is_navigation,int is_download,
    const cef_string_t *request_initiator,int *disable_default_handling);
#endif
