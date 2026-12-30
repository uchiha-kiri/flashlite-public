#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <commdlg.h>
#include <commctrl.h>
#include <shellapi.h>
#include <shlwapi.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>
#include <stdint.h>
#include "include/capi/cef_app_capi.h"
#include "include/cef_api_hash.h"
#include "include/capi/cef_browser_capi.h"
#include "include/capi/cef_client_capi.h"
#include "include/capi/cef_display_handler_capi.h"
#include "include/capi/cef_keyboard_handler_capi.h"
#include "include/capi/cef_life_span_handler_capi.h"
#include "include/capi/cef_load_handler_capi.h"
#include "include/capi/cef_request_context_capi.h"
#include "include/capi/cef_request_context_handler_capi.h"
#include "include/capi/cef_render_process_handler_capi.h"
#include "include/capi/cef_values_capi.h"
#include "speed.h"
#include "compat.h"
#include "escape_hold.h"
#include "user_store.h"
#include "account_ui.h"
#include "shell.h"
#include "automation.h"
#include "diagnostics.h"
#include "memory_policy.h"
#include "flash_gc.h"
#include "flash_versions.h"
#include "display_scale.h"
#include "battle_background.h"
#ifndef FL_RECORDER_ONLY
#include "local_assets.h"
#include "local_assets_ui.h"
#include "battle_replay.h"
#endif
#include "native_compat.h"
#include "module_maintenance.h"
#include "world_background.h"
#include "player_visibility.h"
#include "performance.h"
#include "shared_engine.h"
#include "plugin_binding.h"
#include "data_paths.h"
#include "ui_theme.h"
#include "shift_blur.h"
#include "reconnect.h"

#ifndef MOD_NOREPEAT
#define MOD_NOREPEAT 0x4000
#endif

/* Load the bundled C API explicitly; no system installation or registration. */
#define CEF_API(name) static __typeof__(name) *p_##name
CEF_API(cef_execute_process);CEF_API(cef_initialize);CEF_API(cef_shutdown);
CEF_API(cef_run_message_loop);CEF_API(cef_quit_message_loop);
CEF_API(cef_enable_highdpi_support);CEF_API(cef_browser_host_create_browser);
CEF_API(cef_string_userfree_utf16_free);CEF_API(cef_request_context_create_context);
CEF_API(cef_value_create);CEF_API(cef_do_message_loop_work);








typedef struct {cef_browser_t *browser;HWND window;wchar_t title[160],url[4096],state[180];int error,quality_actual,quality_failed;ULONGLONG quality_tick;
    FLReconnect reconnect;wchar_t reconnect_url[4096];ULONGLONG connection_poll,connection_pending;
    FLGameHealth health;ULONGLONG connection_sent_at;
    int home_theme;wchar_t home_name[64];
#ifndef FL_RECORDER_ONLY
    FLReplayCapture replay;
#endif
} BrowserTab;



 /* low for existing and new profiles without an explicit choice */







#define WM_FL_APPLY_DISPLAY (WM_APP+74)


















enum {ID_BACK=101,ID_FORWARD,ID_RELOAD,ID_HOME,ID_OPEN,ID_GO,ID_FULL,ID_SPEED,ID_ADDRESS,ID_TABS,ID_CLOSE_TAB,ID_ACCOUNTS,ID_DIAGNOSTICS};
enum {HOTKEY_FULLSCREEN=0x201,ID_HOME_HELPER,ID_THEME_ERROR};



/* Use the official CEF 78 x64 C API layout, without the 360 fork ABI shims. */










#include "account_state.h"
typedef struct {
    HMODULE cef_module;
    HINSTANCE app_instance;
    HWND window_main,address_edit,address_combo,speed_combo,status_label,tab_bar,close_tab_button,accounts_button;
    HWND buttons[7],speed_label;
    HFONT ui_font;
    WNDPROC address_original;
    cef_browser_t *browser_main;
    BrowserTab tabs[32];
    int browser_count,closing,fullscreen,smoke_test,popup_test,popup_test_passed,pending_popups;
    int zoom_percent,display_pending;
    int flash_quality;
    ULONGLONG escort_reload_at,survival_reload_at,market_reload_at,treasure_reload_at;
    int display_test,display_hold,display_phase;
    int scale_fixture;
    int native_content_zoom;
    int account_audio_active;
    int account_presentation_active;
    int native_gates_running,native_gates_pulse_pending;
    ULONGLONG native_gates_pulse_tick,native_gates_log_tick;
    int native_task_gift_browser_id,native_first_browser_id;
    ULONGLONG native_first_pulse_tick,native_first_last_tick;
    ULONGLONG native_task_gift_pulse_tick;
    ULONGLONG account_refresh_tick,autofill_tick,status_tick,connection_serial,home_style_tick;
    wchar_t scale_fixture_url[4096];
    int f11_registered,fullscreen_test;
    int isolated_test,account_test,account_test_passed;
    wchar_t test_group[32],data_root[MAX_PATH],profile_id[40],window_class[128];
    FLProfile active_profile;
    FLCredentials saved_credentials;
    HANDLE profile_lock;
    FILETIME credentials_time;
    UINT accounts_changed_message;
    HWND embedded_parent,shell_window;
    wchar_t shell_test_url[4096];
    EscapeHold escape_hold;
    FLShiftBlur shift_blur;
    WINDOWPLACEMENT previous_placement;
    LONG previous_style;
    wchar_t app_dir[MAX_PATH],profile_dir[MAX_PATH],engine_dir[MAX_PATH],flash_path[MAX_PATH];
    wchar_t session_id[80],initial_url[4096],home_url[4096],settings_path[MAX_PATH];
    wchar_t load_state[180];
    ULONGLONG started_at;
    int smoke_phase;
    cef_app_t app;
    cef_browser_process_handler_t process_handler;
    cef_render_process_handler_t render_handler;
    cef_client_t client;
    cef_life_span_handler_t life_handler;
    cef_display_handler_t display_handler;
    cef_load_handler_t load_handler;
    cef_keyboard_handler_t keyboard_handler;
    FLBrowserKeys key_counts;
    cef_request_context_handler_t context_handler;
    cef_request_context_t *request_context;
    HANDLE completion;int finished,pending_initial;DWORD plugin_priority;
    FLShellStatus previous_packet;int status_sent;
} AccountLocal;
static AccountLocal *account_state(void){
    static const AccountLocal defaults={.flash_quality=1,.display_phase=-1,.native_content_zoom=1,.account_presentation_active=1,.profile_id=L"default",.previous_placement={sizeof(WINDOWPLACEMENT)},.load_state=L"就绪"};
    static __thread FLAccountState *cached_owner;static __thread AccountLocal *cached;
    FLAccountState *owner=fl_state_current();
    if(owner!=cached_owner||!cached){cached=fl_state_part(FL_STATE_MAIN,sizeof(*cached),&defaults);cached_owner=owner;}
    return cached;
}

static void shared_finish_account(void);
static void shared_bound(DWORD pid);
#define WM_SHARED_BOUND (WM_APP+101)
static void layout(void);
static void update_status(void);
static void select_tab(int index);
static void fullscreen_hotkeys(int foreground);
static void native_task_gift_bind(int browser_id);
static void native_first_bind(int browser_id);
static void refresh_account(void);
static void autofill_frames(void);
static void open_account(const FLProfile *profile);
static void accounts_changed(void);
static void history_refresh(void);
static void embedded_status(void);
static cef_string_t cef_text(const wchar_t *text);
static void file_url(const wchar_t *path,wchar_t *url,DWORD count);
static void quality_apply(cef_browser_t *browser);
static void choose_quality(int value);
static void queue_display(void){
    if((account_state()->window_main)&&!(account_state()->closing)&&!(account_state()->display_pending)){(account_state()->display_pending)=1;PostMessageW((account_state()->window_main),WM_FL_APPLY_DISPLAY,0,0);}
}
static int is_huoying_page(const wchar_t *url){
    const wchar_t *prefix=L"https://game.huoying.qq.com/main.html";size_t n=wcslen(prefix);
    return !_wcsnicmp(url,prefix,n)&&(!url[n]||url[n]==L'?'||url[n]==L'#');
}
static int needs_game_layout(const wchar_t *url){
    return is_huoying_page(url)||
        ((account_state()->scale_fixture)&&*(account_state()->scale_fixture_url)&&!wcscmp(url,(account_state()->scale_fixture_url)));
}
static double browser_zoom(int index){
    RECT r;GetClientRect((account_state()->tabs)[index].window,&r);
    /* The start page stays readable; manual settings apply to game/web pages.
       Auto uses only the exact official game URL, never a substring match. */
    if(!wcscmp((account_state()->tabs)[index].url,(account_state()->home_url)))return 1.0;
    int game=is_huoying_page((account_state()->tabs)[index].url)||((account_state()->display_test)&&!wcscmp((account_state()->tabs)[index].url,(account_state()->initial_url)));
    return fl_zoom_factor((account_state()->zoom_percent),game,r.right,r.bottom,fl_window_dpi((account_state()->window_main)));
}
static void apply_display(void){
    (account_state()->display_pending)=0;if((account_state()->closing))return;
    /* Chromium shares zoom across same-origin tabs. Apply the visible page
       only, so a hidden file:// home tab cannot override a local SWF. */
    for(int i=0;i<(account_state()->browser_count);i++)if((account_state()->tabs)[i].browser==(account_state()->browser_main)){
        cef_browser_host_t *host=(account_state()->tabs)[i].browser->get_host((account_state()->tabs)[i].browser);if(!host)continue;
        double actual_factor=browser_zoom(i),level=fl_zoom_level(actual_factor);
        if(fabs(host->get_zoom_level(host)-level)>.0001)host->set_zoom_level(host,level);
        host->base.release(&host->base);
        RECT diagnostic_view={0};GetClientRect((account_state()->tabs)[i].window,&diagnostic_view);
        fl_diagnostics_display((account_state()->tabs)[i].browser->get_identifier((account_state()->tabs)[i].browser),(account_state()->zoom_percent),actual_factor,
            fl_window_dpi((account_state()->window_main)),diagnostic_view.right,diagnostic_view.bottom);
        if(needs_game_layout((account_state()->tabs)[i].url)){
            /* Supply the unzoomed client size in monitor DIPs. Deriving it from
               the zoomed page viewport would cancel the user's manual zoom. */
            RECT viewport={0};GetClientRect((account_state()->tabs)[i].window,&viewport);
            UINT dpi=fl_window_dpi((account_state()->window_main));
            wchar_t script[240];_snwprintf(script,239,L"if(window.__flashliteScale)window.__flashliteScale(%d,%.6f,%.6f);",
                (account_state()->zoom_percent),viewport.right*96.0/dpi,viewport.bottom*96.0/dpi);
            cef_string_t code=cef_text(script),source=cef_text(L"flashlite://game-scale");
            cef_frame_t *frame=(account_state()->tabs)[i].browser->get_main_frame((account_state()->tabs)[i].browser);
            if(frame){frame->execute_java_script(frame,&code,&source,1);frame->base.release(&frame->base);}
        }
    }
    embedded_status();
}
static void choose_zoom(int percent){
    if(!fl_zoom_valid(percent))return;(account_state()->zoom_percent)=percent;
    wchar_t value[16];_snwprintf(value,15,L"%d",percent);
    WritePrivateProfileStringW(L"Player",L"ZoomPercent",value,(account_state()->settings_path));queue_display();
}
static void set_caption(const wchar_t *page){
    wchar_t caption[440];_snwprintf(caption,439,L"%ls — [%ls] FlashLite",page,(account_state()->active_profile).name);
    SetWindowTextW((account_state()->window_main),caption);
}

static void log_event(const char *text) {
    wchar_t path[MAX_PATH];FILE *f;
    _snwprintf(path,MAX_PATH-1,L"%ls\\prototype.log",(account_state()->profile_dir));
    f=_wfopen(path,L"ab");if(f){fprintf(f,"%lu %s\n",GetCurrentProcessId(),text);fclose(f);}
}
static cef_string_t cef_text(const wchar_t *text) {
    cef_string_t value;value.str=(char16*)text;value.length=wcslen(text);value.dtor=NULL;return value;
}
static void text_copy(wchar_t *dest,size_t count,const cef_string_t *value) {
    size_t len=value?value->length:0;if(len>=count)len=count-1;
    if(len)memcpy(dest,value->str,len*sizeof(wchar_t));dest[len]=0;
}
/* Callback objects have process lifetime; CEF can retain them until shutdown. */
static void CEF_CALLBACK static_add_ref(cef_base_ref_counted_t *self){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));(void)self;}
static int CEF_CALLBACK static_release(cef_base_ref_counted_t *self){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));(void)self;return 0;}
static int CEF_CALLBACK static_has_one(cef_base_ref_counted_t *self){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));(void)self;return 1;}
static int CEF_CALLBACK static_has_any(cef_base_ref_counted_t *self){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));(void)self;return 1;}
static void base_init(cef_base_ref_counted_t *base,size_t size){
    base->size=size;base->add_ref=static_add_ref;base->release=static_release;
    base->has_one_ref=static_has_one;base->has_at_least_one_ref=static_has_any;
}
static void append_switch(cef_command_line_t *line,const wchar_t *name,const wchar_t *value) {
    cef_string_t n=cef_text(name);
    if(value){cef_string_t v=cef_text(value);line->append_switch_with_value(line,&n,&v);}
    else line->append_switch(line,&n);
}
/* CEF transfers a reference with each incoming C API object. The implicit
   self argument is borrowed; other object arguments must be released. */
static int is_main_browser(cef_browser_t *browser) {
    return (account_state()->browser_main)&&browser->get_identifier(browser)==(account_state()->browser_main)->get_identifier((account_state()->browser_main));
}
static int tab_index(cef_browser_t *browser) {
    int id=browser->get_identifier(browser);
    for(int i=0;i<(account_state()->browser_count);i++)if((account_state()->tabs)[i].browser->get_identifier((account_state()->tabs)[i].browser)==id)return i;
    return -1;
}
static void rebuild_tabs(void) {
    TabCtrl_DeleteAllItems((account_state()->tab_bar));
    for(int i=0;i<(account_state()->browser_count);i++){
        TCITEMW item={0};item.mask=TCIF_TEXT;item.pszText=(account_state()->tabs)[i].title;
        SendMessageW((account_state()->tab_bar),TCM_INSERTITEMW,i,(LPARAM)&item);
    }
    if((account_state()->browser_main))TabCtrl_SetCurSel((account_state()->tab_bar),tab_index((account_state()->browser_main)));
}
static void apply_tab_audio(void){
    /* Per-WebContents muting covers pages within an account; the shell also
       gates Windows audio sessions by the selected account's process tree. */
    for(int pass=0;pass<2;pass++)for(int i=0;i<(account_state()->browser_count);i++){
        int audible=(account_state()->account_audio_active)&&(account_state()->tabs)[i].browser==(account_state()->browser_main);
        if(audible!=pass)continue;
        cef_browser_host_t *host=(account_state()->tabs)[i].browser->get_host((account_state()->tabs)[i].browser);
        if(host){if(host->is_audio_muted(host)==audible)host->set_audio_muted(host,!audible);host->base.release(&host->base);}
    }
}
static void select_tab(int index) {
    if(index<0||index>=(account_state()->browser_count))return;
    (account_state()->browser_main)=(account_state()->tabs)[index].browser;
    apply_tab_audio();
    TabCtrl_SetCurSel((account_state()->tab_bar),index);
    SetWindowTextW((account_state()->address_edit),(account_state()->tabs)[index].url);
    set_caption((account_state()->tabs)[index].title);
    wcscpy((account_state()->load_state),(account_state()->tabs)[index].state);
    EnableWindow((account_state()->buttons)[0],(account_state()->browser_main)->can_go_back((account_state()->browser_main)));
    EnableWindow((account_state()->buttons)[1],(account_state()->browser_main)->can_go_forward((account_state()->browser_main)));
    layout();update_status();
    cef_browser_host_t *host=(account_state()->browser_main)->get_host((account_state()->browser_main));
    if(host){host->set_focus(host,1);host->base.release(&host->base);}
}
static void CEF_CALLBACK before_command(cef_app_t *self,const cef_string_t *type,cef_command_line_t *line) {
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)self;
    append_switch(line,L"no-sandbox",NULL);
    append_switch(line,L"ppapi-flash-path",(account_state()->flash_path));
    append_switch(line,L"ppapi-flash-version",L"34.0.0.376");
    append_switch(line,L"allow-outdated-plugins",NULL);
    append_switch(line,L"always-authorize-plugins",NULL);
    append_switch(line,L"disable-component-update",NULL);
    append_switch(line,L"disable-background-networking",NULL);
    append_switch(line,L"disable-default-apps",NULL);
    append_switch(line,L"disable-direct-composition",NULL);
    append_switch(line,L"disable-background-timer-throttling",NULL);
    append_switch(line,L"disable-renderer-backgrounding",NULL);
    append_switch(line,L"disable-features",L"MimeHandlerViewInCrossProcessFrame");
    if(!type||!type->length)append_switch(line,L"allow-file-access-from-files",NULL);
    line->base.release(&line->base);
}
static void CEF_CALLBACK before_child(cef_browser_process_handler_t *self,cef_command_line_t *line){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    append_switch(line,L"shared-key",fl_binding_key());
    wchar_t value[32];_snwprintf(value,31,L"%lu",GetCurrentProcessId());append_switch(line,L"shared-owner",value);
    if(account_state()->scale_fixture)append_switch(line,L"flashlite-scale-fixture",account_state()->scale_fixture_url);
    line->base.release(&line->base);
}
static cef_browser_process_handler_t* CEF_CALLBACK get_process(cef_app_t *self){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));(void)self;return &(account_state()->process_handler);}
static cef_life_span_handler_t* CEF_CALLBACK get_life(cef_client_t *self){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));(void)self;return &(account_state()->life_handler);}
static cef_display_handler_t* CEF_CALLBACK get_display(cef_client_t *self){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));(void)self;return &(account_state()->display_handler);}
static cef_load_handler_t* CEF_CALLBACK get_load(cef_client_t *self){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));(void)self;return &(account_state()->load_handler);}
static cef_keyboard_handler_t* CEF_CALLBACK get_keyboard(cef_client_t *self){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));(void)self;return &(account_state()->keyboard_handler);}
static cef_render_process_handler_t* CEF_CALLBACK get_render(cef_app_t *self){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));(void)self;return &(account_state()->render_handler);}
static void scale_trace(const char *event,int value){
    if(!(account_state()->scale_fixture))return;wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH-1,L"%ls\\tests\\scale-bootstrap.log",(account_state()->app_dir));
    FILE *f=_wfopen(path,L"ab");if(f){fprintf(f,"%lu %s=%d\n",GetCurrentProcessId(),event,value);fclose(f);}
}
static wchar_t *quality_script(void){
    HRSRC resource=FindResourceW(NULL,MAKEINTRESOURCEW(203),RT_RCDATA);
    DWORD bytes=resource?SizeofResource(NULL,resource):0;
    const char *data=resource?LockResource(LoadResource(NULL,resource)):NULL;
    if(!data||!bytes)return NULL;
    int n=MultiByteToWideChar(CP_UTF8,0,data,bytes,NULL,0);
    wchar_t *text=calloc(n+200,sizeof(wchar_t));if(!text)return NULL;
    int prefix=swprintf(text,100,L"window.__flashliteQualityInitial=%d;\n",(account_state()->flash_quality));
    MultiByteToWideChar(CP_UTF8,0,data,bytes,text+prefix,n);
    _snwprintf(text+prefix+n,99,L"\nwindow.__flashliteQuality.set(%d);",(account_state()->flash_quality));
    return text;
}
static void quality_apply(cef_browser_t *browser){
    if(!browser||(account_state()->closing))return;wchar_t *text=quality_script();if(!text)return;
    cef_string_t code=cef_text(text),source=cef_text(L"flashlite://flash-quality");
    int64 identifiers[128];size_t count=128;browser->get_frame_identifiers(browser,&count,identifiers);if(count>128)count=128;
    for(size_t i=0;i<count;i++){
        cef_frame_t *frame=browser->get_frame_byident(browser,identifiers[i]);if(!frame)continue;
        frame->execute_java_script(frame,&code,&source,1);frame->base.release(&frame->base);
    }
    free(text);
}
static void choose_quality(int value){
    if(value<1||value>3)return;(account_state()->flash_quality)=value;
    wchar_t number[4];swprintf(number,4,L"%d",value);
    WritePrivateProfileStringW(L"Player",L"FlashQuality",number,(account_state()->settings_path));
    for(int i=0;i<(account_state()->browser_count);i++){(account_state()->tabs)[i].quality_tick=0;quality_apply((account_state()->tabs)[i].browser);}
    embedded_status();
}
static void choose_battle_background(int enabled){
    if(!fl_battle_bg_set_enabled(enabled)){
        MessageBoxW((account_state()->window_main),L"背景图片无法读取。请在自定义背景文件夹中放入 1330 × 845 像素的 background.png，再重试。当前设置保持不变。",L"FlashLite · 战斗背景",MB_OK|MB_ICONWARNING);return;
    }
    WritePrivateProfileStringW(L"Player",L"BattleBackground",enabled?L"1":L"0",(account_state()->settings_path));
    embedded_status();
}
static void choose_world_background(int enabled){
    fl_world_bg_set_enabled(enabled);
    WritePrivateProfileStringW(L"Player",L"WorldBackground",enabled?L"1":L"0",(account_state()->settings_path));
    log_event(enabled?"WORLD_BACKGROUND enabled; refresh to apply":"WORLD_BACKGROUND disabled; refresh to restore");
    embedded_status();
}
static void choose_all_map_backgrounds(int enabled){
    fl_world_bg_set_all(enabled);
    WritePrivateProfileStringW(L"Player",L"AllMapBackgrounds",enabled?L"1":L"0",(account_state()->settings_path));
    log_event(enabled?"ALL_MAP_BACKGROUNDS disabled scenery; refresh to apply":"ALL_MAP_BACKGROUNDS restore previous scenery settings; refresh to apply");
    embedded_status();
}
static void choose_player_visibility(int enabled){
    fl_players_set_enabled(enabled);
    WritePrivateProfileStringW(L"Player",L"NoOtherPlayers",enabled?L"1":L"0",(account_state()->settings_path));
    log_event(enabled?"NO_OTHER_PLAYERS enabled; refresh to apply":"NO_OTHER_PLAYERS disabled; refresh to restore");
    embedded_status();
}
static void CEF_CALLBACK scale_context(cef_render_process_handler_t *self,cef_browser_t *browser,cef_frame_t *frame,cef_v8context_t *context){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)self;cef_string_userfree_t location=frame->get_url(frame);wchar_t url[4096];text_copy(url,4096,location);
    if(location)p_cef_string_userfree_utf16_free(location);
    if(!_wcsnicmp(url,L"https://",8)||!_wcsnicmp(url,L"http://",7)||!_wcsnicmp(url,L"file://",7)){
        wchar_t *text=quality_script();
        if(text){cef_string_t code=cef_text(text),source=cef_text(L"flashlite://flash-quality");
            cef_v8value_t *result=NULL;cef_v8exception_t *exception=NULL;
            context->eval(context,&code,&source,1,&result,&exception);
            if(result)result->base.release(&result->base);if(exception)exception->base.release(&exception->base);free(text);}
    }
    scale_trace("context_allowlisted",needs_game_layout(url));
    if(frame->is_main(frame)&&needs_game_layout(url)){
        HRSRC resource=FindResourceW(NULL,MAKEINTRESOURCEW(201),RT_RCDATA);
        HRSRC artwork=FindResourceW(NULL,MAKEINTRESOURCEW(202),RT_RCDATA);
        DWORD bytes=resource?SizeofResource(NULL,resource):0,art_bytes=artwork?SizeofResource(NULL,artwork):0;
        const char *data=resource?LockResource(LoadResource(NULL,resource)):NULL;
        const char *art_data=artwork?LockResource(LoadResource(NULL,artwork)):NULL;
        scale_trace("resource_bytes",bytes);
        if(data&&bytes){
            int count=MultiByteToWideChar(CP_UTF8,0,data,bytes,NULL,0);
            int art_count=art_data?MultiByteToWideChar(CP_UTF8,0,art_data,art_bytes,NULL,0):0;
            wchar_t *script=calloc(art_count+count+240,sizeof(wchar_t));
            if(script){
                if(art_count)MultiByteToWideChar(CP_UTF8,0,art_data,art_bytes,script,art_count);
                MultiByteToWideChar(CP_UTF8,0,data,bytes,script+art_count,count);
                _snwprintf(script+art_count+count,239,L"\nwindow.__flashliteScale(%d,0,0,%d,%ls);",(account_state()->zoom_percent),browser->get_identifier(browser),(account_state()->native_content_zoom)?L"true":L"false");
                cef_string_t code=cef_text(script),source=cef_text(L"flashlite://game-scale");
                cef_v8value_t *result=NULL;cef_v8exception_t *exception=NULL;
                int ok=context->eval(context,&code,&source,1,&result,&exception);scale_trace("script_ok",ok);
                if(result)result->base.release(&result->base);if(exception)exception->base.release(&exception->base);free(script);}
        }
    }
    browser->base.release(&browser->base);frame->base.release(&frame->base);context->base.release(&context->base);
}

static void connection_reset_current(void){
    AccountLocal *a=account_state();int i=a->browser_main?tab_index(a->browser_main):-1;
    if(i>=0){fl_reconnect_reset(&a->tabs[i].reconnect);a->tabs[i].connection_pending=0;}
}
static void navigate(const wchar_t *url) {
    cef_frame_t *frame;cef_string_t target;
    if(!(account_state()->browser_main)||(account_state()->closing)||!url||!*url)return;
    frame=(account_state()->browser_main)->get_main_frame((account_state()->browser_main));if(!frame)return;
    connection_reset_current();target=cef_text(url);frame->load_url(frame,&target);frame->base.release(&frame->base);
}
static int owns_foreground(void) {
    HWND foreground=GetForegroundWindow();
    return (account_state()->window_main)&&foreground&&GetAncestor(foreground,GA_ROOT)==(account_state()->window_main);
}
static void fullscreen_hotkeys(int foreground) {
    /* System hotkeys still arrive when an out-of-process Flash child has
       keyboard focus. Register F11 only while our root is foreground. Esc is
       never intercepted: the separate hold detector leaves short taps intact. */
    int want_f11=foreground&&!(account_state()->closing)&&!(account_state()->embedded_parent);
    if(!want_f11&&(account_state()->f11_registered)){UnregisterHotKey((account_state()->window_main),HOTKEY_FULLSCREEN);(account_state()->f11_registered)=0;}
    if(want_f11&&!(account_state()->f11_registered))(account_state()->f11_registered)=RegisterHotKey((account_state()->window_main),HOTKEY_FULLSCREEN,MOD_NOREPEAT,VK_F11)!=0;
}
static void layout(void) {
    RECT r;int width,height,bar=(account_state()->fullscreen)?0:88,bottom=(account_state()->fullscreen)?0:28;
    if(!(account_state()->window_main))return;GetClientRect((account_state()->window_main),&r);width=r.right;height=r.bottom;queue_display();
    if((account_state()->embedded_parent)){
        for(int i=0;i<7;i++)ShowWindow((account_state()->buttons)[i],SW_HIDE);
        HWND controls[]={(account_state()->address_combo),(account_state()->speed_combo),(account_state()->speed_label),(account_state()->status_label),(account_state()->tab_bar),(account_state()->close_tab_button),(account_state()->accounts_button)};
        for(unsigned i=0;i<sizeof(controls)/sizeof(*controls);i++)ShowWindow(controls[i],SW_HIDE);
        for(int i=0;i<(account_state()->browser_count);i++){MoveWindow((account_state()->tabs)[i].window,0,0,width,height,TRUE);ShowWindow((account_state()->tabs)[i].window,(account_state()->tabs)[i].browser==(account_state()->browser_main)?SW_SHOW:SW_HIDE);}
        return;
    }
    for(int i=0;i<7;i++)ShowWindow((account_state()->buttons)[i],(account_state()->fullscreen)?SW_HIDE:SW_SHOW);
    ShowWindow((account_state()->address_combo),(account_state()->fullscreen)?SW_HIDE:SW_SHOW);ShowWindow((account_state()->speed_combo),(account_state()->fullscreen)?SW_HIDE:SW_SHOW);
    ShowWindow((account_state()->speed_label),(account_state()->fullscreen)?SW_HIDE:SW_SHOW);ShowWindow((account_state()->status_label),(account_state()->fullscreen)?SW_HIDE:SW_SHOW);
    ShowWindow((account_state()->tab_bar),(account_state()->fullscreen)?SW_HIDE:SW_SHOW);ShowWindow((account_state()->close_tab_button),(account_state()->fullscreen)?SW_HIDE:SW_SHOW);
    ShowWindow((account_state()->accounts_button),(account_state()->fullscreen)?SW_HIDE:SW_SHOW);
    if(!(account_state()->fullscreen)){
        MoveWindow((account_state()->buttons)[0],10,11,42,30,TRUE);MoveWindow((account_state()->buttons)[1],57,11,42,30,TRUE);
        MoveWindow((account_state()->buttons)[2],104,11,52,30,TRUE);MoveWindow((account_state()->buttons)[3],161,11,52,30,TRUE);
        MoveWindow((account_state()->buttons)[4],218,11,82,30,TRUE);
        MoveWindow((account_state()->address_combo),310,12,width-655>100?width-655:100,360,TRUE);
        MoveWindow((account_state()->buttons)[5],width-335,11,52,30,TRUE);
        MoveWindow((account_state()->speed_label),width-272,16,36,25,TRUE);
        MoveWindow((account_state()->speed_combo),width-232,12,104,240,TRUE);
        MoveWindow((account_state()->buttons)[6],width-115,11,103,30,TRUE);
        MoveWindow((account_state()->status_label),12,height-26,width-24,24,TRUE);
        MoveWindow((account_state()->tab_bar),10,51,width-260,34,TRUE);
        MoveWindow((account_state()->accounts_button),width-245,53,122,28,TRUE);
        MoveWindow((account_state()->close_tab_button),width-115,53,103,28,TRUE);
    }
    for(int i=0;i<(account_state()->browser_count);i++){
        MoveWindow((account_state()->tabs)[i].window,0,bar,width,height-bar-bottom,TRUE);
        ShowWindow((account_state()->tabs)[i].window,(account_state()->tabs)[i].browser==(account_state()->browser_main)?SW_SHOW:SW_HIDE);
    }
}
static void toggle_fullscreen(void) {
    if(!(account_state()->fullscreen)){
        MONITORINFO monitor={sizeof(MONITORINFO)};GetWindowPlacement((account_state()->window_main),&(account_state()->previous_placement));
        (account_state()->previous_style)=GetWindowLongW((account_state()->window_main),GWL_STYLE);
        GetMonitorInfoW(MonitorFromWindow((account_state()->window_main),MONITOR_DEFAULTTONEAREST),&monitor);
        (account_state()->fullscreen)=1;SetWindowLongW((account_state()->window_main),GWL_STYLE,(account_state()->previous_style)&~WS_OVERLAPPEDWINDOW);
        SetWindowPos((account_state()->window_main),HWND_TOP,monitor.rcMonitor.left,monitor.rcMonitor.top,
                     monitor.rcMonitor.right-monitor.rcMonitor.left,monitor.rcMonitor.bottom-monitor.rcMonitor.top,SWP_FRAMECHANGED);
    }else{
        (account_state()->fullscreen)=0;SetWindowLongW((account_state()->window_main),GWL_STYLE,(account_state()->previous_style));
        SetWindowPlacement((account_state()->window_main),&(account_state()->previous_placement));
        SetWindowPos((account_state()->window_main),NULL,0,0,0,0,SWP_NOMOVE|SWP_NOSIZE|SWP_NOZORDER|SWP_FRAMECHANGED);
    }
    escape_hold_reset(&(account_state()->escape_hold));
    layout();fullscreen_hotkeys(owns_foreground());
    log_event((account_state()->fullscreen)?"fullscreen on":"fullscreen off");
}
static void update_status(void) {
    if((account_state()->embedded_parent))return; /* The shell owns the visible toolbar. */
    wchar_t text[420];DWORD pid=0;LONG hooks=0;
    if(speed_plugin_status(&pid,&hooks))
        _snwprintf(text,419,L"%ls    |    Flash 已运行 · 倍速时钟已接入    |    %.3g×    |    F11 全屏 / 长按 Esc 1秒退出",(account_state()->load_state),speed_get());
    else _snwprintf(text,419,L"%ls    |    等待 Flash 游戏    |    倍速 %.3g×（进入游戏后生效）",(account_state()->load_state),speed_get());
    fl_set_text_changed((account_state()->status_label),text);
}
static void CEF_CALLBACK on_created(cef_life_span_handler_t *self,cef_browser_t *browser) {
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)self;
    if(!browser->is_popup(browser))account_state()->pending_initial=0;
    if(browser->is_popup(browser)&&(account_state()->pending_popups)>0)(account_state()->pending_popups)--;
    if((account_state()->browser_count)>=32){browser->base.release(&browser->base);return;}
    int index=(account_state()->browser_count)++;
    ZeroMemory(&(account_state()->tabs)[index],sizeof((account_state()->tabs)[index]));
    (account_state()->tabs)[index].browser=browser;
    fl_diagnostics_content(FL_DIAG_PAGE_CREATED,browser->get_identifier(browser),(account_state()->browser_count));
    cef_browser_host_t *host=browser->get_host(browser);
    (account_state()->tabs)[index].window=host->get_window_handle(host);host->set_audio_muted(host,1);host->base.release(&host->base);
    wcscpy((account_state()->tabs)[index].title,L"新页面");wcscpy((account_state()->tabs)[index].state,L"正在加载…");
    rebuild_tabs();select_tab(index);
    queue_display();
    log_event(browser->is_popup(browser)?"popup tab created":"main browser created");
    if((account_state()->closing)){host=browser->get_host(browser);host->close_browser(host,1);host->base.release(&host->base);}
}
static void CEF_CALLBACK on_closed(cef_life_span_handler_t *self,cef_browser_t *browser) {
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    if(account_state()->native_first_browser_id==browser->get_identifier(browser))native_first_bind(0);
    if(account_state()->native_task_gift_browser_id==browser->get_identifier(browser))native_task_gift_bind(0);
    int index=tab_index(browser),was_active=is_main_browser(browser);(void)self;
    fl_diagnostics_content(FL_DIAG_PAGE_CLOSED,browser->get_identifier(browser),(account_state()->browser_count));
    if(index>=0){
        if(was_active)(account_state()->browser_main)=NULL;
#ifndef FL_RECORDER_ONLY
        fl_replay_capture_reset(&(account_state()->tabs)[index].replay,NULL);
        fl_replay_clear_received(browser->get_identifier(browser));
#endif
        (account_state()->tabs)[index].browser->base.release(&(account_state()->tabs)[index].browser->base);
        memmove((account_state()->tabs)+index,(account_state()->tabs)+index+1,((account_state()->browser_count)-index-1)*sizeof(*(account_state()->tabs)));(account_state()->browser_count)--;
        rebuild_tabs();
        if((account_state()->browser_count)&&!(account_state()->closing))select_tab(was_active?(index<(account_state()->browser_count)?index:(account_state()->browser_count)-1):tab_index((account_state()->browser_main)));
    }
    browser->base.release(&browser->base);
    log_event("tab closed");
    if(!(account_state()->browser_count)){(account_state()->closing)=1;shared_finish_account();}
}
static int CEF_CALLBACK do_close(cef_life_span_handler_t *self,cef_browser_t *browser) {
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)self;
    int index=tab_index(browser);
    /* Each browser is a child of our tab host. Destroy only its child window;
       CEF's default WM_CLOSE would otherwise close the whole application. */
    if(index>=0)DestroyWindow((account_state()->tabs)[index].window);
    browser->base.release(&browser->base);
    return 1;
}
/* Only the exact packaged home document receives UI state. Do not navigate
   or reload a tab to change colours. No account details go to game pages. */
static int home_frame(cef_frame_t *frame){
    if(!frame||!frame->is_main(frame))return 0;
    const wchar_t *home=account_state()->home_url;
    cef_string_userfree_t url=frame->get_url(frame);
    int ok=url&&url->length==wcslen(home)&&!memcmp(home,url->str,url->length*sizeof(*home));
    if(url)p_cef_string_userfree_utf16_free(url);
    return ok;
}
static void apply_home_theme(BrowserTab *tab,int theme,int force){
    AccountLocal *a=account_state();
    if(a->closing||!tab->browser||wcscmp(tab->url,a->home_url))return;
    if(!force&&tab->home_theme==theme+1&&!wcscmp(tab->home_name,a->active_profile.name))return;
    cef_frame_t *frame=tab->browser->get_main_frame(tab->browser);
    if(!frame)return;
    if(home_frame(frame)){
        /* Encode UTF-16 code units including quotes, newlines and surrogate pairs. */
        wchar_t script[1280],name[64*6+1];
        size_t n=0;
        for(;n<63&&a->active_profile.name[n];n++)
            swprintf(name+n*6,7,L"\\u%04x",(unsigned)a->active_profile.name[n]);
        name[n*6]=0;
        int len=swprintf(script,ARRAYSIZE(script),
            L"if(document.URL.indexOf('file:///')===0&&typeof window.flashLiteApply==='function')"
            L"{window.flashLiteApply(%d,'%ls');%ls}",theme,name,force?
            /* Only the completed local navigation can release the first show.
               Decode the visible artwork and let CEF present a themed frame. */
            L"(function(){var pics=Array.from(document.images).filter(function(i){return i.offsetWidth&&i.decode;});"
            L"Promise.all(pics.map(function(i){return i.decode().catch(function(){});})).then(function(){"
            L"requestAnimationFrame(function(){requestAnimationFrame(function(){console.log('FL_HOME_PAINTED');});});"
            L"});})();":L"");
        if(len>0){
            cef_string_t code=cef_text(script),source=cef_text(L"flashlite://home-style");
            frame->execute_java_script(frame,&code,&source,1);
            tab->home_theme=theme+1;
            lstrcpynW(tab->home_name,a->active_profile.name,ARRAYSIZE(tab->home_name));
        }
    }
    frame->base.release(&frame->base);
}
static void tick_home_style(ULONGLONG now){
    AccountLocal *a=account_state();
    if(a->closing||!fl_poll_due(now,&a->home_style_tick,1000))return;
    int theme=-1;
    for(int i=0;i<a->browser_count;i++){
        if(wcscmp(a->tabs[i].url,a->home_url))continue;
        if(theme<0)theme=fl_theme_get();
        apply_home_theme(&a->tabs[i],theme,0);
    }
}
static int home_popup(const cef_string_t *url,cef_browser_t *browser,cef_frame_t *frame,int gesture){
    AccountLocal *a=account_state();
    size_t prefix=wcslen(a->home_url);
    if(!url||url->length<=prefix||url->length>=4096||
       memcmp(url->str,a->home_url,prefix*sizeof(wchar_t)))return 0;
    wchar_t target[4096];
    text_copy(target,ARRAYSIZE(target),url);
    const wchar_t *command=target+prefix;
    if(wcslen(target)!=url->length)return 0;
    int action=0,theme=-1;
    if(!wcscmp(command,L"#open-swf"))action=ID_OPEN;
    else if(!wcscmp(command,L"#diagnostics"))action=ID_DIAGNOSTICS;
    else if(!wcscmp(command,L"#theme-leaf"))theme=0;
    else if(!wcscmp(command,L"#theme-simple"))theme=1;
    else if(!wcscmp(command,L"#theme-classic"))theme=2;
#ifndef FL_RECORDER_ONLY
    else if(!wcscmp(command,L"#daily-helper"))action=ID_HOME_HELPER;
#endif
    else return 0;
    if(a->closing||!gesture||!is_main_browser(browser)||!home_frame(frame))return 1;
    if(theme>=0){
        if(!fl_theme_set(theme))
            PostMessageW(a->window_main,WM_COMMAND,ID_THEME_ERROR,0);
        int index=tab_index(browser);
        if(index>=0)apply_home_theme(&a->tabs[index],fl_theme_get(),1);
    }
#ifndef FL_RECORDER_ONLY
    else if(action==ID_HOME_HELPER){
        if(a->embedded_parent)PostMessageW(a->shell_window,WM_FL_SHELL,FL_SHELL_HOME_DAILY,(LPARAM)a->window_main);
    }
#endif
    else PostMessageW(a->window_main,WM_COMMAND,action,0);
    return 1;
}
static int CEF_CALLBACK before_popup(cef_life_span_handler_t *self,cef_browser_t *browser,cef_frame_t *frame,
        const cef_string_t *url,const cef_string_t *name,cef_window_open_disposition_t disposition,
        int user_gesture,const cef_popup_features_t *features,cef_window_info_t *info,
        cef_client_t **popup_client,cef_browser_settings_t *settings,cef_dictionary_value_t **extra,int *no_access) {
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)self;(void)name;(void)disposition;
    (void)features;(void)popup_client;(void)no_access;
    int cancel=(account_state()->closing)||(account_state()->browser_count)+(account_state()->pending_popups)>=16;
    if(home_popup(url,browser,frame,user_gesture))cancel=1;
    if(!cancel){
        RECT r;GetClientRect((account_state()->window_main),&r);
        info->parent_window=(account_state()->window_main);info->style=WS_CHILD|WS_VISIBLE|WS_CLIPCHILDREN|WS_CLIPSIBLINGS;
        info->ex_style=0;info->x=0;info->y=((account_state()->fullscreen)||(account_state()->embedded_parent))?0:88;
        info->width=r.right;info->height=r.bottom-(((account_state()->fullscreen)||(account_state()->embedded_parent))?0:116);
        info->menu=NULL;info->windowless_rendering_enabled=0;
        settings->plugins=STATE_ENABLED;
        (account_state()->pending_popups)++;
    }
    /* Let Chromium create the actual browsing context. This preserves opener,
       POST bodies, named-window reuse and the inherited login/session context.
       Delayed login callbacks are allowed even after the click gesture expires. */
    browser->base.release(&browser->base);frame->base.release(&frame->base);
    if(extra&&*extra)(*extra)->base.release(&(*extra)->base);
    return cancel;
}
static void CEF_CALLBACK address_changed(cef_display_handler_t *self,cef_browser_t *browser,cef_frame_t *frame,const cef_string_t *url){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    wchar_t text[4096];(void)self;
    int index=tab_index(browser);
    if(index>=0&&frame->is_main(frame)){
        text_copy(text,4096,url);
        BrowserTab *t=&account_state()->tabs[index];
        if(wcscmp(t->url,text)){memset(&t->health,0,sizeof(t->health));t->home_theme=0;}
        wcscpy(t->url,text);t->connection_pending=0;
        if(fl_reconnect_entry(text)&&t->reconnect.phase==FL_RECON_IDLE)lstrcpynW(t->reconnect_url,text,4096);
        if(is_main_browser(browser))SetWindowTextW((account_state()->address_edit),text);
        queue_display();
    }
    browser->base.release(&browser->base);frame->base.release(&frame->base);
}
static void CEF_CALLBACK title_changed(cef_display_handler_t *self,cef_browser_t *browser,const cef_string_t *title){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    wchar_t page[250];(void)self;text_copy(page,250,title);
    int index=tab_index(browser);
    if(index>=0){text_copy((account_state()->tabs)[index].title,160,title);if(!*(account_state()->tabs)[index].title)wcscpy((account_state()->tabs)[index].title,L"新页面");rebuild_tabs();}
    if(is_main_browser(browser))set_caption(page);
    browser->base.release(&browser->base);
}
static void CEF_CALLBACK main_load_started(cef_load_handler_t *self,cef_browser_t *browser,cef_frame_t *frame,cef_transition_type_t transition){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)self;
    if(frame->is_main(frame)&&account_state()->native_first_browser_id==browser->get_identifier(browser))native_first_bind(0);
    if(frame->is_main(frame)&&account_state()->native_task_gift_browser_id==browser->get_identifier(browser))native_task_gift_bind(0);
#ifndef FL_RECORDER_ONLY
    int replay_index=tab_index(browser);
    if(replay_index>=0){
        FLReplayCapture *replay=&(account_state()->tabs)[replay_index].replay;
        int64 id=frame->get_identifier(frame);
        if(frame->is_main(frame))fl_replay_clear_received(browser->get_identifier(browser));
        if(frame->is_main(frame)||id==replay->preferred_frame)
            fl_replay_capture_reset(replay,account_state()->shell_window);
    }
#endif
    if(frame->is_main(frame)){int index=tab_index(browser);if(index>=0){(account_state()->tabs)[index].quality_tick=0;(account_state()->tabs)[index].connection_pending=0;}fl_diagnostics_content(FL_DIAG_MAIN_LOAD,browser->get_identifier(browser),(int)transition);}
    browser->base.release(&browser->base);frame->base.release(&frame->base);
}
static void CEF_CALLBACK loading_changed(cef_load_handler_t *self,cef_browser_t *browser,int loading,int back,int forward){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)self;int index=tab_index(browser);
    if(!loading){queue_display();quality_apply(browser);(account_state()->autofill_tick)=0;
        if(index>=0&&!wcscmp(account_state()->tabs[index].url,account_state()->home_url))
            apply_home_theme(&account_state()->tabs[index],fl_theme_get(),1);
        if(index>=0){BrowserTab *t=&account_state()->tabs[index];
            if(t->reconnect.phase!=FL_RECON_IDLE&&!fl_reconnect_entry(t->url)&&!t->error)fl_reconnect_halt(&t->reconnect);}}
    if(index>=0){if(loading)(account_state()->tabs)[index].error=0;if(!(account_state()->tabs)[index].error)wcscpy((account_state()->tabs)[index].state,loading?L"正在加载…":L"就绪");}
    if(is_main_browser(browser)){
        wcscpy((account_state()->load_state),index>=0?(account_state()->tabs)[index].state:L"就绪");
        EnableWindow((account_state()->buttons)[0],back);EnableWindow((account_state()->buttons)[1],forward);update_status();
    }
    browser->base.release(&browser->base);
}
static void CEF_CALLBACK load_error(cef_load_handler_t *self,cef_browser_t *browser,cef_frame_t *frame,
       cef_errorcode_t code,const cef_string_t *error,const cef_string_t *url){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)self;(void)error;(void)url;
    int index=tab_index(browser);
    if(index>=0&&frame->is_main(frame)&&code!=ERR_ABORTED){
        (account_state()->tabs)[index].error=1;
        _snwprintf((account_state()->tabs)[index].state,179,L"页面加载失败（%d），可刷新重试",(int)code);
        if(is_main_browser(browser)){wcscpy((account_state()->load_state),(account_state()->tabs)[index].state);update_status();}
        char event[100];snprintf(event,sizeof(event),"main-frame load error browser=%d code=%d",browser->get_identifier(browser),(int)code);log_event(event);
    }
    browser->base.release(&browser->base);frame->base.release(&frame->base);
}
static void update_native_activity_timer(AccountLocal *a){
    if(a->native_gates_running||a->native_task_gift_browser_id||a->native_first_browser_id)SetTimer(a->window_main,9,100,NULL);
    else KillTimer(a->window_main,9);
    fl_shared_priority(a->window_main,a->account_presentation_active);
}
static void native_gates_host_enabled(int enabled){
    AccountLocal *a=account_state();enabled=!!enabled;
    if(a->native_gates_running==enabled)return;
    a->native_gates_running=enabled;a->native_gates_pulse_pending=0;a->native_gates_log_tick=0;
    update_native_activity_timer(a);
    log_event(enabled?"NATIVE_GATES_HOST_PULSE started":"NATIVE_GATES_HOST_PULSE stopped");
}
static void native_gates_host_pulse(void){
    AccountLocal *a=account_state();if(!a->native_gates_running||a->closing)return;
    ULONGLONG now=GetTickCount64();
    /* At most one outstanding call; a stalled renderer cannot build a queue. */
    if(a->native_gates_pulse_pending&&now-a->native_gates_pulse_tick<2000)return;
    cef_frame_t *frame=a->browser_main?a->browser_main->get_main_frame(a->browser_main):NULL;
    if(!frame){native_gates_host_enabled(0);return;}
    a->native_gates_pulse_pending=1;a->native_gates_pulse_tick=now;
    wchar_t script[2800];_snwprintf(script,2799,
        L"(function(){var active=-1,r={code:'unavailable'},hits=[];function scan(w,d){if(d>4)return;try{var a=w.document.querySelectorAll('object,embed');for(var i=0;i<a.length;i++)if(typeof a[i].__flashliteGatesV1==='function')hits.push(a[i]);for(var j=0;j<w.frames.length&&j<16;j++)scan(w.frames[j],d+1);}catch(e){}}try{scan(window,0);if(hits.length===1){r=hits[0].__flashliteGatesV1('pulse-%llu','pulse');active=r&&r.autoRunning===true?1:r&&r.autoRunning===false?0:-1;}}catch(e){r={code:'bridge_error'};}"
        L"var s=r||{};console.log('FLASHLITE_GATES_PULSE_ACK %llu '+active+' '+JSON.stringify({code:s.code,state:s.actionState,block:s.blockedBy,count:s.autoCount,batch:s.autoBatch,replies:s.replies,busy:s.busy,sending:s.sending,selling:s.selling,queued:s.queued,pulses:s.hostPulses,waiting:s.waiting}));})();",now,now);
    cef_string_t code=cef_text(script),source=cef_text(L"flashlite://native-gates-pulse");
    frame->execute_java_script(frame,&code,&source,1);frame->base.release(&frame->base);
}
static void native_task_gift_bind(int browser_id){
    AccountLocal *a=account_state();
    if(a->native_task_gift_browser_id==browser_id)return;
    a->native_task_gift_browser_id=browser_id;a->native_task_gift_pulse_tick=0;
    update_native_activity_timer(a);
    log_event(browser_id?"NATIVE_TASK_GIFT_HOST_PULSE started":"NATIVE_TASK_GIFT_HOST_PULSE stopped");
}
static void native_first_bind(int browser_id){
    AccountLocal *a=account_state();
    if(a->native_first_browser_id==browser_id)return;
    a->native_first_browser_id=browser_id;a->native_first_pulse_tick=a->native_first_last_tick=0;
    update_native_activity_timer(a);
    log_event(browser_id?"ARENA_FIRST_HOST_PULSE started":"ARENA_FIRST_HOST_PULSE stopped");
}
/* Independent browser bindings. The host can drive or stop an existing
   rotation only. The initial click must occur on the game's arena screen. */
static void native_activity_host_call(int stop,int first){
    AccountLocal *a=account_state();
    int bound=first?a->native_first_browser_id:a->native_task_gift_browser_id;
    ULONGLONG *pending=first?&a->native_first_pulse_tick:&a->native_task_gift_pulse_tick;
    if(!bound||a->closing)return;
    ULONGLONG now=GetTickCount64();
    if(!stop&&*pending&&now-*pending<2000)return;
    if(first&&!stop&&now-a->native_first_last_tick<240)return;
    cef_frame_t *frame=NULL;
    for(int i=0;i<a->browser_count;i++){
        cef_browser_t *browser=a->tabs[i].browser;
        if(browser->get_identifier(browser)==bound){frame=browser->get_main_frame(browser);break;}
    }
    if(first){if(!frame)native_first_bind(0);else a->native_first_last_tick=now;}
    else if(!frame||stop)native_task_gift_bind(0);
    if(!frame)return;
    if(!stop||first)*pending=now;
    wchar_t script[1550];_snwprintf(script,1549,
        L"(function(){var callback='%ls',result=-1,hits=[],seen=[];function scan(w,d){if(d>4||seen.length>=16||seen.indexOf(w)>=0)return;seen.push(w);try{var a=w.document.querySelectorAll('object,embed');for(var i=0;i<a.length;i++){try{if(typeof a[i][callback]==='function')hits.push(a[i]);}catch(e){}}for(var j=0;j<w.frames.length&&j<16;j++)scan(w.frames[j],d+1);}catch(e){}}"
        L"try{scan(window,0);if(hits.length===1){var running=hits[0][callback](!!%d);result=running===true?1:running===false?0:-1;}}catch(e){}console.log('%ls %llu '+result);})();",first?L"__flashliteArenaFirstV1":L"__flashliteTaskGiftPulseV1",stop,first?L"FLASHLITE_ARENA_FIRST_ACK":L"FLASHLITE_TASK_GIFT_PULSE_ACK",now);
    cef_string_t code=cef_text(script),source=cef_text(first?L"flashlite://arena-first-pulse":L"flashlite://task-gift-pulse");
    frame->execute_java_script(frame,&code,&source,1);frame->base.release(&frame->base);
}
static void native_task_gift_host_call(int stop){native_activity_host_call(stop,0);}
static void native_first_console(cef_browser_t *browser,const wchar_t *origin,const wchar_t *text){
    AccountLocal *a=account_state();int browser_id=browser->get_identifier(browser);
    if(!wcscmp(text,L"FLASHLITE_ARENA_FIRST_STATE 1")&&is_main_browser(browser)&&!a->closing){
        native_first_bind(browser_id);return;
    }
    if(a->native_first_browser_id!=browser_id)return;
    if(!wcscmp(text,L"FLASHLITE_ARENA_FIRST_STATE 0")){native_first_bind(0);return;}
    unsigned long long tick=0;int running=-1;
    if(!wcscmp(origin,L"flashlite://arena-first-pulse")&&swscanf(text,L"FLASHLITE_ARENA_FIRST_ACK %llu %d",&tick,&running)==2&&
       a->native_first_pulse_tick&&tick==a->native_first_pulse_tick){
        a->native_first_pulse_tick=0;
        if(running==0)native_first_bind(0);
    }
}
static void native_task_gift_console(cef_browser_t *browser,const wchar_t *origin,const wchar_t *text){
    AccountLocal *a=account_state();int browser_id=browser->get_identifier(browser);
    if(!wcscmp(text,L"FLASHLITE_TASK_GIFT_STATE 1")&&is_main_browser(browser)&&!a->closing){native_task_gift_bind(browser_id);return;}
    if(a->native_task_gift_browser_id!=browser_id)return;
    if(!wcscmp(text,L"FLASHLITE_TASK_GIFT_STATE 0")){native_task_gift_bind(0);return;}
    unsigned long long tick=0;int running=-1;
    if(!wcscmp(origin,L"flashlite://task-gift-pulse")&&swscanf(text,L"FLASHLITE_TASK_GIFT_PULSE_ACK %llu %d",&tick,&running)==2&&
       a->native_task_gift_pulse_tick&&tick==a->native_task_gift_pulse_tick){
        a->native_task_gift_pulse_tick=0;
        if(running==0)native_task_gift_bind(0);
    }
}
static void connection_log(BrowserTab *t,const char *event){
    SYSTEMTIME local;GetLocalTime(&local);
    char text[180];snprintf(text,sizeof(text),"CONNECTION %04u-%02u-%02u %02u:%02u:%02u %s browser=%d attempt=%d phase=%d",
        (unsigned)local.wYear,(unsigned)local.wMonth,(unsigned)local.wDay,(unsigned)local.wHour,(unsigned)local.wMinute,(unsigned)local.wSecond,
        event,t->browser->get_identifier(t->browser),t->reconnect.attempts,t->reconnect.phase);log_event(text);
}
/* Only inspect the visible game surface. Hidden/covered accounts use the
   independent game heartbeat. Pixel samples stay in process memory. */
static int game_surface_black(HWND game){
    RECT r;POINT origin={0};HWND root=game?GetAncestor(game,GA_ROOT):NULL;
    if(!root||root!=GetForegroundWindow()||IsIconic(root)||!IsWindowVisible(game)||
       !GetClientRect(game,&r)||r.right<320||r.bottom<200||!ClientToScreen(game,&origin))return 0;
    for(int y=0;y<3;y++)for(int x=0;x<3;x++){
        POINT point={origin.x+1+(r.right-3)*x/2,origin.y+1+(r.bottom-3)*y/2};
        HWND hit=WindowFromPoint(point);
        if(hit!=game&&!IsChild(game,hit))return 0;
    }
    HDC screen=GetDC(NULL);if(!screen)return 0;
    HDC memory=CreateCompatibleDC(screen);
    BITMAPINFO info={0};info.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
    info.bmiHeader.biWidth=96;info.bmiHeader.biHeight=-64;info.bmiHeader.biPlanes=1;info.bmiHeader.biBitCount=32;info.bmiHeader.biCompression=BI_RGB;
    DWORD *pixels=NULL;HBITMAP bitmap=CreateDIBSection(screen,&info,DIB_RGB_COLORS,(void**)&pixels,NULL,0);
    int black=0;
    if(memory&&bitmap&&pixels){
        HGDIOBJ old=SelectObject(memory,bitmap);
        if(old&&old!=HGDI_ERROR){
            SetStretchBltMode(memory,COLORONCOLOR);
            if(StretchBlt(memory,0,0,96,64,screen,origin.x,origin.y,r.right,r.bottom,SRCCOPY)&&GdiFlush()){
                black=1;
                for(int i=0;i<96*64;i++)if(pixels[i]&0x00f8f8f8){black=0;break;}
            }
            SelectObject(memory,old);
        }
    }
    if(bitmap)DeleteObject(bitmap);
    if(memory)DeleteDC(memory);
    ReleaseDC(NULL,screen);return black;
}
static void connection_reply(cef_browser_t *browser,const wchar_t *origin,const wchar_t *text){
    AccountLocal *a=account_state();int i=tab_index(browser),signal=-1;unsigned long long token=0;
    if(i<0||wcscmp(origin,L"flashlite://connection")||swscanf(text,L"FLASHLITE_CONNECTION %llu %d",&token,&signal)!=2||signal<0||signal>3)return;
    BrowserTab *t=&a->tabs[i];
    if(!t->connection_pending||token!=t->connection_pending||!fl_reconnect_entry(t->url))return;
    t->connection_pending=0;int before=t->reconnect.phase;
    ULONGLONG now=GetTickCount64();
    if(signal==FL_CONN_ONLINE)fl_health_online(&t->health,now);
    int action=fl_reconnect_sample(&t->reconnect,signal,now);
    if(action&FL_RECON_STOP){
        if(a->native_task_gift_browser_id==browser->get_identifier(browser))native_task_gift_host_call(1);
        if(is_main_browser(browser)){native_gates_host_enabled(0);PostMessageW(a->window_main,WM_FL_CONTROL,FL_CONTROL_NATIVE_GATES_STOP,0);}
        if(signal!=FL_CONN_MANUAL)connection_log(t,"disconnect_detected");
    }
    if(before!=FL_RECON_HALTED&&signal==FL_CONN_MANUAL)connection_log(t,"manual_login_required");
    if(action&FL_RECON_RECOVERED){lstrcpynW(t->state,L"已恢复游戏连接",180);connection_log(t,"recovered");}
    if(before==FL_RECON_COOLDOWN&&t->reconnect.phase==FL_RECON_WAIT)connection_log(t,"retry_after_cooldown");
    if(before!=FL_RECON_COOLDOWN&&t->reconnect.phase==FL_RECON_COOLDOWN)connection_log(t,"retry_cooldown");
    if(before!=t->reconnect.phase)embedded_status();
}
#include "task_board.h"
static void connection_tick(ULONGLONG now){
    AccountLocal *a=account_state();if(a->closing)return;
    for(int i=0;i<a->browser_count;i++){
        BrowserTab *t=&a->tabs[i];int before=t->reconnect.phase;
        int action=fl_reconnect_tick(&t->reconnect,now);
        if(before==FL_RECON_IDLE&&t->health.next_check&&now>=t->health.next_check&&
           fl_reconnect_entry(t->url)&&!wcscmp(t->url,t->reconnect_url)){
            HWND surface=t->window;
            int reason=fl_health_check(&t->health,now,game_surface_black(surface));
            if(reason){
                connection_log(t,reason==FL_HEALTH_BLACK?"health_persistent_black":"health_game_unresponsive");
                fl_reconnect_wait(&t->reconnect,now);
                if(t->reconnect.phase==FL_RECON_WAIT){
                    t->reconnect.hits=2;t->reconnect.deadline=now;
                    action=fl_reconnect_tick(&t->reconnect,now);
                }
            }
        }
        if(action&FL_RECON_RELOAD){
            /* A user navigation or login redirect must never be pulled back. */
            if(!fl_reconnect_entry(t->reconnect_url)||(!fl_reconnect_entry(t->url)&&!t->error)){
                fl_reconnect_halt(&t->reconnect);connection_log(t,"entry_unavailable");
            }else{
                cef_frame_t *frame=t->browser->get_main_frame(t->browser);
                if(frame){
                    t->connection_pending=0;t->connection_poll=now+3000;t->error=0;
                    connection_log(t,"reload_original_server");
                    cef_string_t url=cef_text(t->reconnect_url);frame->load_url(frame,&url);frame->base.release(&frame->base);
                }
            }
        }
        if(before!=t->reconnect.phase){
            if(t->reconnect.phase==FL_RECON_HALTED)connection_log(t,"retries_stopped");
            if(t->reconnect.phase==FL_RECON_COOLDOWN)connection_log(t,"retry_cooldown");
            embedded_status();
        }
        if(now<t->connection_poll||!fl_reconnect_entry(t->url))continue;
        if(t->connection_pending&&now-t->connection_sent_at<12000)continue;
        t->connection_poll=now+3000;
        cef_frame_t *frame=t->browser->get_main_frame(t->browser);if(!frame)continue;
        if(is_main_browser(t->browser)){
            wchar_t watch_json[16384];int watch=fl_automation_watch_snapshot(watch_json,16384);
            wchar_t *board=fl_task_board_script(a->profile_dir,watch,watch_json);
            if(board){cef_string_t code=cef_text(board),source=cef_text(L"flashlite://task-board");frame->execute_java_script(frame,&code,&source,1);free(board);}
        }
        ULONGLONG token=++a->connection_serial;t->connection_pending=token;t->connection_sent_at=now;
        wchar_t script[2300];_snwprintf(script,2299,
            L"(function(){var found=[],seen=[];function scan(w,d){if(d>4||seen.length>=16||seen.indexOf(w)>=0)return;seen.push(w);try{var es=w.document.querySelectorAll('object,embed');for(var i=0;i<es.length;i++){try{if(typeof es[i].__flashliteConnectionV1==='function')found.push(es[i]);}catch(e){}}for(var j=0;j<w.frames.length;j++)scan(w.frames[j],d+1);}catch(e){}}scan(window,0);var s=0;if(found.length===1)try{var v=found[0].__flashliteConnectionV1();if(typeof v==='number'&&v>=0&&v<=3&&v===Math.floor(v))s=v;}catch(e){}console.log('FLASHLITE_CONNECTION %llu '+s);})();",(unsigned long long)token);
        cef_string_t code=cef_text(script),source=cef_text(L"flashlite://connection");frame->execute_java_script(frame,&code,&source,1);frame->base.release(&frame->base);
    }
}
static int CEF_CALLBACK console_message(cef_display_handler_t *self,cef_browser_t *browser,cef_log_severity_t level,
       const cef_string_t *message,const cef_string_t *source,int line){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
#ifndef FL_RECORDER_ONLY
    int replay_tab=tab_index(browser);
    if(replay_tab>=0&&fl_replay_capture_reply(&account_state()->tabs[replay_tab].replay,message,source,
            account_state()->profile_dir,account_state()->shell_window)){
        browser->base.release(&browser->base);return 1;
    }
#endif
    wchar_t text[1400];char utf8[5000];(void)self;(void)browser;(void)level;(void)source;(void)line;
    text_copy(text,1400,message);
    wchar_t origin[80];text_copy(origin,80,source);
    int gate_index=tab_index(browser);
    if(gate_index>=0&&is_main_browser(browser)&&!wcscmp(origin,L"flashlite://home-style")&&
       !wcscmp(text,L"FL_HOME_PAINTED")&&!wcscmp(account_state()->tabs[gate_index].url,account_state()->home_url)){
        embedded_status();
        PostMessageW(account_state()->shell_window,WM_FL_SHELL,FL_SHELL_HOME_PAINTED,(LPARAM)account_state()->window_main);
    }
    connection_reply(browser,origin,text);
    int game_page=gate_index>=0&&((account_state()->account_test)||
       !_wcsnicmp((account_state()->tabs)[gate_index].url,L"https://game.huoying.qq.com/",wcslen(L"https://game.huoying.qq.com/"))||
        !_wcsnicmp((account_state()->tabs)[gate_index].url,L"http://game.huoying.qq.com/",wcslen(L"http://game.huoying.qq.com/")));
#ifdef FL_INDRA_VIDEO_TEST
    if(!wcsncmp(text,L"FLASHLITE_INDRA_VIDEO ",21)){
        WideCharToMultiByte(CP_UTF8,0,text,-1,utf8,sizeof(utf8),NULL,NULL);log_event(utf8);
    }
#endif
    if(game_page){
        native_first_console(browser,origin,text);
        if(!wcsncmp(text,L"FLASHLITE_ARENA_FIRST ",wcslen(L"FLASHLITE_ARENA_FIRST "))){
            WideCharToMultiByte(CP_UTF8,0,text,-1,utf8,sizeof(utf8),NULL,NULL);log_event(utf8);
        }
        native_task_gift_console(browser,origin,text);
        if(!wcsncmp(text,L"FLASHLITE_TASK_GIFT ",wcslen(L"FLASHLITE_TASK_GIFT "))){
            WideCharToMultiByte(CP_UTF8,0,text,-1,utf8,sizeof(utf8),NULL,NULL);log_event(utf8);
        }
    }
    if(game_page&&is_main_browser(browser)){
        int running=-1;
        if(!wcscmp(origin,L"flashlite://task-board")){
            unsigned day,mask,reset;wchar_t extra;
            if(swscanf(text,L"FLASHLITE_HUB %u %u %u%lc",&day,&mask,&reset,&extra)==3)
                fl_hub_receipt(account_state()->profile_dir,day,mask,reset);
            unsigned stamp;
            if(swscanf(text,L"FLASHLITE_OBS %u %u %u %u%lc",&day,&stamp,&mask,&reset,&extra)==4)
                fl_daily_observation(account_state()->profile_dir,day,stamp,mask,reset);
        }
        if(!wcscmp(text,L"FLASHLITE_ARENA_RANK_START")||!wcscmp(text,L"FLASHLITE_ARENA_RANK_STOP"))
            PostMessageW(account_state()->shell_window,WM_FL_ARENA_QUICK,!wcscmp(text,L"FLASHLITE_ARENA_RANK_START")?1:2,(LPARAM)account_state()->window_main);
        if(!wcscmp(text,L"FLASHLITE_DAILY_START"))PostMessageW(account_state()->shell_window,WM_FL_ARENA_QUICK,3,(LPARAM)account_state()->window_main);
        if(swscanf(text,L"FLASHLITE_AUTO_GATES_STATE %d",&running)==1&&(running==0||running==1))native_gates_host_enabled(running);
        unsigned long long tick=0;running=-1;
        if(!wcscmp(origin,L"flashlite://native-gates-pulse")&&swscanf(text,L"FLASHLITE_GATES_PULSE_ACK %llu %d",&tick,&running)==2&&
           (account_state()->native_gates_pulse_pending)&&tick==(account_state()->native_gates_pulse_tick)){
            AccountLocal *a=account_state();a->native_gates_pulse_pending=0;
            ULONGLONG now=GetTickCount64();
            if(!a->native_gates_log_tick||now-a->native_gates_log_tick>=5000||running==0){
                const wchar_t *detail=wcschr(text,L'{');char state[3200]={0},event[3500];
                if(detail)WideCharToMultiByte(CP_UTF8,0,detail,-1,state,sizeof(state),NULL,NULL);
                HWND foreground=GetForegroundWindow(),root=GetAncestor(a->window_main,GA_ROOT);
                int foreground_game=foreground&&root&&GetAncestor(foreground,GA_ROOT)==root;
                snprintf(event,sizeof(event),"NATIVE_GATES_PROGRESS uptime_s=%lu foreground=%d active=%d %s",(unsigned long)(now/1000),foreground_game,running,state);log_event(event);a->native_gates_log_tick=now;
            }
            /* A temporary callback failure is not an explicit stop notice. */
            if(running==0)native_gates_host_enabled(0);
        }
        if(!wcsncmp(text,L"FLASHLITE_AUTO_GATES ",wcslen(L"FLASHLITE_AUTO_GATES "))){
            WideCharToMultiByte(CP_UTF8,0,text,-1,utf8,sizeof(utf8),NULL,NULL);log_event(utf8);
        }
    }
    if(!wcscmp(origin,L"flashlite://native-gates")&&!wcsncmp(text,L"FLASHLITE_GATES ",16)){
        wchar_t *end=NULL;LONG id=wcstol(text+16,&end,10);
        if(id>0&&end&&*end==L' '&&end[1]==L'{')fl_automation_native_reply((account_state()->window_main),id,end+1);
    }
    if(!wcscmp(origin,L"flashlite://flash-quality")&&!wcsncmp(text,L"FLASHLITE_QUALITY ",18)){
        int requested=0,mask=0,count=0,failed=0,repairs=0;
        if(swscanf(text+18,L"%d %d %d %d %d",&requested,&mask,&count,&failed,&repairs)==5&&requested>=1&&requested<=3&&mask>=0&&mask<=7&&count>0&&count<=32&&failed>=0&&failed<=count){
            if(requested!=(account_state()->flash_quality))quality_apply(browser);
            else {int index=tab_index(browser);if(index>=0){int actual=mask==1?1:mask==2?2:mask==4?3:4;
                if((account_state()->tabs)[index].quality_actual!=actual||(account_state()->tabs)[index].quality_failed!=failed||!(account_state()->tabs)[index].quality_tick){
                    char event[150];snprintf(event,sizeof(event),"FLASH_QUALITY requested=%d actual=%d players=%d failed=%d writes=%d",requested,actual,count,failed,repairs);log_event(event);}
                (account_state()->tabs)[index].quality_actual=actual;(account_state()->tabs)[index].quality_failed=failed;(account_state()->tabs)[index].quality_tick=GetTickCount64();embedded_status();}}
        }
    }
    browser->base.release(&browser->base);
    if(!(account_state()->smoke_test)&&!(account_state()->popup_test)&&!(account_state()->account_test)&&!(account_state()->display_test))return 1;
    if((account_state()->display_test)&&(account_state()->display_hold)&&!wcsncmp(text,L"FLASHLITE_DISPLAY_ZOOM ",22))choose_zoom(_wtoi(text+22));
    if((account_state()->display_test)&&!wcsncmp(text,L"FLASHLITE_DISPLAY_TEST ",22)){
        char event[5600];RECT r={0};int i=(account_state()->browser_main)?tab_index((account_state()->browser_main)):-1;if(i>=0)GetClientRect((account_state()->tabs)[i].window,&r);
        WideCharToMultiByte(CP_UTF8,0,text,-1,utf8,sizeof(utf8),NULL,NULL);
        snprintf(event,sizeof(event),"DISPLAY_SAMPLE phase=%d percent=%d dpi=%u width=%ld height=%ld factor=%.6f %s",(account_state()->display_phase),(account_state()->zoom_percent),fl_window_dpi((account_state()->window_main)),r.right,r.bottom,i>=0?browser_zoom(i):1.0,utf8);log_event(event);
    }
    if(!wcsncmp(text,L"FLASHLITE_TEST ",15)||!wcsncmp(text,L"FLASHLITE_POPUP_TEST ",20)){
        WideCharToMultiByte(CP_UTF8,0,text,-1,utf8,sizeof(utf8),NULL,NULL);log_event(utf8);
    }
    if((account_state()->popup_test)&&!wcscmp(text,L"FLASHLITE_POPUP_TEST PASS"))(account_state()->popup_test_passed)=1;
    if((account_state()->account_test)&&!wcscmp(text,L"FLASHLITE_ACCOUNT_TEST PASS")){(account_state()->account_test_passed)=1;PostMessageW((account_state()->window_main),WM_CLOSE,0,0);}
    if((account_state()->account_test)&&!wcscmp(text,L"FLASHLITE_ACCOUNT_TEST FAIL"))PostMessageW((account_state()->window_main),WM_CLOSE,0,0);
    return 1;
}
static int CEF_CALLBACK plugin_policy(cef_request_context_handler_t *self,const cef_string_t *mime,
        const cef_string_t *url,int main_frame,const cef_string_t *origin,cef_web_plugin_info_t *info,cef_plugin_policy_t *policy){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)self;(void)mime;(void)url;(void)main_frame;(void)origin;(void)info;
    if(info)info->base.release(&info->base);
    *policy=PLUGIN_POLICY_ALLOW;return 1;
}
static int flash_preference(cef_request_context_t *context,const wchar_t *key,int boolean){
    cef_string_t name=cef_text(key),error={0};
    if(!context->has_preference(context,&name)||!context->can_set_preference(context,&name))return 0;
    cef_value_t *value=p_cef_value_create();if(!value)return 0;
    int ready=boolean?value->set_bool(value,1):value->set_int(value,1),ok=0;
    if(ready){
        /* CEF consumes the non-self argument reference at the C API boundary. */
        value->base.add_ref(&value->base);
        ok=context->set_preference(context,&name,value,&error);
    }
    value->base.release(&value->base);
    if(error.dtor)error.dtor(error.str);
    if(ok){
        cef_value_t *saved=context->get_preference(context,&name);
        ok=saved&&(boolean?(saved->get_type(saved)==VTYPE_BOOL&&saved->get_bool(saved)):
            (saved->get_type(saved)==VTYPE_INT&&saved->get_int(saved)==1));
        if(saved)saved->base.release(&saved->base);
    }
    return ok;
}
static void flash_autorun(cef_request_context_t *context){
    /* Chromium 76+ also checks the profile content setting. ALLOW in the
       plugin callback alone still leaves Flash behind a right-click gate.
       Apply before creating any browser, for each account's own context. */
    int content=flash_preference(context,L"profile.default_content_setting_values.plugins",0);
    int all=flash_preference(context,L"plugins.run_all_flash_in_allow_mode",1);
    char event[100];snprintf(event,sizeof(event),"flash autorun content_allow=%d run_all=%d",content,all);log_event(event);
}
static int CEF_CALLBACK keyboard(cef_keyboard_handler_t *self,cef_browser_t *browser,const cef_key_event_t *event,
        cef_event_handle_t os_event,int *shortcut){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));
    (void)self;(void)browser;(void)os_event;(void)shortcut;
    if(event->type==KEYEVENT_RAWKEYDOWN&&!event->focus_on_editable_field&&is_main_browser(browser)){
        if(event->windows_key_code==VK_ESCAPE)account_state()->key_counts.escape_down++;
        else if(event->windows_key_code>='1'&&event->windows_key_code<='4')account_state()->key_counts.skill_down++;
    }
    if(event->type==KEYEVENT_RAWKEYDOWN||event->type==KEYEVENT_KEYUP){
        int key=event->windows_key_code,shift=key==VK_SHIFT||key==VK_LSHIFT||key==VK_RSHIFT;
        HWND root=(account_state()->shell_window)?(account_state()->shell_window):(account_state()->window_main);
        int eligible=!event->focus_on_editable_field&&!(account_state()->closing)&&is_main_browser(browser)&&
            IsWindowVisible((account_state()->window_main))&&IsWindowEnabled(root)&&
            GetAncestor(GetForegroundWindow(),GA_ROOT)==root;
        int blocked=!!(event->modifiers&(EVENTFLAG_CONTROL_DOWN|EVENTFLAG_ALT_DOWN|EVENTFLAG_COMMAND_DOWN|
            EVENTFLAG_LEFT_MOUSE_BUTTON|EVENTFLAG_MIDDLE_MOUSE_BUTTON|EVENTFLAG_RIGHT_MOUSE_BUTTON));
        if(shift){
            /* Detect keys held before Shift as well as combinations which
               arrive through subsequent CEF keyboard events. */
            for(int vk=1;vk<255&&!blocked;vk++)if(vk!=VK_SHIFT&&vk!=VK_LSHIFT&&vk!=VK_RSHIFT)
                if(GetAsyncKeyState(vk)&0x8000)blocked=1;
            if((GetAsyncKeyState(VK_LSHIFT)&0x8000)&&(GetAsyncKeyState(VK_RSHIFT)&0x8000))blocked=1;
        }
        if(fl_shift_blur_key(&(account_state()->shift_blur),shift,event->type==KEYEVENT_RAWKEYDOWN,
                eligible,blocked,browser->get_identifier(browser),GetTickCount64())){
            if((account_state()->embedded_parent))PostMessageW((account_state()->shell_window),WM_FL_SHELL,FL_SHELL_BLUR,(LPARAM)(account_state()->window_main));
            else PostMessageW((account_state()->window_main),WM_FL_CONTROL,FL_CONTROL_BLUR,0);
        }
    }
    browser->base.release(&browser->base);
    if(event->type!=KEYEVENT_RAWKEYDOWN)return 0;
    if(event->windows_key_code==VK_F11){if((account_state()->embedded_parent))PostMessageW((account_state()->shell_window),WM_FL_SHELL,FL_SHELL_FULLSCREEN,0);else PostMessageW((account_state()->window_main),WM_COMMAND,ID_FULL,0);return 1;}
    if(event->windows_key_code==VK_F5){PostMessageW((account_state()->window_main),WM_COMMAND,ID_RELOAD,0);return 1;}
    if(event->windows_key_code=='L'&&(event->modifiers&EVENTFLAG_CONTROL_DOWN)){
        if((account_state()->embedded_parent)){PostMessageW((account_state()->shell_window),WM_FL_SHELL,FL_SHELL_ADDRESS,0);return 1;}
        SetFocus((account_state()->address_edit));SendMessageW((account_state()->address_edit),EM_SETSEL,0,-1);return 1;
    }
    return 0;
}
static void CEF_CALLBACK context_ready(cef_browser_process_handler_t *self) {
    (void)self;
    if(!account_state()->embedded_parent)return;
    cef_window_info_t info={0};cef_browser_settings_t settings={0};cef_request_context_settings_t context_settings={0};
    wchar_t cache[MAX_PATH];RECT r;cef_string_t target=cef_text((account_state()->initial_url));(void)self;
    log_event("context ready");
    context_settings.size=sizeof(context_settings);
    _snwprintf(cache,MAX_PATH-1,L"%ls\\cache",(account_state()->profile_dir));context_settings.cache_path=cef_text(cache);
    context_settings.persist_session_cookies=1;context_settings.persist_user_preferences=1;
    (account_state()->request_context)=p_cef_request_context_create_context(&context_settings,&(account_state()->context_handler));
    if(!(account_state()->request_context)){log_event("create request context failed");PostMessageW((account_state()->window_main),WM_CLOSE,0,0);return;}
    flash_autorun((account_state()->request_context));
    fl_gc_start((account_state()->profile_dir),(account_state()->flash_path));
    GetClientRect((account_state()->window_main),&r);info.parent_window=(account_state()->window_main);
    info.style=WS_CHILD|WS_VISIBLE|WS_CLIPCHILDREN|WS_CLIPSIBLINGS;
    info.x=0;info.y=(account_state()->embedded_parent)?0:88;info.width=r.right;info.height=r.bottom-((account_state()->embedded_parent)?0:116);
    settings.size=sizeof(settings);settings.plugins=STATE_ENABLED;
    settings.file_access_from_file_urls=STATE_ENABLED;
    settings.background_color=0xFF111827;
    if((account_state()->request_context))(account_state()->request_context)->base.add_ref(&(account_state()->request_context)->base);
    account_state()->pending_initial=1;
    if(!p_cef_browser_host_create_browser(&info,(cef_client_t*)&(account_state()->client),&target,&settings,NULL,(account_state()->request_context))){
        account_state()->pending_initial=0;
        log_event("create browser failed");PostMessageW((account_state()->window_main),WM_CLOSE,0,0);
    }
}
static void handlers_init(void){
    base_init(&(account_state()->app).base,sizeof((account_state()->app)));(account_state()->app).on_before_command_line_processing=before_command;(account_state()->app).get_browser_process_handler=get_process;(account_state()->app).get_render_process_handler=get_render;
    base_init(&(account_state()->render_handler).base,sizeof((account_state()->render_handler)));(account_state()->render_handler).on_context_created=scale_context;
    base_init(&(account_state()->process_handler).base,sizeof((account_state()->process_handler)));(account_state()->process_handler).on_context_initialized=context_ready;(account_state()->process_handler).on_before_child_process_launch=before_child;
    base_init(&(account_state()->client).base,sizeof((account_state()->client)));(account_state()->client).get_life_span_handler=get_life;(account_state()->client).get_display_handler=get_display;(account_state()->client).get_load_handler=get_load;(account_state()->client).get_keyboard_handler=get_keyboard;
    base_init(&(account_state()->life_handler).base,sizeof((account_state()->life_handler)));(account_state()->life_handler).on_after_created=on_created;(account_state()->life_handler).on_before_close=on_closed;(account_state()->life_handler).on_before_popup=before_popup;(account_state()->life_handler).do_close=do_close;
    base_init(&(account_state()->display_handler).base,sizeof((account_state()->display_handler)));(account_state()->display_handler).on_address_change=address_changed;(account_state()->display_handler).on_title_change=title_changed;(account_state()->display_handler).on_console_message=console_message;
    base_init(&(account_state()->load_handler).base,sizeof((account_state()->load_handler)));(account_state()->load_handler).on_loading_state_change=loading_changed;(account_state()->load_handler).on_load_error=load_error;(account_state()->load_handler).on_load_start=main_load_started;
    base_init(&(account_state()->keyboard_handler).base,sizeof((account_state()->keyboard_handler)));(account_state()->keyboard_handler).on_pre_key_event=keyboard;
    base_init(&(account_state()->context_handler).base,sizeof((account_state()->context_handler)));(account_state()->context_handler).on_before_plugin_load=plugin_policy;
    (account_state()->context_handler).get_resource_request_handler=fl_battle_bg_request;
}
static int runtime_load(void) {
    wchar_t path[MAX_PATH];SetDllDirectoryW((account_state()->engine_dir));
    _snwprintf(path,MAX_PATH-1,L"%ls\\libcef.dll",(account_state()->engine_dir));(account_state()->cef_module)=LoadLibraryW(path);
    if(!(account_state()->cef_module))return 0;
    const char* (__cdecl *api_hash)(int)=(void*)GetProcAddress((account_state()->cef_module),"cef_api_hash");
    if(!api_hash||strcmp(api_hash(0),CEF_API_HASH_PLATFORM))return 0;
#define LOAD(name) p_##name=(void*)GetProcAddress((account_state()->cef_module),#name);if(!p_##name)return 0
    LOAD(cef_execute_process);LOAD(cef_initialize);LOAD(cef_shutdown);LOAD(cef_run_message_loop);LOAD(cef_quit_message_loop);
    LOAD(cef_enable_highdpi_support);LOAD(cef_browser_host_create_browser);LOAD(cef_string_userfree_utf16_free);LOAD(cef_request_context_create_context);
    LOAD(cef_value_create);LOAD(cef_do_message_loop_work);
#undef LOAD
    return 1;
}
static void file_url(const wchar_t *path,wchar_t *url,DWORD count){
    if(FAILED(UrlCreateFromPathW(path,url,&count,0)))url[0]=0;
}
static void open_swf(const wchar_t *path) {
    wchar_t swf_url[4096],wrapper[MAX_PATH],wrapper_url[4096];char encoded[16000];FILE *f;
    file_url(path,swf_url,4096);if(!*swf_url)return;
    WideCharToMultiByte(CP_UTF8,0,swf_url,-1,encoded,sizeof(encoded),NULL,NULL);
    /* URL creation percent-encodes quotes. Escape ampersands for HTML attributes. */
    char safe[20000];size_t j=0;
    for(size_t i=0;encoded[i]&&j<sizeof(safe)-8;i++){
        if(encoded[i]=='&'){memcpy(safe+j,"&amp;",5);j+=5;}else safe[j++]=encoded[i];
    }safe[j]=0;
    _snwprintf(wrapper,MAX_PATH-1,L"%ls\\local-player.html",(account_state()->profile_dir));
    f=_wfopen(wrapper,L"wb");if(!f){MessageBoxW((account_state()->window_main),L"无法创建本地播放器页面。",L"FlashLite",MB_ICONERROR);return;}
    fprintf(f,"<!doctype html><meta charset=utf-8><title>Local SWF</title><style>html,body,object{width:100%%;height:100%%;margin:0;overflow:hidden;background:#111827}</style><object id=movie type=application/x-shockwave-flash data=\"%s\"><param name=movie value=\"%s\"><param name=allowScriptAccess value=always><param name=allowFullScreen value=true><param name=wmode value=window></object>",safe,safe);
    fclose(f);file_url(wrapper,wrapper_url,4096);navigate(wrapper_url);
}
static void choose_swf(void){
    if((account_state()->embedded_parent)){PostMessageW((account_state()->shell_window),WM_FL_SHELL,FL_SHELL_SWF,(LPARAM)(account_state()->window_main));return;}
    wchar_t file[4096]=L"";OPENFILENAMEW dialog={sizeof(dialog)};
    dialog.hwndOwner=(account_state()->window_main);dialog.lpstrFile=file;dialog.nMaxFile=4096;
    dialog.lpstrFilter=L"Flash 游戏 (*.swf)\0*.swf\0所有文件\0*.*\0";
    dialog.Flags=OFN_FILEMUSTEXIST|OFN_PATHMUSTEXIST|OFN_NOCHANGEDIR;
    if(GetOpenFileNameW(&dialog))open_swf(file);
}
static void go_address(void){
    wchar_t text[4096],url[4096];GetWindowTextW((account_state()->address_edit),text,4096);StrTrimW(text,L" \r\n\t");
    if(!*text)return;
    if(PathFileExistsW(text)&&!PathIsDirectoryW(text)){open_swf(text);return;}
    if(!_wcsnicmp(text,L"http://",7)||!_wcsnicmp(text,L"https://",8)||!_wcsnicmp(text,L"file:///",8))wcscpy(url,text);
    else if(wcsstr(text,L"://")){MessageBoxW((account_state()->window_main),L"请输入 http、https 网址或选择本地 SWF。",L"FlashLite",MB_OK);return;}
    else _snwprintf(url,4095,L"https://%ls",text);
    fl_history_add(url);history_refresh();SetWindowTextW((account_state()->address_edit),url);navigate(url);
}
static void history_refresh(void){
    if(!(account_state()->address_combo))return;
    wchar_t current[4096];GetWindowTextW((account_state()->address_edit),current,4096);
    wchar_t (*urls)[4096]=calloc(FL_HISTORY_MAX,4096*sizeof(wchar_t));if(!urls)return;
    int count=fl_history_read(urls);SendMessageW((account_state()->address_combo),CB_RESETCONTENT,0,0);
    for(int i=0;i<count;i++)SendMessageW((account_state()->address_combo),CB_ADDSTRING,0,(LPARAM)urls[i]);
    SetWindowTextW((account_state()->address_edit),current);free(urls);
}
static void refresh_account(void){
    if(!*(account_state()->active_profile).path)return;
    FLProfile updated;if(fl_profile_get((account_state()->profile_id),&updated)&&wcscmp(updated.name,(account_state()->active_profile).name)){
        (account_state()->active_profile)=updated;if((account_state()->browser_main)){int i=tab_index((account_state()->browser_main));if(i>=0)set_caption((account_state()->tabs)[i].title);}
    }
    wchar_t file[MAX_PATH];_snwprintf(file,MAX_PATH,L"%ls\\credentials.dat",(account_state()->profile_dir));
    WIN32_FILE_ATTRIBUTE_DATA attributes;FILETIME time={0};
    if(GetFileAttributesExW(file,GetFileExInfoStandard,&attributes))time=attributes.ftLastWriteTime;
    if(CompareFileTime(&time,&(account_state()->credentials_time))){
        SecureZeroMemory(&(account_state()->saved_credentials),sizeof((account_state()->saved_credentials)));fl_credentials_read(&(account_state()->active_profile),&(account_state()->saved_credentials));(account_state()->credentials_time)=time;
    }
}
static void autofill_frames(void){
    if((account_state()->closing)||!(account_state()->saved_credentials).enabled||!*(account_state()->saved_credentials).username||!*(account_state()->saved_credentials).password)return;
    for(int i=0;i<(account_state()->browser_count);i++){
        cef_browser_t *browser=(account_state()->tabs)[i].browser;size_t count=browser->get_frame_count(browser);
        if(!count||count>1024)continue;
        int64 *ids=calloc(count,sizeof(*ids));if(!ids)continue;
        browser->get_frame_identifiers(browser,&count,ids);
        for(size_t n=0;n<count;n++){
            cef_frame_t *frame=browser->get_frame_byident(browser,ids[n]);if(!frame)continue;
            cef_string_userfree_t url=frame->get_url(frame);wchar_t origin[128],url_text[4096];text_copy(url_text,4096,url);
            if(url)p_cef_string_userfree_utf16_free(url);
            if(fl_qq_origin(url_text,origin)){
                wchar_t *script=fl_autofill_script(&(account_state()->saved_credentials),origin);
                if(script){
                    cef_string_t code=cef_text(script),source=cef_text(L"flashlite-autofill");frame->execute_java_script(frame,&code,&source,1);
                    SecureZeroMemory(script,wcslen(script)*sizeof(wchar_t));free(script);
                }
            }
            frame->base.release(&frame->base);
        }free(ids);
    }
}
static void accounts_changed(void){
    refresh_account();PostMessageW(HWND_BROADCAST,(account_state()->accounts_changed_message),0,0);
}
static void open_account(const FLProfile *profile){
    wchar_t class_name[128];_snwprintf(class_name,128,L"FlashLiteSharedAccount.%ls.%ls",profile->id,(account_state()->isolated_test)?(account_state()->test_group):L"normal");
    HWND existing=FindWindowW(class_name,NULL);
    if(existing){ShowWindow(existing,SW_RESTORE);SetForegroundWindow(existing);return;}
    wchar_t exe[MAX_PATH],command[10000],testing[100]=L"",start[4096];GetModuleFileNameW(NULL,exe,MAX_PATH);
    fl_profile_home(profile,start);
    if((account_state()->isolated_test))_snwprintf(testing,100,L" --isolated-test --test-group=%ls",(account_state()->test_group));
    _snwprintf(command,10000,L"\"%ls\" --profile=%ls%ls --url=\"%ls\"",exe,profile->id,testing,(account_state()->isolated_test)?(account_state()->home_url):start);
    STARTUPINFOW startup={sizeof(startup)};PROCESS_INFORMATION process={0};
    if(CreateProcessW(exe,command,NULL,NULL,FALSE,0,NULL,(account_state()->app_dir),&startup,&process)){
        CloseHandle(process.hThread);CloseHandle(process.hProcess);
    }else MessageBoxW((account_state()->window_main),L"无法启动账号窗口。",L"FlashLite",MB_ICONERROR);
}
static void embedded_status(void){
    if(!(account_state()->shell_window)||!IsWindow((account_state()->shell_window))||(account_state()->closing))return;
    FLShellStatus packet={0};packet.version=FL_SHELL_STATUS_VERSION;lstrcpynW(packet.profile,(account_state()->profile_id),40);
    packet.pages=(account_state()->browser_count);packet.page=(account_state()->browser_main)?tab_index((account_state()->browser_main)):-1;
    packet.speed_index=1;for(int i=0;i<FL_SPEED_COUNT;i++)if(speed_get()==fl_speed_presets[i])packet.speed_index=i;
    packet.zoom_percent=(account_state()->zoom_percent);packet.zoom_actual=packet.page>=0?(int)(browser_zoom(packet.page)*100+.5):100;
    packet.quality=(account_state()->flash_quality);
    packet.battle_background=fl_battle_bg_enabled();packet.battle_background_hits=fl_battle_bg_hits();
    packet.world_background=fl_world_bg_enabled();packet.world_background_hits=fl_world_bg_hits();
    packet.all_map_backgrounds=fl_world_bg_all_enabled();packet.map_background_module_hits=fl_world_bg_module_hits();
    packet.no_other_players=fl_players_enabled();packet.no_other_players_hits=fl_players_hits();
    if(packet.page>=0&&(account_state()->tabs)[packet.page].quality_tick&&GetTickCount64()-(account_state()->tabs)[packet.page].quality_tick<6000){packet.quality_actual=(account_state()->tabs)[packet.page].quality_actual;packet.quality_failed=(account_state()->tabs)[packet.page].quality_failed;}
    DWORD pid;LONG hooks;packet.flash=speed_plugin_status(&pid,&hooks);
    if(packet.page>=0){
        int phase=(account_state()->tabs)[packet.page].reconnect.phase;
        // Preserve the account bridge's two-bit status and keep task recovery waiting.
        packet.connection=phase==FL_RECON_COOLDOWN?FL_RECON_WAIT:phase;
    }
    fl_diagnostics_snapshot(&packet.memory);
    fl_memory_policy_snapshot(&packet.memory_policy);
    packet.reserved_renderer[0]=(account_state()->native_content_zoom);
    if((account_state()->browser_main)){packet.back=(account_state()->browser_main)->can_go_back((account_state()->browser_main));packet.forward=(account_state()->browser_main)->can_go_forward((account_state()->browser_main));}
    if(packet.page>=0){lstrcpynW(packet.url,(account_state()->tabs)[packet.page].url,4096);lstrcpynW(packet.title,(account_state()->tabs)[packet.page].title,160);lstrcpynW(packet.state,(account_state()->tabs)[packet.page].state,180);}
    if(packet.page>=0){const wchar_t *state=fl_reconnect_status(&(account_state()->tabs)[packet.page].reconnect);if(state)lstrcpynW(packet.state,state,180);}
    for(int i=0;i<(account_state()->browser_count);i++)lstrcpynW(packet.page_titles[i],(account_state()->tabs)[i].title,100);
    FLShellStatus *previous=&account_state()->previous_packet;int *sent=&account_state()->status_sent;
    if(*sent&&!memcmp(previous,&packet,sizeof(packet)))return;
    COPYDATASTRUCT data={FL_WIRE_STATUS,sizeof(packet),&packet};DWORD_PTR result=0;
    if(SendMessageTimeoutW((account_state()->shell_window),WM_COPYDATA,(WPARAM)(account_state()->window_main),(LPARAM)&data,SMTO_ABORTIFHUNG,250,&result)&&result){*previous=packet;*sent=1;}
}
static LRESULT CALLBACK address_proc(HWND hwnd,UINT message,WPARAM wparam,LPARAM lparam){
    FL_ACCOUNT_SCOPE((void*)GetWindowLongPtrW(GetParent(GetParent(hwnd)),GWLP_USERDATA));
    if(message==WM_KEYDOWN&&wparam==VK_RETURN){SendMessageW((account_state()->address_combo),CB_SHOWDROPDOWN,FALSE,0);PostMessageW((account_state()->window_main),WM_COMMAND,ID_GO,0);return 0;}
    return CallWindowProcW((account_state()->address_original),hwnd,message,wparam,lparam);
}
static void display_test_tick(void){
    int phase=(int)((GetTickCount64()-(account_state()->started_at))/3000);
    if(phase==(account_state()->display_phase))return;(account_state()->display_phase)=phase;
    if(phase==0)choose_zoom(0);
    else if(phase==1)choose_zoom(75);
    else if(phase==2)choose_zoom(150);
    else if(phase==3)choose_zoom(100);
    else if(phase==4){choose_zoom(0);SetWindowPos((account_state()->window_main),NULL,0,0,900,650,SWP_NOMOVE|SWP_NOZORDER|SWP_NOACTIVATE);}
    else if(phase==5){SetWindowPos((account_state()->window_main),NULL,0,0,1600,1000,SWP_NOMOVE|SWP_NOZORDER|SWP_NOACTIVATE);}
    else if(phase==6)choose_zoom(125);
    else if(phase==7)choose_zoom(200);
    else if(phase==8){SetWindowPos((account_state()->window_main),NULL,0,0,2600,1600,SWP_NOMOVE|SWP_NOZORDER|SWP_NOACTIVATE);}
    else if(phase==9)choose_zoom(100);
    else if(phase==10)choose_zoom(0);
    else if(phase==11){choose_zoom(75);toggle_fullscreen();}
    else if(phase==12)choose_zoom(150);
    else if(phase==13){toggle_fullscreen();choose_zoom(0);}
    else PostMessageW((account_state()->window_main),WM_CLOSE,0,0);
}
static LRESULT CALLBACK window_proc(HWND hwnd,UINT message,WPARAM wparam,LPARAM lparam){
    if(message==WM_NCCREATE)SetWindowLongPtrW(hwnd,GWLP_USERDATA,(LONG_PTR)((CREATESTRUCTW*)lparam)->lpCreateParams);
    FLAccountState *owner=(void*)GetWindowLongPtrW(hwnd,GWLP_USERDATA);
    if(!owner)return DefWindowProcW(hwnd,message,wparam,lparam);
    FL_ACCOUNT_SCOPE(owner);
    if((account_state()->accounts_changed_message)&&message==(account_state()->accounts_changed_message)){refresh_account();history_refresh();return 0;}
    switch(message){
    case WM_SHARED_BOUND:shared_bound((DWORD)wparam);return 0;
    case WM_COPYDATA:{
        if(!(account_state()->embedded_parent)||(HWND)wparam!=(account_state()->shell_window))return FALSE;
        COPYDATASTRUCT *data=(void*)lparam;
        if((data->dwData!=FL_WIRE_NAVIGATE&&data->dwData!=FL_WIRE_SWF)||data->cbData<2||data->cbData>8192||data->cbData%2)return FALSE;
        const wchar_t *url=data->lpData;if(url[data->cbData/2-1])return FALSE;
        if(data->dwData==FL_WIRE_SWF){open_swf(url);return TRUE;}
        if(_wcsnicmp(url,L"https://",8)&&_wcsnicmp(url,L"http://",7)&&_wcsnicmp(url,L"file:///",8))return FALSE;
        navigate(url);return TRUE;
    }
    case WM_FL_CONTROL:
        if(wparam==FL_CONTROL_GC_QUERY){FLGCStatus status;fl_gc_snapshot(&status);return 0x47000000|(status.state&255)|((status.sent&255)<<8)|((status.completed&255)<<16);}
        if(wparam==FL_CONTROL_GC_REQUEST){int result=fl_gc_request();fl_diagnostics_gc_request(result);return result;}
        if(wparam==FL_CONTROL_GC_OBSERVATION)return (LRESULT)fl_diagnostics_gc_observation();
        if(!(account_state()->embedded_parent))return 0;
        switch(wparam){
        case FL_CONTROL_BACK:PostMessageW(hwnd,WM_COMMAND,ID_BACK,0);break;
        case FL_CONTROL_FORWARD:PostMessageW(hwnd,WM_COMMAND,ID_FORWARD,0);break;
        case FL_CONTROL_RELOAD:PostMessageW(hwnd,WM_COMMAND,ID_RELOAD,0);break;
        case FL_CONTROL_HOME:PostMessageW(hwnd,WM_COMMAND,ID_HOME,0);break;
        case FL_CONTROL_SWF:PostMessageW(hwnd,WM_COMMAND,ID_OPEN,0);break;
#ifndef FL_RECORDER_ONLY
        case FL_CONTROL_REPLAY_SAVE:{
            int index=tab_index(account_state()->browser_main);
            if(index<0){PostMessageW(account_state()->shell_window,WM_FL_REPLAY_NOTICE,FL_REPLAY_EMPTY,0);break;}
            if(fl_replay_save_received(account_state()->browser_main->get_identifier(account_state()->browser_main),
                    account_state()->profile_dir,account_state()->account_test?NULL:account_state()->shell_window))break;
            FLReplayCapture *record=&account_state()->tabs[index].replay;
            record->manual=1;record->due=0;
            fl_replay_capture_tick(record,account_state()->tabs[index].browser,account_state()->profile_dir,account_state()->shell_window);
            break;
        }
#endif
        case FL_CONTROL_SPEED:if(lparam>=0&&lparam<FL_SPEED_COUNT){SendMessageW((account_state()->speed_combo),CB_SETCURSEL,lparam,0);PostMessageW(hwnd,WM_COMMAND,MAKEWPARAM(ID_SPEED,CBN_SELCHANGE),0);}break;
        case FL_CONTROL_SPEED_QUERY:return (LRESULT)(speed_get()*100);
        case FL_CONTROL_TEMP_SPEED:
            for(int i=0;i<FL_SPEED_COUNT;i++)if(lparam==(int)(fl_speed_presets[i]*100)){
                LRESULT old=(LRESULT)(speed_get()*100);speed_set(fl_speed_presets[i]);
                SendMessageW((account_state()->speed_combo),CB_SETCURSEL,i,0);update_status();return old;
            }return 0;
        case FL_CONTROL_PAGE:select_tab((int)lparam);break;
        case FL_CONTROL_CLOSE_PAGE:PostMessageW(hwnd,WM_COMMAND,ID_CLOSE_TAB,0);break;
        case FL_CONTROL_FOCUS:if((account_state()->browser_main)){cef_browser_host_t *host=(account_state()->browser_main)->get_host((account_state()->browser_main));host->set_focus(host,1);host->base.release(&host->base);}break;
        case FL_CONTROL_BLUR:
            if((account_state()->browser_main)&&IsWindowVisible(hwnd)){
                cef_browser_host_t *host=(account_state()->browser_main)->get_host((account_state()->browser_main));
                host->set_focus(host,0);host->base.release(&host->base);
                if(!(account_state()->embedded_parent))SetFocus(hwnd);
                log_event(lparam?"focus released automatically":"focus released by Shift");
            }break;
        case FL_CONTROL_ZOOM:choose_zoom((int)lparam);break;
        case FL_CONTROL_QUALITY:choose_quality((int)lparam);break;
        case FL_CONTROL_BATTLE_BACKGROUND:choose_battle_background(!!lparam);break;
        case FL_CONTROL_WORLD_BACKGROUND:choose_world_background(!!lparam);break;
        case FL_CONTROL_ALL_MAP_BACKGROUNDS:choose_all_map_backgrounds(!!lparam);break;
        case FL_CONTROL_NATIVE_GATES:{
            int reload=fl_automation_take_reload(hwnd,(LONG)lparam);
            if(reload){
                if(reload<0)break;
                AccountLocal *a=account_state();int index=a->browser_main?tab_index(a->browser_main):-1;
                BrowserTab *t=index>=0?&a->tabs[index]:NULL;
                ULONGLONG now=GetTickCount64();
                int survival=reload==2,market=reload==3,treasure=reload==4;
                const wchar_t *bad_entry=treasure?L"{\"code\":\"treasure_entry_unavailable\"}":market?L"{\"code\":\"market_entry_unavailable\"}":L"{\"code\":\"escort_entry_unavailable\"}";
                const wchar_t *cooldown=treasure?L"{\"code\":\"treasure_reload_cooldown\"}":market?L"{\"code\":\"market_reload_cooldown\"}":L"{\"code\":\"escort_reload_cooldown\"}";
                if(!t||t->reconnect.phase!=FL_RECON_IDLE||!fl_reconnect_entry(t->url)||wcscmp(t->url,t->reconnect_url)){
                    fl_automation_native_reply(hwnd,(LONG)lparam,bad_entry);break;
                }
                ULONGLONG *previous_reload=treasure?&a->treasure_reload_at:market?&a->market_reload_at:survival?&a->survival_reload_at:&a->escort_reload_at;
                if(*previous_reload && now-*previous_reload<(survival||market||treasure?180000:600000)){
                    fl_automation_native_reply(hwnd,(LONG)lparam,cooldown);break;
                }
                cef_frame_t *frame=t->browser->get_main_frame(t->browser);
                if(!frame){fl_automation_native_reply(hwnd,(LONG)lparam,L"{\"code\":\"page_closed\"}");break;}
                *previous_reload=now;
                t->connection_pending=0;t->connection_poll=now+3000;
                connection_log(t,treasure?"treasure_stall_reload_original_server":market?"market_ui_reload_original_server":survival?"survival_stall_reload_original_server":"escort_stall_reload_original_server");
                fl_automation_native_reply(hwnd,(LONG)lparam,L"{\"version\":1,\"code\":\"ok\"}");
                if(survival||market||treasure){
                    fl_reconnect_reset(&t->reconnect);
                    t->reconnect.phase=FL_RECON_LOADING;t->reconnect.attempts=1;t->reconnect.deadline=now+90000;
                    embedded_status();
                }
                cef_string_t url=cef_text(t->reconnect_url);frame->load_url(frame,&url);frame->base.release(&frame->base);
                break;
            }
            AccountLocal *owner=account_state();
            int i=owner->browser_main?tab_index(owner->browser_main):-1;
            if(i>=0&&owner->tabs[i].reconnect.phase!=FL_RECON_IDLE){fl_automation_native_reply(hwnd,(LONG)lparam,L"{\"code\":\"target_reconnecting\"}");break;}
            if(i>=0)fl_health_task(&owner->tabs[i].health,GetTickCount64());
            wchar_t script[2048];
            if(fl_automation_native_script(hwnd,(LONG)lparam,script,2048)){
                cef_browser_t *browser=(account_state()->browser_main);cef_frame_t *frame=browser?browser->get_main_frame(browser):NULL;
                if(frame){cef_string_t code=cef_text(script),source=cef_text(L"flashlite://native-gates");frame->execute_java_script(frame,&code,&source,1);frame->base.release(&frame->base);}
                else fl_automation_native_reply(hwnd,(LONG)lparam,L"{\"code\":\"page_closed\"}");
            }break;
        }
        case FL_CONTROL_FIRST_STOP:native_activity_host_call(1,1);return 0;
        case FL_CONTROL_NATIVE_GATES_STOP:{
            native_gates_host_enabled(0);
            native_task_gift_host_call(1);
            /* Stop is idempotent and never spends; no helper process required. */
            cef_browser_t *browser=(account_state()->browser_main);cef_frame_t *frame=browser?browser->get_main_frame(browser):NULL;
            if(frame){
                wchar_t script[1400];_snwprintf(script,1399,L"(function scan(w,d){if(d>4)return;try{var a=w.document.querySelectorAll('object,embed');for(var i=0;i<a.length;i++){if(typeof a[i].__flashliteGatesV1==='function')try{a[i].__flashliteGatesV1('stop-%llu','stop');}catch(e){}if(typeof a[i].__flashliteDailyV1==='function')try{a[i].__flashliteDailyV1('rank-stop-'+Date.now(),'stop_arena_rank');}catch(e){}}for(var j=0;j<w.frames.length&&j<16;j++)scan(w.frames[j],d+1);}catch(e){}})(window,0);",GetTickCount64());
                cef_string_t code=cef_text(script),source=cef_text(L"flashlite://native-gates-stop");frame->execute_java_script(frame,&code,&source,1);frame->base.release(&frame->base);
            }break;
        }
        case FL_CONTROL_NO_OTHER_PLAYERS:choose_player_visibility(!!lparam);break;
        case FL_CONTROL_AUDIO_ACTIVE:(account_state()->account_audio_active)=!!lparam;apply_tab_audio();break;
        case FL_CONTROL_PRESENTATION_ACTIVE:
            (account_state()->account_presentation_active)=!!lparam;fl_diagnostics_background(!(account_state()->account_presentation_active));
            if((account_state()->account_presentation_active)){(account_state()->account_refresh_tick)=(account_state()->autofill_tick)=(account_state()->status_tick)=0;embedded_status();}
            break;
        case FL_CONTROL_DISPLAY:
            for(int i=0;i<(account_state()->browser_count);i++){cef_browser_host_t *host=(account_state()->tabs)[i].browser->get_host((account_state()->tabs)[i].browser);
                host->notify_move_or_resize_started(host);host->base.release(&host->base);}
            layout();break;
        }return 0;
    case WM_FL_APPLY_DISPLAY:apply_display();return 0;
    case WM_DPICHANGED:{
        if(!(account_state()->embedded_parent)){RECT r=*(RECT*)lparam;SetWindowPos(hwnd,NULL,r.left,r.top,r.right-r.left,r.bottom-r.top,SWP_NOZORDER|SWP_NOACTIVATE);}
        layout();return 0;
    }
    case WM_DPICHANGED_AFTERPARENT:case WM_DISPLAYCHANGE:layout();return 0;
    case WM_ACTIVATE:
        fullscreen_hotkeys(LOWORD(wparam)!=WA_INACTIVE);
        if(LOWORD(wparam)==WA_INACTIVE)escape_hold_reset(&(account_state()->escape_hold));
        break;
    case WM_HOTKEY:
        if(!owns_foreground()){fullscreen_hotkeys(0);return 0;}
        if(wparam==HOTKEY_FULLSCREEN)toggle_fullscreen();
        return 0;
    case WM_SIZE:layout();return 0;
    case WM_GETMINMAXINFO:if(!(account_state()->embedded_parent)){((MINMAXINFO*)lparam)->ptMinTrackSize.x=960;((MINMAXINFO*)lparam)->ptMinTrackSize.y=600;}return 0;
    case WM_DROPFILES:{wchar_t file[4096];DragQueryFileW((HDROP)wparam,0,file,4096);DragFinish((HDROP)wparam);open_swf(file);return 0;}
    case WM_NOTIFY:
        if(((NMHDR*)lparam)->idFrom==ID_TABS&&((NMHDR*)lparam)->code==TCN_SELCHANGE)select_tab(TabCtrl_GetCurSel((account_state()->tab_bar)));
        return 0;
    case WM_COMMAND:
        switch(LOWORD(wparam)){
        case ID_GO:go_address();break;
        case ID_HOME:navigate((account_state()->home_url));break;
        case ID_THEME_ERROR:MessageBoxW(hwnd,L"主题未保存，请检查用户目录的写入权限。",L"FlashLite",MB_OK|MB_ICONWARNING);break;
        case ID_OPEN:choose_swf();break;
        case ID_DIAGNOSTICS:
            if((account_state()->embedded_parent))PostMessageW((account_state()->shell_window),WM_FL_SHELL,FL_SHELL_DIAGNOSTICS,(LPARAM)(account_state()->window_main));
            else fl_diagnostics_open((account_state()->window_main),(account_state()->profile_dir),(account_state()->window_main));
            break;
        case ID_BACK:connection_reset_current();if((account_state()->browser_main)){fl_diagnostics_content(FL_DIAG_BACK_REQUEST,(account_state()->browser_main)->get_identifier((account_state()->browser_main)),0);(account_state()->browser_main)->go_back((account_state()->browser_main));}break;
        case ID_FORWARD:connection_reset_current();if((account_state()->browser_main)){fl_diagnostics_content(FL_DIAG_FORWARD_REQUEST,(account_state()->browser_main)->get_identifier((account_state()->browser_main)),0);(account_state()->browser_main)->go_forward((account_state()->browser_main));}break;
        case ID_RELOAD:connection_reset_current();if((account_state()->browser_main)){fl_diagnostics_content(FL_DIAG_RELOAD_REQUEST,(account_state()->browser_main)->get_identifier((account_state()->browser_main)),0);(account_state()->browser_main)->reload((account_state()->browser_main));}break;
        case ID_FULL:toggle_fullscreen();break;
        case ID_ACCOUNTS:fl_account_dialog((account_state()->window_main),(account_state()->app_instance),(account_state()->ui_font),(account_state()->profile_id),open_account,accounts_changed);break;
        case ID_ADDRESS:
            if(HIWORD(wparam)==CBN_DROPDOWN)history_refresh();
            if(HIWORD(wparam)==CBN_SELENDOK)PostMessageW((account_state()->window_main),WM_COMMAND,ID_GO,0);
            break;
        case ID_CLOSE_TAB:if((account_state()->browser_main)){cef_browser_host_t *host=(account_state()->browser_main)->get_host((account_state()->browser_main));host->close_browser(host,0);host->base.release(&host->base);}break;
        case ID_SPEED:if(HIWORD(wparam)==CBN_SELCHANGE){int index=SendMessageW((account_state()->speed_combo),CB_GETCURSEL,0,0);if(index>=0&&index<FL_SPEED_COUNT){
            speed_set(fl_speed_presets[index]);wchar_t value[16];_snwprintf(value,15,L"%d",(int)(fl_speed_presets[index]*100));WritePrivateProfileStringW(L"Player",L"SpeedPercent",value,(account_state()->settings_path));
        }update_status();}break;
        }return 0;
    case WM_TIMER:
        if(wparam==9){native_gates_host_pulse();native_task_gift_host_call(0);native_activity_host_call(0,1);return 0;}
        if(wparam==2){
            int foreground=owns_foreground();fullscreen_hotkeys(foreground);
            int active=(account_state()->fullscreen)&&foreground&&!(account_state()->closing);
            int down=active&&(GetAsyncKeyState(VK_ESCAPE)&0x8000)!=0;
            if(escape_hold_update(&(account_state()->escape_hold),active,down,GetTickCount64()))toggle_fullscreen();
            return 0;
        }
        update_status();
        {ULONGLONG now=GetTickCount64();
            connection_tick(now);
            tick_home_style(now);
#ifndef FL_RECORDER_ONLY
            if(!account_state()->closing)for(int i=0;i<account_state()->browser_count;i++){
                BrowserTab *page=&account_state()->tabs[i];
                if(page->replay.manual||page->replay.bytes)
                    fl_replay_capture_tick(&page->replay,page->browser,account_state()->profile_dir,account_state()->shell_window);
            }
#endif
            int background=(account_state()->embedded_parent)?!(account_state()->account_presentation_active):IsIconic(hwnd)||!IsWindowVisible(hwnd);
            DWORD pid=0;LONG hooks=0;fl_diagnostics_background(background);
            speed_plugin_status(&pid,&hooks);fl_diagnostics_poll(pid,hooks,speed_get(),(account_state()->closing));
            if(fl_poll_due(now,&(account_state()->account_refresh_tick),background?10000:5000))refresh_account();
            if(fl_poll_due(now,&(account_state()->autofill_tick),background?5000:1000))autofill_frames();
            if((account_state()->embedded_parent)){
                if(!IsWindow((account_state()->shell_window))||!IsWindow((account_state()->embedded_parent))){PostMessageW(hwnd,WM_CLOSE,0,0);return 0;}
                if(fl_poll_due(now,&(account_state()->status_tick),background?2000:500))embedded_status();
            }
        }
        if((account_state()->display_test)&&!(account_state()->display_hold))display_test_tick();
        if((account_state()->popup_test)&&GetTickCount64()-(account_state()->started_at)>16000&&!(account_state()->closing))PostMessageW(hwnd,WM_CLOSE,0,0);
        if((account_state()->account_test)&&GetTickCount64()-(account_state()->started_at)>75000&&!(account_state()->closing))PostMessageW(hwnd,WM_CLOSE,0,0);
        if((account_state()->smoke_test)){
            ULONGLONG elapsed=GetTickCount64()-(account_state()->started_at);
            if(elapsed>6500&&(account_state()->smoke_phase)==0){speed_set(2);SendMessageW((account_state()->speed_combo),CB_SETCURSEL,2,0);(account_state()->smoke_phase)=1;log_event("TEST_SPEED 2");}
            if(elapsed>12500&&(account_state()->smoke_phase)==1){speed_set(1);SendMessageW((account_state()->speed_combo),CB_SETCURSEL,1,0);(account_state()->smoke_phase)=2;log_event("TEST_SPEED 1");}
            if(elapsed>18000&&!(account_state()->closing))PostMessageW(hwnd,WM_CLOSE,0,0);
        }return 0;
    case WM_CLOSE:
        (account_state()->closing)=1;
        native_gates_host_enabled(0);
        native_task_gift_bind(0);native_first_bind(0);
        fullscreen_hotkeys(0);
        /* Take references before closing: close callbacks may compact tabs. */
        cef_browser_host_t *hosts[32];int host_count=0;
        for(int i=0;i<(account_state()->browser_count);i++){
            cef_browser_host_t *host=(account_state()->tabs)[i].browser->get_host((account_state()->tabs)[i].browser);
            if(host)hosts[host_count++]=host;
        }
        for(int i=0;i<host_count;i++){hosts[i]->close_browser(hosts[i],1);hosts[i]->base.release(&hosts[i]->base);}
        if(!(account_state()->browser_count)){shared_finish_account();}
        return 0;
    case WM_DESTROY:fullscreen_hotkeys(0);KillTimer(hwnd,1);KillTimer(hwnd,2);KillTimer(hwnd,9);(account_state()->window_main)=NULL;return 0;
    }
    return DefWindowProcW(hwnd,message,wparam,lparam);
}
static HWND control(const wchar_t *class_name,const wchar_t *label,DWORD style,int id){
    HWND hwnd=CreateWindowExW(!wcscmp(class_name,L"EDIT")?WS_EX_CLIENTEDGE:0,class_name,label,WS_CHILD|WS_VISIBLE|style,0,0,10,10,(account_state()->window_main),(HMENU)(INT_PTR)id,(account_state()->app_instance),NULL);
    SendMessageW(hwnd,WM_SETFONT,(WPARAM)(account_state()->ui_font),TRUE);return hwnd;
}
static int create_ui(void){
    InitCommonControls();
    (account_state()->zoom_percent)=GetPrivateProfileIntW(L"Player",L"ZoomPercent",0,(account_state()->settings_path));if(!fl_zoom_valid((account_state()->zoom_percent)))(account_state()->zoom_percent)=0;
    WNDCLASSEXW wc={sizeof(wc)};const wchar_t *labels[]={L"←",L"→",L"刷新",L"首页",L"打开 SWF",L"打开",L"全屏 F11"};
    wc.lpfnWndProc=window_proc;wc.hInstance=(account_state()->app_instance);wc.lpszClassName=(account_state()->window_class);
    wc.hCursor=LoadCursor(NULL,IDC_ARROW);wc.hIcon=(HICON)LoadImageW((account_state()->app_instance),MAKEINTRESOURCEW(101),IMAGE_ICON,32,32,LR_SHARED);wc.hIconSm=(HICON)LoadImageW((account_state()->app_instance),MAKEINTRESOURCEW(101),IMAGE_ICON,16,16,LR_SHARED);wc.hbrBackground=(HBRUSH)(COLOR_BTNFACE+1);
    RegisterClassExW(&wc);
    RECT embedded_rect={0,0,1200,820};if((account_state()->embedded_parent))GetClientRect((account_state()->embedded_parent),&embedded_rect);
    (account_state()->window_main)=CreateWindowExW(WS_EX_ACCEPTFILES,wc.lpszClassName,L"FlashLite 原型",((account_state()->embedded_parent)?WS_CHILD:WS_OVERLAPPEDWINDOW)|WS_CLIPCHILDREN,
        (account_state()->embedded_parent)?0:CW_USEDEFAULT,(account_state()->embedded_parent)?0:CW_USEDEFAULT,embedded_rect.right,embedded_rect.bottom,(account_state()->embedded_parent),NULL,(account_state()->app_instance),fl_state_current());
    if(!(account_state()->window_main))return 0;
    (account_state()->ui_font)=CreateFontW(-16,0,0,0,FW_NORMAL,FALSE,FALSE,FALSE,DEFAULT_CHARSET,OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,CLEARTYPE_QUALITY,DEFAULT_PITCH,L"Microsoft YaHei UI");
    for(int i=0;i<7;i++)(account_state()->buttons)[i]=control(L"BUTTON",labels[i],BS_PUSHBUTTON|WS_TABSTOP,ID_BACK+i);
    (account_state()->address_combo)=control(L"COMBOBOX",L"",CBS_DROPDOWN|CBS_AUTOHSCROLL|WS_VSCROLL|WS_TABSTOP,ID_ADDRESS);
    COMBOBOXINFO combo_info={sizeof(combo_info)};GetComboBoxInfo((account_state()->address_combo),&combo_info);(account_state()->address_edit)=combo_info.hwndItem;
    SendMessageW((account_state()->address_combo),CB_LIMITTEXT,4095,0);SendMessageW((account_state()->address_combo),CB_SETDROPPEDWIDTH,640,0);
    history_refresh();
    (account_state()->address_original)=(WNDPROC)SetWindowLongPtrW((account_state()->address_edit),GWLP_WNDPROC,(LONG_PTR)address_proc);
    (account_state()->speed_label)=control(L"STATIC",L"倍速",0,0);
    (account_state()->speed_combo)=control(L"COMBOBOX",L"",CBS_DROPDOWNLIST|WS_VSCROLL|WS_TABSTOP,ID_SPEED);
    for(int i=0;i<FL_SPEED_COUNT;i++){wchar_t text[30];_snwprintf(text,29,L"%.3g×%ls",fl_speed_presets[i],i==1?L" 正常":L"");SendMessageW((account_state()->speed_combo),CB_ADDSTRING,0,(LPARAM)text);}
    int speed_index=1,percent=GetPrivateProfileIntW(L"Player",L"SpeedPercent",0,(account_state()->settings_path));
    if(percent){for(int i=0;i<FL_SPEED_COUNT;i++)if(percent==(int)(fl_speed_presets[i]*100))speed_index=i;}
    else{
        /* The original index 4 meant the now-removed 2x. Resume unsupported
           legacy values at 1x, never reinterpret an old index as a faster rate. */
        int legacy=GetPrivateProfileIntW(L"Player",L"SpeedIndex",1,(account_state()->settings_path));
        speed_index=legacy==0?0:1;
    }
    SendMessageW((account_state()->speed_combo),CB_SETCURSEL,speed_index,0);speed_set(fl_speed_presets[speed_index]);
    (account_state()->status_label)=control(L"STATIC",L"正在初始化 Flash 内核…",SS_LEFT,0);
    (account_state()->tab_bar)=control(WC_TABCONTROLW,L"",WS_TABSTOP|TCS_SINGLELINE,ID_TABS);
    (account_state()->close_tab_button)=control(L"BUTTON",L"关闭此页",BS_PUSHBUTTON|WS_TABSTOP,ID_CLOSE_TAB);
    (account_state()->accounts_button)=control(L"BUTTON",L"账号 / 多开",BS_PUSHBUTTON|WS_TABSTOP,ID_ACCOUNTS);
    layout();if(!(account_state()->embedded_parent))ShowWindow((account_state()->window_main),SW_SHOW);UpdateWindow((account_state()->window_main));
    (account_state()->account_presentation_active)=!(account_state()->embedded_parent);
    (account_state()->started_at)=GetTickCount64();SetTimer((account_state()->window_main),1,500,NULL);
    /* Embedded accounts share the shell's hotkeys and hold-Esc detector. */
    if(!(account_state()->embedded_parent))SetTimer((account_state()->window_main),2,25,NULL);return 1;
}
static int runtime_path(const wchar_t *config,const wchar_t *key,const wchar_t *fallback,wchar_t *output){
    wchar_t value[MAX_PATH],combined[MAX_PATH];
    DWORD length=GetPrivateProfileStringW(L"Runtime",key,fallback,value,MAX_PATH,config);
    if(!length||length>=MAX_PATH-1)return 0;
    if(PathIsRelativeW(value)){if(!PathCombineW(combined,(account_state()->app_dir),value))return 0;}
    else lstrcpynW(combined,value,MAX_PATH);
    length=GetFullPathNameW(combined,MAX_PATH,output,NULL);
    return length>0&&length<MAX_PATH;
}
static int startup_files(void){
    static const wchar_t *engine_files[]={L"libcef.dll",L"chrome_elf.dll",L"icudtl.dat",L"natives_blob.bin",L"snapshot_blob.bin",L"v8_context_snapshot.bin",L"libEGL.dll",L"libGLESv2.dll",L"d3dcompiler_47.dll",L"pak\\cef.pak",L"pak\\cef_100_percent.pak",L"pak\\cef_200_percent.pak",L"pak\\cef_extensions.pak",L"pak\\zh-CN.pak"};
    wchar_t path[MAX_PATH],message[1000];
    for(unsigned i=0;i<sizeof(engine_files)/sizeof(*engine_files);i++){
        if(!PathCombineW(path,(account_state()->engine_dir),engine_files[i]))return 0;
        if(!PathFileExistsW(path)||PathIsDirectoryW(path))goto missing;
    }
    lstrcpynW(path,(account_state()->flash_path),MAX_PATH);if(!PathFileExistsW(path)||PathIsDirectoryW(path))goto missing;
    if(!PathCombineW(path,(account_state()->app_dir),L"assets\\start.html"))return 0;
    if(!PathFileExistsW(path)||PathIsDirectoryW(path))goto missing;
    return 1;
missing:
    _snwprintf(message,999,L"缺少启动文件：\n%ls\n\n请先将整个压缩包解压到一个文件夹，再双击 FlashLite.exe。不要只复制 EXE，也不要直接在压缩包里运行。",path);
    MessageBoxW(NULL,message,L"FlashLite · 文件不完整",MB_OK|MB_ICONERROR);return 0;
}
static int paths_init(void){
    wchar_t config[MAX_PATH],*tail,start_page[MAX_PATH];
    DWORD length=GetModuleFileNameW(NULL,(account_state()->app_dir),MAX_PATH);if(!length||length>=MAX_PATH)return 0;
    tail=wcsrchr((account_state()->app_dir),L'\\');if(!tail)return 0;*tail=0;
    /* Keep sufficient room for resource paths and profile-local files. */
    if(wcslen((account_state()->app_dir))>MAX_PATH-90||!PathCombineW(config,(account_state()->app_dir),L"FlashLite.ini"))return 0;
    if(!runtime_path(config,L"EngineDirectory",L"runtime\\cef",(account_state()->engine_dir))||
       !runtime_path(config,L"FlashPlugin",L"runtime\\flash\\pepflashplayer64_34_0_0_376.dll",(account_state()->flash_path)))return 0;
    if(!fl_normal_data_root(account_state()->profile_dir))return 0;
    CreateDirectoryW((account_state()->profile_dir),NULL);_snwprintf((account_state()->settings_path),MAX_PATH-1,L"%ls\\preferences.ini",(account_state()->profile_dir));
    _snwprintf(start_page,MAX_PATH-1,L"%ls\\assets\\start.html",(account_state()->app_dir));file_url(start_page,(account_state()->home_url),4096);wcscpy((account_state()->initial_url),(account_state()->home_url));
    return 1;
}
/* Shared CEF host. Account-local state remains alive until cef_shutdown,
   because CEF may retain client/context handlers after a view has closed. */
typedef struct SharedAccount {FLAccountState *owner;AccountLocal *local;HANDLE plugin;volatile LONG plugin_pid;struct SharedAccount *next;} SharedAccount;
static SharedAccount *shared_accounts;
static SRWLOCK shared_accounts_lock=SRWLOCK_INIT;
static HWND pump_window;
static int pump_running,pump_again,engine_ready;
static ULONGLONG pump_deadline;
#define WM_SHARED_PUMP (WM_APP+100)
#define WM_SHARED_BOUND (WM_APP+101)
#define PUMP_IDLE_DELAY 33
#define PUMP_IDLE_PLACEHOLDER 0x7fffffff
static void shared_pump(void){
    if(pump_running){pump_again=1;return;}
    FL_ACCOUNT_SCOPE(NULL);pump_running=1;p_cef_do_message_loop_work();pump_running=0;
    if(pump_again){pump_again=0;PostMessageW(pump_window,WM_SHARED_PUMP,0,0);}
    else if(!pump_deadline)PostMessageW(pump_window,WM_SHARED_PUMP,0,PUMP_IDLE_PLACEHOLDER);
}
static LRESULT CALLBACK pump_proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
    (void)wp;
    if(msg==WM_SHARED_PUMP){
        /* CEF 78's reference external pump also keeps an idle tick: some
           native IPC work does not emit a new scheduler callback. One timer
           serves all accounts, and immediate work is never delayed by it. */
        int64 delay=(int64)lp;
        if(delay==PUMP_IDLE_PLACEHOLDER&&pump_deadline)return 0;
        KillTimer(hwnd,1);pump_deadline=0;
        if(delay<=0)shared_pump();
        else {if(delay>PUMP_IDLE_DELAY)delay=PUMP_IDLE_DELAY;pump_deadline=GetTickCount64()+delay;SetTimer(hwnd,1,(UINT)delay,NULL);}
        return 0;
    }
    if(msg==WM_TIMER&&wp==1){KillTimer(hwnd,1);pump_deadline=0;shared_pump();return 0;}
    return DefWindowProcW(hwnd,msg,wp,lp);
}
static void CEF_CALLBACK shared_schedule(cef_browser_process_handler_t *self,int64 delay){
    (void)self;if(delay>PUMP_IDLE_DELAY)delay=PUMP_IDLE_DELAY;
    PostMessageW(pump_window,WM_SHARED_PUMP,0,(LPARAM)delay);
}
static void CEF_CALLBACK shared_initialized(cef_browser_process_handler_t *self){(void)self;engine_ready=1;}
static SharedAccount *shared_current(void){
    FLAccountState *owner=fl_state_current();SharedAccount *found=NULL;
    AcquireSRWLockShared(&shared_accounts_lock);
    for(SharedAccount *a=shared_accounts;a;a=a->next)if(a->owner==owner){found=a;break;}
    ReleaseSRWLockShared(&shared_accounts_lock);return found;
}
static void shared_finish_account(void){
    AccountLocal *a=account_state();if(a->finished||a->browser_count||a->pending_popups||a->pending_initial)return;
    a->finished=1;a->closing=1;
    if(a->window_main)DestroyWindow(a->window_main);
    if(a->request_context){a->request_context->base.release(&a->request_context->base);a->request_context=NULL;}
    /* Chromium keeps idle PPAPI processes alive for reuse. Once every page
       of this account is closed, release its bound plugin too; otherwise a
       quick reopen can inherit the closed account's obsolete clock mapping.
       Shared browser/GPU/renderer infrastructure is never terminated here. */
    SharedAccount *entry=shared_current();
    if(entry&&entry->plugin&&WaitForSingleObject(entry->plugin,0)==WAIT_TIMEOUT){
        TerminateProcess(entry->plugin,0);WaitForSingleObject(entry->plugin,1500);
    }
    fl_gc_stop();fl_diagnostics_stop();speed_close();fl_memory_policy_close();
    if(a->ui_font){DeleteObject(a->ui_font);a->ui_font=NULL;}
    SecureZeroMemory(&a->saved_credentials,sizeof(a->saved_credentials));
    if(a->profile_lock){CloseHandle(a->profile_lock);a->profile_lock=NULL;}
    if(a->completion)SetEvent(a->completion);
}
HWND fl_shared_start(HWND parent,HWND shell,const FLProfile *profile,const wchar_t *url,HANDLE *completion){
    if(!engine_ready)return NULL;
    AccountLocal *root=account_state();FLAccountState *owner=fl_state_new();if(!owner)return NULL;
    FL_ACCOUNT_SCOPE(owner);AccountLocal *a=account_state();
    a->app_instance=root->app_instance;a->cef_module=root->cef_module;a->isolated_test=root->isolated_test;
    a->account_test=a->isolated_test&&*root->shell_test_url;
    a->scale_fixture=root->scale_fixture;wcscpy(a->scale_fixture_url,root->scale_fixture_url);
    wcscpy(a->app_dir,root->app_dir);wcscpy(a->engine_dir,root->engine_dir);wcscpy(a->flash_path,root->flash_path);
    wcscpy(a->home_url,root->home_url);wcscpy(a->data_root,root->data_root);wcscpy(a->test_group,root->test_group);
    a->active_profile=*profile;wcscpy(a->profile_dir,profile->path);wcscpy(a->profile_id,profile->id);
    lstrcpynW(a->initial_url,url,4096);a->embedded_parent=parent;a->shell_window=shell;
    _snwprintf(a->settings_path,MAX_PATH-1,L"%ls\\preferences.ini",a->profile_dir);
    a->flash_quality=fl_profile_quality(profile);
    _snwprintf(a->window_class,127,L"FlashLiteSharedAccount.%ls.%llu",a->profile_id,(unsigned long long)(uintptr_t)owner);
    int already=0;a->profile_lock=fl_profile_lock(profile,&already);
    if(!a->profile_lock||already){DWORD error=already?ERROR_ALREADY_EXISTS:GetLastError();
        if(a->profile_lock)CloseHandle(a->profile_lock);a->profile_lock=NULL;SetLastError(error);return NULL;}
    if(!fl_flash_resolve(a->profile_dir,a->flash_path)){CloseHandle(a->profile_lock);a->profile_lock=NULL;return NULL;}
    /* One bundled Flash runtime per shared browser. The UI still reports the
       installed runtime; unsupported per-account alternatives fail explicitly. */
    if(_wcsicmp(a->flash_path,root->flash_path)){MessageBoxW(shell,L"共享内核试验版当前只支持随附的 Flash 34。请在管理账号中选择该版本。",L"FlashLite",MB_OK);CloseHandle(a->profile_lock);a->profile_lock=NULL;return NULL;}
    a->completion=CreateEventW(NULL,TRUE,FALSE,NULL);if(!a->completion){CloseHandle(a->profile_lock);a->profile_lock=NULL;return NULL;}
    _snwprintf(a->session_id,79,L"shared-%lu-%llu",GetCurrentProcessId(),(unsigned long long)(uintptr_t)owner);
    if(!speed_create(a->session_id)){CloseHandle(a->completion);CloseHandle(a->profile_lock);a->completion=a->profile_lock=NULL;return NULL;}
    fl_memory_policy_create(a->session_id,fl_memory_policy_read(a->profile_dir),a->flash_path);
    fl_diagnostics_start(a->profile_dir,a->flash_path,a->engine_dir);
    fl_battle_bg_init(a->app_dir,a->profile_dir,p_cef_string_userfree_utf16_free,a->isolated_test);
    fl_battle_bg_set_enabled(GetPrivateProfileIntW(L"Player",L"BattleBackground",0,a->settings_path));
    fl_world_bg_set_enabled(GetPrivateProfileIntW(L"Player",L"WorldBackground",0,a->settings_path));
    fl_world_bg_set_all(GetPrivateProfileIntW(L"Player",L"AllMapBackgrounds",0,a->settings_path));
    fl_players_set_enabled(GetPrivateProfileIntW(L"Player",L"NoOtherPlayers",0,a->settings_path));
    a->accounts_changed_message=RegisterWindowMessageW(L"FlashLiteShared.AccountsChanged.1");refresh_account();handlers_init();
    SharedAccount *entry=calloc(1,sizeof(*entry));if(!entry){shared_finish_account();CloseHandle(a->completion);return NULL;}
    entry->owner=owner;entry->local=a;AcquireSRWLockExclusive(&shared_accounts_lock);entry->next=shared_accounts;shared_accounts=entry;ReleaseSRWLockExclusive(&shared_accounts_lock);
    if(!create_ui()){shared_finish_account();CloseHandle(a->completion);return NULL;}
    *completion=a->completion;context_ready(&a->process_handler);return a->window_main;
}
DWORD fl_shared_plugin(HWND view){
    FLAccountState *owner=(void*)GetWindowLongPtrW(view,GWLP_USERDATA);if(!owner)return 0;
    FL_ACCOUNT_SCOPE(owner);SharedAccount *a=shared_current();return a?(DWORD)InterlockedCompareExchange(&a->plugin_pid,0,0):0;
}
void fl_shared_key_counts(HWND view,FLBrowserKeys *out){
    memset(out,0,sizeof(*out));FLAccountState *owner=(void*)GetWindowLongPtrW(view,GWLP_USERDATA);if(!owner)return;
    FL_ACCOUNT_SCOPE(owner);*out=account_state()->key_counts;
}
int fl_shared_is_plugin(DWORD pid){
    int found=0;AcquireSRWLockShared(&shared_accounts_lock);
    for(SharedAccount *a=shared_accounts;a;a=a->next)if((DWORD)InterlockedCompareExchange(&a->plugin_pid,0,0)==pid){found=1;break;}
    ReleaseSRWLockShared(&shared_accounts_lock);return found;
}
int fl_shared_account_pid(HWND view,DWORD pid){return pid&&fl_shared_plugin(view)==pid;}
void fl_shared_priority(HWND view,int active){
    FLAccountState *owner=(void*)GetWindowLongPtrW(view,GWLP_USERDATA);if(!owner)return;
    FL_ACCOUNT_SCOPE(owner);SharedAccount *a=shared_current();if(!a||!a->plugin)return;
    /* Hidden fixtures exercise Flash without a foreground account/helper.
       Give only isolated tests normal priority so CPU load cannot starve their
       bounded callback checks. Real background accounts keep their policy. */
    DWORD wanted=(active||a->local->native_gates_running||a->local->native_task_gift_browser_id||a->local->native_first_browser_id||a->local->isolated_test)?NORMAL_PRIORITY_CLASS:BELOW_NORMAL_PRIORITY_CLASS;
    if(a->local->plugin_priority!=wanted&&SetPriorityClass(a->plugin,wanted))a->local->plugin_priority=wanted;
}
void fl_shared_force_close(HWND view){
    FLAccountState *owner=(void*)GetWindowLongPtrW(view,GWLP_USERDATA);if(!owner)return;
    FL_ACCOUNT_SCOPE(owner);SharedAccount *a=shared_current();
    /* Only this account's bound Flash process can be terminated on a hung
       account close. Never terminate the shared host, GPU, or another account. */
    if(a&&a->plugin)TerminateProcess(a->plugin,0);if(IsWindow(view))PostMessageW(view,WM_CLOSE,0,0);
}
int fl_shared_bind_request(const wchar_t *url){
    AccountLocal *a=account_state();DWORD pid=0;if(a->finished||!fl_binding_accept(url,a->session_id,&pid))return 0;
    return PostMessageW(a->window_main,WM_SHARED_BOUND,pid,0)!=0;
}
static void shared_bound(DWORD pid){
    SharedAccount *a=shared_current();if(!a||a->local->finished)return;
    HANDLE process=OpenProcess(PROCESS_QUERY_INFORMATION|PROCESS_SET_INFORMATION|PROCESS_TERMINATE|SYNCHRONIZE,FALSE,pid);if(!process)return;
    if(a->plugin)CloseHandle(a->plugin);a->plugin=process;InterlockedExchange(&a->plugin_pid,pid);a->local->plugin_priority=0;
    fl_shared_priority(a->local->window_main,a->local->account_presentation_active);
    log_event("shared Flash ownership bound");
}
int WINAPI WinMain(HINSTANCE instance,HINSTANCE previous,LPSTR command,int show){
    (void)previous;(void)command;(void)show;AccountLocal *a=account_state();a->app_instance=instance;
    if(!paths_init())return 2;
    int argc=0,child=0,plugin=0;DWORD owner=0;wchar_t key[40]=L"";
    wchar_t **argv=CommandLineToArgvW(GetCommandLineW(),&argc);
    for(int i=1;i<argc;i++){
        if(!wcsncmp(argv[i],L"--type=",7)){child=1;plugin=!wcscmp(argv[i]+7,L"ppapi");}
        else if(!wcsncmp(argv[i],L"--shared-key=",13))lstrcpynW(key,argv[i]+13,40);
        else if(!wcsncmp(argv[i],L"--shared-owner=",15))owner=wcstoul(argv[i]+15,NULL,10);
        else if(!wcscmp(argv[i],L"--isolated-test"))a->isolated_test=1;
        else if(!wcsncmp(argv[i],L"--test-group=",13))lstrcpynW(a->test_group,argv[i]+13,32);
        else if(!wcsncmp(argv[i],L"--shell-test=",13))lstrcpynW(a->shell_test_url,argv[i]+13,4096);
        else if(!wcsncmp(argv[i],L"--url=",6))lstrcpynW(a->initial_url,argv[i]+6,4096);
        else if(!wcsncmp(argv[i],L"--flashlite-scale-fixture=",26)){a->scale_fixture=1;lstrcpynW(a->scale_fixture_url,argv[i]+26,4096);}
    }LocalFree(argv);
    if(a->isolated_test&&!child){
        if(!*a->test_group)_snwprintf(a->test_group,31,L"%lu",GetCurrentProcessId());
        for(const wchar_t *p=a->test_group;*p;p++)if(*p<L'0'||*p>L'9')return 8;
        wchar_t local[MAX_PATH];GetEnvironmentVariableW(L"LOCALAPPDATA",local,MAX_PATH);
        _snwprintf(a->profile_dir,MAX_PATH-1,L"%ls\\FlashLiteSharedPreviewTests-%ls",local,a->test_group);CreateDirectoryW(a->profile_dir,NULL);
    }
    if(!child&&*a->shell_test_url&&(!a->isolated_test||wcsncmp(a->shell_test_url,L"http://127.0.0.1:",17)))return 8;
    if(!runtime_load())return 2;handlers_init();cef_main_args_t args={instance};
    if(child){
        if(plugin&&!fl_binding_child_init(a->cef_module,key,owner))return 12;
        int result=p_cef_execute_process(&args,&a->app,NULL);
        if(plugin)fl_binding_child_stop();speed_close();fl_memory_policy_close();return result<0?3:result;
    }
    if(!startup_files())return 2;
    fl_theme_start(a->isolated_test,a->test_group);
#ifndef FL_RECORDER_ONLY
    if(!a->isolated_test)fl_start_module_maintenance();
#endif
    wcscpy(a->data_root,a->profile_dir);if(!fl_store_init(a->data_root))return 8;
    SetCurrentDirectoryW(a->data_root);p_cef_enable_highdpi_support();fl_binding_host_init();
    WNDCLASSW wc={0};wc.lpfnWndProc=pump_proc;wc.hInstance=instance;wc.lpszClassName=L"FlashLiteSharedPump";RegisterClassW(&wc);
    pump_window=CreateWindowW(wc.lpszClassName,L"",0,0,0,0,0,HWND_MESSAGE,NULL,instance,NULL);if(!pump_window)return 5;
    a->process_handler.on_context_initialized=shared_initialized;a->process_handler.on_schedule_message_pump_work=shared_schedule;
    wchar_t resources[MAX_PATH],userdata[MAX_PATH],logpath[MAX_PATH];
    _snwprintf(resources,MAX_PATH-1,L"%ls\\pak",a->engine_dir);_snwprintf(userdata,MAX_PATH-1,L"%ls\\shared-userdata",a->data_root);_snwprintf(logpath,MAX_PATH-1,L"%ls\\cef.log",a->data_root);
    cef_settings_t settings={0};settings.size=sizeof(settings);settings.no_sandbox=1;settings.external_message_pump=1;
    settings.root_cache_path=cef_text(a->data_root);settings.user_data_path=cef_text(userdata);
    settings.persist_session_cookies=1;settings.persist_user_preferences=1;settings.locale=cef_text(L"zh-CN");settings.accept_language_list=cef_text(L"zh-CN,zh,en-US,en");
    settings.resources_dir_path=cef_text(resources);settings.locales_dir_path=cef_text(resources);settings.log_file=cef_text(logpath);settings.log_severity=LOGSEVERITY_ERROR;settings.background_color=0xFF111827;
    if(!p_cef_initialize(&args,&settings,&a->app,NULL))return 6;
#ifndef FL_RECORDER_ONLY
    fl_local_assets_init(a->app_dir,a->data_root,p_cef_string_userfree_utf16_free,a->isolated_test);
    fl_local_assets_ui_init(a->app_dir,a->data_root);
    fl_replay_init(a->data_root);
    fl_replay_player_init(p_cef_browser_host_create_browser,p_cef_request_context_create_context,
        p_cef_string_userfree_utf16_free,flash_autorun,a->data_root);
#endif
    for(int i=0;!engine_ready&&i<100;i++){shared_pump();Sleep(1);}
#ifndef FL_RECORDER_ONLY
    if(engine_ready&&a->isolated_test){
        wchar_t fixture[MAX_PATH];
        DWORD length=GetEnvironmentVariableW(L"FLASHLITE_REPLAY_TEST_FILE",fixture,MAX_PATH);
        if(length&&length<MAX_PATH)fl_replay_player_open(NULL,fixture);
    }
#endif
    int result=engine_ready?fl_shell_run(instance,a->app_dir,a->home_url,a->initial_url,L"default",a->isolated_test,a->test_group,a->shell_test_url):6;
    /* All account completion events must have fired before the shell returns. */
    KillTimer(pump_window,1);pump_deadline=0;
    for(int i=0;i<10;i++){p_cef_do_message_loop_work();Sleep(50);}
#ifndef FL_RECORDER_ONLY
    fl_native_compat_stop();
    fl_replay_player_drain();
    fl_local_assets_flush_log();fl_local_assets_stop();
#endif
    p_cef_shutdown();
#ifndef FL_RECORDER_ONLY
    fl_replay_player_clear();
    fl_local_assets_clear();
    fl_native_compat_clear();
#endif
    for(SharedAccount *entry=shared_accounts;entry;entry=entry->next){FL_ACCOUNT_SCOPE(entry->owner);fl_battle_bg_close();if(entry->plugin)CloseHandle(entry->plugin);}
    DestroyWindow(pump_window);return result;
}
