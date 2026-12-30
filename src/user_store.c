#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include "user_store.h"
#include <wincrypt.h>
#include <shlwapi.h>
#include <objbase.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>
#include <wctype.h>
#include <string.h>

static wchar_t store_root[MAX_PATH];
static volatile LONG broadcasts_blocked = 1;
static uint64_t path_hash(const wchar_t *path){
    uint64_t h=14695981039346656037ULL;
    for(;*path;path++){h^=(uint16_t)towlower(*path);h*=1099511628211ULL;}
    return h;
}
static int atomic_write(const wchar_t *path,const void *data,DWORD bytes){
    wchar_t temp[MAX_PATH];DWORD done=0;
    if(_snwprintf(temp,MAX_PATH,L"%ls.%lu.tmp",path,GetCurrentProcessId())<0)return 0;
    HANDLE file=CreateFileW(temp,GENERIC_WRITE,0,NULL,CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,NULL);
    if(file==INVALID_HANDLE_VALUE)return 0;
    int ok=WriteFile(file,data,bytes,&done,NULL)&&done==bytes&&FlushFileBuffers(file);
    CloseHandle(file);
    if(ok)ok=MoveFileExW(temp,path,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0;
    if(!ok)DeleteFileW(temp);
    return ok;
}
int fl_store_init(const wchar_t *root){
    if(wcslen(root)>MAX_PATH-70)return 0;
    wcscpy(store_root,root);CreateDirectoryW(root,NULL);
    wchar_t dir[MAX_PATH];_snwprintf(dir,MAX_PATH,L"%ls\\profiles",root);CreateDirectoryW(dir,NULL);
    wchar_t settings[MAX_PATH];_snwprintf(settings,MAX_PATH,L"%ls\\global.ini",root);
    InterlockedExchange(&broadcasts_blocked,GetPrivateProfileIntW(L"Player",L"BlockBroadcasts",1,settings)!=0);
    return PathIsDirectoryW(dir)!=0;
}
static int valid_id(const wchar_t *id){
    if(!wcscmp(id,L"default"))return 1;
    if(wcslen(id)!=32)return 0;
    for(int i=0;i<32;i++)if(!((id[i]>=L'0'&&id[i]<=L'9')||(id[i]>=L'a'&&id[i]<=L'f')))return 0;
    return 1;
}
int fl_profile_get(const wchar_t *id,FLProfile *p){
    if(!valid_id(id))return 0;ZeroMemory(p,sizeof(*p));wcscpy(p->id,id);
    if(!wcscmp(id,L"default"))wcscpy(p->path,store_root);
    else _snwprintf(p->path,MAX_PATH,L"%ls\\profiles\\%ls",store_root,id);
    if(!PathIsDirectoryW(p->path))return 0;
    wchar_t file[MAX_PATH];_snwprintf(file,MAX_PATH,L"%ls\\profile.ini",p->path);
    GetPrivateProfileStringW(L"Profile",L"Name",!wcscmp(id,L"default")?L"默认账号":L"账号",p->name,64,file);
    return 1;
}
int fl_profiles(FLProfile *profiles,int capacity){
    if(capacity<1)return 0;int count=0;
    if(fl_profile_get(L"default",&profiles[count]))count++;
    wchar_t pattern[MAX_PATH];_snwprintf(pattern,MAX_PATH,L"%ls\\profiles\\*",store_root);
    WIN32_FIND_DATAW item;HANDLE find=FindFirstFileW(pattern,&item);
    if(find!=INVALID_HANDLE_VALUE){
        do{if(count<capacity&&(item.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY)&&valid_id(item.cFileName)&&
              wcscmp(item.cFileName,L"default")&&fl_profile_get(item.cFileName,&profiles[count]))count++;}
        while(FindNextFileW(find,&item));FindClose(find);
    }
    return count;
}
int fl_profile_name(FLProfile *profile,const wchar_t *name){
    wchar_t clean[64],file[MAX_PATH],content[160];lstrcpynW(clean,name,64);StrTrimW(clean,L" \t\r\n");
    if(!*clean)return 0;
    for(const wchar_t *s=clean;*s;s++)if(*s<32||*s==L'['||*s==L']'||*s==L'"')return 0;
    _snwprintf(file,MAX_PATH,L"%ls\\profile.ini",profile->path);
    _snwprintf(content,160,L"\xfeff[Profile]\r\nName=%ls\r\n",clean);
    if(!atomic_write(file,content,(DWORD)(wcslen(content)*sizeof(wchar_t))))return 0;
    WritePrivateProfileStringW(NULL,NULL,NULL,file);wcscpy(profile->name,clean);return 1;
}
int fl_profile_create(const wchar_t *name,FLProfile *profile){
    GUID guid;if(FAILED(CoCreateGuid(&guid)))return 0;
    wchar_t id[40];const unsigned char *bytes=(const unsigned char*)&guid;
    for(int i=0;i<16;i++)_snwprintf(id+i*2,3,L"%02x",bytes[i]);
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH,L"%ls\\profiles\\%ls",store_root,id);
    if(!CreateDirectoryW(path,NULL))return 0;
    if(!fl_profile_get(id,profile)||!fl_profile_name(profile,name)){RemoveDirectoryW(path);return 0;}return 1;
}
HANDLE fl_profile_lock(const FLProfile *profile,int *already_open){
    wchar_t name[100];_snwprintf(name,100,L"Local\\FlashLite.Profile.%016llx",(unsigned long long)path_hash(profile->path));
    HANDLE mutex=CreateMutexW(NULL,FALSE,name);*already_open=mutex&&GetLastError()==ERROR_ALREADY_EXISTS;return mutex;
}
int fl_profile_opened(const FLProfile *profile){
    /* Observe the existing lifetime lock without creating one: a paint/timer
       must never make an account launch think another instance already owns it. */
    wchar_t name[100];_snwprintf(name,100,L"Local\\FlashLite.Profile.%016llx",(unsigned long long)path_hash(profile->path));
    HANDLE mutex=OpenMutexW(SYNCHRONIZE,FALSE,name);
    if(mutex){CloseHandle(mutex);return 1;}
    return GetLastError()==ERROR_ACCESS_DENIED;
}
int fl_accounts_open_only(void){
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH,L"%ls\\global.ini",store_root);
    return GetPrivateProfileIntW(L"Accounts",L"ShowOpenedOnly",0,path)==1;
}
int fl_accounts_open_only_save(int enabled){
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH,L"%ls\\global.ini",store_root);
    return WritePrivateProfileStringW(L"Accounts",L"ShowOpenedOnly",enabled?L"1":L"0",path)!=0;
}
int fl_broadcasts_blocked(void){
    return InterlockedCompareExchange(&broadcasts_blocked,0,0)!=0;
}
int fl_broadcasts_blocked_save(int enabled){
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH,L"%ls\\global.ini",store_root);
    if(!WritePrivateProfileStringW(L"Player",L"BlockBroadcasts",enabled?L"1":L"0",path))return 0;
    InterlockedExchange(&broadcasts_blocked,!!enabled);
    return 1;
}
int fl_quality_default(void){
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH,L"%ls\\global.ini",store_root);
    int value=GetPrivateProfileIntW(L"Player",L"DefaultFlashQuality",1,path);
    return value>=1&&value<=3?value:1;
}
int fl_profile_quality(const FLProfile *profile){
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH,L"%ls\\preferences.ini",profile->path);
    int fallback=fl_quality_default();int value=GetPrivateProfileIntW(L"Player",L"FlashQuality",fallback,path);
    return value>=1&&value<=3?value:fallback;
}
int fl_quality_all_save(int value){
    if(value<1||value>3)return -1;
    FLProfile *profiles=calloc(FL_PROFILE_MAX,sizeof(*profiles));if(!profiles)return -1;
    wchar_t path[MAX_PATH],number[4];swprintf(number,4,L"%d",value);
    _snwprintf(path,MAX_PATH,L"%ls\\global.ini",store_root);
    if(!WritePrivateProfileStringW(L"Player",L"DefaultFlashQuality",number,path)){free(profiles);return -1;}
    int count=fl_profiles(profiles,FL_PROFILE_MAX),failed=0;
    for(int i=0;i<count;i++){
        _snwprintf(path,MAX_PATH,L"%ls\\preferences.ini",profiles[i].path);
        if(!WritePrivateProfileStringW(L"Player",L"FlashQuality",number,path))failed++;
    }
    free(profiles);return failed;
}
int fl_home_url(const wchar_t *input,wchar_t output[4096]){
    if(!input||wcslen(input)>=4096)return 0;
    wchar_t clean[4096];wcscpy(clean,input);StrTrimW(clean,L" \t\r\n");
    if(!*clean){wcscpy(output,FL_START_URL);return 1;}
    for(const wchar_t *s=clean;*s;s++)if(*s<=32||*s==L'"'||*s==L'\\'||*s==127)return 0;
    if(!_wcsnicmp(clean,L"https://",8)||!_wcsnicmp(clean,L"http://",7))wcscpy(output,clean);
    else{
        if(wcsstr(clean,L"://")||wcschr(clean,L':')||wcslen(clean)>4087)return 0;
        _snwprintf(output,4096,L"https://%ls",clean);
    }
    const wchar_t *host=wcsstr(output,L"://")+3,*end=host;
    while(*end&&*end!=L'/'&&*end!=L'?'&&*end!=L'#')end++;
    if(end==host)return 0;
    for(const wchar_t *s=host;s<end;s++)if(*s==L'@')return 0;
    return 1;
}
void fl_profile_home(const FLProfile *profile,wchar_t url[4096]){
    wchar_t path[MAX_PATH],value[4096];_snwprintf(path,MAX_PATH,L"%ls\\preferences.ini",profile->path);
    DWORD n=GetPrivateProfileStringW(L"Player",L"HomeUrl",FL_START_URL,value,4096,path);
    if(n>=4095||!fl_home_url(value,url))wcscpy(url,FL_START_URL);
}
int fl_profile_home_save(const FLProfile *profile,const wchar_t *url){
    wchar_t safe[4096],path[MAX_PATH];if(!fl_home_url(url,safe))return 0;
    _snwprintf(path,MAX_PATH,L"%ls\\preferences.ini",profile->path);
    return WritePrivateProfileStringW(L"Player",L"HomeUrl",safe,path)!=0;
}
int fl_profile_remove(const FLProfile *profile){
    if(!wcscmp(profile->id,L"default"))return -1;
    FLProfile actual;if(!fl_profile_get(profile->id,&actual)||_wcsicmp(actual.path,profile->path))return 0;
    int opened=0;HANDLE lock=fl_profile_lock(&actual,&opened);
    if(!lock)return 0;if(opened){CloseHandle(lock);return -2;}
    /* Resolve from a validated 32-hex ID. Move one closed profile atomically;
       never recurse through its cookies/cache or follow a directory junction. */
    wchar_t parent[MAX_PATH],archive[MAX_PATH],destination[MAX_PATH];
    _snwprintf(parent,MAX_PATH,L"%ls\\profiles",store_root);
    _snwprintf(archive,MAX_PATH,L"%ls\\deleted-profiles",store_root);
    int ok=!(GetFileAttributesW(parent)&FILE_ATTRIBUTE_REPARSE_POINT)&&
        !(GetFileAttributesW(actual.path)&FILE_ATTRIBUTE_REPARSE_POINT);
    if(ok){CreateDirectoryW(archive,NULL);DWORD attributes=GetFileAttributesW(archive);
        ok=attributes!=INVALID_FILE_ATTRIBUTES&&(attributes&FILE_ATTRIBUTE_DIRECTORY)&&!(attributes&FILE_ATTRIBUTE_REPARSE_POINT);}
    if(ok){
        _snwprintf(destination,MAX_PATH,L"%ls\\%ls",archive,actual.id);
        ok=GetFileAttributesW(destination)==INVALID_FILE_ATTRIBUTES&&
            MoveFileExW(actual.path,destination,MOVEFILE_WRITE_THROUGH);
    }
    CloseHandle(lock);return ok?1:0;
}
int fl_credentials_read(const FLProfile *profile,FLCredentials *credentials){
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH,L"%ls\\credentials.dat",profile->path);ZeroMemory(credentials,sizeof(*credentials));
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if(file==INVALID_HANDLE_VALUE)return GetLastError()==ERROR_FILE_NOT_FOUND?0:-1;
    DWORD size=GetFileSize(file,NULL),got=0;BYTE *data=size>0&&size<65536?malloc(size):NULL;
    int ok=data&&ReadFile(file,data,size,&got,NULL)&&got==size;CloseHandle(file);
    if(!ok){free(data);return -1;}
    DATA_BLOB input={size,data},output={0},entropy={(DWORD)(wcslen(profile->id)*sizeof(wchar_t)),(BYTE*)profile->id};
    ok=CryptUnprotectData(&input,NULL,&entropy,NULL,NULL,CRYPTPROTECT_UI_FORBIDDEN,&output);
    if(ok){
        ok=output.cbData==sizeof(*credentials);
        if(ok){memcpy(credentials,output.pbData,sizeof(*credentials));ok=credentials->version==1&&credentials->enabled<=1&&
            credentials->username[255]==0&&credentials->password[511]==0;}
        SecureZeroMemory(output.pbData,output.cbData);LocalFree(output.pbData);
    }
    free(data);if(!ok)SecureZeroMemory(credentials,sizeof(*credentials));return ok?1:-1;
}
int fl_credentials_write(const FLProfile *profile,const FLCredentials *credentials){
    if(credentials->version!=1||credentials->enabled>1||credentials->username[255]||credentials->password[511])return 0;
    DATA_BLOB input={sizeof(*credentials),(BYTE*)credentials},output={0},entropy={(DWORD)(wcslen(profile->id)*sizeof(wchar_t)),(BYTE*)profile->id};
    if(!CryptProtectData(&input,L"FlashLite account",&entropy,NULL,NULL,CRYPTPROTECT_UI_FORBIDDEN,&output))return 0;
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH,L"%ls\\credentials.dat",profile->path);
    int ok=atomic_write(path,output.pbData,output.cbData);SecureZeroMemory(output.pbData,output.cbData);LocalFree(output.pbData);return ok;
}
int fl_credentials_forget(const FLProfile *profile){
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH,L"%ls\\credentials.dat",profile->path);
    return DeleteFileW(path)||GetLastError()==ERROR_FILE_NOT_FOUND;
}
static int history_url(const wchar_t *input,wchar_t *out){
    if(_wcsnicmp(input,L"https://",8)&&_wcsnicmp(input,L"http://",7))return 0;
    if(wcslen(input)>=4096)return 0;wcscpy(out,input);
    wchar_t *end=wcspbrk(out,L"?#");if(end)*end=0;
    wchar_t *host=wcsstr(out,L"://")+3,*slash=wcschr(host,L'/');
    for(wchar_t *s=host;*s&&s!=slash;s++)if(*s==L'@'||*s==L'\\')return 0;
    for(wchar_t *s=out;*s;s++)if(*s<=32)return 0;
    return *host&&host!=slash;
}
int fl_history_read(wchar_t urls[FL_HISTORY_MAX][4096]){
    wchar_t file[MAX_PATH],key[20],url[4096];int count=1;wcscpy(urls[0],FL_START_URL);
    _snwprintf(file,MAX_PATH,L"%ls\\history.ini",store_root);
    for(int i=0;i<FL_HISTORY_MAX-1;i++){
        _snwprintf(key,20,L"Url%d",i);GetPrivateProfileStringW(L"History",key,L"",url,4096,file);
        wchar_t safe[4096];if(!history_url(url,safe))continue;
        int duplicate=0;for(int j=0;j<count;j++)if(!wcscmp(safe,urls[j]))duplicate=1;
        if(!duplicate)wcscpy(urls[count++],safe);
    }return count;
}
int fl_history_add(const wchar_t *url){
    wchar_t safe[4096],name[100],file[MAX_PATH];if(!history_url(url,safe))return 0;
    _snwprintf(name,100,L"Local\\FlashLite.History.%016llx",(unsigned long long)path_hash(store_root));
    HANDLE mutex=CreateMutexW(NULL,FALSE,name);if(!mutex)return 0;
    DWORD wait=WaitForSingleObject(mutex,3000);if(wait!=WAIT_OBJECT_0&&wait!=WAIT_ABANDONED){CloseHandle(mutex);return 0;}
    wchar_t (*urls)[4096]=calloc(FL_HISTORY_MAX,4096*sizeof(wchar_t));
    wchar_t *content=calloc(FL_HISTORY_MAX*4120,sizeof(wchar_t));int ok=0;
    if(urls&&content){
        int count=fl_history_read(urls),n=0;wcscpy(content,L"\xfeff[History]\r\n");
        if(wcscmp(safe,FL_START_URL)){_snwprintf(content+wcslen(content),4120,L"Url%d=%ls\r\n",n++,safe);}
        for(int i=1;i<count&&n<FL_HISTORY_MAX-1;i++)if(wcscmp(safe,urls[i]))_snwprintf(content+wcslen(content),4120,L"Url%d=%ls\r\n",n++,urls[i]);
        _snwprintf(file,MAX_PATH,L"%ls\\history.ini",store_root);ok=atomic_write(file,content,(DWORD)(wcslen(content)*sizeof(wchar_t)));
        WritePrivateProfileStringW(NULL,NULL,NULL,file);
    }
    free(urls);free(content);ReleaseMutex(mutex);CloseHandle(mutex);return ok;
}
int fl_qq_origin(const wchar_t *url,wchar_t origin[128]){
    static const wchar_t *hosts[]={L"xui.ptlogin2.qq.com",L"ui.ptlogin2.qq.com",L"ssl.ptlogin2.qq.com"};
    if(_wcsnicmp(url,L"https://",8))return 0;
    const wchar_t *host=url+8,*end=wcspbrk(host,L"/?#");size_t size=end?(size_t)(end-host):wcslen(host);
    for(unsigned i=0;i<sizeof(hosts)/sizeof(hosts[0]);i++){
        size_t len=wcslen(hosts[i]);
        if(size!=len&&(size!=len+4||wcsncmp(host+len,L":443",4)))continue;
        if(!_wcsnicmp(host,hosts[i],len)){_snwprintf(origin,128,L"https://%ls",hosts[i]);return 1;}
    }return 0;
}
/* Encode every UTF-16 code unit: credentials cannot break out of JS literals. */
static void js_string(wchar_t **out,const wchar_t *text){
    *(*out)++=L'"';for(;*text;text++){_snwprintf(*out,7,L"\\u%04x",(unsigned)(uint16_t)*text);*out+=6;}*(*out)++=L'"';**out=0;
}
wchar_t *fl_autofill_script(const FLCredentials *c,const wchar_t *origin){
    if(!c->enabled||!*c->username||!*c->password)return NULL;
    size_t capacity=16000;wchar_t *script=calloc(capacity,sizeof(wchar_t));if(!script)return NULL;wchar_t *p=script;
    /* No observer retains credentials. Native polling retries dynamic login
       forms; WeakSet marks each filled input without storing password strings. */
    const wchar_t *prefix=L"(()=>{'use strict';const origin=";wcscpy(p,prefix);p+=wcslen(p);js_string(&p,origin);
    const wchar_t *check=L";if(location.origin!==origin||location.protocol!=='https:')return;const u=document.getElementById('u'),p=document.getElementById('p');if(!(u instanceof HTMLInputElement)||!(p instanceof HTMLInputElement)||p.type!=='password'||!u.getClientRects().length||!p.getClientRects().length||u.disabled||p.disabled||u.readOnly||p.readOnly)return;const s=window.__flashLiteFillState||(window.__flashLiteFillState={done:new WeakSet(),edited:new WeakSet(),watched:new WeakSet()});for(const el of [u,p]){if(!s.watched.has(el)){s.watched.add(el);for(const ev of ['input','change'])el.addEventListener(ev,e=>{if(e.isTrusted)s.edited.add(el);});}}if(s.done.has(p)||s.edited.has(u)||s.edited.has(p)||p.value)return;const username=";
    wcscpy(p,check);p+=wcslen(p);js_string(&p,c->username);
    wcscpy(p,L",password=");p+=wcslen(p);js_string(&p,c->password);
    wcscpy(p,L";if(u.value&&u.value!==username)return;const setter=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set;s.done.add(p);if(!u.value){setter.call(u,username);u.dispatchEvent(new Event('input',{bubbles:true}));u.dispatchEvent(new Event('change',{bubbles:true}));}setter.call(p,password);p.dispatchEvent(new Event('input',{bubbles:true}));p.dispatchEvent(new Event('change',{bubbles:true}));})();");
    return script;
}
