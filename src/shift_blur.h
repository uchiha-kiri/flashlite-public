#ifndef FLASHLITE_SHIFT_BLUR_H
#define FLASHLITE_SHIFT_BLUR_H
#include <stdint.h>

/* A short, unmodified Shift press. Key-up is passed to the game before the
   caller asynchronously moves focus. No hooks or synthetic input are used. */
typedef struct {int down,armed,target;uint64_t started;} FLShiftBlur;
static inline int fl_shift_blur_key(FLShiftBlur *state,int shift,int down,
                                    int eligible,int blocked,int target,uint64_t now){
    if(!shift){state->armed=0;return 0;}
    if(down){
        if(!state->down){state->down=1;state->armed=eligible&&!blocked;state->target=target;state->started=now;}
        else if(!eligible||blocked||target!=state->target)state->armed=0;
        return 0;
    }
    int fire=state->down&&state->armed&&eligible&&!blocked&&target==state->target&&
             now>=state->started&&now-state->started<=1500;
    state->down=state->armed=0;
    return fire;
}
#endif
