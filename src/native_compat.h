#ifndef FLASHLITE_NATIVE_COMPAT_H
#define FLASHLITE_NATIVE_COMPAT_H
#include <windows.h>
#include "world_background.h"
/* Anonymous HTTPS read of a fixed public path; caller owns returned bytes. */
int fl_native_verified_public_swf(const wchar_t *path,const char *expected,FLWorldBackgroundResource *output);
#include "include/capi/cef_request_callback_capi.h"

/* Only unknown versions of existing daily plugins can enter this path. */
int fl_exchange_inventory_resource(const wchar_t *url,FLWorldBackgroundResource *result);
int fl_native_compat_candidate(const wchar_t *url);
int fl_native_compat_quarantined(const wchar_t *url,const wchar_t *app_dir);
int fl_native_compat_begin(const wchar_t *url,const wchar_t *app_dir,cef_request_callback_t *callback);
int fl_native_compat_resource(const wchar_t *url,int filtered,FLWorldBackgroundResource *result);
void fl_native_compat_stop(void);  /* before cef_shutdown */
void fl_native_compat_clear(void); /* after cef_shutdown and the last resource read */
#endif
