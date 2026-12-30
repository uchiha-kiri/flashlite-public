#ifndef FLASHLITE_SHORTCUTS_H
#define FLASHLITE_SHORTCUTS_H
#include <windows.h>
enum {FL_SHORTCUT_NONE,FL_SHORTCUT_BOSS,FL_SHORTCUT_NEXT};
void fl_shortcuts_init(HWND owner,const wchar_t *settings);
void fl_shortcuts_poll(int cycle_allowed);
int fl_shortcuts_action(WPARAM id,LPARAM keys);
int fl_shortcuts_problem(void);
int fl_shortcuts_auto_blur(void);
void fl_shortcuts_dialog(void);
void fl_shortcuts_shutdown(void);
#endif
