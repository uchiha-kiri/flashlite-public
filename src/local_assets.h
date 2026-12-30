#ifndef FLASHLITE_LOCAL_ASSETS_H
#define FLASHLITE_LOCAL_ASSETS_H
#include <windows.h>
#include <stdint.h>
#include <stddef.h>
#include "include/capi/cef_resource_request_handler_capi.h"

typedef struct FLLocalAssetStats {
    int enabled, index_ready, learn_ready;
    size_t index_count;
    uint64_t hits, misses, errors, bypassed, bytes_served, cache_bytes, disk_bytes, new_files;
    unsigned pending;
    wchar_t status[192];
    wchar_t archive_dir[1024];
} FLLocalAssetStats;

/* Host process only. Initialize once before CEF; index and public bytes are
   shared across accounts. File workers never access account-local state. */
void fl_local_assets_init(const wchar_t *app_dir, const wchar_t *data_root,
    void (*free_string)(cef_string_userfree_t), int isolated_test);
/* request is BORROWED. Call only after the existing interception chain has
   declined the URL. The caller retains responsibility for releasing request. */
cef_resource_request_handler_t *fl_local_assets_request(
    cef_request_t *request, int navigation, int download);
int fl_local_assets_set_enabled(int enabled);
void fl_local_assets_stats(FLLocalAssetStats *output);
void fl_local_assets_summary(wchar_t *output, size_t capacity);
/* Optional UI/main-thread aggregation; never called from a CEF IO callback. */
void fl_local_assets_flush_log(void);
void fl_local_assets_stop(void);  /* stop/join workers while CEF is alive */
void fl_local_assets_clear(void); /* free index/cache after cef_shutdown */
#endif
