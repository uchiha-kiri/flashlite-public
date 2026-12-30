#ifndef FLASHLITE_AUTOMATION_ACCOUNTS_H
#define FLASHLITE_AUTOMATION_ACCOUNTS_H
#include <windows.h>
#include <stdint.h>
#include "user_store.h"
#define WM_FL_AUTOMATION_ACCOUNTS (WM_APP+110)
enum { FL_ACCOUNTS_LIST=1,FL_ACCOUNTS_SELECT=2 };
enum { FL_ACCOUNTS_OK,FL_ACCOUNTS_CHANGED,FL_ACCOUNTS_CLOSED,FL_ACCOUNTS_BUSY,FL_ACCOUNTS_INVALID,FL_ACCOUNTS_CANCELLED };
typedef struct {
    uint64_t target;uint32_t runnable;
    wchar_t id[40],name[64],path[MAX_PATH];
    uint32_t connection_stamp; /* formerly trailing padding: generation << 2 | reconnect phase */
} FLAutomationAccount;
typedef struct {
    volatile LONG request,response,cancel;uint32_t version,operation,revision;
    uint64_t target,tick;wchar_t id[40];
    uint32_t expected_epoch,result,epoch,count;int32_t selected;uint32_t current_revision;
    FLAutomationAccount accounts[FL_PROFILE_MAX];
} FLAutomationAccounts;
void fl_automation_accounts_interrupt(void);
int fl_automation_accounts_begin(int *operation,wchar_t *id);
void fl_automation_accounts_end(int result,const FLAutomationAccount *accounts,int count,int selected);
#endif
