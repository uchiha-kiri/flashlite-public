#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <string.h>
#include "world_background.h"
typedef struct {
    const wchar_t *id;
    const wchar_t *const *tiles;
    size_t tile_count;
    const unsigned char *preview;
    size_t preview_size;
} WorldMap;
#include "world_background_data.h"
#include "world_background_all_data.h"


/* AMF3 Dictionary, inline with zero entries and strong keys. The actual
   WorldPlugin calls readObject() and passes this Dictionary to MapControl. */



#include "account_state.h"
typedef struct {
    volatile LONG enabled,hits,all_enabled,module_hits;
} AccountLocal;
static AccountLocal *account_state(void){
    static const AccountLocal defaults={0};
    static __thread FLAccountState *cached_owner;static __thread AccountLocal *cached;
    FLAccountState *owner=fl_state_current();
    if(owner!=cached_owner||!cached){cached=fl_state_part(FL_STATE_WORLD,sizeof(*cached),&defaults);cached_owner=owner;}
    return cached;
}

void fl_world_bg_set_enabled(int value){InterlockedExchange(&(account_state()->enabled),!!value);}
int fl_world_bg_enabled(void){return InterlockedCompareExchange(&(account_state()->enabled),0,0)!=0;}
int fl_world_bg_hits(void){return (int)InterlockedCompareExchange(&(account_state()->hits),0,0);}
void fl_world_bg_record_hit(void){InterlockedIncrement(&(account_state()->hits));}
void fl_world_bg_set_all(int value){InterlockedExchange(&(account_state()->all_enabled),!!value);}
int fl_world_bg_all_enabled(void){return InterlockedCompareExchange(&(account_state()->all_enabled),0,0)!=0;}
int fl_world_bg_module_hits(void){return (int)InterlockedCompareExchange(&(account_state()->module_hits),0,0);}
void fl_world_bg_record_module_hit(void){InterlockedIncrement(&(account_state()->module_hits));}
int fl_world_bg_map_resource(const wchar_t *url,FLWorldBackgroundResource *result){
    if(!url)return 0;const wchar_t *scheme=wcsstr(url,L"://");if(!scheme)return 0;
    const wchar_t *path=wcschr(scheme+3,L'/');if(!path)return 0;
    const wchar_t *expected=L"/NarutoBeta7.24Build301/flash/map/MapPlugin.swf";size_t n=wcslen(expected);
    if(wcsncmp(path,expected,n)||(path[n]&&path[n]!=L'?'&&path[n]!=L'#'))return 0;
    if(result)*result=(FLWorldBackgroundResource){world_map_plugin,sizeof(world_map_plugin),L"application/x-shockwave-flash"};
    return 1;
}
void fl_world_bg_black_battle(FLWorldBackgroundResource *result){
    if(result)*result=(FLWorldBackgroundResource){world_battle_black,sizeof(world_battle_black),L"image/png"};
}
int fl_world_bg_resource(const wchar_t *path,FLWorldBackgroundResource *result){
    const wchar_t *prefix=L"assets/scene/map/";size_t n=wcslen(prefix);
    if(!path||wcsncmp(path,prefix,n))return 0;const wchar_t *id=path+n,*slash=wcschr(id,L'/');
    if(!slash)return 0;n=slash-id;const WorldMap *map=NULL;
    for(size_t i=0;i<sizeof(world_maps)/sizeof(*world_maps);i++){
        if(wcslen(world_maps[i].id)==n&&!wcsncmp(id,world_maps[i].id,n)){map=&world_maps[i];break;}
    }
    if(!map)return 0;
    const wchar_t *file=slash+1;wchar_t name[128];n=wcscspn(file,L"?#");
    if(!n||n>=sizeof(name)/sizeof(*name))return 0;memcpy(name,file,n*sizeof(*name));name[n]=0;
    FLWorldBackgroundResource value={NULL,0,L"image/png"};
    if(!wcscmp(name,L"_scene_fg.cfg")||!wcscmp(name,L"_scene_mg.cfg")){
        static const unsigned char empty_dictionary[]={0x11,0x01,0x00};
        value.data=empty_dictionary;value.size=sizeof(empty_dictionary);value.mime=L"application/octet-stream";
    }else if(!wcscmp(name,L"sceneMap.jpg")){
        value.data=map->preview;value.size=map->preview_size;
    }else if(!wcsncmp(name,L"ImgItem/",8)){
        size_t lo=0,hi=map->tile_count;
        while(lo<hi){size_t mid=lo+(hi-lo)/2;int order=wcscmp(name+8,map->tiles[mid]);
            if(!order){value.data=world_black_tile;value.size=sizeof(world_black_tile);break;}
            if(order<0)hi=mid;else lo=mid+1;
        }
    }
    /* Background positions, pathing, alpha data, UI, NPCs and unknown assets
       deliberately fall through to the original resource loader. */
    if(!value.data)return 0;if(result)*result=value;return 1;
}
