#ifndef FLASHLITE_MACRO_TIMELINE_H
#define FLASHLITE_MACRO_TIMELINE_H
#include <stdint.h>
/* Preserve recorded holds and movement. A configurable minimum between
   press events adds time without compressing key/button release intervals. */
static inline uint64_t fl_macro_next_due(uint64_t previous,uint32_t recorded_delay,
        int press,int have_previous_press,uint64_t last_press,uint32_t minimum){
    uint64_t due=previous+recorded_delay;
    if(press&&have_previous_press&&minimum&&due<last_press+minimum)due=last_press+minimum;
    return due;
}
#endif
