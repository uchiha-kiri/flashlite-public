#ifndef FLASHLITE_ACCOUNT_STATE_H
#define FLASHLITE_ACCOUNT_STATE_H
#include <windows.h>
#include <stddef.h>
typedef struct FLAccountState FLAccountState;
enum {FL_STATE_MAIN,FL_STATE_SPEED,FL_STATE_DIAGNOSTICS,FL_STATE_POLICY,
      FL_STATE_GC,FL_STATE_BACKGROUND,FL_STATE_WORLD,FL_STATE_PLAYERS,FL_STATE_COUNT};
FLAccountState *fl_state_new(void);
FLAccountState *fl_state_current(void);
FLAccountState *fl_state_swap(FLAccountState *value);
void *fl_state_part(int slot,size_t size,const void *initial);
FLAccountState *fl_state_owner(const void *member,int slot);
void fl_state_shutdown(void);
static inline void fl_state_restore(FLAccountState **old){fl_state_swap(*old);}
#define FL_ACCOUNT_SCOPE(value) FLAccountState *fl_previous_state __attribute__((cleanup(fl_state_restore)))=fl_state_swap(value)
#endif
