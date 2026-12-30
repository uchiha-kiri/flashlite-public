#ifndef FLASHLITE_PLUGIN_BINDING_H
#define FLASHLITE_PLUGIN_BINDING_H
#include <windows.h>
void fl_binding_host_init(void);
const wchar_t *fl_binding_key(void);
int fl_binding_child_init(HMODULE cef,const wchar_t *key,DWORD owner);
void fl_binding_child_stop(void);
int fl_binding_url(const wchar_t *url);
int fl_binding_accept(const wchar_t *url,const wchar_t *session,DWORD *pid);
#endif
