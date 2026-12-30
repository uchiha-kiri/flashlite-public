/* Fake Core Audio session: exercise account isolation and idempotent updates
   without reading or changing the machine's actual audio sessions. */
#include "../src/audio.c"
#include <assert.h>
HBRUSH fl_panel_brush(void){return NULL;}
void fl_paint_button(const DRAWITEMSTRUCT *item,HFONT font,int accent){(void)item;(void)font;(void)accent;}
void fl_modern_window(HWND window){(void)window;}
int fl_shared_is_plugin(DWORD pid){return pid==111||pid==121;}
static float test_volume=1;static BOOL test_mute=FALSE;static int writes,reads;
static HRESULT WINAPI set_volume(void *self,float value,const GUID *id){(void)self;(void)id;test_volume=value;writes++;return S_OK;}
static HRESULT WINAPI get_volume(void *self,float *value){(void)self;*value=test_volume;reads++;return S_OK;}
static HRESULT WINAPI set_mute(void *self,BOOL value,const GUID *id){(void)self;(void)id;test_mute=value;writes++;return S_OK;}
static HRESULT WINAPI get_mute(void *self,BOOL *value){(void)self;*value=test_mute;reads++;return S_OK;}
int main(void){
    FLVolumeV methods={0};methods.set_volume=set_volume;methods.get_volume=get_volume;methods.set_mute=set_mute;methods.get_mute=get_mute;
    FLVolume volume={&methods};ProcessLink links[]={{11,1},{12,1},{111,11},{121,12},{999,998}};
    AudioApply state={0};state.root=1;state.active=11;state.links=links;state.count=5;state.percent=40;
    apply_session(999,&volume,&state);assert(!reads&&!writes); /* foreign application */
    apply_session(111,&volume,&state);assert(writes==1&&test_volume==.4f&&!test_mute);
    for(int i=0;i<100;i++)apply_session(111,&volume,&state);assert(writes==1);
    apply_session(121,&volume,&state);assert(test_mute&&writes==2);
    state.active=12;apply_session(121,&volume,&state);assert(!test_mute&&writes==3);
    state.muted=1;apply_session(121,&volume,&state);assert(test_mute&&writes==4);
    /* Shared host: Flash sessions use explicit account ownership; shared
       Chromium audio relies on per-WebContents muting, never parent PID. */
    state.active=111;state.muted=0;InterlockedExchange(&shared_audio,1);InterlockedExchange(&allow_web_audio,1);
    apply_session(111,&volume,&state);assert(!test_mute&&writes==5);
    apply_session(121,&volume,&state);assert(test_mute&&writes==6);
    state.active=121;apply_session(121,&volume,&state);assert(!test_mute&&writes==7);
    apply_session(11,&volume,&state);assert(!test_mute&&writes==7);
    InterlockedExchange(&allow_web_audio,0);apply_session(11,&volume,&state);assert(test_mute&&writes==8);
    int before=reads;apply_session(999,&volume,&state);assert(reads==before&&writes==8);
    puts("{\"foreign_audio_untouched\":true,\"unchanged_writes_skipped\":true,\"account_switch_mute\":true,\"global_mute\":true,\"passed\":true}");return 0;
}
