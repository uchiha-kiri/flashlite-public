#include <assert.h>
#include <stdio.h>
#include "../src/auto_blur.h"
int main(void){
    FLAutoBlur state={0};
    assert(!fl_auto_blur_update(&state,1,1,0,100));
    assert(!fl_auto_blur_update(&state,1,1,0,249));
    assert(fl_auto_blur_update(&state,1,1,0,250));
    assert(!fl_auto_blur_update(&state,1,1,0,500));
    /* A new click/focus episode can release again, never during a drag. */
    assert(!fl_auto_blur_update(&state,1,0,0,600));
    assert(!fl_auto_blur_update(&state,1,1,1,700));
    assert(!fl_auto_blur_update(&state,1,1,1,5000));
    assert(!fl_auto_blur_update(&state,1,1,0,5010));
    assert(!fl_auto_blur_update(&state,1,1,0,5159));
    assert(fl_auto_blur_update(&state,1,1,0,5160));
    /* Account changes, menus and disabled/blocked contexts restart delay. */
    assert(!fl_auto_blur_update(&state,2,1,0,5200));
    assert(!fl_auto_blur_update(&state,2,0,0,5300));
    assert(!fl_auto_blur_update(&state,2,1,0,5400));
    assert(!fl_auto_blur_update(&state,2,1,0,5549));
    assert(fl_auto_blur_update(&state,2,1,0,5550));
    puts("Automatic blur: idle delay, one-shot, held input, focus/account reset passed");
    return 0;
}
