#ifndef FLASHLITE_WORLD_BACKGROUND_H
#define FLASHLITE_WORLD_BACKGROUND_H
#include <stddef.h>
#include <wchar.h>
typedef struct {
    const unsigned char *data;
    size_t size;
    const wchar_t *mime;
} FLWorldBackgroundResource;
void fl_world_bg_set_enabled(int enabled);
int fl_world_bg_enabled(void);
int fl_world_bg_hits(void);
void fl_world_bg_record_hit(void);
/* Accepts a trusted URL's asset path, WITHOUT host, version prefix or '/'. */
int fl_world_bg_resource(const wchar_t *path,FLWorldBackgroundResource *result);
void fl_world_bg_set_all(int enabled);
int fl_world_bg_all_enabled(void);
int fl_world_bg_module_hits(void);
void fl_world_bg_record_module_hit(void);
/* Caller must validate the URL host. Unknown module versions pass through. */
int fl_world_bg_map_resource(const wchar_t *url,FLWorldBackgroundResource *result);
void fl_world_bg_black_battle(FLWorldBackgroundResource *result);
#endif
