#ifndef FLASHLITE_FLASH_INPUT_H
#define FLASHLITE_FLASH_INPUT_H
#include <windows.h>
int fl_input_create(const wchar_t *session);
void fl_input_scale(int browser_id,double scale);
void fl_input_forget(int browser_id);
int fl_input_connect(const wchar_t *session,HMODULE cef,const wchar_t *trace);
void fl_input_close(void);
#endif
