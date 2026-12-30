#define UNICODE
#define _UNICODE
#include "../src/data_paths.h"
#include "../src/user_store.h"
#include <stdio.h>
#include <stdlib.h>
/* Reads the real account table via the exact application store/DPAPI code.
   Emits counts only: never usernames, passwords, cookies or saved URLs. */
int main(void){
    wchar_t root[MAX_PATH];if(!fl_normal_data_root(root)||!fl_store_init(root))return 1;
    FLProfile *profiles=calloc(FL_PROFILE_MAX,sizeof(*profiles));if(!profiles)return 2;
    int count=fl_profiles(profiles,FL_PROFILE_MAX),readable=0,complete=0,errors=0;
    for(int i=0;i<count;i++){
        FLCredentials value;int result=fl_credentials_read(&profiles[i],&value);
        if(result==1){readable++;if(*value.username&&*value.password)complete++;}
        else if(result<0)errors++;
        SecureZeroMemory(&value,sizeof(value));
    }
    /* Old and shared hosts use this same cache-path-derived lifetime lock. */
    int already=0,conflict=0;HANDLE first=NULL,second=NULL;
    if(count){first=fl_profile_lock(&profiles[0],&already);if(first&&!already){
        second=fl_profile_lock(&profiles[0],&conflict);if(second)CloseHandle(second);
    }if(first)CloseHandle(first);}
    printf("{\"profiles\":%d,\"credentials_readable\":%d,\"complete_credentials\":%d,\"credential_errors\":%d,\"duplicate_profile_lock\":%s}\n",count,readable,complete,errors,conflict?"true":"false");
    free(profiles);return count&&readable&&!errors&&conflict?0:3;
}
