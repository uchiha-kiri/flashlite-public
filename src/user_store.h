#ifndef FLASHLITE_USER_STORE_H
#define FLASHLITE_USER_STORE_H
#include <windows.h>
#include <stdint.h>
#ifndef SecureZeroMemory
static inline void fl_secure_zero(void *memory,size_t bytes){volatile unsigned char *p=memory;while(bytes--)*p++=0;}
#define SecureZeroMemory fl_secure_zero
#endif
#define FL_HISTORY_MAX 24
#define FL_PROFILE_MAX 64
#define FL_START_URL L"https://huoying.qq.com/server/website/"
typedef struct {wchar_t id[40],name[64],path[MAX_PATH];} FLProfile;
typedef struct {uint32_t version,enabled;wchar_t username[256],password[512];} FLCredentials;
int fl_store_init(const wchar_t *root);
int fl_profile_get(const wchar_t *id,FLProfile *profile);
int fl_profiles(FLProfile *profiles,int capacity);
int fl_profile_create(const wchar_t *name,FLProfile *profile);
int fl_profile_name(FLProfile *profile,const wchar_t *name);
int fl_home_url(const wchar_t *input,wchar_t output[4096]);
void fl_profile_home(const FLProfile *profile,wchar_t url[4096]);
int fl_profile_home_save(const FLProfile *profile,const wchar_t *url);
/* 1=removed to local recovery folder, -1=default, -2=running, 0=failed. */
int fl_profile_remove(const FLProfile *profile);
HANDLE fl_profile_lock(const FLProfile *profile,int *already_open);
int fl_profile_opened(const FLProfile *profile);
int fl_accounts_open_only(void);
int fl_accounts_open_only_save(int enabled);
int fl_broadcasts_blocked(void);
int fl_broadcasts_blocked_save(int enabled);
int fl_quality_default(void);
int fl_profile_quality(const FLProfile *profile);
/* 0=all saved, -1=default write failed, >0=profile write failures. */
int fl_quality_all_save(int value);
/* 1=loaded, 0=not saved, -1=unreadable; plaintext never reaches disk. */
int fl_credentials_read(const FLProfile *profile,FLCredentials *credentials);
int fl_credentials_write(const FLProfile *profile,const FLCredentials *credentials);
int fl_credentials_forget(const FLProfile *profile);
int fl_history_read(wchar_t urls[FL_HISTORY_MAX][4096]);
int fl_history_add(const wchar_t *url);
int fl_qq_origin(const wchar_t *url,wchar_t origin[128]);
wchar_t *fl_autofill_script(const FLCredentials *credentials,const wchar_t *origin);
#endif
