#define UNICODE
#define _UNICODE
#include "flash_zoom.h"
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <math.h>

/* Native Flash content zoom bridge. No wmode change, CSS transform, paint
   interception, clock hook or mouse-coordinate remapping. NPNVCSSZoomFactor=23
   follows Firefox's NPAPI contract (double via GetValue and SetValue).
   https://github.com/mozilla/gecko-dev/blob/esr52/dom/plugins/base/npapi.h
   https://github.com/mozilla/gecko-dev/blob/esr52/dom/plugins/ipc/PluginInstanceChild.cpp
   Windows NPAPI ABI, independently declared subset. Reference:
   https://github.com/mozilla/npapi-sdk/blob/master/headers/npfunctions.h
   https://github.com/mozilla/npapi-sdk/blob/master/headers/npapi.h
   Export entry points are stdcall, NPP callbacks are cdecl. */
typedef void *Instance;
typedef struct {void *handle;int32_t x,y;uint32_t width,height;uint16_t clip[4];int type;} PluginWindow;
typedef struct {uint16_t event;uintptr_t wparam,lparam;} PluginEvent;
typedef int16_t (*NewFn)(char*,Instance,uint16_t,int16_t,char**,char**,void*);
typedef int16_t (*DestroyFn)(Instance,void**);
typedef int16_t (*WindowFn)(Instance,PluginWindow*);
typedef int16_t (*EventFn)(Instance,void*);
typedef struct {uint16_t size,version;NewFn create;DestroyFn destroy;WindowFn window;void *unused[6];EventFn event;void *urlnotify,*java,*getvalue;int16_t (*setvalue)(Instance,int,void*);} PluginFunctions;
typedef int16_t (WINAPI *EntryFn)(PluginFunctions*);
typedef struct {volatile LONG id,scale;} ZoomRow;
typedef struct {DWORD magic;ZoomRow rows[32];volatile LONG plugin_pid,live_movies,created,zoom_updates,zoom_errors,last_scale;} ZoomMap;
typedef struct Movie {Instance instance;int id;PluginWindow window;double applied;struct Movie *next;} Movie;
static HANDLE mapping;
static ZoomMap *state;
static FARPROC (WINAPI *original_getproc)(HMODULE,LPCSTR);
static EntryFn original_entry;
static NewFn original_new;
static DestroyFn original_destroy;
static WindowFn original_window;
static EventFn original_event;
static Movie *movies;
static ULONG_PTR *import_slot;
static wchar_t trace_path[MAX_PATH];


typedef struct {uint16_t size,version;void *slots[58];} BrowserFunctions;
typedef int16_t (WINAPI *InitFn)(BrowserFunctions*);
static InitFn real_init;
static BrowserFunctions browser_functions;
static int16_t (*real_getvalue)(Instance,int,void*);
static int16_t (*real_setvalue)(Instance,int,void*);
static void trace(const char *event,int key,double value){
 if(!*trace_path)return;FILE *f=_wfopen(trace_path,L"ab");if(f){fprintf(f,"%s %d %.6f\n",event,key,value);fclose(f);}
}
static Movie *find_movie(Instance instance){for(Movie *m=movies;m;m=m->next)if(m->instance==instance)return m;return NULL;}
static void drop_movie(Instance instance){
    Movie **p=&movies;while(*p){if((*p)->instance==instance){Movie *m=*p;*p=m->next;free(m);if(state)InterlockedDecrement(&state->live_movies);return;}p=&(*p)->next;}
}
static double read_scale(int id){
    if(state&&id>0)for(int i=0;i<32;i++)if(state->rows[i].id==id){
        LONG value=state->rows[i].scale;
        if(value>=62500&&value<=16000000)return value/1000000.0;
    }return 1;
}
static int16_t zoom_getvalue(Instance n,int key,void *out){
 if(key==23){Movie *m=find_movie(n);if(m&&out){*(double*)out=read_scale(m->id);return 0;}}
 return real_getvalue(n,key,out);
}
static int16_t WINAPI zoom_initialize(BrowserFunctions *f){
 if(!f||f->size>sizeof(browser_functions)||f->size<offsetof(BrowserFunctions,slots[17]))return real_init(f);
 memcpy(&browser_functions,f,f->size);real_getvalue=(void*)f->slots[16];
 if(!real_getvalue)return real_init(f);browser_functions.slots[16]=(void*)zoom_getvalue;return real_init(&browser_functions);
}
static void zoom_update(Movie *m){
 if(!m||!real_setvalue)return;double z=read_scale(m->id);
 if(z!=m->applied){m->applied=z;int e=real_setvalue(m->instance,23,&z);trace("zoom_set",e,z);
    if(state){InterlockedIncrement(&state->zoom_updates);if(e)InterlockedIncrement(&state->zoom_errors);InterlockedExchange(&state->last_scale,(LONG)lround(z*1000000));}}
}
static int16_t zoom_new(char *type,Instance instance,uint16_t mode,int16_t count,char **names,char **values,void *saved){
    int id=0,direct=0;
    for(int i=0;i<count;i++)if(names[i]&&values[i]){
        if(!_stricmp(names[i],"flashlite-zoom-id")){char *end;long value=strtol(values[i],&end,10);if(value>0&&value<=0x3fffffff&&!*end)id=(int)value;}
        if(!_stricmp(names[i],"wmode")&&!_stricmp(values[i],"direct"))direct=1;
    }
    if(id>0&&direct){Movie *m=calloc(1,sizeof(*m));if(m){m->instance=instance;m->id=id;m->next=movies;movies=m;if(state){InterlockedIncrement(&state->live_movies);InterlockedIncrement(&state->created);}}}
    int16_t result=original_new(type,instance,mode,count,names,values,saved);if(result)drop_movie(instance);return result;
}
static int16_t zoom_destroy(Instance instance,void **saved){int16_t result=original_destroy(instance,saved);drop_movie(instance);return result;}
static int16_t zoom_window(Instance instance,PluginWindow *window){Movie *m=find_movie(instance);if(m&&window)m->window=*window;zoom_update(m);return original_window(instance,window);}
static int16_t zoom_event(Instance instance,void *raw){
    Movie *m=find_movie(instance);PluginEvent *event=raw;
    (void)event;zoom_update(m);
    return original_event(instance,raw);
}
static int16_t WINAPI zoom_entry(PluginFunctions *f){
    int16_t result=original_entry(f);
    if(!result&&f&&f->size>=sizeof(*f)&&f->create&&f->destroy&&f->window&&f->event&&f->event!=zoom_event&&f->setvalue){
        real_setvalue=f->setvalue;original_new=f->create;original_destroy=f->destroy;original_window=f->window;original_event=f->event;
        f->create=zoom_new;f->destroy=zoom_destroy;f->window=zoom_window;f->event=zoom_event;
    }return result;
}
static FARPROC WINAPI zoom_getproc(HMODULE module,LPCSTR name){
    FARPROC found=original_getproc(module,name);
    if(found&&(uintptr_t)name>65535&&(!strcmp(name,"NP_GetEntryPoints")||!strcmp(name,"NP_Initialize"))){
        wchar_t path[MAX_PATH];if(GetModuleFileNameW(module,path,MAX_PATH)){
            wchar_t *file=wcsrchr(path,L'\\');file=file?file+1:path;
            if(!_wcsnicmp(file,L"NPSWF",5)){if(!strcmp(name,"NP_Initialize")){real_init=(void*)found;return (void*)zoom_initialize;}original_entry=(EntryFn)(void*)found;return (FARPROC)(void*)zoom_entry;}
        }
    }return found;
}
static int hook_cef(HMODULE module){
    BYTE *base=(BYTE*)module;IMAGE_DOS_HEADER *dos=(void*)base;if(!module||dos->e_magic!=IMAGE_DOS_SIGNATURE)return 0;
    IMAGE_NT_HEADERS *nt=(void*)(base+dos->e_lfanew);if(nt->Signature!=IMAGE_NT_SIGNATURE)return 0;
    DWORD rva=nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT].VirtualAddress;if(!rva)return 0;
    for(IMAGE_IMPORT_DESCRIPTOR *d=(void*)(base+rva);d->Name;d++){
        if(!d->OriginalFirstThunk)continue;
        IMAGE_THUNK_DATA *n=(void*)(base+d->OriginalFirstThunk),*slot=(void*)(base+d->FirstThunk);
        for(;n->u1.AddressOfData;n++,slot++)if(!IMAGE_SNAP_BY_ORDINAL(n->u1.Ordinal)){
            IMAGE_IMPORT_BY_NAME *named=(void*)(base+n->u1.AddressOfData);
            if(strcmp((char*)named->Name,"GetProcAddress"))continue;
            DWORD protect,ignored;if(!VirtualProtect(&slot->u1.Function,sizeof(void*),PAGE_READWRITE,&protect))return 0;
            original_getproc=(void*)slot->u1.Function;
            import_slot=&slot->u1.Function;
            InterlockedExchange((LONG*)&slot->u1.Function,(LONG)(void*)zoom_getproc);
            VirtualProtect(&slot->u1.Function,sizeof(void*),protect,&ignored);return 1;
        }
    }return 0;
}
int fl_flash_zoom_create(const wchar_t *session){
    wchar_t name[180];_snwprintf(name,179,L"Local\\FlashLiteNativeZoom-%ls",session);
    mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(ZoomMap),name);
    if(!mapping)return 0;if(GetLastError()==ERROR_ALREADY_EXISTS){fl_flash_zoom_close();return 0;}
    state=MapViewOfFile(mapping,FILE_MAP_ALL_ACCESS,0,0,sizeof(ZoomMap));if(!state){fl_flash_zoom_close();return 0;}
    ZeroMemory(state,sizeof(*state));state->magic=0x464C5A32;return 1;
}
void fl_flash_zoom_scale(int id,double scale){
    if(!state||id<=0||!isfinite(scale)||scale<.0625||scale>16)return;
    int row=-1;for(int i=0;i<32;i++){if(state->rows[i].id==id){row=i;break;}if(!state->rows[i].id&&row<0)row=i;}
    if(row<0)return;InterlockedExchange(&state->rows[row].scale,(LONG)lround(scale*1000000));InterlockedExchange(&state->rows[row].id,id);
}
void fl_flash_zoom_forget(int id){if(state)for(int i=0;i<32;i++)if(state->rows[i].id==id)InterlockedExchange(&state->rows[i].id,0);}
int fl_flash_zoom_connect(const wchar_t *session,HMODULE cef,const wchar_t *trace){
    wchar_t name[180];_snwprintf(name,179,L"Local\\FlashLiteNativeZoom-%ls",session);
    mapping=OpenFileMappingW(FILE_MAP_ALL_ACCESS,FALSE,name);if(!mapping)return 0;
    state=MapViewOfFile(mapping,FILE_MAP_ALL_ACCESS,0,0,sizeof(ZoomMap));
    if(!state||state->magic!=0x464C5A32){fl_flash_zoom_close();return 0;}
    if(trace)lstrcpynW(trace_path,trace,MAX_PATH);
    if(!hook_cef(cef)){fl_flash_zoom_close();return 0;}
    state->live_movies=state->created=state->zoom_updates=state->zoom_errors=state->last_scale=0;
    InterlockedExchange(&state->plugin_pid,GetCurrentProcessId());return 1;
}
void fl_flash_zoom_stats(FLZoomStats *out){
    ZeroMemory(out,sizeof(*out));if(!state)return;
    out->pid=state->plugin_pid;out->live_movies=state->live_movies;out->created=state->created;
    out->zoom_updates=state->zoom_updates;out->zoom_errors=state->zoom_errors;out->last_scale=state->last_scale/1000000.0;
}
void fl_flash_zoom_close(void){
    if(import_slot){DWORD old,ignored;if(VirtualProtect(import_slot,sizeof(void*),PAGE_READWRITE,&old)){
        InterlockedCompareExchange((LONG*)import_slot,(LONG)(void*)original_getproc,(LONG)(void*)zoom_getproc);
        VirtualProtect(import_slot,sizeof(void*),old,&ignored);
    }import_slot=NULL;}
    while(movies)drop_movie(movies->instance);
    if(state){UnmapViewOfFile(state);state=NULL;}if(mapping){CloseHandle(mapping);mapping=NULL;}
}
