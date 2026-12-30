#ifndef FLASHLITE_FLASH_ZOOM_H
#define FLASHLITE_FLASH_ZOOM_H
#include <windows.h>
typedef struct {DWORD pid,live_movies,created,zoom_updates,zoom_errors;double last_scale;} FLZoomStats;
void fl_flash_zoom_stats(FLZoomStats *out);
int fl_flash_zoom_create(const wchar_t *session);
void fl_flash_zoom_scale(int browser_id,double scale);
void fl_flash_zoom_forget(int browser_id);
int fl_flash_zoom_connect(const wchar_t *session,HMODULE cef,const wchar_t *trace);
void fl_flash_zoom_close(void);
#endif
