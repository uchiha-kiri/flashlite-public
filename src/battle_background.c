#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>
#include <stdint.h>
#include <string.h>
#include "battle_background.h"
#ifndef FL_RECORDER_ONLY
#include "local_assets.h"
#include "battle_replay.h"
#endif
#include "world_background.h"
#include "native_gates.h"
#include "native_compat.h"
#include "puzzle_entry_data.h"
#include "player_visibility.h"
#include "user_store.h"
#include "shared_engine.h"
#include "plugin_binding.h"
#include "include/capi/cef_resource_request_handler_capi.h"
#include "include/capi/cef_resource_handler_capi.h"
#ifdef FL_INDRA_VIDEO_TEST
#include "speed.h"
#include <shlwapi.h>
#endif

#define BG_MAX_BYTES (8*1024*1024)











#include "account_state.h"
typedef struct {
    SRWLOCK state_lock,log_lock;
    unsigned char *picture;
    size_t picture_size;
    int enabled,loopback_test;
    volatile LONG hits;
    wchar_t picture_path[MAX_PATH],log_path[MAX_PATH],app_dir[MAX_PATH],profile_dir[MAX_PATH];
    void (*string_free)(cef_string_userfree_t);
    cef_resource_request_handler_t requests,compat_requests,replay_requests;
} AccountLocal;
static AccountLocal *account_state(void){
    static const AccountLocal defaults={.state_lock=SRWLOCK_INIT,.log_lock=SRWLOCK_INIT};
    static __thread FLAccountState *cached_owner;static __thread AccountLocal *cached;
    FLAccountState *owner=fl_state_current();
    if(owner!=cached_owner||!cached){cached=fl_state_part(FL_STATE_BACKGROUND,sizeof(*cached),&defaults);cached_owner=owner;}
    return cached;
}

typedef struct {
    cef_resource_handler_t api;
    volatile LONG refs;
    size_t size,offset;
    const wchar_t *mime;
    const unsigned char *data;
#ifdef FL_INDRA_VIDEO_TEST
    const void *mapped;
#endif
    unsigned char owned_data[];
} BGResponse;

static cef_string_t text(const wchar_t *s){cef_string_t t={(char16*)s,wcslen(s),NULL};return t;}
static void log_event(const char *event,const wchar_t *path){
    if(!*(account_state()->log_path))return;
    AcquireSRWLockExclusive(&(account_state()->log_lock));
    FILE *f=_wfopen((account_state()->log_path),L"ab");
    if(f){SYSTEMTIME now;GetLocalTime(&now);char value[1024]="";
        if(path)WideCharToMultiByte(CP_UTF8,0,path,-1,value,sizeof(value),NULL,NULL);
        fprintf(f,"%04u-%02u-%02u %02u:%02u:%02u pid=%lu %s %s\n",now.wYear,now.wMonth,now.wDay,
            now.wHour,now.wMinute,now.wSecond,GetCurrentProcessId(),event,value);fclose(f);}
    ReleaseSRWLockExclusive(&(account_state()->log_lock));
}

/* Match only the game's numeric battle-background image, never role/effect
   SWFs, overworld tiles, arbitrary hosts, or a URL merely containing the path. */
static const wchar_t *asset_path(const wchar_t *url,int allow_loopback){
    if(!url)return 0;const wchar_t *host;
    if(!_wcsnicmp(url,L"https://",8))host=url+8;
    else if(!_wcsnicmp(url,L"http://",7))host=url+7;else return 0;
    const wchar_t *path=wcschr(host,L'/');if(!path)return 0;size_t n=path-host;
    int trusted=(n==wcslen(L"res.huoying.qq.com")&&!_wcsnicmp(host,L"res.huoying.qq.com",n))||
            (n==wcslen(L"game.huoying.qq.com")&&!_wcsnicmp(host,L"game.huoying.qq.com",n));
    if(!trusted&&allow_loopback&&n>=9&&!wcsncmp(host,L"127.0.0.1",9)){
        trusted=n==9;
        if(n>10&&host[9]==L':'){trusted=1;for(const wchar_t *p=host+10;p<path;p++)if(*p<L'0'||*p>L'9')trusted=0;}
    }
    if(!trusted)return 0;
    const wchar_t *p=path+1;
    if(!wcsncmp(p,L"NarutoBeta",10)){
        p+=10;const wchar_t *version=p;
        while((*p>=L'a'&&*p<=L'z')||(*p>=L'A'&&*p<=L'Z')||(*p>=L'0'&&*p<=L'9')||*p==L'.'||*p==L'-'||*p==L'_')p++;
        if(p==version||*p!=L'/')return 0;p++;
    }
    return p;
}
static int is_battle_picture(const wchar_t *p){
    const wchar_t *prefix=L"assets/battle/scene/";size_t n=wcslen(prefix);
    if(wcsncmp(p,prefix,n))return 0;p+=n;
    const wchar_t *number=p;while(*p>=L'0'&&*p<=L'9')p++;
    if(p==number||p-number>12)return 0;
    if(wcsncmp(p,L".jpg",4)&&wcsncmp(p,L".png",4))return 0;p+=4;
    return !*p||*p==L'?'||*p==L'#';
}
int fl_battle_bg_match(const wchar_t *url,int allow_loopback){
    const wchar_t *path=asset_path(url,allow_loopback);
    return path && is_battle_picture(path);
}
static uint32_t be32(const unsigned char *p){return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
static uint32_t crc32_bytes(const unsigned char *p,size_t n){
    uint32_t crc=0xffffffffu;
    for(size_t i=0;i<n;i++){crc^=p[i];for(int b=0;b<8;b++)crc=(crc>>1)^((0u-(crc&1))&0xedb88320u);}
    return ~crc;
}
static int valid_png(const unsigned char *p,size_t size){
    static const unsigned char signature[]={137,80,78,71,13,10,26,10};
    if(size<45||memcmp(p,signature,8)||be32(p+8)!=13||memcmp(p+12,"IHDR",4)||
       be32(p+16)!=1330||be32(p+20)!=845)return 0;
    int idat=0;size_t at=8;
    while(size-at>=12){size_t count=be32(p+at);if(count>size-at-12)return 0;
        if(crc32_bytes(p+at+4,count+4)!=be32(p+at+8+count))return 0;
        if(!memcmp(p+at+4,"IDAT",4))idat=1;
        if(!memcmp(p+at+4,"IEND",4))return idat&&!count&&at+12==size;
        at+=count+12;
    }return 0;
}
int fl_battle_bg_set_enabled(int value){
    unsigned char *next=NULL;size_t size=0;
    if(value){
        FILE *f=_wfopen((account_state()->picture_path),L"rb");if(!f){log_event("image_missing",NULL);return 0;}
        if(!fseek(f,0,SEEK_END)){long end=ftell(f);if(end>0&&end<=BG_MAX_BYTES){size=(size_t)end;rewind(f);next=malloc(size);
            if(next&&fread(next,1,size,f)!=size){free(next);next=NULL;}}}fclose(f);
        if(!next||!valid_png(next,size)){free(next);log_event("image_invalid_expected_1330x845_png",NULL);return 0;}
    }
    AcquireSRWLockExclusive(&(account_state()->state_lock));unsigned char *old=(account_state()->picture);
    (account_state()->picture)=next;(account_state()->picture_size)=size;(account_state()->enabled)=!!value;ReleaseSRWLockExclusive(&(account_state()->state_lock));free(old);
    log_event(value?"enabled_refresh_game_to_apply":"disabled_refresh_game_to_restore",NULL);return 1;
}
int fl_battle_bg_enabled(void){AcquireSRWLockShared(&(account_state()->state_lock));int value=(account_state()->enabled);ReleaseSRWLockShared(&(account_state()->state_lock));return value;}
int fl_battle_bg_hits(void){return (int)InterlockedCompareExchange(&(account_state()->hits),0,0);}
void fl_battle_bg_close(void){AcquireSRWLockExclusive(&(account_state()->state_lock));free((account_state()->picture));(account_state()->picture)=NULL;(account_state()->picture_size)=0;(account_state()->enabled)=0;ReleaseSRWLockExclusive(&(account_state()->state_lock));}

static void CEF_CALLBACK response_add(cef_base_ref_counted_t *base){InterlockedIncrement(&((BGResponse*)base)->refs);}
static int CEF_CALLBACK response_release(cef_base_ref_counted_t *base){BGResponse *r=(BGResponse*)base;if(!InterlockedDecrement(&r->refs)){
#ifdef FL_INDRA_VIDEO_TEST
    if(r->mapped)UnmapViewOfFile(r->mapped);
#endif
    free(r);return 1;}return 0;}
static int CEF_CALLBACK response_one(cef_base_ref_counted_t *base){return InterlockedCompareExchange(&((BGResponse*)base)->refs,0,0)==1;}
static int CEF_CALLBACK response_any(cef_base_ref_counted_t *base){return InterlockedCompareExchange(&((BGResponse*)base)->refs,0,0)>0;}
static int CEF_CALLBACK response_open(cef_resource_handler_t *self,cef_request_t *request,int *handle,cef_callback_t *callback){
    (void)self;*handle=1;if(request)request->base.release(&request->base);if(callback)callback->base.release(&callback->base);return 1;
}
static void CEF_CALLBACK response_headers(cef_resource_handler_t *self,cef_response_t *response,int64 *length,cef_string_t *redirect){
    (void)redirect;BGResponse *r=(BGResponse*)self;*length=(int64)r->size;
    cef_string_t mime=text(r->mime),ok=text(L"OK"),name=text(L"Cache-Control"),value=text(L"no-store, max-age=0");
    response->set_status(response,200);response->set_status_text(response,&ok);response->set_mime_type(response,&mime);
    response->set_header_by_name(response,&name,&value,1);
    name=text(L"Access-Control-Allow-Origin");value=text(L"*");response->set_header_by_name(response,&name,&value,1);
    response->base.release(&response->base);
}
static int CEF_CALLBACK response_read(cef_resource_handler_t *self,void *out,int wanted,int *count,cef_resource_read_callback_t *callback){
    BGResponse *r=(BGResponse*)self;*count=0;if(callback)callback->base.release(&callback->base);
    if(wanted<=0||r->offset>=r->size)return 0;size_t n=r->size-r->offset;if(n>(size_t)wanted)n=(size_t)wanted;
    memcpy(out,r->data+r->offset,n);r->offset+=n;*count=(int)n;return 1;
}
static int CEF_CALLBACK response_skip(cef_resource_handler_t *self,int64 wanted,int64 *count,cef_resource_skip_callback_t *callback){
    BGResponse *r=(BGResponse*)self;if(callback)callback->base.release(&callback->base);*count=0;
    if(wanted<0||wanted>(int64)(r->size-r->offset)){*count=-2;return 0;}r->offset+=(size_t)wanted;*count=wanted;return 1;
}
static void CEF_CALLBACK response_cancel(cef_resource_handler_t *self){BGResponse *r=(BGResponse*)self;r->offset=r->size;}
#ifdef FL_INDRA_VIDEO_TEST
static int indra_clip(const wchar_t *url,const wchar_t *asset){
    static const wchar_t clip[]=L"/NarutoBeta11.30Build301/assets/battle/video/DatongmuYintuoluoSSQL.flv";
    const wchar_t *path=wcschr(wcsstr(url,L"://")+3,L'/');
    size_t length=ARRAYSIZE(clip)-1;
    return path<asset&&!wcsncmp(path,clip,length)&&(!path[length]||path[length]==L'?');
}
static BGResponse *indra_response(cef_request_t *request,FLWorldBackgroundResource *value){
    const double speed=speed_get();
    if(speed<1)return NULL;
    cef_string_t header=text(L"Range");
    cef_string_userfree_t range=request->get_header_by_name(request,&header);
    int ranged=range&&range->length;
    if(range)account_state()->string_free(range);
    if(ranged){log_event("indra_original_range",NULL);return NULL;}
    const unsigned rate=speed>=10?4:speed>=5?2:1;
    wchar_t path[MAX_PATH];
    if(_snwprintf(path,ARRAYSIZE(path),L"%ls\\build\\indra-video-test\\indra-%ux.flv",account_state()->app_dir,rate)<0)return NULL;
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if(file==INVALID_HANDLE_VALUE){log_event("indra_original_missing_sample",NULL);return NULL;}
    LARGE_INTEGER length;
    HANDLE mapping=GetFileSizeEx(file,&length)&&length.QuadPart>=13&&length.QuadPart<=32*1024*1024?
        CreateFileMappingW(file,NULL,PAGE_READONLY,0,0,NULL):NULL;
    CloseHandle(file);
    const unsigned char *bytes=mapping?MapViewOfFile(mapping,FILE_MAP_READ,0,0,0):NULL;
    if(mapping)CloseHandle(mapping);
    BGResponse *response=bytes&&!memcmp(bytes,"FLV\x01",4)?calloc(1,sizeof(*response)):NULL;
    if(!response){if(bytes)UnmapViewOfFile(bytes);log_event("indra_original_unreadable_sample",NULL);return NULL;}
    response->mapped=bytes;
    *value=(FLWorldBackgroundResource){bytes,(size_t)length.QuadPart,L"video/x-flv"};
    wchar_t detail[96];
    swprintf(detail,ARRAYSIZE(detail),L"host=%.3g video=%u bytes=%llu",speed,rate,(unsigned long long)value->size);
    log_event("indra_local_sample",detail);
    return response;
}
#endif
static int module_kind(const wchar_t *url,FLWorldBackgroundResource *resource){
#ifndef FL_RECORDER_ONLY
    /* Check every pinned replacement before it can populate the response,
       including independent player, map, chat and HuntLife resources. */
    if(fl_native_compat_quarantined(url,account_state()->app_dir))return 9;
#endif
    const unsigned char *player;size_t size;
    if(fl_players_resource(url,&player,&size)){
        if(resource)*resource=(FLWorldBackgroundResource){player,size,L"application/x-shockwave-flash"};
        return 3;
    }
    if(fl_world_bg_map_resource(url,resource))return 5;
#ifdef FL_RECORDER_ONLY
    return 0;
#else
    static const wchar_t mail[] = L"https://res.huoying.qq.com/NarutoBeta8.13Build304/flash/mail/MailPlugin.swf";
    if(!wcsncmp(url,mail,ARRAYSIZE(mail)-1) && (!url[ARRAYSIZE(mail)-1]||url[ARRAYSIZE(mail)-1]==L'?')){
        if(fl_replay_asset(212,L"application/x-shockwave-flash",resource))return 11;
    }
    if(fl_exchange_inventory_resource(url,resource)||fl_replay_capture_resource(url,resource))return 11;
    if(fl_broadcasts_blocked()&&fl_broadcast_resource(url,resource))return 7;
    if(fl_native_gates_resource(url,resource))return 6;
    return fl_native_compat_candidate(url)?8:0;
#endif
}
static int request_matches(cef_request_t *request,wchar_t *url,FLWorldBackgroundResource *resource){
    cef_string_userfree_t value=request->get_url(request);size_t n=value?value->length:0;int valid=n>0&&n<2048;
    if(valid){memcpy(url,value->str,n*sizeof(wchar_t));url[n]=0;}if(value)(account_state()->string_free)(value);
    if(!valid)return 0;
    if(fl_binding_url(url))return 4;
#ifndef FL_RECORDER_ONLY
    if(!wcscmp(url,L"https://flashlite.invalid/__replay_capture_v1__"))return 12;
#endif
    const wchar_t *path=asset_path(url,account_state()->loopback_test);
    if(!path)return 0;
    int kind=0;
    if(!wcsncmp(path,L"flash/",6))kind=module_kind(url,resource);
    else if(!wcsncmp(path,L"assets/miniGame/MiniGameEntry.swf?",wcslen(L"assets/miniGame/MiniGameEntry.swf?"))
            && wcsstr(path,L"?id=800034&") && wcsstr(path,L"&flPuzzle=")){
        kind=10;
        if(resource)*resource=(FLWorldBackgroundResource){puzzle_entry_swf,sizeof(puzzle_entry_swf),L"application/x-shockwave-flash"};
    }
#ifdef FL_INDRA_VIDEO_TEST
    else if(indra_clip(url,path))kind=13;
#endif
    else if(is_battle_picture(path))kind=1;
    else if(fl_world_bg_resource(path,resource))kind=2;
    if(!kind)return 0;
    value=request->get_method(request);valid=value&&value->length==3&&!wcsncmp((const wchar_t*)value->str,L"GET",3);
    if(value)(account_state()->string_free)(value);return valid?kind:0;
}
static cef_return_value_t CEF_CALLBACK verify_version(cef_resource_request_handler_t *self,cef_browser_t *browser,
        cef_frame_t *frame,cef_request_t *request,cef_request_callback_t *callback){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_BACKGROUND));
#ifdef FL_RECORDER_ONLY
    int async=0;
#else
    wchar_t url[2048];
    int async=request && request_matches(request,url,NULL)==8 && fl_native_compat_begin(url,account_state()->app_dir,callback);
#endif
    if(!async && callback)callback->base.release(&callback->base);
    if(browser)browser->base.release(&browser->base);if(frame)frame->base.release(&frame->base);
    if(request)request->base.release(&request->base);
    return async?RV_CONTINUE_ASYNC:RV_CONTINUE;
}
static cef_resource_handler_t *CEF_CALLBACK get_resource(cef_resource_request_handler_t *self,cef_browser_t *browser,cef_frame_t *frame,cef_request_t *request){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_BACKGROUND));
    wchar_t url[2048];BGResponse *r=NULL;
    FLWorldBackgroundResource value={0};
    int kind=request?request_matches(request,url,&value):0;
    if(kind){
        int black_battle=0;
#ifdef FL_INDRA_VIDEO_TEST
        if(kind==13)r=indra_response(request,&value);
        else
#endif
#ifndef FL_RECORDER_ONLY
        if(kind==12){
            cef_string_userfree_t method=request->get_method(request);
            int post=method&&method->length==4&&!wmemcmp((const wchar_t*)method->str,L"POST",4);
            if(method)(account_state()->string_free)(method);
            int ok=post&&browser&&self==&account_state()->replay_requests&&
                fl_replay_receive_record(request,browser->get_identifier(browser),account_state()->profile_dir);
            value=(FLWorldBackgroundResource){(const unsigned char *)(ok?"ok":"no"),2,L"text/plain"};
        }else if(kind==9){
            url[wcscspn(url,L"?#")]=0;
            log_event("native_daily_quarantined_original",wcsstr(url,L"/NarutoBeta"));
        }else if(kind==8){
            int adapted=fl_native_compat_resource(url,fl_broadcasts_blocked(),&value);
            url[wcscspn(url,L"?#")]=0;
            log_event(adapted?"native_daily_version_adapted":"native_daily_original_passthrough",wcsstr(url,L"/NarutoBeta"));
        }else
#endif
        if(kind==4){
            int ok=fl_shared_bind_request(url);
            value=(FLWorldBackgroundResource){(const unsigned char *)(ok?"ok":"no"),2,L"text/plain"};
        }else if(kind==1&&fl_world_bg_all_enabled()){
            fl_world_bg_black_battle(&value);black_battle=1;
        }else if(kind==1){
            /* The user's picture can be replaced while CEF is still reading it. */
            AccountLocal *state=account_state();
            AcquireSRWLockShared(&state->state_lock);
            if(state->enabled && state->picture && state->picture_size){
                r=calloc(1,sizeof(*r)+state->picture_size);
                if(r){
                    memcpy(r->owned_data,state->picture,state->picture_size);
                    value=(FLWorldBackgroundResource){r->owned_data,state->picture_size,L"image/png"};
                }
            }
            ReleaseSRWLockShared(&state->state_lock);
        }else if((kind==2&&!fl_world_bg_enabled()) || (kind==5&&!fl_world_bg_all_enabled())
                 || (kind==3&&!fl_players_enabled())){
            value.data=NULL;
        }
        /* Embedded assets live for the process lifetime. Each request owns only its cursor. */
        if(value.data&&!r)r=calloc(1,sizeof(*r));
        if(r){r->data=value.data;r->size=value.size;r->mime=value.mime;
            r->refs=1;r->api.base.size=sizeof(r->api);r->api.base.add_ref=response_add;r->api.base.release=response_release;
            r->api.base.has_one_ref=response_one;r->api.base.has_at_least_one_ref=response_any;
            r->api.open=response_open;r->api.get_response_headers=response_headers;r->api.read=response_read;r->api.skip=response_skip;r->api.cancel=response_cancel;
            if(kind==1)InterlockedIncrement(&(account_state()->hits));else if(kind==2)fl_world_bg_record_hit();else if(kind==3)fl_players_record_hit();else if(kind==5)fl_world_bg_record_module_hit();
            wchar_t *query=wcschr(url,L'?');if(query)*query=0;query=wcschr(url,L'#');if(query)*query=0;
            if(kind==11)log_event("replay_or_aid_module",wcsstr(url,L"/NarutoBeta"));
            else if(kind!=4&&kind!=8&&kind!=12&&kind!=13)log_event(kind==1?(black_battle?"all_maps_battle_black":"replace"):kind==2?"world_replace":kind==5?"all_maps_scenery_bypass":kind==7?"broadcast_display_blocked":kind==6?"native_gates_bridge":"other_players_plugin_replace",wcsstr(url,(kind==3||kind==5||kind==6||kind==7)?L"/flash/":L"/assets/"));}
    }
    if(browser)browser->base.release(&browser->base);if(frame)frame->base.release(&frame->base);if(request)request->base.release(&request->base);
    return r?&r->api:NULL;
}
/* This account's handler lives until after cef_shutdown. */
static void CEF_CALLBACK static_add(cef_base_ref_counted_t *base){(void)base;}
static int CEF_CALLBACK static_release(cef_base_ref_counted_t *base){(void)base;return 0;}
static int CEF_CALLBACK static_one(cef_base_ref_counted_t *base){(void)base;return 1;}
void fl_battle_bg_init(const wchar_t *app_dir,const wchar_t *profile_dir,void (*free_string)(cef_string_userfree_t),int isolated_test){
    (account_state()->string_free)=free_string;(account_state()->loopback_test)=isolated_test;
    lstrcpynW(account_state()->profile_dir,profile_dir,MAX_PATH);
    if(wcslen(app_dir)<MAX_PATH)wcscpy(account_state()->app_dir,app_dir);
    _snwprintf((account_state()->picture_path),MAX_PATH-1,L"%ls\\assets\\battle-background\\background.png",app_dir);
    _snwprintf((account_state()->log_path),MAX_PATH-1,L"%ls\\battle-background.log",profile_dir);
    (account_state()->requests).base.size=sizeof((account_state()->requests));(account_state()->requests).base.add_ref=static_add;(account_state()->requests).base.release=static_release;
    (account_state()->requests).base.has_one_ref=static_one;(account_state()->requests).base.has_at_least_one_ref=static_one;(account_state()->requests).get_resource_handler=get_resource;
    account_state()->compat_requests=account_state()->requests;
    account_state()->compat_requests.on_before_resource_load=verify_version;
    account_state()->replay_requests=account_state()->requests;
}
#ifndef FL_RECORDER_ONLY
static int replay_origin(const cef_string_t *origin,int test) {
    if(!origin)return 0;
    const wchar_t *value=(const wchar_t *)origin->str;
    static const wchar_t *const trusted[]={L"https://game.huoying.qq.com",L"https://res.huoying.qq.com"};
    for(size_t i=0;i<ARRAYSIZE(trusted);i++){
        size_t n=wcslen(trusted[i]);
        if(origin->length==n&&!wmemcmp(value,trusted[i],n))return 1;
    }
    if(!test)return 0;
    static const wchar_t *const loopback[]={L"http://127.0.0.1:",L"http://localhost:"};
    for(size_t i=0;i<ARRAYSIZE(loopback);i++){
        size_t n=wcslen(loopback[i]);
        if(origin->length>n&&origin->length<=n+5&&!wmemcmp(value,loopback[i],n)){
            size_t p=n;
            while(p<origin->length&&value[p]>=L'0'&&value[p]<=L'9')p++;
            if(p==origin->length)return 1;
        }
    }
    return 0;
}
#endif
cef_resource_request_handler_t *CEF_CALLBACK fl_battle_bg_request(cef_request_context_handler_t *self,cef_browser_t *browser,cef_frame_t *frame,
    cef_request_t *request,int navigation,int download,const cef_string_t *initiator,int *disable){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)initiator;(void)disable;wchar_t url[2048];int match=0;
    if(!navigation&&!download&&request)match=request_matches(request,url,NULL);
    cef_resource_request_handler_t *local=NULL;
#ifndef FL_RECORDER_ONLY
    if(match==12&&disable)*disable=1;
    /* Existing replacements and compatibility checks always own their URLs.
       Inactive visual overrides can use the original archived image instead. */
    int local_candidate=!match;
    if(match==1&&!fl_world_bg_all_enabled()){
        AccountLocal *state=account_state();AcquireSRWLockShared(&state->state_lock);
        local_candidate=!state->enabled;ReleaseSRWLockShared(&state->state_lock);
    }else if(match==2&&!fl_world_bg_enabled())local_candidate=1;
    if(local_candidate)local=fl_local_assets_request(request,navigation,download);
#endif
    if(browser)browser->base.release(&browser->base);if(frame)frame->base.release(&frame->base);if(request)request->base.release(&request->base);
    if(match==8)return &account_state()->compat_requests;
#ifndef FL_RECORDER_ONLY
    if(match==12&&replay_origin(initiator,account_state()->loopback_test))return &account_state()->replay_requests;
#endif
    return local?local:(match?&(account_state()->requests):NULL);
}
