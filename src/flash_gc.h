#ifndef FLASHLITE_FLASH_GC_H
#define FLASHLITE_FLASH_GC_H
#include <windows.h>
enum {FL_GC_OFF,FL_GC_CONNECTING,FL_GC_READY,FL_GC_FAILED,FL_GC_UNSUPPORTED};
enum {FL_GC_UNAVAILABLE,FL_GC_QUEUED,FL_GC_COOLDOWN};
typedef struct {
    LONG state,clients,completed,sent,error;
    LONG collections,collections_before,parser_errors,replies,rejections,request_id;
    ULONGLONG used_bytes,total_bytes,used_tick,total_tick;
} FLGCStatus;
int fl_gc_enabled(const wchar_t *profile);
int fl_gc_save(const wchar_t *profile,int enabled);
void fl_gc_start(const wchar_t *profile,const wchar_t *plugin);
int fl_gc_request(void);
void fl_gc_snapshot(FLGCStatus *out);
void fl_gc_stop(void);
unsigned fl_gc_packet(unsigned char *out,unsigned capacity,unsigned request_id);
#endif
