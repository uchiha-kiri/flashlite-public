#ifndef FLASHLITE_FRAME_RATE_H
#define FLASHLITE_FRAME_RATE_H
#include <windows.h>
#include <stdint.h>
#include "frame_metrics.h"

/* Read-only UI measurement, in wall-clock seconds. Never use speed_virtual_qpc. */
/* Keyboard diagnostics are counts only, for Esc and 1..4 as two groups. */
typedef struct {ULONGLONG escape_down,skill_down,escape_handled,skill_handled,focus_changes;int focused,input_hook;} FLFrameKeys;
typedef struct {
    int valid,mode;double fps,window_ms,pending_ms;ULONGLONG sampled_at;
    LONG generation,pending;ULONGLONG submissions,errors;
    FLFramePhase phase[FL_FRAME_PHASES];FLFrameKeys keys;
} FLFrameRate;
typedef struct {
    HANDLE mapping,process;const void *shared;
    DWORD pid,owner;LONG generation;
    LONGLONG previous_qpc;ULONGLONG previous_frames,retry_at;
    FLFrameTotals previous_totals;
    FLFrameRate last;
} FLFrameReader;
int fl_frames_child_start(const wchar_t *key,DWORD owner);
void fl_frames_child_stop(void);
const void *fl_frames_interface(const char *name,const void *original);
void fl_frames_instance(int32_t instance,int created);
void fl_frames_view(int32_t instance,int width,int height,int visible);
void fl_frames_read(FLFrameReader *reader,const wchar_t *key,DWORD owner,DWORD pid,FLFrameRate *out);
void fl_frames_reader_close(FLFrameReader *reader);
void fl_frames_input_hook(void);
void fl_frames_focus(int32_t instance,int focused);
void fl_frames_key(int32_t instance,int key,int handled);
#endif
