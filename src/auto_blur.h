#ifndef FLASHLITE_AUTO_BLUR_H
#define FLASHLITE_AUTO_BLUR_H
#include <stdint.h>

/* Once per focus episode, after input/capture has been idle for 150 ms. */
typedef struct {uintptr_t target;uint64_t idle_since;int sent;} FLAutoBlur;
static inline int fl_auto_blur_update(FLAutoBlur *state,uintptr_t target,int eligible,int busy,uint64_t now){
    if(!eligible||!target||busy){state->target=0;state->idle_since=0;state->sent=0;return 0;}
    if(state->target!=target){state->target=target;state->idle_since=now;state->sent=0;return 0;}
    if(!state->sent&&now>=state->idle_since&&now-state->idle_since>=150){state->sent=1;return 1;}
    return 0;
}
#endif
