#ifndef FLASHLITE_DIAGNOSTICS_H
#define FLASHLITE_DIAGNOSTICS_H
#include <windows.h>
typedef struct {
    DWORD valid,pid,pressure,release_after_pressure;
    ULONGLONG sampled_at,total,free,largest,private_bytes,virtual_sampled_at;
} FLMemoryStatus;
void fl_diagnostics_background(int background);
void fl_diagnostics_snapshot(FLMemoryStatus *out);
void fl_diagnostics_start(const wchar_t *profile, const wchar_t *flash, const wchar_t *engine);
void fl_diagnostics_poll(DWORD pid, LONG hooks, double speed, int closing);
void fl_diagnostics_stop(void);
void fl_diagnostics_open(HWND owner,const wchar_t *profile,HWND account_window);
void fl_diagnostics_gc_request(int result);
ULONGLONG fl_diagnostics_gc_observation(void);
void fl_diagnostics_account_exit(const wchar_t *profile, DWORD pid, DWORD code, int expected);
void fl_diagnostics_window_event(const wchar_t *profile,DWORD pid,HWND window,DWORD event,DWORD event_time);
typedef enum {
    FL_DIAG_PAGE_CREATED, FL_DIAG_PAGE_CLOSED, FL_DIAG_MAIN_LOAD,
    FL_DIAG_RELOAD_REQUEST, FL_DIAG_BACK_REQUEST, FL_DIAG_FORWARD_REQUEST
} FLDiagnosticContentEvent;
void fl_diagnostics_content(FLDiagnosticContentEvent event,int browser_id,int detail);
void fl_diagnostics_display(int browser_id,int requested_percent,double actual_factor,UINT dpi,int width,int height);
#endif
