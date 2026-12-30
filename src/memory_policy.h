#ifndef FLASHLITE_MEMORY_POLICY_H
#define FLASHLITE_MEMORY_POLICY_H
#include <windows.h>
enum {FL_HEAP_PENDING,FL_HEAP_OFF,FL_HEAP_CONFIGURED,FL_HEAP_EXTERNAL,FL_HEAP_FAILED,FL_HEAP_UNSUPPORTED};
typedef struct {
    DWORD requested_mib,plugin_pid,environment_mib,result,error;
} FLMemoryPolicyStatus;
int fl_memory_policy_read(const wchar_t *profile);
int fl_memory_policy_save(const wchar_t *profile,int enabled);
void fl_memory_policy_create(const wchar_t *session,int mib,const wchar_t *flash);
void fl_memory_policy_child(const wchar_t *session);
void fl_memory_policy_snapshot(FLMemoryPolicyStatus *out);
void fl_memory_policy_close(void);
#endif
