#ifndef FLASHLITE_PLAYER_TOOLS_H
#define FLASHLITE_PLAYER_TOOLS_H
#include <windows.h>
typedef HWND (*FLGameTarget)(void);
void fl_audio_init(HWND owner,HFONT font,const wchar_t *settings);
void fl_audio_select(DWORD account_pid);
void fl_audio_select_shared(DWORD plugin_pid,int audible);
void fl_audio_popup(HWND anchor);
void fl_audio_label(wchar_t text[32]);
void fl_audio_shutdown(void);
int fl_audio_dialog_message(MSG *message);
void fl_macro_init(HWND owner,HFONT font,const wchar_t *settings,FLGameTarget target);
void fl_macro_popup(void);
void fl_macro_tick(void);
void fl_macro_raw_input(LPARAM handle);
int fl_macro_hotkey(WPARAM id);
void fl_macro_cancel(void);
int fl_macro_active(void);
void fl_macro_shutdown(void);
void fl_macro_label(wchar_t text[32]);
int fl_macro_dialog_message(MSG *message);
#endif
