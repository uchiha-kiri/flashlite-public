#ifndef FLASHLITE_SPEED_H
#define FLASHLITE_SPEED_H
#include <windows.h>
enum {FL_SPEED_COUNT=5};
extern const double fl_speed_presets[FL_SPEED_COUNT];
int speed_create(const wchar_t *session);
int speed_connect(const wchar_t *session);
void speed_close(void);
void speed_set(double factor);
double speed_get(void);
LONGLONG speed_virtual_qpc(void);
int speed_patch_module(HMODULE module);
void speed_start_plugin_worker(void);
int speed_plugin_status(DWORD *pid, LONG *hooks);
int speed_self_test(const wchar_t *fixture, const wchar_t *report);
#endif
