#ifndef FLASHLITE_SHARED_ENGINE_H
#define FLASHLITE_SHARED_ENGINE_H
#include <windows.h>
#include "user_store.h"
typedef struct {ULONGLONG escape_down,skill_down;} FLBrowserKeys;
void fl_shared_key_counts(HWND view,FLBrowserKeys *out);
HWND fl_shared_start(HWND parent,HWND shell,const FLProfile *profile,const wchar_t *url,HANDLE *completion);
int fl_shared_account_pid(HWND view,DWORD pid);
void fl_shared_priority(HWND view,int active);
DWORD fl_shared_plugin(HWND view);
int fl_shared_is_plugin(DWORD pid);
void fl_shared_force_close(HWND view);
int fl_shared_bind_request(const wchar_t *url);
#endif
