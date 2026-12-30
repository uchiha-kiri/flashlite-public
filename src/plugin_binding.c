#define UNICODE
#define _UNICODE
#include "plugin_binding.h"
#include "speed.h"
#include "memory_policy.h"
#include "frame_rate.h"
#include <objbase.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include "ppapi/c/ppp_instance.h"
#include "ppapi/c/ppp_input_event.h"
#include "ppapi/c/ppb_input_event.h"
#include "ppapi/c/ppb_core.h"
#include "ppapi/c/ppb_view.h"
#include "ppapi/c/ppb_var.h"
#include "ppapi/c/ppb_url_loader.h"
#include "ppapi/c/ppb_url_request_info.h"
#include "ppapi/c/trusted/ppb_url_loader_trusted.h"

/* Each PPAPI instance makes one local, intercepted request through its own
   BrowserContext. That context, not child-launch order or URL heuristics,
   determines ownership. Nothing is sent to an external server. */
typedef struct {DWORD magic,owner,pid;volatile LONG ready;wchar_t session[80];} Binding;
static wchar_t engine_key[40];static DWORD owner_pid;
static HANDLE binding_map,binding_worker;static Binding *binding;static volatile LONG stopping;
static FARPROC (WINAPI *real_get_proc)(HMODULE,LPCSTR);
typedef const void *(*GetInterface)(const char *);
static GetInterface browser_interface,plugin_interface;
static int32_t (*plugin_initialize)(PP_Module,GetInterface);
static struct PPP_Instance_1_1 original11,wrapper11;
static struct PPP_Instance_1_0 original10,wrapper10;
static int wrapped11,wrapped10;
static struct PPP_InputEvent_0_1 original_input,wrapper_input;static int wrapped_input;
static const struct PPB_InputEvent_1_0 *input_api;
static const struct PPB_KeyboardInputEvent_1_0 *key_api;
static void map_name(wchar_t name[160],DWORD pid){_snwprintf(name,159,L"Local\\FlashLiteSharedBind-%ls-%lu",engine_key,pid);}
void fl_binding_host_init(void){
    GUID id;CoCreateGuid(&id);const unsigned char *bytes=(const unsigned char*)&id;
    for(int i=0;i<16;i++)swprintf(engine_key+i*2,3,L"%02x",bytes[i]);owner_pid=GetCurrentProcessId();
}
const wchar_t *fl_binding_key(void){return engine_key;}
static const wchar_t binding_prefix[]=L"https://flashlite.invalid/__bind/";
int fl_binding_url(const wchar_t *url){return url&&!wcsncmp(url,binding_prefix,wcslen(binding_prefix));}
int fl_binding_accept(const wchar_t *url,const wchar_t *session,DWORD *pid){
    if(!fl_binding_url(url)||!*engine_key)return 0;
    const wchar_t *value=url+wcslen(binding_prefix);if(wcslen(value)<34||wcsncmp(value,engine_key,32)||value[32]!=L'/')return 0;
    wchar_t *end;unsigned long parsed=wcstoul(value+33,&end,10);if(!parsed||*end)return 0;
    HANDLE process=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION|SYNCHRONIZE,FALSE,parsed);if(!process)return 0;
    wchar_t child[MAX_PATH],own[MAX_PATH];DWORD length=MAX_PATH;GetModuleFileNameW(NULL,own,MAX_PATH);
    int valid=WaitForSingleObject(process,0)==WAIT_TIMEOUT&&QueryFullProcessImageNameW(process,0,child,&length)&&!_wcsicmp(child,own);CloseHandle(process);
    if(!valid)return 0;
    wchar_t name[160];map_name(name,parsed);HANDLE handle=OpenFileMappingW(FILE_MAP_ALL_ACCESS,FALSE,name);if(!handle)return 0;
    Binding *data=MapViewOfFile(handle,FILE_MAP_ALL_ACCESS,0,0,sizeof(*data));valid=0;
    if(data&&data->magic==0x464c4231&&data->owner==GetCurrentProcessId()&&data->pid==parsed){
        if(!InterlockedCompareExchange(&data->ready,0,0)){lstrcpynW(data->session,session,80);MemoryBarrier();InterlockedExchange(&data->ready,1);valid=1;}
        else valid=!wcscmp(data->session,session);
    }
    if(data)UnmapViewOfFile(data);CloseHandle(handle);if(valid&&pid)*pid=parsed;return valid;
}
typedef struct {PP_Instance instance;PP_Resource loader,request;} BindRequest;
static void finish_request(void *context,int32_t result){
    (void)result;BindRequest *request=context;const struct PPB_Core_1_0 *core=browser_interface(PPB_CORE_INTERFACE);
    const struct PPB_URLLoader_1_0 *loader=browser_interface(PPB_URLLOADER_INTERFACE);
    if(request->loader){loader->Close(request->loader);core->ReleaseResource(request->loader);}
    if(request->request)core->ReleaseResource(request->request);free(request);
}
static void begin_request(void *context,int32_t result){
    (void)result;BindRequest *request=context;
    const struct PPB_Core_1_0 *core=browser_interface(PPB_CORE_INTERFACE);
    const struct PPB_Var_1_2 *vars=browser_interface(PPB_VAR_INTERFACE);
    const struct PPB_URLLoader_1_0 *loader=browser_interface(PPB_URLLOADER_INTERFACE);
    const struct PPB_URLRequestInfo_1_0 *info=browser_interface(PPB_URLREQUESTINFO_INTERFACE);
    const struct PPB_URLLoaderTrusted_0_3 *trusted=browser_interface(PPB_URLLOADERTRUSTED_INTERFACE);
    if(!core||!vars||!loader||!info||!trusted){free(request);return;}
    request->loader=loader->Create(request->instance);request->request=info->Create(request->instance);
    if(!request->loader||!request->request){finish_request(request,-1);return;}
    char url[160],key[40];WideCharToMultiByte(CP_UTF8,0,engine_key,-1,key,40,NULL,NULL);
    snprintf(url,sizeof(url),"https://flashlite.invalid/__bind/%s/%lu",key,GetCurrentProcessId());
    struct PP_Var target=vars->VarFromUtf8(url,(uint32_t)strlen(url));
    int valid=info->SetProperty(request->request,PP_URLREQUESTPROPERTY_URL,target);vars->Release(target);
    if(!valid){finish_request(request,-1);return;}
    trusted->GrantUniversalAccess(request->loader);
    struct PP_CompletionCallback callback={finish_request,request,0};
    int32_t opened=loader->Open(request->loader,request->request,callback);
    if(opened!=-1)finish_request(request,opened); /* PP_OK_COMPLETIONPENDING == -1 */
}
static void request_binding(PP_Instance instance){
    if(!binding||InterlockedCompareExchange(&binding->ready,0,0)||!browser_interface)return;
    const struct PPB_Core_1_0 *core=browser_interface(PPB_CORE_INTERFACE);if(!core)return;
    BindRequest *request=calloc(1,sizeof(*request));if(!request)return;request->instance=instance;
    struct PP_CompletionCallback callback={begin_request,request,0};core->CallOnMainThread(0,callback,0);
}
static PP_Bool create11(PP_Instance instance,uint32_t argc,const char *argn[],const char *argv[]){
    fl_frames_instance(instance,1);PP_Bool result=original11.DidCreate(instance,argc,argn,argv);
    if(result)request_binding(instance);else fl_frames_instance(instance,0);return result;
}
static PP_Bool create10(PP_Instance instance,uint32_t argc,const char *argn[],const char *argv[]){
    fl_frames_instance(instance,1);PP_Bool result=original10.DidCreate(instance,argc,argn,argv);
    if(result)request_binding(instance);else fl_frames_instance(instance,0);return result;
}
static void destroy11(PP_Instance instance){original11.DidDestroy(instance);fl_frames_instance(instance,0);}
static void destroy10(PP_Instance instance){original10.DidDestroy(instance);fl_frames_instance(instance,0);}
static void focus11(PP_Instance instance,PP_Bool focused){fl_frames_focus(instance,focused);if(original11.DidChangeFocus)original11.DidChangeFocus(instance,focused);}
static void focus10(PP_Instance instance,PP_Bool focused){fl_frames_focus(instance,focused);if(original10.DidChangeFocus)original10.DidChangeFocus(instance,focused);}
static PP_Bool input_event(PP_Instance instance,PP_Resource event){
    /* Count just two shortcut groups; never inspect text/IME resources. */
    int key=0;if(input_api&&key_api&&input_api->GetType(event)==PP_INPUTEVENT_TYPE_KEYDOWN)key=key_api->GetKeyCode(event);
    PP_Bool result=original_input.HandleInputEvent(instance,event);
    if(key==VK_ESCAPE||(key>='1'&&key<='4'))fl_frames_key(instance,key,result);
    return result;
}
static void view11(PP_Instance instance,PP_Resource view){
    const struct PPB_View_1_0 *api=browser_interface(PPB_VIEW_INTERFACE_1_0);struct PP_Rect r={0};
    if(api&&api->GetRect(view,&r))fl_frames_view(instance,r.size.width,r.size.height,api->IsVisible(view)&&api->IsPageVisible(view));
    original11.DidChangeView(instance,view);
}
static void view10(PP_Instance instance,const struct PP_Rect *position,const struct PP_Rect *clip){
    if(position)fl_frames_view(instance,position->size.width,position->size.height,clip&&clip->size.width>0&&clip->size.height>0);
    original10.DidChangeView(instance,position,clip);
}
static const void *get_plugin_interface(const char *name){
    const void *result=plugin_interface(name);if(!result)return result;
    if(!strcmp(name,PPP_INSTANCE_INTERFACE_1_1)){
        if(!wrapped11){original11=*(const struct PPP_Instance_1_1*)result;wrapper11=original11;wrapper11.DidCreate=create11;wrapper11.DidDestroy=destroy11;wrapper11.DidChangeView=view11;wrapper11.DidChangeFocus=focus11;wrapped11=1;}return &wrapper11;
    }
    if(!strcmp(name,PPP_INSTANCE_INTERFACE_1_0)){
        if(!wrapped10){original10=*(const struct PPP_Instance_1_0*)result;wrapper10=original10;wrapper10.DidCreate=create10;wrapper10.DidDestroy=destroy10;wrapper10.DidChangeView=view10;wrapper10.DidChangeFocus=focus10;wrapped10=1;}return &wrapper10;
    }
    if(!strcmp(name,PPP_INPUT_EVENT_INTERFACE_0_1)){
        if(!wrapped_input){original_input=*(const struct PPP_InputEvent_0_1*)result;wrapper_input=original_input;wrapper_input.HandleInputEvent=input_event;wrapped_input=1;fl_frames_input_hook();}return &wrapper_input;
    }
    return result;
}
static const void *get_browser_interface(const char *name){return fl_frames_interface(name,browser_interface(name));}
static int32_t initialize_plugin(PP_Module module,GetInterface get){
    browser_interface=get;input_api=get(PPB_INPUT_EVENT_INTERFACE_1_0);key_api=get(PPB_KEYBOARD_INPUT_EVENT_INTERFACE_1_0);
    return plugin_initialize(module,get_browser_interface);
}
static FARPROC WINAPI bridge_get_proc(HMODULE module,LPCSTR name){
    FARPROC result=real_get_proc(module,name);if(!result||(uintptr_t)name<=65535)return result;
    if(strcmp(name,"PPP_GetInterface")&&strcmp(name,"PPP_InitializeModule"))return result;
    wchar_t path[MAX_PATH];if(!GetModuleFileNameW(module,path,MAX_PATH))return result;
    wchar_t *base=wcsrchr(path,L'\\');base=base?base+1:path;if(_wcsnicmp(base,L"pepflashplayer",13))return result;
    if(!strcmp(name,"PPP_GetInterface")){plugin_interface=(void*)result;return (void*)get_plugin_interface;}
    plugin_initialize=(void*)result;return (void*)initialize_plugin;
}
static DWORD WINAPI wait_binding(void *unused){
    (void)unused;
    while(!InterlockedCompareExchange(&stopping,0,0)){
        if(InterlockedCompareExchange(&binding->ready,0,0)){
            if(speed_connect(binding->session)){fl_memory_policy_child(binding->session);speed_start_plugin_worker();return 0;}
        }
        Sleep(20);
    }return 0;
}
int fl_binding_child_init(HMODULE cef,const wchar_t *key,DWORD owner){
    if(!key||wcslen(key)!=32||!owner)return 0;
    for(int i=0;i<32;i++)if(!((key[i]>=L'0'&&key[i]<=L'9')||(key[i]>=L'a'&&key[i]<=L'f')))return 0;
    lstrcpynW(engine_key,key,40);owner_pid=owner;wchar_t name[160];map_name(name,GetCurrentProcessId());
    binding_map=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(Binding),name);
    if(!binding_map||GetLastError()==ERROR_ALREADY_EXISTS)return 0;
    binding=MapViewOfFile(binding_map,FILE_MAP_ALL_ACCESS,0,0,sizeof(Binding));if(!binding)return 0;
    binding->magic=0x464c4231;binding->owner=owner;binding->pid=GetCurrentProcessId();
    real_get_proc=GetProcAddress;BYTE *base=(BYTE*)cef;IMAGE_DOS_HEADER *dos=(void*)base;
    IMAGE_NT_HEADERS *nt=(void*)(base+dos->e_lfanew);IMAGE_IMPORT_DESCRIPTOR *imports=(void*)(base+nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT].VirtualAddress);
    int hooked=0;
    for(;imports->Name;imports++){
        if(!imports->OriginalFirstThunk)continue;
        IMAGE_THUNK_DATA *names=(void*)(base+imports->OriginalFirstThunk),*slots=(void*)(base+imports->FirstThunk);
        for(;names->u1.AddressOfData;names++,slots++){
            if(IMAGE_SNAP_BY_ORDINAL(names->u1.Ordinal))continue;
            IMAGE_IMPORT_BY_NAME *named=(void*)(base+names->u1.AddressOfData);
            if(strcmp((char*)named->Name,"GetProcAddress"))continue;
            DWORD protect,ignored;if(VirtualProtect(&slots->u1.Function,sizeof(void*),PAGE_READWRITE,&protect)){
                InterlockedExchangePointer((PVOID volatile*)&slots->u1.Function,bridge_get_proc);
                VirtualProtect(&slots->u1.Function,sizeof(void*),protect,&ignored);hooked++;
            }
        }
    }
    if(!hooked)return 0;fl_frames_child_start(key,owner);
    binding_worker=CreateThread(NULL,0,wait_binding,NULL,0,NULL);return binding_worker!=NULL;
}
void fl_binding_child_stop(void){
    InterlockedExchange(&stopping,1);if(binding_worker){
        if(WaitForSingleObject(binding_worker,2000)!=WAIT_OBJECT_0)return;
        CloseHandle(binding_worker);binding_worker=NULL;
    }
    /* PPAPI callbacks have finished when cef_execute_process returns. */
    fl_frames_child_stop();
    if(binding){UnmapViewOfFile(binding);binding=NULL;}if(binding_map){CloseHandle(binding_map);binding_map=NULL;}
}
