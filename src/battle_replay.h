#ifndef FLASHLITE_BATTLE_REPLAY_H
#define FLASHLITE_BATTLE_REPLAY_H
#include <windows.h>
#include <stdint.h>
#include "include/capi/cef_client_capi.h"
#include "include/capi/cef_request_context_capi.h"
#include "world_background.h"

#define WM_FL_REPLAY_NOTICE (WM_APP + 113)
enum {FL_REPLAY_SAVED=1, FL_REPLAY_EMPTY, FL_REPLAY_TRANSFER, FL_REPLAY_SLOW,
      FL_REPLAY_INVALID, FL_REPLAY_DISK, FL_REPLAY_CHECKSUM};

typedef struct {
    ULONGLONG due, deadline, token, last_report;
    int64 frame, preferred_frame;
    unsigned sequence, saved, length, offset;
    unsigned frame_position, frame_count;
    int manual, manual_transfer, waiting, discovery_error;
    unsigned char *bytes;
} FLReplayCapture;

void fl_replay_init(const wchar_t *profile_root);
int fl_replay_automatic(void);
int fl_replay_toggle(void);
void fl_replay_capture_reset(FLReplayCapture *capture, HWND notice);
void fl_replay_capture_tick(FLReplayCapture *capture, cef_browser_t *browser, const wchar_t *profile, HWND notice);
int fl_replay_capture_reply(FLReplayCapture *capture, const cef_string_t *message,
    const cef_string_t *source, const wchar_t *profile, HWND notice);
int fl_replay_capture_resource(const wchar_t *url, FLWorldBackgroundResource *resource);
int fl_replay_receive_record(cef_request_t *request, int browser, const wchar_t *profile);
int fl_replay_save_received(int browser, const wchar_t *profile, HWND notice);
void fl_replay_clear_received(int browser);
int fl_replay_asset(int id, const wchar_t *mime, FLWorldBackgroundResource *resource);
int fl_replay_version(const unsigned char *data, size_t size, char version[64]);
int fl_replay_folder(const wchar_t *profile, wchar_t path[MAX_PATH], DWORD *error);
int fl_replay_set_directory(const wchar_t *directory, DWORD *error);
void fl_replay_directory(wchar_t path[MAX_PATH]);
void fl_replay_notice(HWND window, int result, DWORD error);
void fl_replay_player_init(__typeof__(cef_browser_host_create_browser) *browser,
    __typeof__(cef_request_context_create_context) *context,
    void (*free_string)(cef_string_userfree_t), void (*allow_flash)(cef_request_context_t *), const wchar_t *profile_root);
void fl_replay_player_pick(HWND owner, const wchar_t *profile);
void fl_replay_choose_directory(HWND owner);
int fl_replay_player_open(HWND owner, const wchar_t *path);
void fl_replay_player_close(void);
int fl_replay_player_pending(void);
void fl_replay_player_drain(void);
void fl_replay_player_clear(void);
#endif
