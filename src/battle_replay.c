#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include "battle_replay.h"
#include <wincrypt.h>
#include <stdio.h>
#include <stdlib.h>
#include <zlib.h>

#define REPLAY_LIMIT (16u * 1024u * 1024u)
#define EXPANDED_LIMIT (64u * 1024u * 1024u)
#define REPLAY_CHUNK 8192u
#define REPLAY_PACKET (2u * REPLAY_CHUNK + 104u)
#define REPLAY_PATH_RESERVE (1 + 32 + 1 + 64 + 4)
static wchar_t settings[MAX_PATH], account_root[MAX_PATH], replay_root[MAX_PATH];
static volatile LONG automatic;
static volatile LONG64 request_number;
static SRWLOCK replay_lock = SRWLOCK_INIT;

typedef struct Recording {
    struct Recording *next;
    volatile LONG refs;
    int browser;
    unsigned size;
    unsigned char data[];
} Recording;
static Recording *received;
void fl_replay_init(const wchar_t *profile_root) {
    lstrcpynW(account_root, profile_root, MAX_PATH);
    swprintf(settings, MAX_PATH, L"%ls\\preferences.ini", profile_root);
    automatic = !!GetPrivateProfileIntW(L"BattleReplay", L"Automatic", 0, settings);
    if (!GetPrivateProfileStringW(L"BattleReplay", L"Directory", L"", replay_root, MAX_PATH, settings))
        swprintf(replay_root, MAX_PATH, L"%ls\\replays", profile_root);
}

int fl_replay_automatic(void) { return InterlockedCompareExchange(&automatic, 0, 0) != 0; }

int fl_replay_toggle(void) {
    int enabled = !fl_replay_automatic();
    if (!WritePrivateProfileStringW(L"BattleReplay", L"Automatic", enabled ? L"1" : L"0", settings)) return 0;
    InterlockedExchange(&automatic, enabled);
    return 1;
}

int fl_replay_asset(int id, const wchar_t *mime, FLWorldBackgroundResource *resource) {
    HRSRC location = FindResourceW(NULL, MAKEINTRESOURCEW(id), RT_RCDATA);
    const unsigned char *data = location ? LockResource(LoadResource(NULL, location)) : NULL;
    DWORD size = location ? SizeofResource(NULL, location) : 0;
    if (!data || !size) return 0;
    if (resource) *resource = (FLWorldBackgroundResource){data, size, mime};
    return 1;
}

static int match(const wchar_t *url, const wchar_t *path) {
    static const wchar_t origin[] = L"https://res.huoying.qq.com";
    if (wcsncmp(url, origin, ARRAYSIZE(origin) - 1)) return 0;
    url += ARRAYSIZE(origin) - 1;
    size_t n = wcslen(path);
    return !wcsncmp(url, path, n) && (!url[n] || url[n] == L'?');
}

int fl_replay_capture_resource(const wchar_t *url, FLWorldBackgroundResource *resource) {
    if (match(url, L"/NarutoBeta11.43Build301/flash/battle/BattlePlugin.swf")) {
#ifdef FL_INDRA_VIDEO_TEST
        if (fl_replay_asset(210, L"application/x-shockwave-flash", resource)) return 1;
#endif
        return fl_replay_asset(204, L"application/x-shockwave-flash", resource);
    }
    if (match(url, L"/NarutoBeta10.28Build301/flash/ninjaAid/NinjaAidPlugin.swf"))
        return fl_replay_asset(207, L"application/x-shockwave-flash", resource);
    return 0;
}

static int ensure_directory(const wchar_t *path, int accept_link, DWORD *error) {
    if (CreateDirectoryW(path, NULL)) return 1;
    *error = GetLastError();
    if (*error != ERROR_ALREADY_EXISTS) return 0;
    DWORD attrs = GetFileAttributesW(path);
    if (attrs == INVALID_FILE_ATTRIBUTES) *error = GetLastError();
    else if (!(attrs & FILE_ATTRIBUTE_DIRECTORY)) *error = ERROR_DIRECTORY;
    else if (!accept_link && (attrs & FILE_ATTRIBUTE_REPARSE_POINT)) *error = ERROR_REPARSE_TAG_INVALID;
    else return 1;
    return 0;
}

void fl_replay_directory(wchar_t path[MAX_PATH]) {
    AcquireSRWLockShared(&replay_lock);
    lstrcpynW(path, replay_root, MAX_PATH);
    ReleaseSRWLockShared(&replay_lock);
}

int fl_replay_set_directory(const wchar_t *directory, DWORD *error) {
    if (wcslen(directory) + REPLAY_PATH_RESERVE + 2 >= MAX_PATH) {
        *error = ERROR_FILENAME_EXCED_RANGE;
        return 0;
    }
    DWORD attrs = GetFileAttributesW(directory);
    if (attrs == INVALID_FILE_ATTRIBUTES || !(attrs & FILE_ATTRIBUTE_DIRECTORY)) {
        *error = attrs == INVALID_FILE_ATTRIBUTES ? GetLastError() : ERROR_DIRECTORY;
        return 0;
    }
    wchar_t probe[MAX_PATH];
    if (!GetTempFileNameW(directory, L"flr", 0, probe)) {
        *error = GetLastError();
        return 0;
    }
    if (!DeleteFileW(probe) || !WritePrivateProfileStringW(L"BattleReplay", L"Directory", directory, settings)) {
        *error = GetLastError();
        return 0;
    }
    AcquireSRWLockExclusive(&replay_lock);
    lstrcpynW(replay_root, directory, MAX_PATH);
    ReleaseSRWLockExclusive(&replay_lock);
    return 1;
}

int fl_replay_folder(const wchar_t *profile, wchar_t path[MAX_PATH], DWORD *error) {
    wchar_t root[MAX_PATH];
    fl_replay_directory(root);
    if (!ensure_directory(root, 1, error)) return 0;
    if (!profile) {
        lstrcpynW(path, root, MAX_PATH);
        return 1;
    }
    const wchar_t *id = L"default";
    if (_wcsicmp(profile, account_root)) {
        const wchar_t *leaf = wcsrchr(profile, L'\\');
        if (leaf && wcslen(leaf + 1) == 32 && wcsspn(leaf + 1, L"0123456789abcdef") == 32) id = leaf + 1;
        else { *error = ERROR_INVALID_NAME; return 0; }
    }
    size_t root_length = wcslen(root);
    if (root_length + REPLAY_PATH_RESERVE + 2 >= MAX_PATH) {
        *error = ERROR_FILENAME_EXCED_RANGE;
        return 0;
    }
    wchar_t pattern[MAX_PATH], ini[MAX_PATH], label[65], account[MAX_PATH];
    swprintf(pattern, ARRAYSIZE(pattern), L"%ls\\*-%ls", root, id);
    WIN32_FIND_DATAW item;
    HANDLE found = FindFirstFileW(pattern, &item);
    if (found != INVALID_HANDLE_VALUE) {
        do {
            if ((item.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) && !(item.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT)
                    && root_length + wcslen(item.cFileName) + 72 < MAX_PATH) {
                swprintf(path, MAX_PATH, L"%ls\\%ls", root, item.cFileName);
                FindClose(found);
                return 1;
            }
        } while (FindNextFileW(found, &item));
        FindClose(found);
    }
    swprintf(ini, ARRAYSIZE(ini), L"%ls\\profile.ini", profile);
    GetPrivateProfileStringW(L"Profile", L"Name", L"账号", label, ARRAYSIZE(label), ini);
    size_t capacity = MAX_PATH - root_length - wcslen(id) - 73;
    if (capacity >= ARRAYSIZE(label)) capacity = ARRAYSIZE(label) - 1;
    label[capacity] = 0;
    for (wchar_t *p = label; *p; ++p)
        if (*p < 32 || wcschr(L"\\/:*?\"<>|", *p)) *p = L'_';
    swprintf(account, ARRAYSIZE(account), L"%ls-%ls", *label ? label : L"账号", id);
    swprintf(path, MAX_PATH, L"%ls\\%ls", root, account);
    return ensure_directory(path, 0, error);
}

static int valid_tag(char *tag) {
    if (!strcmp(tag, "NONE")) return 1;  /* The official standalone client uses this for unversioned recordings. */
    static const char heading[] = "NarutoBeta";
    if (strncmp(tag, heading, sizeof(heading) - 1)) return 0;
    char *p = tag + sizeof(heading) - 1;
    if (!strchr("0123456789", *p) || !*p) return 0;
    p += strspn(p, "0123456789");
    if (*p++ != '.') return 0;
    size_t part = strspn(p, "0123456789");
    if (!part || strncmp(p + part, "Build", 5)) return 0;
    p += part + 5;
    part = strspn(p, "0123456789");
    return part && !p[part];
}

int fl_replay_version(const unsigned char *data, size_t size, char version[64]) {
    if (size < 20 || size > REPLAY_LIMIT || memcmp(data, "Noruto", 6)) return 0;
    size_t tag = ((unsigned)data[6] << 8) + data[7];
    if (!tag || tag >= 64 || tag + 16 >= size || memchr(data + 8, 0, tag)) return 0;
    memcpy(version, data + 8, tag);
    version[tag] = 0;
    if (!valid_tag(version)) return 0;
    uint64_t encoded = 0;
    for (unsigned i = 0; i < 8; i++) encoded = (encoded << 8) | data[8 + tag + i];
    double declared;
    memcpy(&declared, &encoded, sizeof(declared));
    size_t offset = tag + 16;
    if (declared != (double)(size - offset)) return 0;
    z_stream stream = {0};
    if (inflateInit(&stream) != Z_OK) return 0;
    stream.next_in = (Bytef *)(data + offset);
    stream.avail_in = (uInt)(size - offset);
    unsigned char output[16384];
    int result;
    do {
        stream.next_out = output;
        stream.avail_out = sizeof(output);
        result = inflate(&stream, Z_NO_FLUSH);
    } while (result == Z_OK && stream.total_out <= EXPANDED_LIMIT);
    int ok = result == Z_STREAM_END && !stream.avail_in && stream.total_out && stream.total_out <= EXPANDED_LIMIT;
    inflateEnd(&stream);
    return ok;
}

static int fingerprint(const unsigned char *data, unsigned size, wchar_t name[65]) {
    HCRYPTPROV provider = 0;
    HCRYPTHASH hash = 0;
    unsigned char digest[32];
    DWORD bytes = sizeof(digest);
    int ok = CryptAcquireContextW(&provider, NULL, NULL, PROV_RSA_AES, CRYPT_VERIFYCONTEXT)
        && CryptCreateHash(provider, CALG_SHA_256, 0, 0, &hash)
        && CryptHashData(hash, data, size, 0)
        && CryptGetHashParam(hash, HP_HASHVAL, digest, &bytes, 0) && bytes == sizeof(digest);
    if (hash) CryptDestroyHash(hash);
    if (provider) CryptReleaseContext(provider, 0);
    if (!ok) return 0;
    for (unsigned i = 0; i < bytes; i++) swprintf(name + i * 2, 3, L"%02x", digest[i]);
    return 1;
}

static int store_record(const wchar_t *profile, const unsigned char *data, unsigned size, DWORD *error) {
    wchar_t dir[MAX_PATH], end[MAX_PATH], temp[MAX_PATH], digest[65];
    char current[64];
    if (!fl_replay_version(data, size, current)) return FL_REPLAY_INVALID;
    if (!fingerprint(data, size, digest)) return FL_REPLAY_CHECKSUM;
    if (!fl_replay_folder(profile, dir, error)) return FL_REPLAY_DISK;
    swprintf(end, MAX_PATH, L"%ls\\%ls.nbr", dir, digest);
    if (!GetTempFileNameW(dir, L"flr", 0, temp)) {
        *error = GetLastError();
        return FL_REPLAY_DISK;
    }
    HANDLE file = CreateFileW(temp, GENERIC_WRITE, 0, NULL, TRUNCATE_EXISTING, FILE_ATTRIBUTE_TEMPORARY, NULL);
    DWORD count = 0;
    *error = 0;
    if (file == INVALID_HANDLE_VALUE) *error = GetLastError();
    else {
        if (!WriteFile(file, data, size, &count, NULL)) *error = GetLastError();
        else if (count != size) *error = ERROR_WRITE_FAULT;
        if (!CloseHandle(file) && !*error) *error = GetLastError();
    }
    if (!*error && !MoveFileExW(temp, end, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) *error = GetLastError();
    if (*error) DeleteFileW(temp);
    return *error ? FL_REPLAY_DISK : FL_REPLAY_SAVED;
}

static void capture_finish(FLReplayCapture *capture, HWND notice, int reason, DWORD error) {
    if (capture->manual_transfer) {
        if (notice) PostMessageW(notice, WM_FL_REPLAY_NOTICE, reason, error);
        capture->manual = 0;
    }
    capture->manual_transfer = capture->waiting = 0;
    capture->length = capture->offset = 0;
    capture->frame_position = capture->frame_count = capture->discovery_error = 0;
    capture->frame = 0;
    capture->due = capture->manual ? 0 : GetTickCount64() + 1500;
    free(capture->bytes);
    capture->bytes = NULL;
}

static void log_failure(FLReplayCapture *capture, const wchar_t *profile, int result, DWORD error, const char *step) {
    ULONGLONG now = GetTickCount64();
    if (!capture->manual_transfer && capture->last_report && now < capture->last_report + 15000
            && capture->frame_position + 1 < capture->frame_count) return;
    capture->last_report = now;
    wchar_t path[MAX_PATH];
    int length = swprintf(path, ARRAYSIZE(path), L"%ls\\prototype.log", profile);
    if (length < 0 || length >= MAX_PATH) return;
    FILE *file = _wfopen(path, L"ab");
    if (!file) return;
    const char *stage = result == FL_REPLAY_DISK ? "disk" : result == FL_REPLAY_INVALID ? "format"
        : result == FL_REPLAY_CHECKSUM ? "checksum" : "transfer";
    fprintf(file, "%lu REPLAY_SAVE_FAILED stage=%s step=%s error=%lu bytes=%u received=%u frame=%u/%u\n",
        (unsigned long)GetCurrentProcessId(), stage, step, (unsigned long)error, capture->length, capture->offset,
        capture->frame_position + 1, capture->frame_count);
    fclose(file);
}

static void release_recording(Recording *record) {
    if (record && !InterlockedDecrement(&record->refs)) free(record);
}

static Recording **recording_slot(int browser) {
    Recording **slot = &received;
    while (*slot && (*slot)->browser != browser) slot = &(*slot)->next;
    return slot;
}

void fl_replay_clear_received(int browser) {
    AcquireSRWLockExclusive(&replay_lock);
    Recording **slot = recording_slot(browser), *record = *slot;
    if (record) *slot = record->next;
    ReleaseSRWLockExclusive(&replay_lock);
    release_recording(record);
}

static int save_received(Recording *record, const wchar_t *profile, int manual, DWORD *error) {
    int result = store_record(profile, record->data, record->size, error);
    if (result != FL_REPLAY_SAVED) {
        FLReplayCapture diagnostics = {.length = record->size, .offset = record->size, .manual_transfer = manual};
        log_failure(&diagnostics, profile, result, *error, "received_store");
    }
    return result;
}

int fl_replay_save_received(int browser, const wchar_t *profile, HWND notice) {
    AcquireSRWLockShared(&replay_lock);
    Recording *record = *recording_slot(browser);
    if (record) InterlockedIncrement(&record->refs);
    ReleaseSRWLockShared(&replay_lock);
    if (!record) return 0;
    DWORD error = 0;
    int result = save_received(record, profile, 1, &error);
    release_recording(record);
    if (notice) PostMessageW(notice, WM_FL_REPLAY_NOTICE, result, error);
    return 1;
}

int fl_replay_receive_record(cef_request_t *request, int browser, const wchar_t *profile) {
    cef_post_data_t *post = request->get_post_data(request);
    if (!post) return 0;
    cef_post_data_element_t *element = NULL;
    size_t count = 1;
    if (post->get_element_count(post) == 1 && !post->has_excluded_elements(post))
        post->get_elements(post, &count, &element);
    post->base.release(&post->base);
    if (!element) return 0;
    size_t size = element->get_type(element) == PDE_TYPE_BYTES ? element->get_bytes_count(element) : 0;
    Recording *record = size >= 20 && size <= REPLAY_LIMIT ? malloc(sizeof(*record) + size) : NULL;
    if (record && element->get_bytes(element, size, record->data) != size) {
        free(record);
        record = NULL;
    }
    element->base.release(&element->base);
    if (!record) return 0;
    char version[64];
    if (!fl_replay_version(record->data, size, version)) {
        free(record);
        FLReplayCapture diagnostics = {.length = (unsigned)size, .offset = (unsigned)size};
        log_failure(&diagnostics, profile, FL_REPLAY_INVALID, 0, "received_format");
        return 0;
    }
    record->refs = 2;
    record->browser = browser;
    record->size = (unsigned)size;
    AcquireSRWLockExclusive(&replay_lock);
    Recording **slot = recording_slot(browser), *previous = *slot;
    record->next = previous ? previous->next : NULL;
    *slot = record;
    ReleaseSRWLockExclusive(&replay_lock);
    release_recording(previous);
    DWORD error = 0;
    if (fl_replay_automatic()) save_received(record, profile, 0, &error);
    release_recording(record);
    return 1;
}

void fl_replay_capture_reset(FLReplayCapture *capture, HWND notice) {
    if (capture->manual) capture->manual_transfer = 1;
    capture_finish(capture, notice, FL_REPLAY_EMPTY, 0);
    memset(capture, 0, sizeof(*capture));
}

static cef_frame_t *capture_frame(FLReplayCapture *capture, cef_browser_t *browser) {
    if (capture->bytes) return browser->get_frame_byident(browser, capture->frame);
    int64 frames[24];
    size_t count = ARRAYSIZE(frames);
    browser->get_frame_identifiers(browser, &count, frames);
    if (count > ARRAYSIZE(frames)) count = ARRAYSIZE(frames);
    capture->frame_count = (unsigned)count;
    for (size_t i = 1; i < count; ++i) {
        if (frames[i] != capture->preferred_frame) continue;
        int64 first = frames[0];
        frames[0] = frames[i];
        frames[i] = first;
        break;
    }
    while (capture->frame_position < count) {
        int64 id = frames[capture->frame_position];
        cef_frame_t *frame = browser->get_frame_byident(browser, id);
        if (frame) return frame;
        ++capture->frame_position;
    }
    return NULL;
}

void fl_replay_capture_tick(FLReplayCapture *capture, cef_browser_t *browser, const wchar_t *profile, HWND notice) {
    ULONGLONG now = GetTickCount64();
    if (capture->waiting) {
        if (now < capture->deadline) return;
        log_failure(capture, profile, FL_REPLAY_SLOW, 0, "ipc_timeout");
        if (!capture->bytes && ++capture->frame_position < capture->frame_count) {
            capture->waiting = 0;
            capture->discovery_error = 1;
            return;
        }
        capture_finish(capture, notice, FL_REPLAY_SLOW, 0);
    }
    if ((!capture->manual && !automatic && !capture->bytes) || now < capture->due) return;
    if (!capture->bytes && capture->manual) capture->manual_transfer = 1;
    cef_frame_t *frame = capture_frame(capture, browser);
    if (!frame) {
        capture_finish(capture, notice, capture->bytes ? FL_REPLAY_TRANSFER : FL_REPLAY_EMPTY, 0);
        return;
    }
    capture->frame = frame->get_identifier(frame);
    capture->token = (ULONGLONG)InterlockedIncrement64(&request_number);
    wchar_t js[1850];
    swprintf(js, ARRAYSIZE(js),
        L"console.log('FLREPLAY %llu '+(function(){var method='__flashliteReplayCapture',a=document.querySelectorAll('object,embed'),"
        L"seq='%u',off=%u,len=%u,result='unsupported';"
        L"for(var i=0;i<a.length;i++){var movie=a[i];try{if(typeof movie[method]!=='function')continue;"
        L"if(!len){var q=movie[method]('%ls','%u');"
        L"if(q===''){result='empty';continue}if(typeof q==='string'&&/^[0-9]+ [0-9]+$/.test(q))return 'offer '+q;"
        L"if(result!=='empty')result='offer_shape';continue}"
        L"var p=movie[method]('chunk',seq+':'+off);"
        L"if(typeof p!=='string'||!p.length){result='chunk_missing';continue}"
        L"if(off+p.length/2===len)try{movie[method]('release',seq)}catch(e){}"
        L"return 'data '+off+' '+p;"
        L"}catch(e){if(result!=='empty')result=e&&e.name==='SecurityError'?'access_error':'call_error'}}return result})());",
        (unsigned long long)capture->token, capture->sequence, capture->offset, capture->length, capture->manual_transfer ? L"probe" : L"next",
        capture->frame == capture->preferred_frame ? capture->saved : 0);
    static const wchar_t source_url[] = L"flashlite://battle-replay";
    cef_string_t script = {(char16 *)js, wcslen(js), NULL};
    cef_string_t source = {(char16 *)source_url, ARRAYSIZE(source_url) - 1, NULL};
    capture->waiting = 1;
    capture->deadline = now + 6000;
    frame->execute_java_script(frame, &script, &source, 1);
    frame->base.release(&frame->base);
}

static int hex(wchar_t value) {
    if (value >= L'0' && value <= L'9') return (int)(value - L'0');
    if (value >= L'a' && value <= L'f') return (int)(value - L'a') + 10;
    return -1;
}

static const char *reply_error(const wchar_t *body) {
    if (!wcscmp(body, L"access_error")) return "flash_access";
    if (!wcscmp(body, L"call_error")) return "flash_call";
    if (!wcscmp(body, L"eval_error")) return "frame_evaluation";
    if (!wcscmp(body, L"context_error")) return "frame_context";
    if (!wcscmp(body, L"offer_shape")) return "flash_reply_shape";
    if (!wcscmp(body, L"chunk_missing")) return "chunk_missing";
    return "packet_shape";
}

static int receive_chunk(FLReplayCapture *capture, const wchar_t *data) {
    unsigned offset;
    int at = 0;
    if (swscanf(data, L"%u %n", &offset, &at) != 1 || !at || offset != capture->offset) return 0;
    unsigned length = capture->length - offset;
    if (length > REPLAY_CHUNK) length = REPLAY_CHUNK;
    const wchar_t *bytes = data + at;
    if (!length || wcslen(bytes) != length * 2) return 0;
    for (unsigned i = 0; i < length; ++i) {
        int high = hex(bytes[i * 2]), low = hex(bytes[i * 2 + 1]);
        if (high < 0 || low < 0) return 0;
        capture->bytes[offset + i] = (unsigned char)(high * 16 + low);
    }
    capture->offset += length;
    return 1;
}

static void accept_reply(FLReplayCapture *capture, const wchar_t *body, const wchar_t *profile, HWND notice) {
    capture->waiting = 0;
    const char *error_step = reply_error(body);
    if (!capture->bytes && !wcsncmp(body, L"offer ", 6)) {
        unsigned sequence, length;
        wchar_t extra;
        if (swscanf(body + 6, L"%u %u%lc", &sequence, &length, &extra) != 2
            || !sequence || length < 20 || length > REPLAY_LIMIT) {
            error_step = "offer_length";
        } else if ((capture->bytes = malloc(length)) == NULL) {
            error_step = "buffer_allocate";
        } else {
            if (capture->frame != capture->preferred_frame) capture->saved = 0;
            capture->preferred_frame = capture->frame;
            capture->sequence = sequence;
            capture->length = length;
            capture->due = 0;
            return;
        }
    } else if (capture->bytes && !wcsncmp(body, L"data ", 5)) {
        if (receive_chunk(capture, body + 5)) {
            if (capture->offset == capture->length) {
                DWORD error = 0;
                int result = store_record(profile, capture->bytes, capture->length, &error);
                if (result == FL_REPLAY_SAVED && !capture->manual_transfer) capture->saved = capture->sequence;
                if (result != FL_REPLAY_SAVED) log_failure(capture, profile, result, error, "store");
                capture_finish(capture, notice, result, error);
            }
            return;
        }
        error_step = "chunk_decode";
    }
    if (!capture->bytes) {
        int absent = !wcscmp(body, L"empty") || !wcscmp(body, L"unsupported");
        if (!absent) {
            capture->discovery_error = 1;
            log_failure(capture, profile, FL_REPLAY_TRANSFER, 0, error_step);
        }
        if (++capture->frame_position < capture->frame_count) {
            capture->due = 0;
            return;
        }
        capture_finish(capture, notice, capture->discovery_error ? FL_REPLAY_TRANSFER : FL_REPLAY_EMPTY, 0);
        return;
    }
    log_failure(capture, profile, FL_REPLAY_TRANSFER, 0, error_step);
    capture_finish(capture, notice, FL_REPLAY_TRANSFER, 0);
}

int fl_replay_capture_reply(FLReplayCapture *capture, const cef_string_t *message,
        const cef_string_t *source, const wchar_t *profile, HWND notice) {
    static const wchar_t expected[] = L"flashlite://battle-replay";
    if (!capture->waiting || !source || source->length != ARRAYSIZE(expected) - 1
            || wmemcmp((const wchar_t *)source->str, expected, source->length)
            || !message || message->length >= REPLAY_PACKET) return 0;
    wchar_t packet[REPLAY_PACKET];
    wmemcpy(packet, (const wchar_t *)message->str, message->length);
    packet[message->length] = 0;
    unsigned long long sequence;
    int at = 0;
    if (swscanf(packet, L"FLREPLAY %llu %n", &sequence, &at) != 1
            || !at || sequence != capture->token) return 0;
    accept_reply(capture, packet + at, profile, notice);
    return 1;
}

void fl_replay_notice(HWND window, int result, DWORD error) {
    wchar_t disk[168];
    if (result == FL_REPLAY_DISK)
        swprintf(disk, ARRAYSIZE(disk), L"无法写入账号的录像目录。Windows 错误码 %lu。", (unsigned long)error);
    const wchar_t *message = result == FL_REPLAY_SAVED ? L"录像已保存在发起保存时的账号目录。"
        : result == FL_REPLAY_EMPTY ? L"当前游戏页面没有可保存的已结算战斗。"
        : result == FL_REPLAY_SLOW ? L"读取录像超时，请在游戏就绪后再试。"
        : result == FL_REPLAY_INVALID ? L"游戏返回的录像文件不完整或格式无效。"
        : result == FL_REPLAY_DISK ? disk
        : result == FL_REPLAY_CHECKSUM ? L"无法计算录像文件的校验值。"
        : L"读取录像时收到不完整的分段，请重试保存。";
    MessageBoxW(window, message, L"FlashLite 战斗录像", MB_OK | (result == FL_REPLAY_SAVED ? MB_ICONINFORMATION : MB_ICONWARNING));
}
