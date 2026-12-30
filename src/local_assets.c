/* Public, version-pinned original resources. No account data or URL rewriting.
   Index lookup is memory-only on CEF IO; four workers verify/cache file bytes. */
#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wincrypt.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <wchar.h>
#include <errno.h>
#include "local_assets.h"
#include "include/capi/cef_resource_handler_capi.h"
#include "include/capi/cef_response_filter_capi.h"

#define LA_WORKERS 4
#define LA_QUEUE 64
#define LA_WAITERS 512
#define LA_PATH 4096
#define LA_WPATH 8192
#define LA_INDEX_MAX (64u*1024u*1024u)
#define LA_ROWS_MAX 250000u
#define LA_LEARN_BUCKETS 8192u
#define LA_LEARN_MAX (32u*1024u*1024u)
#define LA_CAPTURE_MAX (64u*1024u*1024u)
#define LA_DISK_LIMIT (4ULL*1024u*1024u*1024u)

typedef struct Blob {
    volatile LONG refs;
    size_t size;
    wchar_t mime[96];
    unsigned char data[];
} Blob;
typedef struct Waiter {cef_request_callback_t *callback;struct Waiter *next;} Waiter;
typedef struct Entry {
    char *path,*mime;
    uint64_t size;
    unsigned char digest[32];
    Blob *blob;
    Waiter *waiters;
    ULONGLONG used,retry;
    int queued,learned,capturing;
    struct Entry *older,*newer;
} Entry;
typedef struct Learned {
    Entry entry;
    struct Learned *next;
    char path[];
} Learned;
typedef struct LearnedHeader {
    unsigned char magic[8],key[32],digest[32];
    uint64_t size;
    char mime[96];
} LearnedHeader;
typedef struct Capture {
    cef_response_filter_t api;
    volatile LONG refs;
    uint64_t request_id;
    Entry *entry;
    struct Capture *next;
    size_t capacity,size;
    char mime[96];
    unsigned char bytes[];
} Capture;
typedef struct Response {
    cef_resource_handler_t api;
    volatile LONG refs;
    SRWLOCK lock;
    Blob *blob;
    size_t cursor;
} Response;
static struct {
    SRWLOCK lock;
    CONDITION_VARIABLE wake;
    int initialized,ready,isolated,learn_ready;
    volatile LONG enabled,stopping;
    wchar_t archive[LA_PATH],files[LA_WPATH],final_files[LA_WPATH],index[LA_WPATH],log[LA_WPATH];
    wchar_t learned_dir[LA_WPATH];
    wchar_t status[192];
    char *text;
    Entry *entries;
    Entry *oldest,*newest;
    size_t count;
    Learned *learned[LA_LEARN_BUCKETS];
    size_t learned_count;
    Capture *captures,*write_head,*write_tail;
    uint64_t capture_bytes,disk_bytes,disk_reserved,new_files;
    uint64_t budget,cache_bytes,reserved,hits,misses,errors,bypassed,served;
    Entry *queue[LA_QUEUE];
    unsigned head,tail,queued,pending,waiter_count;
    HANDLE workers[LA_WORKERS];
    unsigned worker_count;
    ULONGLONG last_log;
    uint64_t last_hits,last_errors,last_misses,last_served,last_bypassed,last_new_files;
    int last_enabled;
    void (*string_free)(cef_string_userfree_t);
    cef_resource_request_handler_t handler;
} g={.lock=SRWLOCK_INIT,.wake=CONDITION_VARIABLE_INIT};

static cef_string_t ctext(const wchar_t *s){cef_string_t t={(char16*)s,wcslen(s),NULL};return t;}
static int active(void){return g.ready&&InterlockedCompareExchange(&g.enabled,0,0)&&!InterlockedCompareExchange(&g.stopping,0,0);}
static void counter(uint64_t *value){AcquireSRWLockExclusive(&g.lock);(*value)++;ReleaseSRWLockExclusive(&g.lock);}
static int hex(unsigned char c){if(c>='0'&&c<='9')return c-'0';if(c>='a'&&c<='f')return c-'a'+10;if(c>='A'&&c<='F')return c-'A'+10;return -1;}
static const char *digits(const char *p){const char *begin=p;while(*p>='0'&&*p<='9')p++;return p==begin?NULL:p;}
static const char *version_body(const char *path){
    if(strncmp(path,"/NarutoBeta",11))return NULL;
    const char *p=digits(path+11);
    if(!p||*p!='.'||!(p=digits(p+1))||strncmp(p,"Build",5)||!(p=digits(p+5))||*p!='/')return NULL;
    return p+1;
}
static int reserved_component(const char *begin,size_t n){
    size_t base=0;while(base<n&&begin[base]!='.')base++;
    if(base==3&&(!_strnicmp(begin,"con",3)||!_strnicmp(begin,"prn",3)||!_strnicmp(begin,"aux",3)||!_strnicmp(begin,"nul",3)))return 1;
    return base==4&&begin[3]>='1'&&begin[3]<='9'&&(!_strnicmp(begin,"com",3)||!_strnicmp(begin,"lpt",3));
}
static int valid_path(const char *path){
    if(!version_body(path)||!path[1]||strlen(path)>=LA_PATH)return 0;
    for(const unsigned char *p=(const unsigned char*)path;*p;p++)
        if(*p<32||*p==127||strchr("\\:?\"<>|*#",*p))return 0;
    const char *start=path+1;
    for(const char *p=start;;p++)if(!*p||*p=='/'){
        size_t n=(size_t)(p-start);
        if(!n||(n==1&&start[0]=='.')||(n==2&&start[0]=='.'&&start[1]=='.')||start[n-1]=='.'||start[n-1]==' '||reserved_component(start,n))return 0;
        if(!*p)break;start=p+1;
    }
    return MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,path,-1,NULL,0)>0;
}
static int public_path(const char *path){
    const char *body=version_body(path);if(!body)return 0;
    const char *name=strrchr(body,'/');name=name?name+1:body;
    if(!_stricmp(name,"crossdomain.xml")||!_stricmp(name,"version.js")||!_stricmp(name,"resource.cfg"))return 0;
    if(!strcmp(body,"assets/miniGame/MiniGameEntry.swf"))return 0;
    if(!strncmp(body,"flash/",6)){
        size_t n=strlen(body);
        if(strncmp(body,"flash/archives/",15)||n<4||strcmp(body+n-4,".pkg"))return 0;
    }
    return 1;
}
static int query_ok(const char *q,const char *end){
    if(q==end)return 0;
    const char *bare=q;while(bare<end&&*bare>='0'&&*bare<='9')bare++;
    if(bare==end)return 1;
    while(q<end){
        const char *part=q;while(q<end&&*q!='&')q++;
        if(q-part<3||part[1]!='='||(part[0]!='v'&&part[0]!='t'&&part[0]!='_'))return 0;
        const char *value=part+2;
        if(value==q)return 0;
        for(const char *p=value;p<q;p++)if(*p<'0'||*p>'9')return 0;
        if(q<end){q++;if(q==end)return 0;}
    }
    return 1;
}
static int url_path(const wchar_t *url,size_t length,char out[LA_PATH]){
    char raw[LA_PATH*3];
    if(!length||length>LA_PATH*2||length>INT_MAX)return 0;
    for(size_t i=0;i<length;i++)if(!url[i])return 0;
    int n=WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,url,(int)length,raw,sizeof(raw)-1,NULL,NULL);
    if(n<=0)return 0;raw[n]=0;
    char *host;int secure;
    if(!_strnicmp(raw,"https://",8)){host=raw+8;secure=1;}
    else if(!_strnicmp(raw,"http://",7)){host=raw+7;secure=0;}else return 0;
    char *path=strchr(host,'/');if(!path)return 0;
    size_t authority=(size_t)(path-host);int trusted=0;
    const char *names[]={"res.huoying.qq.com","game.huoying.qq.com"};
    for(size_t i=0;i<2;i++){
        size_t count=strlen(names[i]);
        if(authority>=count&&!_strnicmp(host,names[i],count)){
            if(authority==count)trusted=1;
            else {const char *port=secure?":443":":80";if(authority==count+strlen(port)&&!memcmp(host+count,port,strlen(port)))trusted=1;}
        }
    }
    if(!trusted&&g.isolated&&authority>=9&&!memcmp(host,"127.0.0.1",9)){
        if(authority==9)trusted=1;
        else if(authority>10&&host[9]==':'){
            unsigned port=0;trusted=1;
            for(const char *p=host+10;p<path;p++){if(*p<'0'||*p>'9'||port>6553){trusted=0;break;}port=port*10+(unsigned)(*p-'0');}
            if(!port||port>65535)trusted=0;
        }
    }
    if(!trusted)return 0;
    char *end=path+strcspn(path,"#"),*query=memchr(path,'?',(size_t)(end-path));
    if(query&&!query_ok(query+1,end))return 0;
    if(query)end=query;
    size_t used=0;
    for(char *p=path;p<end;p++){
        unsigned char c=(unsigned char)*p;
        if(c=='%'){
            if(end-p<3)return 0;int a=hex((unsigned char)p[1]),b=hex((unsigned char)p[2]);
            if(a<0||b<0)return 0;c=(unsigned char)((a<<4)|b);p+=2;
            if(c=='/')return 0;
        }
        if(!c||c=='\\'||used+1>=LA_PATH)return 0;out[used++]=(char)c;
    }
    out[used]=0;return valid_path(out)&&public_path(out);
}
static Entry *lookup(const char *path){
    size_t low=0,high=g.count;
    while(low<high){size_t middle=low+(high-low)/2;int order=strcmp(path,g.entries[middle].path);
        if(!order)return &g.entries[middle];if(order<0)high=middle;else low=middle+1;}
    return NULL;
}
static Entry *learned_entry(const char *path,int create){
    uint32_t hash=2166136261u;
    for(const unsigned char *p=(const unsigned char*)path;*p;p++)hash=(hash^*p)*16777619u;
    unsigned bucket=hash%LA_LEARN_BUCKETS;
    AcquireSRWLockExclusive(&g.lock);
    Learned *node=g.learned[bucket];
    for(;node;node=node->next)if(!strcmp(node->path,path))break;
    if(!node&&create&&g.learned_count<LA_ROWS_MAX){
        node=calloc(1,sizeof(*node)+strlen(path)+1);
        if(node){
            strcpy(node->path,path);node->entry.path=node->path;node->entry.learned=1;
            node->next=g.learned[bucket];g.learned[bucket]=node;g.learned_count++;
        }
    }
    ReleaseSRWLockExclusive(&g.lock);
    return node?&node->entry:NULL;
}
static int request_eligible(cef_request_t *request,char path[LA_PATH]){
    if(!request||!g.string_free||!request->get_method||!request->get_url||!request->get_header_by_name)return 0;
    cef_string_userfree_t method=request->get_method(request);
    int get=method&&method->length==3&&!wmemcmp((wchar_t*)method->str,L"GET",3);
    if(method)g.string_free(method);if(!get)return 0;
    cef_string_t name=ctext(L"Range");cef_string_userfree_t range=request->get_header_by_name(request,&name);
    int ranged=range&&range->length;if(range)g.string_free(range);if(ranged)return 0;
    cef_string_userfree_t url=request->get_url(request);
    int ok=url&&url_path((const wchar_t*)url->str,url->length,path);if(url)g.string_free(url);return ok;
}
static int learnable(cef_request_t *request,const char *path){
    const char *body=version_body(path);
    const char *extension=strrchr(path,'.');
    static const char *extensions[]={".png",".jpg",".jpeg",".gif",".webp",".swf",".mp3",".ogg",".wav",".mp4",".flv",".bin",".pkg",".xml",".cfg",".dat"};
    int asset=0;
    for(size_t i=0;extension&&i<sizeof(extensions)/sizeof(*extensions);i++)if(!_stricmp(extension,extensions[i])){asset=1;break;}
    if(!g.learn_ready||!asset||!body||
        (strncmp(body,"assets/",7)&&strncmp(body,"flash/archives/",15)))return 0;
    cef_string_t name=ctext(L"Authorization");cef_string_userfree_t auth=request->get_header_by_name(request,&name);
    int authorized=auth&&auth->length;if(auth)g.string_free(auth);
    if(authorized)return 0;
    cef_string_userfree_t url=request->get_url(request);
    static const wchar_t cdn[]=L"https://res.huoying.qq.com";
    static const wchar_t local[]=L"http://127.0.0.1:";
    int trusted=0;
    if(url){
        const wchar_t *text=(const wchar_t*)url->str;size_t prefix=wcslen(cdn);
        trusted=url->length>prefix&&!_wcsnicmp(text,cdn,prefix)&&
            (text[prefix]==L'/'||(url->length>prefix+4&&!wmemcmp(text+prefix,L":443/",5)));
        if(g.isolated&&url->length>wcslen(local)&&!_wcsnicmp(text,local,wcslen(local)))trusted=1;
        g.string_free(url);
    }
    return trusted;
}
static Entry *request_entry(cef_request_t *request){
    char path[LA_PATH];if(!request_eligible(request,path))return NULL;
    Entry *entry=lookup(path);
    return entry?entry:(learnable(request,path)?learned_entry(path,0):NULL);
}
static void blob_release(Blob *blob){if(blob&&!InterlockedDecrement(&blob->refs))free(blob);}
/* All LRU operations hold g.lock; never scan the full asset index on IO. */
static void lru_remove(Entry *entry){
    if(entry->older)entry->older->newer=entry->newer;else if(g.oldest==entry)g.oldest=entry->newer;
    if(entry->newer)entry->newer->older=entry->older;else if(g.newest==entry)g.newest=entry->older;
    entry->older=entry->newer=NULL;
}
static void lru_touch(Entry *entry){
    if(g.newest==entry)return;lru_remove(entry);entry->older=g.newest;
    if(g.newest)g.newest->newer=entry;else g.oldest=entry;g.newest=entry;
}
static int reserve_space(uint64_t bytes){
    if(bytes>g.budget)return 0;
    while(g.cache_bytes+g.reserved>g.budget-bytes){
        Entry *oldest=g.oldest;
        while(oldest&&InterlockedCompareExchange(&oldest->blob->refs,0,0)!=1)oldest=oldest->newer;
        if(!oldest)return 0;
        Blob *blob=oldest->blob;lru_remove(oldest);oldest->blob=NULL;g.cache_bytes-=blob->size;blob_release(blob);
    }
    g.reserved+=bytes;return 1;
}
static int same_root(const wchar_t *file){
    size_t n=wcslen(g.final_files);
    return n&&!_wcsnicmp(file,g.final_files,n)&&file[n]==L'\\';
}
static const unsigned char learned_magic[8]={'F','L','C','A','C','H','E','1'};
static int digest_bytes(const void *data,DWORD size,unsigned char digest[32]){
    HCRYPTPROV provider=0;
    HCRYPTHASH hash=0;
    DWORD count=32;
    int ok=CryptAcquireContextW(&provider,NULL,NULL,PROV_RSA_AES,CRYPT_VERIFYCONTEXT)&&
        CryptCreateHash(provider,CALG_SHA_256,0,0,&hash)&&CryptHashData(hash,data,size,0)&&
        CryptGetHashParam(hash,HP_HASHVAL,digest,&count,0)&&count==32;
    if(hash)CryptDestroyHash(hash);
    if(provider)CryptReleaseContext(provider,0);
    return ok;
}
static int learned_path(const Entry *entry,wchar_t out[LA_WPATH],unsigned char key[32]){
    if(!digest_bytes(entry->path,(DWORD)strlen(entry->path),key))return 0;
    static const wchar_t alphabet[]=L"0123456789abcdef";
    size_t n=wcslen(g.learned_dir);
    if(n+73>=LA_WPATH)return 0;
    wcscpy(out,g.learned_dir);
    out[n++]=L'\\';
    for(size_t i=0;i<32;i++){
        out[n++]=alphabet[key[i]>>4];
        out[n++]=alphabet[key[i]&15];
    }
    wcscpy(out+n,L".flasset");
    return 1;
}
static int static_mime(const char *mime){
    for(const unsigned char *p=(const unsigned char*)mime;*p;p++)
        if(!((*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9')||strchr("/.-+",*p)))return 0;
    return !_strnicmp(mime,"image/",6)||!_strnicmp(mime,"audio/",6)||!_strnicmp(mime,"video/",6)||
        !_stricmp(mime,"application/octet-stream")||!_stricmp(mime,"application/x-shockwave-flash")||
        !_stricmp(mime,"application/xml")||!_stricmp(mime,"text/xml");
}
static Blob *load_learned(const Entry *entry,uint64_t *reserved){
    wchar_t path[LA_WPATH],final[LA_WPATH];
    unsigned char key[32],digest[32];
    if(!learned_path(entry,path,key))return NULL;
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,NULL,OPEN_EXISTING,
        FILE_FLAG_SEQUENTIAL_SCAN|FILE_FLAG_OPEN_REPARSE_POINT,NULL);
    if(file==INVALID_HANDLE_VALUE)return NULL;
    DWORD n=GetFinalPathNameByHandleW(file,final,LA_WPATH,FILE_NAME_NORMALIZED),read=0;
    BY_HANDLE_FILE_INFORMATION info;
    LARGE_INTEGER length;
    LearnedHeader header;
    Blob *blob=NULL;
    if(!n||n>=LA_WPATH||_wcsicmp(final,path)||!GetFileInformationByHandle(file,&info)||
        (info.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))||
        !GetFileSizeEx(file,&length)||!ReadFile(file,&header,sizeof(header),&read,NULL)||read!=sizeof(header)||
        memcmp(header.magic,learned_magic,8)||memcmp(header.key,key,32)||!header.size||header.size>LA_LEARN_MAX||
        length.QuadPart!=(LONGLONG)(sizeof(header)+header.size)||
        !memchr(header.mime,0,sizeof(header.mime))||!static_mime(header.mime))goto done;
    AcquireSRWLockExclusive(&g.lock);
    if(!g.stopping&&reserve_space(header.size))*reserved=header.size;
    ReleaseSRWLockExclusive(&g.lock);
    if(!*reserved)goto done;
    blob=malloc(sizeof(*blob)+(size_t)header.size);
    if(!blob)goto done;
    blob->refs=1;
    blob->size=(size_t)header.size;
    if(!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,header.mime,-1,blob->mime,96)||
        !ReadFile(file,blob->data,(DWORD)header.size,&read,NULL)||read!=header.size||
        !digest_bytes(blob->data,read,digest)||memcmp(digest,header.digest,32)){
        blob_release(blob);
        blob=NULL;
    }
done:
    CloseHandle(file);
    return blob;
}
static Blob *load_blob(Entry *entry){
    wchar_t path[LA_WPATH],relative[LA_PATH],final[LA_WPATH];
    int converted=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,entry->path,-1,relative,LA_PATH);
    if(!converted)return NULL;
    for(wchar_t *p=relative;*p;p++)if(*p==L'/')*p=L'\\';
    if(wcslen(g.final_files)+wcslen(relative)+1>=LA_WPATH)return NULL;
    wcscpy(path,g.final_files);wcscat(path,relative);
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,NULL,OPEN_EXISTING,FILE_FLAG_SEQUENTIAL_SCAN,NULL);
    if(file==INVALID_HANDLE_VALUE)return NULL;
    LARGE_INTEGER size;DWORD final_n=GetFinalPathNameByHandleW(file,final,LA_WPATH,FILE_NAME_NORMALIZED);
    Blob *blob=NULL;HCRYPTPROV provider=0;HCRYPTHASH hash=0;int ok=0;
    if(!final_n||final_n>=LA_WPATH||!same_root(final)||GetFileType(file)!=FILE_TYPE_DISK||!GetFileSizeEx(file,&size)||size.QuadPart<0||(uint64_t)size.QuadPart!=entry->size||entry->size>SIZE_MAX-sizeof(*blob))goto done;
    blob=malloc(sizeof(*blob)+(size_t)entry->size);if(!blob)goto done;
    blob->refs=1;blob->size=(size_t)entry->size;
    if(!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,entry->mime,-1,blob->mime,96))goto done;
    if(!CryptAcquireContextW(&provider,NULL,NULL,PROV_RSA_AES,CRYPT_VERIFYCONTEXT)||!CryptCreateHash(provider,CALG_SHA_256,0,0,&hash))goto done;
    for(size_t at=0;at<blob->size;){
        if(InterlockedCompareExchange(&g.stopping,0,0))goto done;
        DWORD wanted=(DWORD)((blob->size-at)>65536?65536:(blob->size-at)),read=0;
        if(!ReadFile(file,blob->data+at,wanted,&read,NULL)||read!=wanted||!CryptHashData(hash,blob->data+at,read,0))goto done;at+=read;
    }
    {unsigned char digest[32];DWORD bytes=32;
        if(!CryptGetHashParam(hash,HP_HASHVAL,digest,&bytes,0)||bytes!=32||memcmp(digest,entry->digest,32))goto done;}
    ok=1;
done:
    if(hash)CryptDestroyHash(hash);if(provider)CryptReleaseContext(provider,0);CloseHandle(file);
    if(!ok){free(blob);blob=NULL;}return blob;
}
static void resume_waiters(Waiter *waiter){
    while(waiter){Waiter *next=waiter->next;waiter->callback->cont(waiter->callback,1);waiter->callback->base.release(&waiter->callback->base);free(waiter);waiter=next;}
}
static void CEF_CALLBACK capture_add(cef_base_ref_counted_t *base){
    InterlockedIncrement(&((Capture*)base)->refs);
}
static int CEF_CALLBACK capture_release(cef_base_ref_counted_t *base){
    Capture *capture=(Capture*)base;
    if(InterlockedDecrement(&capture->refs))return 0;
    AcquireSRWLockExclusive(&g.lock);
    capture->entry->capturing=0;
    g.capture_bytes-=capture->capacity;
    ReleaseSRWLockExclusive(&g.lock);
    free(capture);
    return 1;
}
static int CEF_CALLBACK capture_one(cef_base_ref_counted_t *base){
    return InterlockedCompareExchange(&((Capture*)base)->refs,0,0)==1;
}
static int CEF_CALLBACK capture_any(cef_base_ref_counted_t *base){
    return InterlockedCompareExchange(&((Capture*)base)->refs,0,0)>0;
}
static void write_learned(Capture *capture){
    static volatile LONG serial;
    wchar_t path[LA_WPATH],temp[LA_WPATH];
    LearnedHeader header={0};
    memcpy(header.magic,learned_magic,sizeof(header.magic));
    memcpy(header.mime,capture->mime,sizeof(header.mime));
    header.size=capture->size;
    if(!learned_path(capture->entry,path,header.key)||
        !digest_bytes(capture->bytes,(DWORD)capture->size,header.digest))return;
    WIN32_FILE_ATTRIBUTE_DATA previous;
    uint64_t old_size=0;
    if(GetFileAttributesExW(path,GetFileExInfoStandard,&previous)&&
        !(previous.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))){
        old_size=((uint64_t)previous.nFileSizeHigh<<32)|previous.nFileSizeLow;
    }
    uint64_t file_size=sizeof(header)+capture->size;
    uint64_t growth=file_size>old_size?file_size-old_size:0;
    AcquireSRWLockExclusive(&g.lock);
    int fits=!growth||g.disk_bytes+g.disk_reserved<=LA_DISK_LIMIT-growth;
    if(fits)g.disk_reserved+=growth;
    ReleaseSRWLockExclusive(&g.lock);
    if(!fits)return;
    swprintf(temp,LA_WPATH,L"%ls\\capture-%lu-%ld.tmp",g.learned_dir,GetCurrentProcessId(),InterlockedIncrement(&serial));
    HANDLE file=CreateFileW(temp,GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    int stored=0;
    if(file!=INVALID_HANDLE_VALUE){
        DWORD bytes=0;
        int written=WriteFile(file,&header,sizeof(header),&bytes,NULL)&&bytes==sizeof(header)&&
            WriteFile(file,capture->bytes,(DWORD)capture->size,&bytes,NULL)&&bytes==capture->size;
        CloseHandle(file);
        stored=written&&MoveFileExW(temp,path,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH);
        if(!stored)DeleteFileW(temp);
    }
    AcquireSRWLockExclusive(&g.lock);
    g.disk_reserved-=growth;
    if(stored){
        g.disk_bytes+=file_size;
        if(g.disk_bytes>=old_size)g.disk_bytes-=old_size;
        g.new_files++;
        capture->entry->retry=0;
    }else if(!g.stopping)g.errors++;
    ReleaseSRWLockExclusive(&g.lock);
}
static DWORD WINAPI worker(LPVOID unused){
    (void)unused;
    for(;;){
        AcquireSRWLockExclusive(&g.lock);
        while(!g.queued&&!g.write_head&&!g.stopping)SleepConditionVariableSRW(&g.wake,&g.lock,INFINITE,0);
        if(g.write_head){
            Capture *capture=g.write_head;
            g.write_head=capture->next;
            if(!g.write_head)g.write_tail=NULL;
            ReleaseSRWLockExclusive(&g.lock);
            write_learned(capture);
            capture_release(&capture->api.base);
            continue;
        }
        if(!g.queued&&g.stopping){ReleaseSRWLockExclusive(&g.lock);return 0;}
        Entry *entry=g.queue[g.head];g.head=(g.head+1)%LA_QUEUE;g.queued--;
        int can_read=!g.stopping&&(entry->learned||reserve_space(entry->size));
        uint64_t reserved=can_read?entry->size:0;
        ReleaseSRWLockExclusive(&g.lock);
        Blob *blob=NULL;
        if(can_read)blob=entry->learned?load_learned(entry,&reserved):load_blob(entry);
        AcquireSRWLockExclusive(&g.lock);
        g.reserved-=reserved;
        if(blob){entry->blob=blob;lru_touch(entry);g.cache_bytes+=blob->size;entry->used=GetTickCount64();entry->retry=0;}
        else {entry->retry=GetTickCount64()+30000;if(!g.stopping&&!entry->learned)g.errors++;}
        entry->queued=0;g.pending--;Waiter *waiting=entry->waiters;entry->waiters=NULL;
        for(Waiter *p=waiting;p;p=p->next)g.waiter_count--;
        ReleaseSRWLockExclusive(&g.lock);
        resume_waiters(waiting);
    }
}
static cef_return_value_t CEF_CALLBACK before_load(cef_resource_request_handler_t *self,cef_browser_t *browser,cef_frame_t *frame,cef_request_t *request,cef_request_callback_t *callback){
    (void)self;int deferred=0;Entry *entry=active()?request_entry(request):NULL;
    if(entry&&callback){
        AcquireSRWLockExclusive(&g.lock);
        if(active()&&!entry->blob&&!entry->capturing&&(!entry->retry||GetTickCount64()>=entry->retry)&&g.waiter_count<LA_WAITERS&&(entry->queued||g.queued<LA_QUEUE)){
            Waiter *waiter=malloc(sizeof(*waiter));
            if(waiter){waiter->callback=callback;waiter->next=entry->waiters;entry->waiters=waiter;g.waiter_count++;deferred=1;
                if(!entry->queued){entry->queued=1;g.queue[g.tail]=entry;g.tail=(g.tail+1)%LA_QUEUE;g.queued++;g.pending++;WakeConditionVariable(&g.wake);}}
        }
        ReleaseSRWLockExclusive(&g.lock);
    }
    if(!deferred&&callback)callback->base.release(&callback->base);
    if(browser)browser->base.release(&browser->base);if(frame)frame->base.release(&frame->base);if(request)request->base.release(&request->base);
    return deferred?RV_CONTINUE_ASYNC:RV_CONTINUE;
}
static void CEF_CALLBACK response_add(cef_base_ref_counted_t *base){InterlockedIncrement(&((Response*)base)->refs);}
static int CEF_CALLBACK response_release(cef_base_ref_counted_t *base){Response *r=(Response*)base;if(!InterlockedDecrement(&r->refs)){blob_release(r->blob);free(r);return 1;}return 0;}
static int CEF_CALLBACK response_one(cef_base_ref_counted_t *base){return InterlockedCompareExchange(&((Response*)base)->refs,0,0)==1;}
static int CEF_CALLBACK response_any(cef_base_ref_counted_t *base){return InterlockedCompareExchange(&((Response*)base)->refs,0,0)>0;}
static int CEF_CALLBACK response_open(cef_resource_handler_t *self,cef_request_t *request,int *handle,cef_callback_t *callback){
    (void)self;*handle=1;if(request)request->base.release(&request->base);if(callback)callback->base.release(&callback->base);return 1;
}
static void CEF_CALLBACK response_headers(cef_resource_handler_t *self,cef_response_t *response,int64 *length,cef_string_t *redirect){
    (void)redirect;Response *r=(Response*)self;*length=(int64)r->blob->size;
    cef_string_t mime=ctext(r->blob->mime),ok=ctext(L"OK"),name=ctext(L"Cache-Control"),value=ctext(L"no-store, max-age=0");
    response->set_status(response,200);response->set_status_text(response,&ok);response->set_mime_type(response,&mime);response->set_header_by_name(response,&name,&value,1);
    name=ctext(L"Access-Control-Allow-Origin");value=ctext(L"*");response->set_header_by_name(response,&name,&value,1);response->base.release(&response->base);
}
static int CEF_CALLBACK response_read(cef_resource_handler_t *self,void *out,int wanted,int *count,cef_resource_read_callback_t *callback){
    Response *r=(Response*)self;*count=0;if(callback)callback->base.release(&callback->base);if(wanted<=0)return 0;
    AcquireSRWLockExclusive(&r->lock);size_t n=r->blob->size-r->cursor;if(n>(size_t)wanted)n=(size_t)wanted;
    if(n){memcpy(out,r->blob->data+r->cursor,n);r->cursor+=n;*count=(int)n;}
    ReleaseSRWLockExclusive(&r->lock);
    if(n){AcquireSRWLockExclusive(&g.lock);g.served+=n;ReleaseSRWLockExclusive(&g.lock);}
    return n!=0;
}
static int CEF_CALLBACK response_skip(cef_resource_handler_t *self,int64 wanted,int64 *count,cef_resource_skip_callback_t *callback){
    Response *r=(Response*)self;if(callback)callback->base.release(&callback->base);*count=0;
    AcquireSRWLockExclusive(&r->lock);int ok=wanted>=0&&(uint64_t)wanted<=r->blob->size-r->cursor;
    if(ok){r->cursor+=(size_t)wanted;*count=wanted;}else *count=-2;ReleaseSRWLockExclusive(&r->lock);return ok;
}
static void CEF_CALLBACK response_cancel(cef_resource_handler_t *self){Response *r=(Response*)self;AcquireSRWLockExclusive(&r->lock);r->cursor=r->blob->size;ReleaseSRWLockExclusive(&r->lock);}
static cef_resource_handler_t *CEF_CALLBACK get_resource(cef_resource_request_handler_t *self,cef_browser_t *browser,cef_frame_t *frame,cef_request_t *request){
    (void)self;Entry *entry=active()?request_entry(request):NULL;Response *response=NULL;
    if(entry){
        AcquireSRWLockExclusive(&g.lock);
        if(active()&&entry->blob){response=calloc(1,sizeof(*response));if(response){response->blob=entry->blob;InterlockedIncrement(&entry->blob->refs);entry->used=GetTickCount64();lru_touch(entry);g.hits++;}}
        if(!response)g.misses++;ReleaseSRWLockExclusive(&g.lock);
    }
    if(browser)browser->base.release(&browser->base);if(frame)frame->base.release(&frame->base);if(request)request->base.release(&request->base);
    if(!response)return NULL;
    response->refs=1;InitializeSRWLock(&response->lock);response->api.base.size=sizeof(response->api);
    response->api.base.add_ref=response_add;response->api.base.release=response_release;response->api.base.has_one_ref=response_one;response->api.base.has_at_least_one_ref=response_any;
    response->api.open=response_open;response->api.get_response_headers=response_headers;response->api.read=response_read;response->api.skip=response_skip;response->api.cancel=response_cancel;return &response->api;
}
static int CEF_CALLBACK capture_init(cef_response_filter_t *self){
    (void)self;
    return 1;
}
static cef_response_filter_status_t CEF_CALLBACK capture_filter(cef_response_filter_t *self,
        void *input,size_t available,size_t *consumed,void *output,size_t space,size_t *written){
    Capture *capture=(Capture*)self;
    size_t count=available<space?available:space;
    if(count){
        memcpy(output,input,count);
        if(capture->size<=capture->capacity&&count<=capture->capacity-capture->size){
            memcpy(capture->bytes+capture->size,input,count);
            capture->size+=count;
        }else capture->size=capture->capacity+1;
    }
    *consumed=count;
    *written=count;
    return count==available?RESPONSE_FILTER_DONE:RESPONSE_FILTER_NEED_MORE_DATA;
}
static int response_header(cef_response_t *response,const wchar_t *name,wchar_t *out,size_t capacity){
    cef_string_t key=ctext(name);
    cef_string_userfree_t value=response->get_header_by_name(response,&key);
    size_t count=value?value->length:0;
    if(count<capacity){
        if(count)wmemcpy(out,(const wchar_t*)value->str,count);
        out[count]=0;
    }
    if(value)g.string_free(value);
    return count<capacity;
}
static DWORD capture_size(cef_response_t *response,char mime[96]){
    wchar_t length[24],control[512],header[128];
    if(!response||response->get_status(response)!=200||
        !response_header(response,L"Content-Length",length,24)||!*length||
        !response_header(response,L"Content-Encoding",header,128)||(*header&&_wcsicmp(header,L"identity"))||
        !response_header(response,L"Set-Cookie",header,128)||*header||
        !response_header(response,L"Vary",header,128)||(*header&&_wcsicmp(header,L"Accept-Encoding"))||
        !response_header(response,L"Cache-Control",control,512))return 0;
    _wcslwr(control);
    if(wcsstr(control,L"private")||wcsstr(control,L"no-store"))return 0;
    DWORD size=0;
    for(const wchar_t *p=length;*p;p++){
        if(*p<L'0'||*p>L'9'||size>LA_LEARN_MAX/10)return 0;
        size=size*10+(*p-L'0');
    }
    if(!size||size>LA_LEARN_MAX)return 0;
    cef_string_userfree_t type=response->get_mime_type(response);
    int ok=type&&type->length>0&&type->length<96&&
        WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,(wchar_t*)type->str,(int)type->length,mime,95,NULL,NULL)>0;
    if(type)g.string_free(type);
    return ok&&static_mime(mime)?size:0;
}
static void release_load_args(cef_browser_t *browser,cef_frame_t *frame,cef_request_t *request,cef_response_t *response){
    if(browser)browser->base.release(&browser->base);
    if(frame)frame->base.release(&frame->base);
    if(request)request->base.release(&request->base);
    if(response)response->base.release(&response->base);
}
static cef_response_filter_t *CEF_CALLBACK get_filter(cef_resource_request_handler_t *self,
        cef_browser_t *browser,cef_frame_t *frame,cef_request_t *request,cef_response_t *response){
    (void)self;
    Capture *capture=NULL;
    Entry *entry=active()?request_entry(request):NULL;
    uint64_t id=entry&&entry->learned?request->get_identifier(request):0;
    char mime[96]={0};
    DWORD size=id?capture_size(response,mime):0;
    if(size){
        AcquireSRWLockExclusive(&g.lock);
        if(active()&&!entry->blob&&!entry->capturing&&g.capture_bytes+size<=LA_CAPTURE_MAX){
            capture=malloc(sizeof(*capture)+size);
            if(capture){
                memset(capture,0,sizeof(*capture));
                capture->refs=2;
                capture->request_id=id;
                capture->entry=entry;
                capture->capacity=size;
                memcpy(capture->mime,mime,sizeof(mime));
                capture->api.base.size=sizeof(capture->api);
                capture->api.base.add_ref=capture_add;
                capture->api.base.release=capture_release;
                capture->api.base.has_one_ref=capture_one;
                capture->api.base.has_at_least_one_ref=capture_any;
                capture->api.init_filter=capture_init;
                capture->api.filter=capture_filter;
                capture->next=g.captures;
                g.captures=capture;
                g.capture_bytes+=size;
                entry->capturing=1;
            }
        }
        ReleaseSRWLockExclusive(&g.lock);
    }
    release_load_args(browser,frame,request,response);
    return capture?&capture->api:NULL;
}
static void CEF_CALLBACK load_complete(cef_resource_request_handler_t *self,
        cef_browser_t *browser,cef_frame_t *frame,cef_request_t *request,cef_response_t *response,
        cef_urlrequest_status_t status,int64 received){
    (void)self;
    (void)received;
    uint64_t id=request?request->get_identifier(request):0;
    AcquireSRWLockExclusive(&g.lock);
    Capture **link=&g.captures;
    while(*link&&(*link)->request_id!=id)link=&(*link)->next;
    Capture *capture=*link;
    if(capture){
        *link=capture->next;
        if(active()&&status==UR_SUCCESS&&capture->size==capture->capacity){
            capture->next=NULL;
            if(g.write_tail)g.write_tail->next=capture;
            else g.write_head=capture;
            g.write_tail=capture;
            capture=NULL;
            WakeConditionVariable(&g.wake);
        }
    }
    ReleaseSRWLockExclusive(&g.lock);
    if(capture)capture_release(&capture->api.base);
    release_load_args(browser,frame,request,response);
}
static void CEF_CALLBACK static_add(cef_base_ref_counted_t *base){(void)base;}
static int CEF_CALLBACK static_release(cef_base_ref_counted_t *base){(void)base;return 0;}
static int CEF_CALLBACK static_one(cef_base_ref_counted_t *base){(void)base;return 1;}
cef_resource_request_handler_t *fl_local_assets_request(cef_request_t *request,int navigation,int download){
    char path[LA_PATH];
    if(!active())return NULL;
    if(navigation||download||!request_eligible(request,path)){counter(&g.bypassed);return NULL;}
    Entry *entry=lookup(path);
    if(!entry&&learnable(request,path))entry=learned_entry(path,1);
    if(!entry||entry->size>g.budget){counter(&g.misses);return NULL;}
    return &g.handler;
}
static int absolute_path(const wchar_t *base,const wchar_t *input,wchar_t *out,size_t capacity){
    wchar_t joined[LA_WPATH];if(!input||!*input)return 0;
    int absolute=(wcslen(input)>2&&input[1]==L':')||(input[0]==L'\\'&&input[1]==L'\\');
    if(absolute){if(wcslen(input)>=LA_WPATH)return 0;wcscpy(joined,input);}
    else {if(wcslen(base)+wcslen(input)+2>=LA_WPATH)return 0;swprintf(joined,LA_WPATH,L"%ls\\%ls",base,input);}
    DWORD n=GetFullPathNameW(joined,(DWORD)capacity,out,NULL);if(!n||n>=capacity)return 0;
    while(n>3&&(out[n-1]==L'\\'||out[n-1]==L'/'))out[--n]=0;return 1;
}
static int read_setting(const wchar_t *ini,const wchar_t *key,const wchar_t *env,const wchar_t *fallback,wchar_t *out,DWORD capacity){
    DWORD n=env?GetEnvironmentVariableW(env,out,capacity):0;
    if(n){if(n>=capacity)return 0;return 1;}
    n=GetPrivateProfileStringW(L"LocalAssets",key,fallback,out,capacity,ini);return n<capacity-1;
}
static int read_index(void){
    FILE *file=_wfopen(g.index,L"rb");if(!file)return 0;
    int ok=0;if(_fseeki64(file,0,SEEK_END))goto done;__int64 bytes=_ftelli64(file);
    if(bytes<11||bytes>LA_INDEX_MAX||_fseeki64(file,0,SEEK_SET))goto done;
    g.text=malloc((size_t)bytes+1);if(!g.text)goto done;
    if(fread(g.text,1,(size_t)bytes,file)!=(size_t)bytes||memchr(g.text,0,(size_t)bytes)||g.text[bytes-1]!='\n')goto done;
    g.text[bytes]=0;char *line=g.text,*newline=strchr(line,'\n');if(!newline)goto done;*newline=0;
    if(strncmp(line,"FLASSET1\t",9))goto done;
    for(char *p=line+9;*p;p++)if(*p<'0'||*p>'9')goto done;
    char *end;errno=0;unsigned long declared=strtoul(line+9,&end,10);
    if(errno||end==line+9||*end||declared>LA_ROWS_MAX)goto done;
    g.entries=calloc(declared?declared:1,sizeof(Entry));if(!g.entries)goto done;
    line=newline+1;
    for(size_t i=0;i<declared;i++){
        newline=strchr(line,'\n');if(!newline)goto done;*newline=0;
        char *size=strchr(line,'\t');if(!size)goto done;*size++=0;
        char *sha=strchr(size,'\t');if(!sha)goto done;*sha++=0;
        char *mime=strchr(sha,'\t');if(!mime)goto done;*mime++=0;
        char *slash=strchr(mime,'/');
        if(!valid_path(line)||(i&&strcmp(g.entries[i-1].path,line)>=0)||strlen(sha)!=64||strlen(mime)>=96||!slash||slash==mime||!slash[1]||strchr(slash+1,'/'))goto done;
        for(const char *p=mime;*p;p++)if(!((*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9')||strchr("/.-+",*p)))goto done;
        for(const char *p=size;*p;p++)if(*p<'0'||*p>'9')goto done;
        errno=0;unsigned long long actual=strtoull(size,&end,10);if(errno||end==size||*end)goto done;
        Entry *entry=&g.entries[i];entry->path=line;entry->mime=mime;entry->size=actual;
        for(int b=0;b<32;b++){int a=hex((unsigned char)sha[b*2]),c=hex((unsigned char)sha[b*2+1]);if(a<0||c<0)goto done;entry->digest[b]=(unsigned char)((a<<4)|c);}
        line=newline+1;
    }
    if(*line)goto done;g.count=declared;ok=1;
done:
    fclose(file);if(!ok){free(g.entries);g.entries=NULL;free(g.text);g.text=NULL;g.count=0;}return ok;
}
static int open_archive(void){
    HANDLE directory=CreateFileW(g.files,FILE_READ_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
        NULL,OPEN_EXISTING,FILE_FLAG_BACKUP_SEMANTICS,NULL);
    if(directory==INVALID_HANDLE_VALUE)return 0;
    DWORD n=GetFinalPathNameByHandleW(directory,g.final_files,LA_WPATH,FILE_NAME_NORMALIZED);
    CloseHandle(directory);
    if(!n||n>=LA_WPATH)return 0;
    while(n>3&&g.final_files[n-1]==L'\\')g.final_files[--n]=0;
    return read_index();
}
static int open_learned(void){
    wchar_t cache[LA_WPATH],pattern[LA_WPATH];
    if(!absolute_path(g.archive,L"FlashLiteCache",cache,LA_WPATH)||
        (!CreateDirectoryW(cache,NULL)&&GetLastError()!=ERROR_ALREADY_EXISTS))return 0;
    HANDLE directory=CreateFileW(cache,FILE_READ_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
        NULL,OPEN_EXISTING,FILE_FLAG_BACKUP_SEMANTICS|FILE_FLAG_OPEN_REPARSE_POINT,NULL);
    if(directory==INVALID_HANDLE_VALUE)return 0;
    BY_HANDLE_FILE_INFORMATION info;
    DWORD n=GetFinalPathNameByHandleW(directory,g.learned_dir,LA_WPATH,FILE_NAME_NORMALIZED);
    int ok=n&&n+80<LA_WPATH&&GetFileInformationByHandle(directory,&info)&&
        (info.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY)&&!(info.dwFileAttributes&FILE_ATTRIBUTE_REPARSE_POINT);
    CloseHandle(directory);
    if(!ok)return 0;
    swprintf(pattern,LA_WPATH,L"%ls\\*.flasset",g.learned_dir);
    WIN32_FIND_DATAW found;
    HANDLE search=FindFirstFileW(pattern,&found);
    if(search!=INVALID_HANDLE_VALUE){
        do{
            if(!(found.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))&&wcslen(found.cFileName)==72)
                g.disk_bytes+=((uint64_t)found.nFileSizeHigh<<32)|found.nFileSizeLow;
        }while(FindNextFileW(search,&found));
        FindClose(search);
    }
    return 1;
}
void fl_local_assets_init(const wchar_t *app_dir,const wchar_t *data_root,void (*free_string)(cef_string_userfree_t),int isolated_test){
    if(g.initialized)return;g.initialized=1;g.string_free=free_string;g.isolated=isolated_test;
    wchar_t ini[LA_WPATH],value[LA_PATH],index[LA_PATH],enabled[32];
    wcscpy(g.status,L"Not configured");
    if(!app_dir||!data_root||wcslen(app_dir)+20>=LA_WPATH||wcslen(data_root)+24>=LA_WPATH)return;
    swprintf(ini,LA_WPATH,L"%ls\\FlashLite.ini",app_dir);swprintf(g.log,LA_WPATH,L"%ls\\local-assets.log",data_root);
    UINT mib=GetPrivateProfileIntW(L"LocalAssets",L"CacheMiB",128,ini);if(mib<16)mib=16;if(mib>512)mib=512;g.budget=(uint64_t)mib*1024*1024;
    if(!read_setting(ini,L"Enabled",L"FLASHLITE_LOCAL_ASSETS_ENABLED",L"0",enabled,32)||!read_setting(ini,L"ArchiveDirectory",L"FLASHLITE_LOCAL_ASSETS_ROOT",L"",value,LA_PATH)||!read_setting(ini,L"IndexFile",L"FLASHLITE_LOCAL_ASSETS_INDEX",L"local-assets-v1.tsv",index,LA_PATH))goto failed;
    if(!*value)return;
    if(!absolute_path(app_dir,value,g.archive,LA_PATH))goto failed;
    int archive_ready=absolute_path(g.archive,L"files",g.files,LA_WPATH)&&
        absolute_path(g.archive,index,g.index,LA_WPATH)&&open_archive();
    wchar_t learn_test[8];
    if(!isolated_test||(GetEnvironmentVariableW(L"FLASHLITE_LOCAL_ASSETS_LEARN",learn_test,8)==1&&learn_test[0]==L'1'))
        g.learn_ready=open_learned();
    if(!archive_ready&&!g.learn_ready)goto failed;
    g.handler.base.size=sizeof(g.handler);g.handler.base.add_ref=static_add;g.handler.base.release=static_release;
    g.handler.base.has_one_ref=static_one;g.handler.base.has_at_least_one_ref=static_one;g.handler.on_before_resource_load=before_load;g.handler.get_resource_handler=get_resource;
    if(g.learn_ready){g.handler.get_resource_response_filter=get_filter;g.handler.on_resource_load_complete=load_complete;}
    for(unsigned i=0;i<LA_WORKERS;i++){
        g.workers[i]=CreateThread(NULL,0,worker,NULL,0,NULL);
        if(!g.workers[i]){fl_local_assets_stop();goto failed;}g.worker_count++;
    }
    g.ready=1;InterlockedExchange(&g.enabled,!wcscmp(enabled,L"1"));wcscpy(g.status,g.enabled?L"Ready":L"Ready (disabled)");return;
failed:
    g.errors++;g.ready=0;InterlockedExchange(&g.enabled,0);wcscpy(g.status,L"Asset directory unavailable");
}
int fl_local_assets_set_enabled(int enabled){
    AcquireSRWLockExclusive(&g.lock);
    int ok=!enabled||(g.ready&&!g.stopping);if(ok){
        InterlockedExchange(&g.enabled,!!enabled);if(g.ready)wcscpy(g.status,enabled?L"Ready":L"Ready (disabled)");
    }
    ReleaseSRWLockExclusive(&g.lock);return ok;
}
void fl_local_assets_stats(FLLocalAssetStats *out){
    if(!out)return;memset(out,0,sizeof(*out));AcquireSRWLockShared(&g.lock);
    out->enabled=!!g.enabled;out->index_ready=g.ready;out->index_count=g.count;out->hits=g.hits;out->misses=g.misses;out->errors=g.errors;out->bypassed=g.bypassed;out->bytes_served=g.served;out->cache_bytes=g.cache_bytes;out->pending=g.pending;
    out->learn_ready=g.learn_ready;out->disk_bytes=g.disk_bytes;out->new_files=g.new_files;
    wcsncpy(out->status,g.status,191);wcsncpy(out->archive_dir,g.archive,1023);ReleaseSRWLockShared(&g.lock);
}
void fl_local_assets_summary(wchar_t *out,size_t capacity){
    if(!out||!capacity)return;FLLocalAssetStats s;fl_local_assets_stats(&s);
    _snwprintf(out,capacity-1,L"Local assets: %ls | %I64u entries | hits %I64u, misses %I64u, errors %I64u | %.1f MiB cached | %u pending",s.enabled?L"ON":L"OFF",(unsigned long long)s.index_count,(unsigned long long)s.hits,(unsigned long long)s.misses,(unsigned long long)s.errors,(double)s.cache_bytes/1048576.0,s.pending);out[capacity-1]=0;
}
void fl_local_assets_flush_log(void){
    if(!*g.log)return;FLLocalAssetStats s;fl_local_assets_stats(&s);ULONGLONG now=GetTickCount64();
    AcquireSRWLockExclusive(&g.lock);
    int write=!g.last_log||(now-g.last_log>=10000&&(s.hits!=g.last_hits||s.errors!=g.last_errors||
        s.misses!=g.last_misses||s.bytes_served!=g.last_served||s.bypassed!=g.last_bypassed||
        s.enabled!=g.last_enabled||s.new_files!=g.last_new_files));
    if(write){
        g.last_log=now;g.last_hits=s.hits;g.last_errors=s.errors;g.last_misses=s.misses;
        g.last_served=s.bytes_served;g.last_bypassed=s.bypassed;g.last_enabled=s.enabled;
        g.last_new_files=s.new_files;
    }
    ReleaseSRWLockExclusive(&g.lock);if(!write)return;
    FILE *file=_wfopen(g.log,L"ab");if(!file)return;
    char archive[4096]="",status[768]="";WideCharToMultiByte(CP_UTF8,0,s.archive_dir,-1,archive,sizeof(archive),NULL,NULL);WideCharToMultiByte(CP_UTF8,0,s.status,-1,status,sizeof(status),NULL,NULL);
    fprintf(file,"tick=%I64u enabled=%d entries=%I64u hits=%I64u misses=%I64u errors=%I64u bypassed=%I64u served=%I64u cache=%I64u disk=%I64u new_files=%I64u pending=%u status=%s archive=%s\n",
        (unsigned long long)now,s.enabled,(unsigned long long)s.index_count,(unsigned long long)s.hits,
        (unsigned long long)s.misses,(unsigned long long)s.errors,(unsigned long long)s.bypassed,
        (unsigned long long)s.bytes_served,(unsigned long long)s.cache_bytes,(unsigned long long)s.disk_bytes,
        (unsigned long long)s.new_files,s.pending,status,archive);
    fclose(file);
}
void fl_local_assets_stop(void){
    AcquireSRWLockExclusive(&g.lock);InterlockedExchange(&g.enabled,0);InterlockedExchange(&g.stopping,1);WakeAllConditionVariable(&g.wake);ReleaseSRWLockExclusive(&g.lock);
    for(unsigned i=0;i<g.worker_count;i++)CancelSynchronousIo(g.workers[i]);
    for(unsigned i=0;i<g.worker_count;i++){WaitForSingleObject(g.workers[i],INFINITE);CloseHandle(g.workers[i]);g.workers[i]=NULL;}g.worker_count=0;
}
void fl_local_assets_clear(void){
    if(g.worker_count)fl_local_assets_stop();
    while(g.captures){
        Capture *capture=g.captures;
        g.captures=capture->next;
        capture_release(&capture->api.base);
    }
    for(size_t i=0;i<LA_LEARN_BUCKETS;i++){
        Learned *node=g.learned[i];
        while(node){
            Learned *next=node->next;
            blob_release(node->entry.blob);
            free(node);
            node=next;
        }
    }
    for(size_t i=0;i<g.count;i++)blob_release(g.entries[i].blob);
    free(g.entries);free(g.text);memset(&g,0,sizeof(g));InitializeSRWLock(&g.lock);InitializeConditionVariable(&g.wake);
}
