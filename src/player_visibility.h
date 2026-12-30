#ifndef FLASHLITE_PLAYER_VISIBILITY_H
#define FLASHLITE_PLAYER_VISIBILITY_H
#include <stddef.h>
#include <wchar.h>
void fl_players_set_enabled(int value);
int fl_players_enabled(void);
int fl_players_hits(void);
void fl_players_record_hit(void);
/* Must also pass the shared handler's trusted-host check. Version is pinned:
   a future game update falls through to the new, unmodified plugin. */
int fl_players_resource(const wchar_t *url,const unsigned char **data,size_t *size);
#endif
