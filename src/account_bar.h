#ifndef FLASHLITE_ACCOUNT_BAR_H
#define FLASHLITE_ACCOUNT_BAR_H
#include "user_store.h"
/* Positions are display ordinals only; account IDs, handles and selection keep
   their original slot indexes. Starting accounts stay visible until ready. */
typedef struct {int count,position[FL_PROFILE_MAX];} FLAccountBar;
static inline FLAccountBar fl_account_bar(const int *states,int count,int opened_only){
    FLAccountBar bar={0};
    for(int i=0;i<FL_PROFILE_MAX;i++)bar.position[i]=-1;
    if(count>FL_PROFILE_MAX)count=FL_PROFILE_MAX;
    for(int i=0;i<count;i++)if(!opened_only||states[i]==1||states[i]==2)bar.position[i]=bar.count++;
    return bar;
}
static inline int fl_account_bar_scroll(int total,int first,int capacity,int reveal){
    if(capacity<1)capacity=1;
    if(reveal>=0&&reveal<total){
        if(reveal<first)first=reveal;
        if(reveal>=first+capacity)first=reveal-capacity+1;
    }
    int last=total>capacity?total-capacity:0;
    if(first>last)first=last;if(first<0)first=0;return first;
}
#endif
