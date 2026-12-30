#include <assert.h>
#include <stdio.h>
#include "../src/shift_blur.h"
int main(void){
    FLShiftBlur s={0};
    assert(!fl_shift_blur_key(&s,1,1,1,0,1,100));
    assert(fl_shift_blur_key(&s,1,0,1,0,1,180));
    assert(!fl_shift_blur_key(&s,1,0,1,0,1,190));
    /* Repeats cannot trigger while held or extend the tap deadline. */
    fl_shift_blur_key(&s,1,1,1,0,1,200);
    fl_shift_blur_key(&s,1,1,1,0,1,300);
    assert(fl_shift_blur_key(&s,1,0,1,0,1,400));
    fl_shift_blur_key(&s,1,1,1,0,1,500);
    fl_shift_blur_key(&s,1,1,1,0,1,1800);
    assert(!fl_shift_blur_key(&s,1,0,1,0,1,2100));
    /* Shift+key, pre-held modifiers, input fields and changed accounts. */
    fl_shift_blur_key(&s,1,1,1,0,1,2200);
    fl_shift_blur_key(&s,0,1,1,0,1,2250);
    assert(!fl_shift_blur_key(&s,1,0,1,0,1,2300));
    fl_shift_blur_key(&s,1,1,1,1,1,2400);
    assert(!fl_shift_blur_key(&s,1,0,1,0,1,2450));
    fl_shift_blur_key(&s,1,1,0,0,1,2500);
    assert(!fl_shift_blur_key(&s,1,0,0,0,1,2550));
    fl_shift_blur_key(&s,1,1,1,0,1,2600);
    assert(!fl_shift_blur_key(&s,1,0,1,0,2,2650));
    fl_shift_blur_key(&s,1,1,1,0,1,2700);
    assert(!fl_shift_blur_key(&s,1,0,0,0,1,2750));
    puts("Shift blur: tap/repeat/combinations/editable/focus/account checks passed");
    return 0;
}
