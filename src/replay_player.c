#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include "battle_replay.h"
#include <shobjidl.h>
#include "local_assets.h"
#include "native_compat.h"
#include "include/capi/cef_request_context_handler_capi.h"
#include "include/capi/cef_resource_handler_capi.h"
#include "include/capi/cef_display_handler_capi.h"
#include <commdlg.h>
#include <stdio.h>
#include <stdlib.h>

#define REPLAY_ORIGIN L"https://res.huoying.qq.com"
#define REPLAY_PAGE REPLAY_ORIGIN L"/__flashlite_replay__.html"
#define REPLAY_FILE REPLAY_ORIGIN L"/__flashlite_replay/record.nbr"
#define REPLAY_TAG "NarutoBeta11.40Build301"

typedef struct {
    volatile LONG refs;
    DWORD length;
    unsigned char bytes[];
} ReplayRecord;

typedef struct {
    cef_resource_handler_t api;
    volatile LONG refs;
    FLWorldBackgroundResource data;
    size_t at;
    ReplayRecord *owner;
} Response;

typedef struct UiWaiter {
    cef_request_callback_t *callback;
    struct UiWaiter *next;
} UiWaiter;
typedef struct {
    const wchar_t *path;
    const char *fingerprint;
    FLWorldBackgroundResource data;
    UiWaiter *waiting;
    int reading, checked;
} UiAsset;
static UiAsset wrapped_ui[] = {
    {L"/NarutoBeta8.23Build301/flash/battle/BattleStartUI.swf", "b4ca528e9e26fcfd5be14046dc87b6965fb9502f38347129b98f938761d28931"},
    {L"/NarutoBeta6.38Build302/flash/battle/BattleFinishUI.swf", "c2cbfd80e8294f8d2ae47ef23682a52915a7bbeb37f9b667047961f0b0209c40"},
};
static CONDITION_VARIABLE ui_finished = CONDITION_VARIABLE_INIT;
static int ui_stopping;
static unsigned ui_workers;

static struct {
    HWND window;
    cef_browser_t *browser;
    cef_request_context_t *context;
    int pending, closing;
    ReplayRecord *record;
    SRWLOCK lock;
    __typeof__(cef_browser_host_create_browser) *create_browser;
    __typeof__(cef_request_context_create_context) *create_context;
    void (*free_string)(cef_string_userfree_t);
    void (*allow_flash)(cef_request_context_t *);
    wchar_t trace[MAX_PATH];
    wchar_t profile[MAX_PATH];
    cef_client_t client;
    cef_life_span_handler_t lifespan;
    cef_display_handler_t display;
    cef_request_context_handler_t context_handler;
    cef_resource_request_handler_t route;
} player = {.lock = SRWLOCK_INIT};

static const char page[] =
    "<!doctype html><html lang=zh><meta charset=utf-8><title>FlashLite 战斗回放</title>"
    "<meta http-equiv=Content-Security-Policy content=\"default-src 'self';script-src 'unsafe-inline';style-src 'unsafe-inline'\">"
    "<style>html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#151c26;color:#eee;font:15px sans-serif}"
    "#status{position:absolute;top:16px;left:18px;z-index:1;background:#202b39;padding:8px 13px;border-radius:4px}"
    "embed{display:block;width:100%;height:100%}</style>"
    "<script>function getUin(){return '0'}function debugInstall(){}function clientReport(){}function onGameReady(){}"
    "var battleError='',checkpoint='',rendered=false;function flashliteReplayError(error){battleError=String(error)}"
    "function flashliteReplayRendered(){rendered=true}"
    "function flashliteReplayConfirmed(){console.info('FlashLite replay rendered 144 frames')}"
    "function flashliteReplayCheckpoint(value){checkpoint=String(value)}"
    "function play(){var m=document.getElementById('film'),s=document.getElementById('status'),until=Date.now()+100000;"
    "var timer=setInterval(function(){try{var x=typeof m.__flashliteReplayView==='function'?m.__flashliteReplayView():'';"
    "if(rendered)x='playing';else if(battleError)x='error:战斗组件错误 '+battleError.slice(0,145);"
    "if(x==='playing'){clearInterval(timer);s.hidden=true;document.title='FlashLite 战斗回放 · 播放中'}"
    "else if(x&&x.indexOf('error:')===0){clearInterval(timer);s.textContent=x.slice(6);document.title='FlashLite 战斗回放 · '+x.slice(6)}"
    "else if(x){var n={waiting:'加载游戏框架',loading:'读取录像',command:'加载战斗模块',module:'初始化战斗模块',starting:'等待首帧'};"
    "document.title='FlashLite 战斗回放 · '+(n[x]||x.slice(0,145))+(checkpoint?' · '+checkpoint:'')}}catch(e){}"
    "if(Date.now()>until){clearInterval(timer);if(!s.hidden&&s.textContent==='正在加载录像…'){s.textContent='回放加载超时，请检查游戏资源';document.title='FlashLite 战斗回放 · 加载超时'}}} ,300)}</script>"
    "<body onload=play()><div role=status id=status>正在加载录像…</div>"
    "<embed id=film type=application/x-shockwave-flash allowscriptaccess=always wmode=opaque src=\""
    "/" REPLAY_TAG "/entry.swf?host=https%3A%2F%2Fres.huoying.qq.com&amp;baseURL=https%3A%2F%2Fres.huoying.qq.com"
    "&amp;zone_id=0&amp;ip=127.0.0.1&amp;port=1&amp;source=flashlite_replay\">"
    "</body></html>";

static cef_string_t cef_text(const wchar_t *s) {
    cef_string_t text = {(char16 *)s, wcslen(s), NULL};
    return text;
}

static void trace(const wchar_t *event, const wchar_t *url) {
    if (!*player.trace) return;
    if (!wcsncmp(url, L"https://flashlite.invalid/", 26)) url = L"https://flashlite.invalid/";
    FILE *file = _wfopen(player.trace, L"ab");
    if (!file) return;
    int length = (int)(!wcsncmp(url, L"https://", 8) ? wcscspn(url, L"?#") : wcslen(url));
    fwprintf(file, L"%ls %.*ls\n", event, length, url);
    fclose(file);
}

static void release_record(ReplayRecord *record) {
    if (record && !InterlockedDecrement(&record->refs)) free(record);
}

static void CEF_CALLBACK add_static(cef_base_ref_counted_t *self) { (void)self; }
static int CEF_CALLBACK release_static(cef_base_ref_counted_t *self) { (void)self; return 0; }
static int CEF_CALLBACK static_ref(cef_base_ref_counted_t *self) { (void)self; return 1; }
static void base(cef_base_ref_counted_t *self, size_t size) {
    self->size = size;
    self->add_ref = add_static;
    self->release = release_static;
    self->has_one_ref = static_ref;
    self->has_at_least_one_ref = static_ref;
}

static void CEF_CALLBACK add_response(cef_base_ref_counted_t *self) {
    InterlockedIncrement(&((Response *)self)->refs);
}
static int CEF_CALLBACK release_response(cef_base_ref_counted_t *self) {
    Response *response = (Response *)self;
    if (InterlockedDecrement(&response->refs)) return 0;
    release_record(response->owner);
    free(response);
    return 1;
}
static int CEF_CALLBACK one_response(cef_base_ref_counted_t *self) {
    return InterlockedCompareExchange(&((Response *)self)->refs, 0, 0) == 1;
}
static int CEF_CALLBACK any_response(cef_base_ref_counted_t *self) {
    return InterlockedCompareExchange(&((Response *)self)->refs, 0, 0) > 0;
}

static int CEF_CALLBACK open_response(cef_resource_handler_t *self, cef_request_t *request,
        int *handle, cef_callback_t *callback) {
    (void)self;
    *handle = 1;
    if (request) request->base.release(&request->base);
    if (callback) callback->base.release(&callback->base);
    return 1;
}

static void CEF_CALLBACK headers(cef_resource_handler_t *self, cef_response_t *response,
        int64 *length, cef_string_t *redirect) {
    (void)redirect;
    Response *current = (Response *)self;
    *length = (int64)current->data.size;
    cef_string_t mime = cef_text(current->data.mime), name = cef_text(L"Cache-Control"), value = cef_text(L"no-store");
    response->set_status(response, current->data.data ? 200 : 404);
    response->set_mime_type(response, &mime);
    response->set_header_by_name(response, &name, &value, 1);
    name = cef_text(L"Content-Type");
    if (!wcscmp(current->data.mime,L"text/html")) mime = cef_text(L"text/html; charset=utf-8");
    response->set_header_by_name(response, &name, &mime, 1);
    response->base.release(&response->base);
}

static int CEF_CALLBACK read_response(cef_resource_handler_t *self, void *output, int max,
        int *count, cef_resource_read_callback_t *callback) {
    Response *response = (Response *)self;
    if (callback) callback->base.release(&callback->base);
    *count = 0;
    if (max <= 0 || response->at == response->data.size) return 0;
    size_t bytes = response->data.size - response->at;
    if (bytes > (size_t)max) bytes = (size_t)max;
    memcpy(output, response->data.data + response->at, bytes);
    response->at += bytes;
    *count = (int)bytes;
    return 1;
}

static cef_resource_handler_t *response_for(FLWorldBackgroundResource data, ReplayRecord *owner) {
    Response *response = calloc(1, sizeof(*response));
    if (!response) {
        release_record(owner);
        return NULL;
    }
    base(&response->api.base, sizeof(response->api));
    response->api.base.add_ref = add_response;
    response->api.base.release = release_response;
    response->api.base.has_one_ref = one_response;
    response->api.base.has_at_least_one_ref = any_response;
    response->api.open = open_response;
    response->api.get_response_headers = headers;
    response->api.read = read_response;
    response->data = data;
    response->owner = owner;
    response->refs = 1;
    return &response->api;
}

static int request_url(cef_request_t *request, wchar_t url[2048]) {
    cef_string_userfree_t name = request->get_url(request), method = request->get_method(request);
    int ok = name && name->length && name->length < 2048 && method && method->length == 3
        && !wmemcmp((const wchar_t *)method->str, L"GET", 3);
    if (ok) {
        wmemcpy(url, (const wchar_t *)name->str, name->length);
        url[name->length] = 0;
    }
    if (name) player.free_string(name);
    if (method) player.free_string(method);
    return ok;
}

static unsigned local_route(const wchar_t *url) {
    if (!wcscmp(url, REPLAY_PAGE)) return 1;
    if (!wcscmp(url, REPLAY_FILE)) return 2;
    const wchar_t *query = wcschr(url, L'?');
    size_t length = query ? (size_t)(query - url) : wcslen(url);
    static const wchar_t *paths[] = {
        REPLAY_ORIGIN L"/NarutoBeta11.40Build301/entry.swf",
        REPLAY_ORIGIN L"/NarutoBeta11.43Build301/flash/battle/BattlePlugin.swf",
        REPLAY_ORIGIN L"/NarutoBeta9.33Build300/flash/battle/BattleConfig.xml"
    };
    for (size_t i = 0; i < ARRAYSIZE(paths); i++)
        if (wcslen(paths[i]) == length && !wcsncmp(url, paths[i], length)) return (unsigned)i + 3;
    const size_t origin = ARRAYSIZE(REPLAY_ORIGIN) - 1;
    if (length > origin && !wcsncmp(url, REPLAY_ORIGIN, origin))
        for (size_t i = 0; i < ARRAYSIZE(wrapped_ui); i++)
            if (wcslen(wrapped_ui[i].path) == length - origin &&
                !wcsncmp(url + origin, wrapped_ui[i].path, length - origin)) return (unsigned)i + 6;
    return 0;
}

static int public_asset(const wchar_t *url) {
    if (!wcscmp(url, REPLAY_ORIGIN L"/empty.swf") ||
        !wcscmp(url, REPLAY_ORIGIN L"/crossdomain.xml")) return 1;
    const wchar_t *prefix = REPLAY_ORIGIN L"/NarutoBeta";
    if (wcsncmp(url, prefix, wcslen(prefix))) return 0;
    const wchar_t *path = wcschr(url + wcslen(prefix), L'/');
    if (!path || wcsstr(path, L"..") || wcschr(path, L'\\') || wcschr(path, L'#')) return 0;
    /* Allow only the original viewer's static game assets. */
    if (!wcsncmp(path, L"/assets/", 8) || !wcsncmp(path, L"/config/", 8) || !wcsncmp(path, L"/flash/", 7)) return 1;
    static const wchar_t manifest[] = L"/resource.cfg";
    return !wcsncmp(path, manifest, ARRAYSIZE(manifest) - 1)
        && (!path[ARRAYSIZE(manifest) - 1] || path[ARRAYSIZE(manifest) - 1] == L'?');
}

static cef_resource_handler_t *CEF_CALLBACK resource(cef_resource_request_handler_t *self,
        cef_browser_t *browser, cef_frame_t *frame, cef_request_t *request) {
    (void)self;
    wchar_t url[2048];
    unsigned local = request && request_url(request, url) ? local_route(url) : 0;
    if (request) request->base.release(&request->base);
    if (browser) browser->base.release(&browser->base);
    if (frame) frame->base.release(&frame->base);
    if (!local) return NULL;
    FLWorldBackgroundResource bytes = {NULL, 0, L"text/plain"};
    ReplayRecord *record = NULL;
    if (local == 1) bytes = (FLWorldBackgroundResource){(const unsigned char *)page, sizeof(page) - 1, L"text/html"};
    else if (local == 2) {
        AcquireSRWLockShared(&player.lock);
        record = player.record;
        if (record) {
            InterlockedIncrement(&record->refs);
            bytes = (FLWorldBackgroundResource){record->bytes, record->length, L"application/octet-stream"};
        }
        ReleaseSRWLockShared(&player.lock);
    } else if (local == 3) fl_replay_asset(205, L"application/x-shockwave-flash", &bytes);
    else if (local == 4) fl_replay_asset(206, L"application/x-shockwave-flash", &bytes);
    else if (local == 5) fl_replay_asset(208, L"text/xml", &bytes);
    else {
        AcquireSRWLockShared(&player.lock);
        bytes = wrapped_ui[local - 6].data;
        ReleaseSRWLockShared(&player.lock);
        if (!bytes.data) return NULL;
    }
    return response_for(bytes, record);
}

static DWORD WINAPI prepare_ui(void *context) {
    UiAsset *asset = context;
    FLWorldBackgroundResource data = {0};
    fl_native_verified_public_swf(asset->path, asset->fingerprint, &data);
    AcquireSRWLockExclusive(&player.lock);
    asset->data = data;
    asset->checked = data.data != NULL;
    asset->reading = 0;
    UiWaiter *next = asset->waiting;
    asset->waiting = NULL;
    ReleaseSRWLockExclusive(&player.lock);
    while (next) {
        UiWaiter *waiting = next;
        next = waiting->next;
        waiting->callback->cont(waiting->callback, 1);
        waiting->callback->base.release(&waiting->callback->base);
        free(waiting);
    }
    AcquireSRWLockExclusive(&player.lock);
    --ui_workers;
    WakeAllConditionVariable(&ui_finished);
    ReleaseSRWLockExclusive(&player.lock);
    return 0;
}

static int defer_ui(UiAsset *asset, cef_request_callback_t *callback) {
    if (!callback) return 0;
    int deferred = 0;
    AcquireSRWLockExclusive(&player.lock);
    if (asset->checked || ui_stopping) goto done;
    UiWaiter *waiter = malloc(sizeof(*waiter));
    if (!waiter) goto done;
    if (!asset->reading) {
        asset->reading = 1;
        ++ui_workers;
        if (!QueueUserWorkItem(prepare_ui, asset, WT_EXECUTELONGFUNCTION)) {
            asset->reading = 0;
            --ui_workers;
            free(waiter);
            goto done;
        }
    }
    waiter->callback = callback;
    waiter->next = asset->waiting;
    asset->waiting = waiter;
    deferred = 1;
done:
    ReleaseSRWLockExclusive(&player.lock);
    return deferred;
}

static cef_return_value_t CEF_CALLBACK before_load(cef_resource_request_handler_t *self,
        cef_browser_t *browser, cef_frame_t *frame, cef_request_t *request, cef_request_callback_t *callback) {
    (void)self;
    wchar_t url[2048];
    int get = request && request_url(request, url);
    unsigned kind = get ? local_route(url) : 0;
    int ok = get && (kind || public_asset(url));
    int deferred = kind >= 6 && defer_ui(&wrapped_ui[kind - 6], callback);
    if (browser) browser->base.release(&browser->base);
    if (frame) frame->base.release(&frame->base);
    if (request) request->base.release(&request->base);
    if (!deferred && callback) callback->base.release(&callback->base);
    if (deferred) return RV_CONTINUE_ASYNC;
    return ok ? RV_CONTINUE : RV_CANCEL;
}

static cef_resource_request_handler_t *CEF_CALLBACK request_handler(cef_request_context_handler_t *self,
        cef_browser_t *browser, cef_frame_t *frame, cef_request_t *request, int navigation, int download,
        const cef_string_t *initiator, int *disable) {
    (void)self;
    (void)initiator;
    wchar_t url[2048];
    int get = request && request_url(request, url);
    unsigned local = get ? local_route(url) : 0;
    cef_resource_request_handler_t *handler = &player.route;
    if (!download && !navigation && get && !local && public_asset(url)) {
        cef_resource_request_handler_t *cache = fl_local_assets_request(request, navigation, download);
        if (cache) handler = cache;
    }
    if (disable && ((local && local < 6) || navigation || download || !get || !public_asset(url))) *disable = 1;
    if (get) trace(local ? L"local" : (public_asset(url) ? L"asset" : L"blocked"), url);
    if (browser) browser->base.release(&browser->base);
    if (frame) frame->base.release(&frame->base);
    if (request) request->base.release(&request->base);
    return handler;
}

static void CEF_CALLBACK load_complete(cef_resource_request_handler_t *self, cef_browser_t *browser,
        cef_frame_t *frame, cef_request_t *request, cef_response_t *response, cef_urlrequest_status_t status, int64 size) {
    (void)self;
    wchar_t url[2048], event[80];
    if (*player.trace && request && request_url(request, url)) {
        swprintf(event, ARRAYSIZE(event), L"http=%d status=%d bytes=%lld", response ? response->get_status(response) : 0,
            (int)status, (long long)size);
        trace(event, url);
    }
    if (request) request->base.release(&request->base);
    if (response) response->base.release(&response->base);
    if (frame) frame->base.release(&frame->base);
    if (browser) browser->base.release(&browser->base);
}

static int CEF_CALLBACK plugin(cef_request_context_handler_t *self, const cef_string_t *mime,
        const cef_string_t *url, int main_frame, const cef_string_t *origin, cef_web_plugin_info_t *info,
        cef_plugin_policy_t *policy) {
    (void)self; (void)url; (void)main_frame; (void)origin;
    static const wchar_t flash[] = L"application/x-shockwave-flash";
    if (info) info->base.release(&info->base);
    if (!mime || mime->length != ARRAYSIZE(flash) - 1 || wmemcmp((const wchar_t *)mime->str, flash, mime->length)) return 0;
    *policy = PLUGIN_POLICY_ALLOW;
    return 1;
}

static void reset_player(void) {
    if (player.context) player.context->base.release(&player.context->base);
    player.context = NULL;
    HWND old = player.window;
    player.window = NULL;
    if (old) DestroyWindow(old);
    AcquireSRWLockExclusive(&player.lock);
    ReplayRecord *record = player.record;
    player.record = NULL;
    ReleaseSRWLockExclusive(&player.lock);
    release_record(record);
    player.closing = player.pending = 0;
}

static void CEF_CALLBACK created(cef_life_span_handler_t *self, cef_browser_t *browser) {
    (void)self;
    player.pending = 0;
    player.browser = browser;
    if (*player.trace) {
        cef_browser_host_t *host = browser->get_host(browser);
        if (host) {
            host->set_audio_muted(host, 1);
            host->base.release(&host->base);
        }
    }
    if (player.closing) fl_replay_player_close();
}

static void CEF_CALLBACK closed(cef_life_span_handler_t *self, cef_browser_t *browser) {
    (void)self;
    if (player.browser) player.browser->base.release(&player.browser->base);
    player.browser = NULL;
    browser->base.release(&browser->base);
    reset_player();
}

static int CEF_CALLBACK do_close(cef_life_span_handler_t *self, cef_browser_t *browser) {
    (void)self;
    cef_browser_host_t *host = browser->get_host(browser);
    if (host) {
        HWND child = host->get_window_handle(host);
        if (child && child != player.window) DestroyWindow(child);
        host->base.release(&host->base);
    }
    browser->base.release(&browser->base);
    return 1;
}

static int CEF_CALLBACK popup(cef_life_span_handler_t *self, cef_browser_t *browser, cef_frame_t *frame,
        const cef_string_t *url, const cef_string_t *target, cef_window_open_disposition_t disposition,
        int user_gesture, const cef_popup_features_t *features, cef_window_info_t *window_info,
        cef_client_t **client, cef_browser_settings_t *settings, cef_dictionary_value_t **extra_info,
        int *no_javascript_access) {
    (void)self; (void)url; (void)target; (void)disposition; (void)user_gesture; (void)features;
    (void)window_info; (void)client; (void)settings; (void)extra_info; (void)no_javascript_access;
    if (browser) browser->base.release(&browser->base);
    if (frame) frame->base.release(&frame->base);
    return 1;
}

static cef_life_span_handler_t *CEF_CALLBACK lifespan(cef_client_t *client) {
    (void)client;
    return &player.lifespan;
}

static void CEF_CALLBACK title_changed(cef_display_handler_t *self, cef_browser_t *browser, const cef_string_t *title) {
    (void)self;
    if (player.window && title && title->length < 200) {
        wchar_t label[200];
        wmemcpy(label, (const wchar_t *)title->str, title->length);
        label[title->length] = 0;
        SetWindowTextW(player.window, label);
        trace(L"title", label);
    }
    if (browser) browser->base.release(&browser->base);
}

static int CEF_CALLBACK console_message(cef_display_handler_t *self, cef_browser_t *browser,
        cef_log_severity_t level, const cef_string_t *message, const cef_string_t *source, int line) {
    (void)self; (void)level; (void)source; (void)line;
    static const wchar_t confirmation[] = L"FlashLite replay rendered 144 frames";
    if (*player.trace && message && message->length == ARRAYSIZE(confirmation) - 1
            && !wmemcmp((const wchar_t *)message->str, confirmation, message->length))
        trace(L"renderer", confirmation);
    if (browser) browser->base.release(&browser->base);
    return 0;
}

static cef_display_handler_t *CEF_CALLBACK display(cef_client_t *client) {
    (void)client;
    return &player.display;
}

static LRESULT CALLBACK window_proc(HWND window, UINT message, WPARAM wp, LPARAM lp) {
    if (message == WM_CLOSE) {
        fl_replay_player_close();
        return 0;
    }
    if (message == WM_SIZE && player.browser) {
        cef_browser_host_t *host = player.browser->get_host(player.browser);
        if (host) {
            SetWindowPos(host->get_window_handle(host), NULL, 0, 0, LOWORD(lp), HIWORD(lp), SWP_NOZORDER | SWP_NOACTIVATE);
            host->base.release(&host->base);
        }
        return 0;
    }
    return DefWindowProcW(window, message, wp, lp);
}

void fl_replay_player_init(__typeof__(cef_browser_host_create_browser) *browser,
        __typeof__(cef_request_context_create_context) *context, void (*free_string)(cef_string_userfree_t),
        void (*allow_flash)(cef_request_context_t *), const wchar_t *profile_root) {
    player.create_browser = browser;
    player.create_context = context;
    player.free_string = free_string;
    player.allow_flash = allow_flash;
    swprintf(player.profile, MAX_PATH, L"%ls\\replay-browser", profile_root);
    base(&player.client.base, sizeof(player.client));
    base(&player.lifespan.base, sizeof(player.lifespan));
    base(&player.display.base, sizeof(player.display));
    base(&player.context_handler.base, sizeof(player.context_handler));
    base(&player.route.base, sizeof(player.route));
    player.client.get_life_span_handler = lifespan;
    player.client.get_display_handler = display;
    player.display.on_title_change = title_changed;
    player.display.on_console_message = console_message;
    player.lifespan.on_after_created = created;
    player.lifespan.do_close = do_close;
    player.lifespan.on_before_close = closed;
    player.lifespan.on_before_popup = popup;
    player.context_handler.on_before_plugin_load = plugin;
    player.context_handler.get_resource_request_handler = request_handler;
    player.route.on_before_resource_load = before_load;
    player.route.get_resource_handler = resource;
    player.route.on_resource_load_complete = load_complete;
}

void fl_replay_player_close(void) {
    player.closing = 1;
    if (!player.browser) return;
    cef_browser_host_t *host = player.browser->get_host(player.browser);
    if (host) {
        host->close_browser(host, 1);
        host->base.release(&host->base);
    }
}

int fl_replay_player_pending(void) { return player.pending || player.browser != NULL; }

void fl_replay_player_drain(void) {
    AcquireSRWLockExclusive(&player.lock);
    ui_stopping = 1;
    while (ui_workers) SleepConditionVariableSRW(&ui_finished, &player.lock, INFINITE, 0);
    ReleaseSRWLockExclusive(&player.lock);
}

void fl_replay_player_clear(void) {
    for (size_t i = 0; i < ARRAYSIZE(wrapped_ui); i++) free((void *)wrapped_ui[i].data.data);
}

static ReplayRecord *read_record(const wchar_t *path) {
    HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_FLAG_SEQUENTIAL_SCAN, NULL);
    if (file == INVALID_HANDLE_VALUE) return NULL;
    LARGE_INTEGER size;
    ReplayRecord *record = NULL;
    if (GetFileType(file) == FILE_TYPE_DISK && GetFileSizeEx(file, &size)
            && size.QuadPart >= 20 && size.QuadPart <= 16 * 1024 * 1024) {
        DWORD length = (DWORD)size.QuadPart, bytes = 0;
        record = malloc(sizeof(*record) + length);
        if (record) {
            record->refs = 1;
            record->length = length;
            if (!ReadFile(file, record->bytes, length, &bytes, NULL) || bytes != length) {
                free(record);
                record = NULL;
            }
        }
    }
    CloseHandle(file);
    return record;
}

int fl_replay_player_open(HWND owner, const wchar_t *path) {
    if (player.window) {
        if (IsIconic(player.window)) ShowWindow(player.window, SW_RESTORE);
        SetForegroundWindow(player.window);
        return 0;
    }
    ReplayRecord *record = read_record(path);
    char version[64];
    if (!record || !fl_replay_version(record->bytes, record->length, version)) {
        release_record(record);
        return -1;
    }
    if (strcmp(version, REPLAY_TAG) && strcmp(version, "NONE")) {
        release_record(record);
        return -2;
    }
    HINSTANCE instance = GetModuleHandleW(NULL);
    const wchar_t *name = L"FlashLiteBattleReplay";
    WNDCLASSW wc = {0};
    wc.lpfnWndProc = window_proc;
    wc.hInstance = instance;
    wc.lpszClassName = name;
    wc.hCursor = LoadCursorW(NULL, IDC_ARROW);
    wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    RegisterClassW(&wc);
    if (!owner) swprintf(player.trace, MAX_PATH, L"%ls.log", path);
    player.window = CreateWindowExW(owner ? 0 : WS_EX_TOOLWINDOW, name, L"FlashLite 战斗回放", WS_OVERLAPPEDWINDOW | WS_CLIPCHILDREN,
        owner ? CW_USEDEFAULT : -32000, owner ? CW_USEDEFAULT : -32000, 1150, 750, owner, NULL, instance, NULL);
    if (!player.window) { release_record(record); return -3; }
    cef_request_context_settings_t context = {0};
    context.size = sizeof(context);
    /* PPAPI SharedObject needs a writable profile even without a game session. */
    context.cache_path = cef_text(player.profile);
    player.context = player.create_context(&context, &player.context_handler);
    AcquireSRWLockExclusive(&player.lock);
    player.record = record;
    ReleaseSRWLockExclusive(&player.lock);
    player.closing = 0;
    if (!player.context) { reset_player(); return -3; }
    player.allow_flash(player.context);
    RECT rect;
    GetClientRect(player.window, &rect);
    cef_window_info_t win = {0};
    win.parent_window = player.window;
    win.style = WS_CHILD | WS_VISIBLE;
    win.width = rect.right;
    win.height = rect.bottom;
    cef_browser_settings_t browser = {0};
    browser.size = sizeof(browser);
    browser.plugins = STATE_ENABLED;
    browser.background_color = 0xff151c26;
    cef_string_t url = cef_text(REPLAY_PAGE);
    player.context->base.add_ref(&player.context->base);
    player.pending = 1;
    if (!player.create_browser(&win, &player.client, &url, &browser, NULL, player.context)) {
        reset_player();
        return -3;
    }
    ShowWindow(player.window, owner ? SW_SHOWNORMAL : SW_SHOWNOACTIVATE);
    return 1;
}

static int pick_path(HWND owner, const wchar_t *folder, int choose_directory, wchar_t path[MAX_PATH]) {
    HRESULT initialized = CoInitializeEx(NULL, COINIT_APARTMENTTHREADED);
    IFileOpenDialog *dialog = NULL;
    HRESULT status = CoCreateInstance(&CLSID_FileOpenDialog, NULL, CLSCTX_INPROC_SERVER,
        &IID_IFileOpenDialog, (void **)&dialog);
    if (SUCCEEDED(status)) {
        FILEOPENDIALOGOPTIONS flags = 0;
        dialog->lpVtbl->GetOptions(dialog, &flags);
        dialog->lpVtbl->SetOptions(dialog, flags | FOS_FORCEFILESYSTEM | FOS_PATHMUSTEXIST
            | (choose_directory ? FOS_PICKFOLDERS : FOS_FILEMUSTEXIST));
        dialog->lpVtbl->SetTitle(dialog, choose_directory ? L"选择录像保存位置" : L"打开战斗录像");
        COMDLG_FILTERSPEC filter = {L"战斗录像 (*.nbr)", L"*.nbr"};
        if (!choose_directory) dialog->lpVtbl->SetFileTypes(dialog, 1, &filter);
        IShellItem *initial = NULL;
        if (*folder && SUCCEEDED(SHCreateItemFromParsingName(folder, NULL, &IID_IShellItem, (void **)&initial))) {
            dialog->lpVtbl->SetFolder(dialog, initial);
            initial->lpVtbl->Release(initial);
        }
        status = dialog->lpVtbl->Show(dialog, owner);
        if (SUCCEEDED(status)) {
            IShellItem *selected = NULL;
            status = dialog->lpVtbl->GetResult(dialog, &selected);
            if (SUCCEEDED(status)) {
                PWSTR absolute = NULL;
                status = selected->lpVtbl->GetDisplayName(selected, SIGDN_FILESYSPATH, &absolute);
                if (SUCCEEDED(status)) {
                    if (wcslen(absolute) < MAX_PATH) lstrcpynW(path, absolute, MAX_PATH);
                    else status = HRESULT_FROM_WIN32(ERROR_FILENAME_EXCED_RANGE);
                    CoTaskMemFree(absolute);
                }
                selected->lpVtbl->Release(selected);
            }
        }
        dialog->lpVtbl->Release(dialog);
    }
    if (SUCCEEDED(initialized)) CoUninitialize();
    if (FAILED(status) && status != HRESULT_FROM_WIN32(ERROR_CANCELLED))
        MessageBoxW(owner, L"无法打开或选择这个位置。", L"FlashLite 战斗录像", MB_OK | MB_ICONWARNING);
    return SUCCEEDED(status);
}

void fl_replay_choose_directory(HWND owner) {
    wchar_t folder[MAX_PATH], path[MAX_PATH];
    fl_replay_directory(folder);
    if (!pick_path(owner, folder, 1, path)) return;
    DWORD error = 0;
    if (!fl_replay_set_directory(path, &error)) fl_replay_notice(owner, FL_REPLAY_DISK, error);
    else MessageBoxW(owner, L"录像位置已更新。后续录像会按账号保存到所选目录。", L"FlashLite 战斗录像", MB_OK | MB_ICONINFORMATION);
}

void fl_replay_player_pick(HWND owner, const wchar_t *profile) {
    wchar_t path[MAX_PATH], folder[MAX_PATH];
    DWORD error = 0;
    if (!fl_replay_folder(profile, folder, &error)) {
        fl_replay_notice(owner, FL_REPLAY_DISK, error);
        return;
    }
    if (!pick_path(owner, folder, 0, path)) return;
    int result = fl_replay_player_open(owner, path);
    if (result < 0) MessageBoxW(owner,
        result == -2 ? L"此录像的游戏资源版本尚未适配。" :
        result == -1 ? L"录像文件不完整或格式无效。" : L"无法打开回放窗口。",
        L"FlashLite 战斗回放", MB_OK | MB_ICONWARNING);
}
