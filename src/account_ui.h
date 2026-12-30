#ifndef FLASHLITE_ACCOUNT_UI_H
#define FLASHLITE_ACCOUNT_UI_H
#include "user_store.h"
void fl_account_dialog(HWND owner,HINSTANCE instance,HFONT font,const wchar_t *current_id,
                       void (*open_profile)(const FLProfile*),void (*changed)(void));
#endif
