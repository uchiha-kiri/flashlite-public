/* Deterministic PPAPI harness. No browser, Flash DLL, game or user profile. */
#include <windows.h>
#include <assert.h>
#include <math.h>
#include <stdio.h>
static ULONGLONG wall_ms=1000;
static BOOL WINAPI test_qpc(LARGE_INTEGER *out){out->QuadPart=wall_ms*1000;return TRUE;}
static BOOL WINAPI test_frequency(LARGE_INTEGER *out){out->QuadPart=1000000;return TRUE;}
static ULONGLONG WINAPI test_ticks(void){return wall_ms;}
#define QueryPerformanceCounter test_qpc
#define QueryPerformanceFrequency test_frequency
#define GetTickCount64 test_ticks
#include "../src/frame_rate.c"

static int32_t next_result=PP_OK_COMPLETIONPENDING;
static int bind_ok=1,called,seen_flags,call_delay_ms;static void *seen_data;
static struct PP_CompletionCallback pending_callback;
static PP_Bool fake_bind(PP_Instance id,PP_Resource device){(void)id;(void)device;return bind_ok;}
static int32_t fake_present(PP_Resource device,struct PP_CompletionCallback callback){
    (void)device;pending_callback=callback;seen_flags=callback.flags;seen_data=callback.user_data;wall_ms+=call_delay_ms;return next_result;
}
static void notified(void *data,int32_t result){assert(data==(void*)1234);assert(result==PP_OK||result==PP_ERROR_ABORTED);called++;}
static void finish(int32_t result){struct PP_CompletionCallback callback=pending_callback;callback.func(callback.user_data,result);}
static struct PP_CompletionCallback callback={notified,(void*)1234,PP_COMPLETIONCALLBACK_FLAG_NONE};
static const wchar_t key[]=L"000000000000000000000000000000f1";
static FLFrameReader reader;static FLFrameRate rate;
static void read_rate(void){fl_frames_read(&reader,key,GetCurrentProcessId(),GetCurrentProcessId(),&rate);}
static void advance(int ms){wall_ms+=ms;read_rate();}
int main(void){
    assert(fl_frames_child_start(key,GetCurrentProcessId()));
    struct PPB_Instance_1_0 raw_instance={fake_bind,NULL};
    struct PPB_Graphics2D_1_0 raw20={0};raw20.Flush=fake_present;
    struct PPB_Graphics2D_1_1 raw21={0};raw21.Flush=fake_present;
    struct PPB_Graphics2D_1_2 raw22={0};raw22.Flush=fake_present;
    struct PPB_Graphics3D_1_0 raw30={0};raw30.SwapBuffers=fake_present;
    const struct PPB_Instance_1_0 *inst=fl_frames_interface(PPB_INSTANCE_INTERFACE,&raw_instance);
    const struct PPB_Graphics2D_1_0 *g20=fl_frames_interface(PPB_GRAPHICS_2D_INTERFACE_1_0,&raw20);
    const struct PPB_Graphics2D_1_1 *g21=fl_frames_interface(PPB_GRAPHICS_2D_INTERFACE_1_1,&raw21);
    const struct PPB_Graphics2D_1_2 *g22=fl_frames_interface(PPB_GRAPHICS_2D_INTERFACE_1_2,&raw22);
    const struct PPB_Graphics3D_1_0 *g30=fl_frames_interface(PPB_GRAPHICS_3D_INTERFACE,&raw30);
    assert(fl_frames_interface("unknown",&raw30)==&raw30);assert(fl_frames_interface("unknown",NULL)==NULL);
    read_rate();assert(!rate.valid);
    fl_frames_instance(1,1);fl_frames_view(1,1280,720,1);assert(inst->BindGraphics(1,100));
    assert(g22->Flush(100,callback)==PP_OK_COMPLETIONPENDING);
    assert(child->frames==0);finish(PP_OK);assert(child->frames==1&&called==1);read_rate();assert(!rate.valid);
    for(int i=0;i<60;i++){g22->Flush(100,callback);finish(PP_OK);}
    advance(1000);assert(rate.valid&&fabs(rate.fps-60)<.001);
    /* Actual elapsed wall time, not an assumed timer interval or speed factor. */
    for(int i=0;i<30;i++){g21->Flush(100,callback);finish(PP_OK);}
    advance(1500);assert(rate.valid&&fabs(rate.fps-20)<.001);
    advance(1000);assert(rate.valid&&rate.fps==0);
    /* Errors are forwarded with the same callback flags but never count. */
    int before=called;g20->Flush(100,callback);finish(PP_ERROR_ABORTED);assert(called==before+1);
    next_result=PP_ERROR_INPROGRESS;assert(g22->Flush(100,callback)==PP_ERROR_INPROGRESS);assert(called==before+1);
    advance(1000);assert(rate.valid&&rate.fps==0);
    /* Optional synchronous success and blocking NULL callbacks are preserved. */
    next_result=PP_OK;struct PP_CompletionCallback optional=callback;optional.flags=PP_COMPLETIONCALLBACK_FLAG_OPTIONAL;
    g20->Flush(100,optional);assert(seen_flags==PP_COMPLETIONCALLBACK_FLAG_OPTIONAL&&called==before+1);
    struct PP_CompletionCallback blocking={NULL,(void*)5678,0};g21->Flush(100,blocking);assert(!pending_callback.func&&seen_data==(void*)5678);
    advance(1000);assert(rate.valid&&rate.fps==2);
    /* Offscreen/secondary surfaces must not multiply the game's FPS. */
    fl_frames_instance(2,1);fl_frames_view(2,100,100,1);inst->BindGraphics(2,200);
    next_result=PP_OK_COMPLETIONPENDING;before=called;g22->Flush(200,callback);assert(seen_data==callback.user_data);finish(PP_OK);
    g22->Flush(999,callback);assert(seen_data==callback.user_data);finish(PP_OK);assert(called==before+2);
    advance(1000);assert(rate.valid&&rate.fps==0);
    /* Old pending completion is forwarded, but excluded after rebinding. */
    g22->Flush(100,callback);struct PP_CompletionCallback old=pending_callback;
    inst->BindGraphics(1,101);old.func(old.user_data,PP_OK);assert(child->frames==0);read_rate();assert(!rate.valid);
    g30->SwapBuffers(101,callback);finish(PP_OK);read_rate();advance(1000);assert(rate.valid&&rate.mode==3&&rate.fps==0);
    for(int i=0;i<120;i++){g30->SwapBuffers(101,callback);finish(PP_OK);}
    advance(1000);assert(rate.valid&&fabs(rate.fps-120)<.001);
    /* Becoming invisible clears the old result; the new visible target warms up. */
    fl_frames_view(1,1280,720,0);read_rate();assert(!rate.valid&&primary==2);
    g22->Flush(200,callback);finish(PP_OK);read_rate();advance(1000);assert(rate.valid);
    advance(5000);assert(!rate.valid);advance(1000);assert(rate.valid&&rate.fps==0);
    /* A failed bind leaves the valid surface and callback chain untouched. */
    bind_ok=0;assert(!inst->BindGraphics(2,333));assert(primary_device==200);bind_ok=1;
    /* Destroy/recreate cannot count a stale callback against a new instance. */
    g22->Flush(200,callback);old=pending_callback;fl_frames_instance(2,0);before=called;
    fl_frames_instance(3,1);fl_frames_view(3,1280,720,1);inst->BindGraphics(3,300);
    g22->Flush(300,callback);old.func(old.user_data,PP_OK);assert(called==before);finish(PP_OK);assert(child->frames==1);
    /* Seqlock is bounded on a crashed writer; mapping is opened READ ONLY. */
    InterlockedIncrement(&child->sequence);read_rate();assert(!rate.valid);InterlockedIncrement(&child->sequence);
    /* A different account/process must never retain the previous readout. */
    fl_frames_read(&reader,key,GetCurrentProcessId(),0,&rate);assert(!rate.valid&&!reader.shared);
    read_rate();advance(1000);assert(rate.valid);
    /* Real-clock phase durations, slow-frame histogram, and hung callback age. */
    inst->BindGraphics(3,301);wall_ms=100000;call_delay_ms=2;next_result=PP_OK_COMPLETIONPENDING;
    g30->SwapBuffers(301,callback);wall_ms+=2;finish(PP_OK); /* total wait 4 ms */
    wall_ms+=6;g30->SwapBuffers(301,callback);wall_ms+=12;finish(PP_OK); /* wait 14 ms, interval 20 ms */
    assert(child->totals.phase[FL_FRAME_GAP].count==1&&child->totals.phase[FL_FRAME_GAP].total_us==6000);
    assert(child->totals.phase[FL_FRAME_WAIT].count==2&&child->totals.phase[FL_FRAME_WAIT].total_us==18000);
    assert(child->totals.phase[FL_FRAME_API].total_us==4000);
    assert(child->totals.phase[FL_FRAME_INTERVAL].total_us==20000);
    FLFrameHistogram zero={0};FLFramePhase phase=fl_frame_hist_delta(&child->totals.phase[FL_FRAME_WAIT],&zero);
    assert(phase.samples==2&&fabs(phase.mean_ms-9)<.001&&phase.p95_upper_ms==16);
    fl_frame_hist_add(&zero,50000);fl_frame_hist_add(&zero,50001);fl_frame_hist_add(&zero,100000);fl_frame_hist_add(&zero,100001);
    FLFrameHistogram empty={0};phase=fl_frame_hist_delta(&zero,&empty);assert(phase.over_50ms==3&&phase.over_100ms==1);
    read_rate();g30->SwapBuffers(301,callback);advance(1000);assert(rate.valid&&rate.fps==0&&rate.pending==1&&rate.pending_ms>=1000);
    finish(PP_OK);advance(1000);assert(rate.valid&&rate.pending==0&&rate.phase[FL_FRAME_WAIT].over_100ms==1);
    next_result=PP_ERROR_INPROGRESS;g30->SwapBuffers(301,callback);g30->SwapBuffers(301,blocking);
    assert(child->totals.errors==2&&child->pending==0);
    fl_frames_input_hook();fl_frames_focus(3,1);fl_frames_key(3,VK_ESCAPE,1);fl_frames_key(3,'2',0);fl_frames_key(3,'A',1);fl_frames_key(999,'1',1);
    assert(child->keys.input_hook&&child->keys.focused&&child->keys.escape_down==1&&child->keys.skill_down==1&&child->keys.skill_handled==0);
    /* New resource clears timings and old pending completions cannot pollute it. */
    next_result=PP_OK_COMPLETIONPENDING;g30->SwapBuffers(301,callback);old=pending_callback;
    inst->BindGraphics(3,300);old.func(old.user_data,PP_OK);assert(child->frames==0&&child->totals.phase[FL_FRAME_WAIT].count==0&&child->pending==0);
    call_delay_ms=0;
    /* Missing callbacks cannot allocate forever or interrupt Flash. */
    for(int i=0;i<PENDING+1;i++)g22->Flush(300,callback);
    assert(child->lost);read_rate();assert(!rate.valid);fl_frames_instance(3,0);
    for(int i=0;i<PENDING;i++)assert(!completions[i].ticket);
    fl_frames_reader_close(&reader);fl_frames_child_stop();
    puts("PASS: FPS, phase timings, pending age, percentiles, callbacks/errors, visibility, rebind, shortcut counts, bounded storage");return 0;
}
