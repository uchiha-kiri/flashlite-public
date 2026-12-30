#ifndef FLASHLITE_ESCAPE_HOLD_H
#define FLASHLITE_ESCAPE_HOLD_H
#include <stdint.h>

typedef struct {uint64_t started;int tracking,armed;} EscapeHold;
static inline void escape_hold_reset(EscapeHold *hold) {
    hold->started=0;hold->tracking=0;hold->armed=0;
}
/* Require a release in this foreground/fullscreen session before accepting a
   fresh press. Short presses and presses in another app never accumulate. */
static inline int escape_hold_update(EscapeHold *hold,int active,int down,uint64_t now) {
    if(!active){escape_hold_reset(hold);return 0;}
    if(!down){hold->tracking=0;hold->armed=1;return 0;}
    if(!hold->armed)return 0;
    if(!hold->tracking){hold->started=now;hold->tracking=1;}
    if(now-hold->started<1000)return 0;
    escape_hold_reset(hold);return 1;
}
#endif
