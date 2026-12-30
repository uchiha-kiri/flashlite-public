#include "account_state.h"
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
struct FLAccountState {void *parts[FL_STATE_COUNT];size_t sizes[FL_STATE_COUNT];struct FLAccountState *next;};
static FLAccountState root,*accounts;
static SRWLOCK state_lock=SRWLOCK_INIT;
static __thread FLAccountState *selected;
FLAccountState *fl_state_current(void){return selected?selected:&root;}
FLAccountState *fl_state_swap(FLAccountState *value){FLAccountState *old=selected;selected=value;return old;}
FLAccountState *fl_state_new(void){
    FLAccountState *value=calloc(1,sizeof(*value));if(!value)return NULL;
    AcquireSRWLockExclusive(&state_lock);value->next=accounts;accounts=value;ReleaseSRWLockExclusive(&state_lock);return value;
}
void *fl_state_part(int slot,size_t size,const void *initial){
    FLAccountState *owner=fl_state_current();
    AcquireSRWLockShared(&state_lock);void *part=owner->parts[slot];ReleaseSRWLockShared(&state_lock);
    if(part)return part;
    AcquireSRWLockExclusive(&state_lock);
    if(!owner->parts[slot]){owner->parts[slot]=malloc(size);owner->sizes[slot]=size;
        if(owner->parts[slot]){if(initial)memcpy(owner->parts[slot],initial,size);else memset(owner->parts[slot],0,size);}}
    part=owner->parts[slot];ReleaseSRWLockExclusive(&state_lock);
    if(!part)ExitProcess(ERROR_NOT_ENOUGH_MEMORY);return part;
}
FLAccountState *fl_state_owner(const void *member,int slot){
    uintptr_t address=(uintptr_t)member;FLAccountState *found=&root;
    AcquireSRWLockShared(&state_lock);
    for(FLAccountState *a=accounts;a;a=a->next){uintptr_t start=(uintptr_t)a->parts[slot];
        if(start&&address>=start&&address-start<a->sizes[slot]){found=a;break;}}
    ReleaseSRWLockShared(&state_lock);return found;
}
/* Called after CEF shutdown and after every account's own worker has joined. */
void fl_state_shutdown(void){
    while(accounts){FLAccountState *next=accounts->next;for(int i=0;i<FL_STATE_COUNT;i++)free(accounts->parts[i]);free(accounts);accounts=next;}
    for(int i=0;i<FL_STATE_COUNT;i++){free(root.parts[i]);root.parts[i]=NULL;}selected=NULL;
}
