#define UNICODE
#define _UNICODE
#include "frame_rate.h"
#include <string.h>
#include <stdio.h>
#include <wchar.h>
#include "ppapi/c/ppb_instance.h"
#include "ppapi/c/ppb_graphics_2d.h"
#include "ppapi/c/ppb_graphics_3d.h"
#include "ppapi/c/pp_errors.h"

/* Only the largest visible, bound Flash surface is counted. Unbound Stage3D
   surfaces, other SWFs, failed submissions and other accounts are excluded.
   A successful completion is a delivered frame, not a monitor scan-out or
   proof that its pixels differ. No draw, clock, callback flags or thread change. */
typedef struct {
    DWORD magic,owner,pid;volatile LONG sequence;
    LONG generation,mode,active,lost;
    ULONGLONG frames;
    LONGLONG frequency,last_completion,pending_since;
    LONG pending;FLFrameTotals totals;FLFrameKeys keys;
} SharedFrames;
typedef struct {PP_Instance id;PP_Resource device;int width,height,visible;} Surface;
typedef struct {
    uintptr_t ticket;PP_Instance instance;PP_Resource device;LONG generation;
    struct PP_CompletionCallback original;
    LONGLONG submitted,previous_completion;
} Completion;
enum {SURFACES=64,PENDING=256};
static HANDLE child_mapping;static SharedFrames *child;
static SRWLOCK frames_lock=SRWLOCK_INIT,interfaces_lock=SRWLOCK_INIT;
static Surface surfaces[SURFACES];static PP_Instance primary;static PP_Resource primary_device;
static Completion completions[PENDING];static uintptr_t next_ticket=1;
static struct PPB_Instance_1_0 instance_original,instance_wrapper;
static struct PPB_Graphics2D_1_0 g20_original,g20_wrapper;
static struct PPB_Graphics2D_1_1 g21_original,g21_wrapper;
static struct PPB_Graphics2D_1_2 g22_original,g22_wrapper;
static struct PPB_Graphics3D_1_0 g30_original,g30_wrapper;
static int instance_ready,g20_ready,g21_ready,g22_ready,g30_ready;

static void mapping_name(wchar_t name[160],const wchar_t *key,DWORD pid){
    _snwprintf(name,159,L"Local\\FlashLiteFrames2-%ls-%lu",key,pid);name[159]=0;
}
static LONGLONG frame_now(void){LARGE_INTEGER t;return QueryPerformanceCounter(&t)?t.QuadPart:0;}
static void duration(FLFrameHistogram *h,LONGLONG start,LONGLONG end){
    if(child->frequency>0&&start>0&&end>=start)fl_frame_hist_add(h,(uint64_t)((end-start)*1000000.0/child->frequency));
}
static void write_begin(void){InterlockedIncrement(&child->sequence);MemoryBarrier();}
static void write_end(void){MemoryBarrier();InterlockedIncrement(&child->sequence);}
static Surface *surface(PP_Instance id,int create){
    Surface *empty=NULL;
    for(int i=0;i<SURFACES;i++){if(surfaces[i].id==id)return &surfaces[i];if(!surfaces[i].id&&!empty)empty=&surfaces[i];}
    if(create&&empty){empty->id=id;return empty;}return NULL;
}
/* Called under frames_lock. A new target starts a new measurement epoch. */
static void select_surface(void){
    Surface *best=NULL;int64_t area=0;
    for(int i=0;i<SURFACES;i++){
        Surface *s=&surfaces[i];int64_t size=(int64_t)s->width*s->height;
        if(s->id&&s->device&&s->visible&&size>0&&(size>area||(size==area&&s->id==primary))){best=s;area=size;}
    }
    PP_Instance id=best?best->id:0;PP_Resource device=best?best->device:0;
    if(primary!=id||primary_device!=device){
        primary=id;primary_device=device;write_begin();
        child->generation++;child->active=id!=0;child->frames=0;child->mode=0;child->lost=0;
        memset(&child->totals,0,sizeof(child->totals));child->last_completion=child->pending_since=child->pending=0;write_end();
    }
}
int fl_frames_child_start(const wchar_t *key,DWORD owner){
    if(!key||wcslen(key)!=32||!owner||child)return 0;
    wchar_t name[160];mapping_name(name,key,GetCurrentProcessId());
    child_mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(SharedFrames),name);
    if(!child_mapping)return 0;
    if(GetLastError()==ERROR_ALREADY_EXISTS){CloseHandle(child_mapping);child_mapping=NULL;return 0;}
    child=MapViewOfFile(child_mapping,FILE_MAP_ALL_ACCESS,0,0,sizeof(*child));
    if(!child){CloseHandle(child_mapping);child_mapping=NULL;return 0;}
    child->owner=owner;child->pid=GetCurrentProcessId();child->generation=1;
    LARGE_INTEGER frequency;if(QueryPerformanceFrequency(&frequency))child->frequency=frequency.QuadPart;
    MemoryBarrier();InterlockedExchange((LONG*)&child->magic,0x464c4632);return 1;
}
void fl_frames_input_hook(void){if(child){AcquireSRWLockExclusive(&frames_lock);write_begin();child->keys.input_hook=1;write_end();ReleaseSRWLockExclusive(&frames_lock);}}
void fl_frames_focus(int32_t instance,int focused){
    if(!child)return;AcquireSRWLockExclusive(&frames_lock);
    if(instance==primary){write_begin();child->keys.focused=!!focused;child->keys.focus_changes++;write_end();}
    ReleaseSRWLockExclusive(&frames_lock);
}
void fl_frames_key(int32_t instance,int key,int handled){
    if(!child||(key!=VK_ESCAPE&&(key<'1'||key>'4')))return;AcquireSRWLockExclusive(&frames_lock);
    if(instance==primary){write_begin();
        if(key==VK_ESCAPE){child->keys.escape_down++;if(handled)child->keys.escape_handled++;}
        else {child->keys.skill_down++;if(handled)child->keys.skill_handled++;}write_end();}
    ReleaseSRWLockExclusive(&frames_lock);
}
void fl_frames_child_stop(void){
    /* Called only after cef_execute_process has returned, with no callbacks. */
    if(child){UnmapViewOfFile(child);child=NULL;}
    if(child_mapping){CloseHandle(child_mapping);child_mapping=NULL;}
}
void fl_frames_instance(int32_t id,int created){
    if(!child||!id)return;AcquireSRWLockExclusive(&frames_lock);
    Surface *s=surface(id,created);
    if(!created){
        if(s)memset(s,0,sizeof(*s));
        /* PPAPI suppresses pending flush callbacks when an instance is removed.
           Tickets also reject a late callback instead of reusing its context. */
        for(int i=0;i<PENDING;i++)if(completions[i].instance==id)completions[i].ticket=0;
    }
    select_surface();ReleaseSRWLockExclusive(&frames_lock);
}
void fl_frames_view(int32_t id,int width,int height,int visible){
    if(!child||!id)return;AcquireSRWLockExclusive(&frames_lock);Surface *s=surface(id,1);
    if(s){s->width=width>0?width:0;s->height=height>0?height:0;s->visible=!!visible;}
    select_surface();ReleaseSRWLockExclusive(&frames_lock);
}
static PP_Bool bind_graphics(PP_Instance id,PP_Resource device){
    PP_Bool result=instance_original.BindGraphics(id,device);
    if(result&&child){AcquireSRWLockExclusive(&frames_lock);Surface *s=surface(id,1);if(s)s->device=device;
        select_surface();ReleaseSRWLockExclusive(&frames_lock);}
    return result;
}
static void count_frame(PP_Resource device,LONG generation,int32_t result){
    if(result==PP_OK&&device==primary_device&&generation==child->generation&&primary){
        write_begin();child->frames++;write_end();
    }
}
/* Lock held. No timing/callback policy is changed; these are observations. */
static void finish_timing(PP_Resource device,LONG generation,int32_t result,LONGLONG submitted,LONGLONG previous,LONGLONG now,int pending){
    if(!child||device!=primary_device||generation!=child->generation||!primary)return;
    write_begin();
    if(pending&&child->pending>0){child->pending--;if(!child->pending)child->pending_since=0;}
    if(result==PP_OK){
        duration(&child->totals.phase[FL_FRAME_GAP],previous,submitted);
        duration(&child->totals.phase[FL_FRAME_WAIT],submitted,now);
        duration(&child->totals.phase[FL_FRAME_INTERVAL],child->last_completion,now);
        child->last_completion=now;
    }else child->totals.errors++;
    write_end();
}
static void complete(uintptr_t ticket,int32_t result,int forward){
    struct PP_CompletionCallback original={0};
    LONGLONG now=frame_now();
    AcquireSRWLockExclusive(&frames_lock);Completion *c=&completions[ticket%PENDING];
    if(c->ticket==ticket){
        original=c->original;c->ticket=0;
        if(child){count_frame(c->device,c->generation,result);finish_timing(c->device,c->generation,result,c->submitted,c->previous_completion,now,1);}
    }
    ReleaseSRWLockExclusive(&frames_lock);
    /* Free the slot before calling Flash: its callback may immediately submit
       another frame. Never hold our lock while running either Flash or CEF. */
    if(forward&&original.func)original.func(original.user_data,result);
}
static void frame_complete(void *data,int32_t result){complete((uintptr_t)data,result,1);}
typedef int32_t (*Present)(PP_Resource,struct PP_CompletionCallback);
static int32_t present(Present original,PP_Resource device,struct PP_CompletionCallback callback,int mode){
    uintptr_t ticket=0;LONG generation=0;int track=0;
    LONGLONG started=frame_now(),previous=0;
    AcquireSRWLockExclusive(&frames_lock);
    if(child&&primary&&device==primary_device){
        track=1;generation=child->generation;previous=child->last_completion;
        write_begin();child->totals.submissions++;write_end();
        if(child->mode!=mode){write_begin();child->mode=mode;write_end();}
        if(callback.func){
            for(int i=0;i<PENDING;i++){
                uintptr_t candidate=next_ticket++;if(!candidate)candidate=next_ticket++;
                Completion *c=&completions[candidate%PENDING];if(c->ticket)continue;
                c->ticket=ticket=candidate;c->instance=primary;c->device=device;c->generation=generation;c->original=callback;
                c->submitted=started;c->previous_completion=previous;
                write_begin();if(!child->pending)child->pending_since=started;child->pending++;write_end();break;
            }
            if(!ticket){write_begin();child->lost=1;write_end();}
        }
    }
    ReleaseSRWLockExclusive(&frames_lock);
    struct PP_CompletionCallback wrapped=callback;
    if(ticket){wrapped.func=frame_complete;wrapped.user_data=(void*)ticket;}
    int32_t result=original(device,wrapped);
    LONGLONG returned=frame_now();
    if(track){AcquireSRWLockExclusive(&frames_lock);
        if(child&&generation==child->generation&&device==primary_device){write_begin();duration(&child->totals.phase[FL_FRAME_API],started,returned);write_end();}
        ReleaseSRWLockExclusive(&frames_lock);}
    if(ticket&&result!=PP_OK_COMPLETIONPENDING)complete(ticket,result,0);
    else if(track&&!callback.func&&result!=PP_OK_COMPLETIONPENDING){
        AcquireSRWLockExclusive(&frames_lock);if(child){count_frame(device,generation,result);finish_timing(device,generation,result,started,previous,returned,0);}ReleaseSRWLockExclusive(&frames_lock);
    }
    return result;
}
static int32_t flush20(PP_Resource r,struct PP_CompletionCallback c){return present(g20_original.Flush,r,c,2);}
static int32_t flush21(PP_Resource r,struct PP_CompletionCallback c){return present(g21_original.Flush,r,c,2);}
static int32_t flush22(PP_Resource r,struct PP_CompletionCallback c){return present(g22_original.Flush,r,c,2);}
static int32_t swap30(PP_Resource r,struct PP_CompletionCallback c){return present(g30_original.SwapBuffers,r,c,3);}
const void *fl_frames_interface(const char *name,const void *original){
    if(!original||!child)return original;const void *result=original;
    AcquireSRWLockExclusive(&interfaces_lock);
#define WRAP_INTERFACE(label,type,prefix,field,hook) \
    if(!strcmp(name,label)){if(!prefix##_ready){prefix##_original=*(const struct type*)original; \
        prefix##_wrapper=prefix##_original;prefix##_wrapper.field=hook;prefix##_ready=1;}result=&prefix##_wrapper;}
    WRAP_INTERFACE(PPB_INSTANCE_INTERFACE_1_0,PPB_Instance_1_0,instance,BindGraphics,bind_graphics)
    else WRAP_INTERFACE(PPB_GRAPHICS_2D_INTERFACE_1_0,PPB_Graphics2D_1_0,g20,Flush,flush20)
    else WRAP_INTERFACE(PPB_GRAPHICS_2D_INTERFACE_1_1,PPB_Graphics2D_1_1,g21,Flush,flush21)
    else WRAP_INTERFACE(PPB_GRAPHICS_2D_INTERFACE_1_2,PPB_Graphics2D_1_2,g22,Flush,flush22)
    else WRAP_INTERFACE(PPB_GRAPHICS_3D_INTERFACE_1_0,PPB_Graphics3D_1_0,g30,SwapBuffers,swap30)
#undef WRAP_INTERFACE
    ReleaseSRWLockExclusive(&interfaces_lock);return result;
}
void fl_frames_reader_close(FLFrameReader *r){
    if(r->shared)UnmapViewOfFile(r->shared);if(r->mapping)CloseHandle(r->mapping);if(r->process)CloseHandle(r->process);memset(r,0,sizeof(*r));
}
static int copy_sample(const SharedFrames *s,SharedFrames *out){
    /* Bounded retry: UI must never spin if the child dies during an update. */
    for(int i=0;i<4;i++){
        LONG before=s->sequence;if(before&1)continue;
        MemoryBarrier();memcpy(out,s,sizeof(*out));MemoryBarrier();
        LONG after=s->sequence;
        if(before==after&&!(after&1))return 1;
    }return 0;
}
void fl_frames_read(FLFrameReader *r,const wchar_t *key,DWORD owner,DWORD pid,FLFrameRate *out){
    memset(out,0,sizeof(*out));ULONGLONG tick=GetTickCount64();
    if(r->pid!=pid||r->owner!=owner)fl_frames_reader_close(r);
    if(!pid||!key||wcslen(key)!=32)return;
    if(!r->shared){
        if(tick<r->retry_at)return;r->pid=pid;r->owner=owner;
        wchar_t name[160];mapping_name(name,key,pid);
        r->process=OpenProcess(SYNCHRONIZE,FALSE,pid);r->mapping=OpenFileMappingW(FILE_MAP_READ,FALSE,name);
        if(r->mapping)r->shared=MapViewOfFile(r->mapping,FILE_MAP_READ,0,0,sizeof(SharedFrames));
        if(!r->shared||!r->process){fl_frames_reader_close(r);r->pid=pid;r->owner=owner;r->retry_at=tick+1000;return;}
    }
    if(WaitForSingleObject(r->process,0)!=WAIT_TIMEOUT){fl_frames_reader_close(r);return;}
    SharedFrames s;
    if(!copy_sample(r->shared,&s)||s.magic!=0x464c4632||s.owner!=owner||s.pid!=pid){r->previous_qpc=0;r->last.valid=0;return;}
    out->keys=s.keys;out->generation=s.generation;out->sampled_at=tick;
    if(!s.active||!s.mode||s.lost){r->previous_qpc=0;r->last.valid=0;return;}
    LARGE_INTEGER now,freq;QueryPerformanceCounter(&now);QueryPerformanceFrequency(&freq);
    if(!r->previous_qpc||r->generation!=s.generation||s.frames<r->previous_frames){
        r->generation=s.generation;r->previous_qpc=now.QuadPart;r->previous_frames=s.frames;r->previous_totals=s.totals;r->last.valid=0;return;
    }
    double elapsed=(double)(now.QuadPart-r->previous_qpc)/freq.QuadPart;
    if(elapsed>=1.0){
        /* After a long blocked UI/sleep, discard the stale average and warm up. */
        r->last.valid=elapsed<=3.0;r->last.fps=(s.frames-r->previous_frames)/elapsed;
        r->last.window_ms=elapsed*1000;r->last.generation=s.generation;r->last.keys=s.keys;
        r->last.pending=s.pending;r->last.pending_ms=s.pending_since&&s.frequency>0&&now.QuadPart>=s.pending_since?(now.QuadPart-s.pending_since)*1000.0/s.frequency:0;
        r->last.submissions=s.totals.submissions-r->previous_totals.submissions;r->last.errors=s.totals.errors-r->previous_totals.errors;
        for(int i=0;i<FL_FRAME_PHASES;i++)r->last.phase[i]=fl_frame_hist_delta(&s.totals.phase[i],&r->previous_totals.phase[i]);
        r->previous_totals=s.totals;
        r->last.mode=s.mode;r->last.sampled_at=tick;r->previous_frames=s.frames;r->previous_qpc=now.QuadPart;
    }
    *out=r->last;
}
