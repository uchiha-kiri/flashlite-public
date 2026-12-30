#define UNICODE
#define _UNICODE
#include "flash_input.h"
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <math.h>

/* Windows NPAPI ABI, independently declared subset. Reference:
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
typedef struct {uint16_t size,version;NewFn create;DestroyFn destroy;WindowFn window;void *unused[6];EventFn event;} PluginFunctions;
typedef int16_t (WINAPI *EntryFn)(PluginFunctions*);
typedef struct {volatile LONG id,scale;} InputRow;
typedef struct {DWORD magic;InputRow rows[32];} InputMap;
typedef struct Movie {Instance instance;int id;PluginWindow window;struct Movie *next;} Movie;
static HANDLE mapping;
static InputMap *state;
static FARPROC (WINAPI *original_getproc)(HMODULE,LPCSTR);
static EntryFn original_entry;
static NewFn original_new;
static DestroyFn original_destroy;
static WindowFn original_window;
static EventFn original_event;
static Movie *movies;
static ULONG_PTR *import_slot;
static wchar_t trace_path[MAX_PATH];
static int trace_count;

static Movie *find_movie(Instance instance){for(Movie *m=movies;m;m=m->next)if(m->instance==instance)return m;return NULL;}
static void drop_movie(Instance instance){
    Movie **p=&movies;while(*p){if((*p)->instance==instance){Movie *m=*p;*p=m->next;free(m);return;}p=&(*p)->next;}
}
static double read_scale(int id){
    if(state&&id>0)for(int i=0;i<32;i++)if(state->rows[i].id==id){
        LONG value=state->rows[i].scale;
        if(value>=62500&&value<=16000000)return value/1000000.0;
    }return 1;
}
static int16_t input_new(char *type,Instance instance,uint16_t mode,int16_t count,char **names,char **values,void *saved){
    int id=0,opaque=0;
    for(int i=0;i<count;i++)if(names[i]&&values[i]){
        if(!_stricmp(names[i],"flashlite-input-id")){char *end;long value=strtol(values[i],&end,10);if(value>0&&value<=0x3fffffff&&!*end)id=(int)value;}
        if(!_stricmp(names[i],"wmode")&&!_stricmp(values[i],"opaque"))opaque=1;
    }
    if(id>0&&opaque){Movie *m=calloc(1,sizeof(*m));if(m){m->instance=instance;m->id=id;m->next=movies;movies=m;}}
    int16_t result=original_new(type,instance,mode,count,names,values,saved);if(result)drop_movie(instance);return result;
}
static int16_t input_destroy(Instance instance,void **saved){int16_t result=original_destroy(instance,saved);drop_movie(instance);return result;}
static int16_t input_window(Instance instance,PluginWindow *window){Movie *m=find_movie(instance);if(m&&window)m->window=*window;return original_window(instance,window);}
static int16_t input_event(Instance instance,void *raw){
    Movie *m=find_movie(instance);PluginEvent *event=raw;
    if(m&&event&&m->window.type==2&&
       ((event->event>=WM_MOUSEMOVE&&event->event<=WM_MBUTTONDBLCLK)||
        (event->event>=WM_XBUTTONDOWN&&event->event<=WM_XBUTTONDBLCLK))){
        double scale=read_scale(m->id);PluginEvent copy=*event;
        int x=(int16_t)LOWORD(event->lparam),y=(int16_t)HIWORD(event->lparam);
        int nx=(int)lround(m->window.x+(x-m->window.x)/scale),ny=(int)lround(m->window.y+(y-m->window.y)/scale);
        if(nx<-32768)nx=-32768;if(nx>32767)nx=32767;if(ny<-32768)ny=-32768;if(ny>32767)ny=32767;
        copy.lparam=(uintptr_t)MAKELPARAM((short)nx,(short)ny);
        if(*trace_path&&event->event!=WM_MOUSEMOVE&&trace_count++<100){
            FILE *f=_wfopen(trace_path,L"ab");if(f){fprintf(f,"id=%d event=%u scale=%.6f origin=%d,%d input=%d,%d output=%d,%d\n",m->id,event->event,scale,m->window.x,m->window.y,x,y,nx,ny);fclose(f);}
        }
        return original_event(instance,&copy);
    }
    return original_event(instance,raw);
}
static int16_t WINAPI input_entry(PluginFunctions *f){
    int16_t result=original_entry(f);
    if(!result&&f&&f->size>=sizeof(*f)&&f->create&&f->destroy&&f->window&&f->event&&f->event!=input_event){
        original_new=f->create;original_destroy=f->destroy;original_window=f->window;original_event=f->event;
        f->create=input_new;f->destroy=input_destroy;f->window=input_window;f->event=input_event;
    }return result;
}
static FARPROC WINAPI input_getproc(HMODULE module,LPCSTR name){
    FARPROC found=original_getproc(module,name);
    if(found&&(uintptr_t)name>65535&&!strcmp(name,"NP_GetEntryPoints")){
        wchar_t path[MAX_PATH];if(GetModuleFileNameW(module,path,MAX_PATH)){
            wchar_t *file=wcsrchr(path,L'\\');file=file?file+1:path;
            if(!_wcsnicmp(file,L"NPSWF",5)){original_entry=(EntryFn)(void*)found;return (FARPROC)(void*)input_entry;}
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
            InterlockedExchange((LONG*)&slot->u1.Function,(LONG)(void*)input_getproc);
            VirtualProtect(&slot->u1.Function,sizeof(void*),protect,&ignored);return 1;
        }
    }return 0;
}
int fl_input_create(const wchar_t *session){
    wchar_t name[180];_snwprintf(name,179,L"Local\\FlashLiteInput-%ls",session);
    mapping=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(InputMap),name);
    if(!mapping)return 0;if(GetLastError()==ERROR_ALREADY_EXISTS){fl_input_close();return 0;}
    state=MapViewOfFile(mapping,FILE_MAP_ALL_ACCESS,0,0,sizeof(InputMap));if(!state){fl_input_close();return 0;}
    ZeroMemory(state,sizeof(*state));state->magic=0x464C4931;return 1;
}
void fl_input_scale(int id,double scale){
    if(!state||id<=0||!isfinite(scale)||scale<.0625||scale>16)return;
    int row=-1;for(int i=0;i<32;i++){if(state->rows[i].id==id){row=i;break;}if(!state->rows[i].id&&row<0)row=i;}
    if(row<0)return;InterlockedExchange(&state->rows[row].scale,(LONG)lround(scale*1000000));InterlockedExchange(&state->rows[row].id,id);
}
void fl_input_forget(int id){if(state)for(int i=0;i<32;i++)if(state->rows[i].id==id)InterlockedExchange(&state->rows[i].id,0);}
int fl_input_connect(const wchar_t *session,HMODULE cef,const wchar_t *trace){
    wchar_t name[180];_snwprintf(name,179,L"Local\\FlashLiteInput-%ls",session);
    mapping=OpenFileMappingW(FILE_MAP_READ,FALSE,name);if(!mapping)return 0;
    state=MapViewOfFile(mapping,FILE_MAP_READ,0,0,sizeof(InputMap));
    if(!state||state->magic!=0x464C4931){fl_input_close();return 0;}
    if(trace)lstrcpynW(trace_path,trace,MAX_PATH);
    if(!hook_cef(cef)){fl_input_close();return 0;}return 1;
}
void fl_input_close(void){
    if(import_slot){DWORD old,ignored;if(VirtualProtect(import_slot,sizeof(void*),PAGE_READWRITE,&old)){
        InterlockedCompareExchange((LONG*)import_slot,(LONG)(void*)original_getproc,(LONG)(void*)input_getproc);
        VirtualProtect(import_slot,sizeof(void*),old,&ignored);
    }import_slot=NULL;}
    while(movies)drop_movie(movies->instance);
    if(state){UnmapViewOfFile(state);state=NULL;}if(mapping){CloseHandle(mapping);mapping=NULL;}
}
