/* Exercise the actual sampling implementation against this disposable process.
   No browser, player, user profile, or live game is opened. */
#include "../src/diagnostics.c"
#include <assert.h>
void fl_gc_snapshot(FLGCStatus *out){ZeroMemory(out,sizeof(*out));}
void fl_memory_policy_snapshot(FLMemoryPolicyStatus *out){ZeroMemory(out,sizeof(*out));}
int fl_memory_policy_read(const wchar_t *path){(void)path;return 2048;}
int fl_gc_enabled(const wchar_t *path){(void)path;return 0;}
int fl_gc_save(const wchar_t *path,int enabled){(void)path;(void)enabled;return 0;}
void fl_modern_window(HWND window){(void)window;}
int main(void){
    process=OpenProcess(PROCESS_QUERY_INFORMATION|PROCESS_VM_READ|SYNCHRONIZE,FALSE,GetCurrentProcessId());assert(process);
    observed_pid=GetCurrentProcessId();assert(sample_memory());assert(virtual_scan_complete&&virtual_sampled_at);
    ULONGLONG scan=virtual_attempt_at,before=private_bytes,stamp=sampled_at;
    void *allocation=VirtualAlloc(NULL,32*1024*1024,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);assert(allocation);
    Sleep(20);assert(sample_memory());assert(virtual_attempt_at==scan&&sampled_at>stamp);assert(private_bytes>before+24*MIB);
    virtual_attempt_at=GetTickCount64()-16000;fl_diagnostics_background(1);ULONGLONG old=virtual_attempt_at;
    assert(sample_memory());assert(virtual_attempt_at==old); /* hidden account waits 30 s */
    fl_diagnostics_background(0);assert(sample_memory());assert(virtual_attempt_at>old); /* foreground catches up at 15 s */
    virtual_attempt_at=GetTickCount64()-31000;fl_diagnostics_background(1);old=virtual_attempt_at;
    assert(sample_memory());assert(virtual_attempt_at>old);
    memory_pressure=1;virtual_attempt_at=GetTickCount64()-1100;old=virtual_attempt_at;
    assert(sample_memory());assert(virtual_attempt_at>old);memory_pressure=0;
    FLMemoryStatus snapshot;fl_diagnostics_snapshot(&snapshot);assert(snapshot.valid&&snapshot.virtual_sampled_at==virtual_sampled_at);
    ended=1;fl_diagnostics_snapshot(&snapshot);assert(!snapshot.valid);ended=0;
    /* Compare repeated counter-only sampling with the former every-poll walk. */
    LARGE_INTEGER a,b,c,freq;QueryPerformanceFrequency(&freq);QueryPerformanceCounter(&a);
    for(int i=0;i<50;i++){virtual_attempt_at=0;assert(sample_memory());}
    QueryPerformanceCounter(&b);for(int i=0;i<50;i++)assert(sample_memory());QueryPerformanceCounter(&c);
    printf("{\"live_memory_updates\":true,\"scan_cadence\":true,\"pressure_rescan\":true,\"exit_invalidates\":true,\"full_walk_50_ms\":%.3f,\"counters_only_50_ms\":%.3f,\"passed\":true}\n",
        (b.QuadPart-a.QuadPart)*1000.0/freq.QuadPart,(c.QuadPart-b.QuadPart)*1000.0/freq.QuadPart);
    VirtualFree(allocation,0,MEM_RELEASE);CloseHandle(process);return 0;
}
