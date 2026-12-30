/* Exercise the CEF selection used by the desktop client without launching the game. */
#include "../src/battle_background.c"
#include <assert.h>

int fl_shared_bind_request(const wchar_t *url){(void)url;return 0;}
int fl_binding_url(const wchar_t *url){(void)url;return 0;}
static cef_string_t fixture_url,fixture_method;
static cef_string_userfree_t CEF_CALLBACK url_value(cef_request_t *r){(void)r;return &fixture_url;}
static cef_string_userfree_t CEF_CALLBACK method_value(cef_request_t *r){(void)r;return &fixture_method;}
static void borrowed(cef_string_userfree_t value){(void)value;}
static int CEF_CALLBACK release_fixture(cef_base_ref_counted_t *value){(void)value;return 0;}
static BGResponse *open_fixture(const wchar_t *url){
    cef_request_t request={0};
    fixture_url=text(url);fixture_method=text(L"GET");
    request.get_url=url_value;request.get_method=method_value;request.base.release=release_fixture;
    return (BGResponse*)get_resource(&account_state()->requests,NULL,NULL,&request);
}
static int lookup(const wchar_t *url,const wchar_t *method){
    wchar_t copied[2048];
    cef_request_t request={0};
    fixture_url=text(url);fixture_method=text(method);
    request.get_url=url_value;request.get_method=method_value;
    return request_matches(&request,copied,NULL);
}
int wmain(int argc,wchar_t **argv){
    assert(argc==2 && fl_store_init(argv[1]));
    const wchar_t *chat=L"https://res.huoying.qq.com/NarutoBeta9.37Build300/flash/chat/ChatPlugin.swf?v=1";
    const wchar_t *hud=L"https://game.huoying.qq.com/NarutoBeta11.17Build302/flash/hud/HudPlugin.swf";
    const wchar_t *activity=L"https://res.huoying.qq.com/NarutoBeta11.32Build301/flash/operatingActivity/OperatingActivityPlugin.swf";
    account_state()->string_free=borrowed;
    assert(fl_broadcasts_blocked());
    assert(lookup(chat,L"GET")==7 && lookup(hud,L"GET")==7 && lookup(activity,L"GET")==7);
    assert(lookup(chat,L"POST")==0);
    assert(lookup(L"https://other.example/NarutoBeta9.37Build300/flash/chat/ChatPlugin.swf",L"GET")==0);
    assert(lookup(L"https://res.huoying.qq.com/NarutoBeta9.37Build301/flash/chat/ChatPlugin.swf",L"GET")==0);
    FLWorldBackgroundResource filtered,original;
    assert(fl_broadcast_resource(hud,&filtered) && fl_native_gates_resource(hud,&original));
    assert(filtered.data!=original.data && filtered.size>8 && original.size>8);
    BGResponse *first=open_fixture(hud),*second=open_fixture(hud);
    assert(first && second && first->data==filtered.data && second->data==first->data);
    int count;unsigned char buffer[8];
    assert(response_read(&first->api,buffer,8,&count,NULL) && count==8);
    assert(!memcmp(buffer,filtered.data,8) && first->offset==8 && second->offset==0);
    assert(response_release(&first->api.base) && response_release(&second->api.base));
    /* Closing custom backgrounds must not invalidate the outstanding response. */
    AccountLocal *state=account_state();
    state->enabled=1;state->picture_size=4;state->picture=malloc(4);
    assert(state->picture);memcpy(state->picture,"abcd",4);
    const wchar_t *picture=L"https://res.huoying.qq.com/assets/battle/scene/30004.png";
    first=open_fixture(picture);
    assert(first && first->data!=state->picture);
    fl_battle_bg_close();
    assert(response_read(&first->api,buffer,8,&count,NULL) && count==4 && !memcmp(buffer,"abcd",4));
    assert(response_release(&first->api.base) && !open_fixture(picture));
    assert(fl_broadcasts_blocked_save(0) && fl_store_init(argv[1]) && !fl_broadcasts_blocked());
    assert(lookup(chat,L"GET")==0 && lookup(hud,L"GET")==6 && lookup(activity,L"GET")==6);
    assert(fl_broadcasts_blocked_save(1) && lookup(chat,L"GET")==7);
    puts("Broadcast routes, daily fallback and saved global switch verified");
    return 0;
}
