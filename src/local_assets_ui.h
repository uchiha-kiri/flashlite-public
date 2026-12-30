#ifndef FLASHLITE_LOCAL_ASSETS_UI_H
#define FLASHLITE_LOCAL_ASSETS_UI_H
#include <windows.h>
void fl_local_assets_ui_init(const wchar_t *app_dir,const wchar_t *data_root);
void fl_local_assets_ui_open(HWND owner,HWND anchor);
void fl_local_assets_ui_poll(HWND owner);
void fl_local_assets_ui_shutdown(void);
#endif
