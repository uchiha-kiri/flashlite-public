#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "../src/world_background.h"
#include "../src/account_state.h"
int main(void){
    FLWorldBackgroundResource value;
    const wchar_t *yes[]={
        L"assets/scene/map/10003/ImgItem/230e643ac6b3a1978ad858a7ba6707cb.jpg",
        L"assets/scene/map/10053/ImgItem/63591ab091bc009df94da85d0ff32e91.jpg?v=1",
        L"assets/scene/map/10058/ImgItem/014e64dbb0129b810b40a95d947c7c04.jpg",
        L"assets/scene/map/10059/ImgItem/d164e8c1bce267a71b8903833de04d0e.jpg",
        L"assets/scene/map/10060/ImgItem/fe7ac5e653cec750079c251e0e975388.jpg",
        L"assets/scene/map/10061/ImgItem/a6100bb240aac450fc0b0cd7882d861e.jpg",
        L"assets/scene/map/10059/sceneMap.jpg"
    };
    for(size_t i=0;i<sizeof(yes)/sizeof(*yes);i++){
        assert(fl_world_bg_resource(yes[i],&value));assert(!wcscmp(value.mime,L"image/png"));
        assert(value.size>24&&!memcmp(value.data,"\x89PNG",4));
    }
    assert(fl_world_bg_resource(L"assets/scene/map/10059/_scene_mg.cfg",&value));
    assert(value.size==3&&!memcmp(value.data,"\x11\x01\x00",3));
    assert(fl_world_bg_resource(L"assets/scene/map/10059/_scene_fg.cfg?ver=1",&value));
    assert(value.size==3&&!memcmp(value.data,"\x11\x01\x00",3));
    const wchar_t *no[]={
        L"assets/scene/map/10059/MapInfo.map",L"assets/scene/map/10059/_scene_bg.cfg",
        L"assets/scene/map/10059/alphaMap.png",L"assets/scene/map/10059/_scene_bg.xml",
        L"assets/scene/map/10059/ImgItem/00000000000000000000000000000000.jpg",
        L"assets/scene/map/10059/ImgItem/d164e8c1bce267a71b8903833de04d0e.png",
        L"assets/scene/map/10059/ImgItem/d164e8c1bce267a71b8903833de04d0e.swf",
        L"assets/scene/map/10059/ImgItem/d164e8c1bce267a71b8903833de04d0e.jpg/other",
        L"assets/scene/map/100590/_scene_fg.cfg",L"assets/scene/map/10059/../10059/_scene_fg.cfg",
        L"assets/scene/map/30041/_scene_fg.cfg",L"config/role/npc/scene/npccfg_scene2015002.xml",
        L"assets/battle/scene/10059.jpg",L"assets/scene/map/10002/sceneMap.jpg"
    };
    for(size_t i=0;i<sizeof(no)/sizeof(*no);i++)assert(!fl_world_bg_resource(no[i],&value));
    assert(!fl_world_bg_resource(NULL,&value));
    fl_world_bg_set_enabled(1);assert(fl_world_bg_enabled());fl_world_bg_set_enabled(0);assert(!fl_world_bg_enabled());
    const wchar_t *module=L"https://res.huoying.qq.com/NarutoBeta7.24Build301/flash/map/MapPlugin.swf?v=1";
    assert(fl_world_bg_map_resource(module,&value));assert(value.size>8);
    assert(!memcmp(value.data,"FWS",3)||!memcmp(value.data,"CWS",3)||!memcmp(value.data,"ZWS",3));
    const wchar_t *unchanged[]={NULL,
        L"https://res.huoying.qq.com/NarutoBeta7.25Build301/flash/map/MapPlugin.swf",
        L"https://res.huoying.qq.com/flash/map/MapPlugin.swf",
        L"https://res.huoying.qq.com/NarutoBeta7.24Build301/flash/map/MapPlugin.swf/extra",
        L"https://res.huoying.qq.com/NarutoBeta7.24Build301/flash/npc/NpcPlugin.swf",
        L"https://res.huoying.qq.com/NarutoBeta7.24Build301/flash/world/WorldPlugin.swf"};
    for(size_t i=0;i<sizeof(unchanged)/sizeof(*unchanged);i++)assert(!fl_world_bg_map_resource(unchanged[i],&value));
    fl_world_bg_black_battle(&value);assert(value.size>24&&!memcmp(value.data,"\x89PNG",4));
    assert(value.data[16]==0&&value.data[17]==0&&value.data[18]==5&&value.data[19]==50); /* 1330 */
    assert(value.data[20]==0&&value.data[21]==0&&value.data[22]==3&&value.data[23]==77); /* 845 */
    assert(!fl_world_bg_all_enabled());fl_world_bg_set_all(1);fl_world_bg_record_module_hit();
    FLAccountState *other=fl_state_new();assert(other);FLAccountState *old=fl_state_swap(other);
    assert(!fl_world_bg_all_enabled()&&!fl_world_bg_module_hits());fl_world_bg_set_enabled(1);
    fl_state_swap(old);assert(fl_world_bg_all_enabled()&&fl_world_bg_module_hits()==1&&!fl_world_bg_enabled());
    fl_world_bg_set_all(0);assert(!fl_world_bg_all_enabled());fl_state_shutdown();
    puts("Map version boundaries, original Konoha behavior, battle dimensions and account isolation passed");return 0;
}
