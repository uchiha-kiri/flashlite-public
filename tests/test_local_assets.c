/* Standalone white-box test: parser boundaries, real file verification,
   async callback ownership, independent reader cursors and pinned eviction.
   Compile this translation unit alone (it includes the implementation). */
#include <assert.h>
#include <direct.h>
#include "../src/local_assets.c"

typedef struct {cef_request_t api;const wchar_t *url,*method,*range;LONG released;} TestRequest;
typedef struct {cef_request_callback_t api;HANDLE event;LONG continued,released;} TestCallback;
typedef struct {cef_response_t api;int status,released,cache,cors,encoding;wchar_t mime[96];} TestHeaders;
static cef_string_userfree_t user_string(const wchar_t *value){
    cef_string_userfree_t result=calloc(1,sizeof(*result));assert(result);result->length=wcslen(value);
    result->str=(char16*)_wcsdup(value);assert(result->str);return result;
}
static void free_string(cef_string_userfree_t value){free(value->str);free(value);}
static cef_string_userfree_t CEF_CALLBACK request_url(cef_request_t *self){return user_string(((TestRequest*)self)->url);}
static cef_string_userfree_t CEF_CALLBACK request_method(cef_request_t *self){return user_string(((TestRequest*)self)->method);}
static cef_string_userfree_t CEF_CALLBACK request_range(cef_request_t *self,const cef_string_t *name){(void)name;return user_string(((TestRequest*)self)->range);}
static int CEF_CALLBACK request_release(cef_base_ref_counted_t *base){InterlockedIncrement(&((TestRequest*)base)->released);return 0;}
static void CEF_CALLBACK continued(cef_request_callback_t *self,int allow){TestCallback *cb=(TestCallback*)self;assert(allow==1);InterlockedIncrement(&cb->continued);SetEvent(cb->event);}
static int CEF_CALLBACK callback_release(cef_base_ref_counted_t *base){TestCallback *cb=(TestCallback*)base;InterlockedIncrement(&cb->released);return 0;}
static void request_init(TestRequest *request,const wchar_t *url){
    memset(request,0,sizeof(*request));request->url=url;request->method=L"GET";request->range=L"";
    request->api.base.release=request_release;request->api.get_url=request_url;request->api.get_method=request_method;request->api.get_header_by_name=request_range;
}
static void callback_init(TestCallback *callback){
    memset(callback,0,sizeof(*callback));callback->api.base.release=callback_release;callback->api.cont=continued;callback->event=CreateEventW(NULL,TRUE,FALSE,NULL);assert(callback->event);
}
static void CEF_CALLBACK header_status(cef_response_t *self,int status){((TestHeaders*)self)->status=status;}
static void CEF_CALLBACK header_text(cef_response_t *self,const cef_string_t *value){(void)self;assert(value->length==2);}
static void CEF_CALLBACK header_mime(cef_response_t *self,const cef_string_t *value){TestHeaders *out=(TestHeaders*)self;assert(value->length<96);wmemcpy(out->mime,(wchar_t*)value->str,value->length);}
static void CEF_CALLBACK header_set(cef_response_t *self,const cef_string_t *name,const cef_string_t *value,int overwrite){
    (void)overwrite;TestHeaders *out=(TestHeaders*)self;
    if(!wcsncmp((wchar_t*)name->str,L"Cache-Control",name->length)){out->cache++;assert(!wcsncmp((wchar_t*)value->str,L"no-store",8));}
    if(!wcsncmp((wchar_t*)name->str,L"Access-Control-Allow-Origin",name->length)){out->cors++;assert(value->length==1&&value->str[0]=='*');}
    if(!wcsncmp((wchar_t*)name->str,L"Content-Encoding",name->length))out->encoding++;
}
static int CEF_CALLBACK header_release(cef_base_ref_counted_t *base){((TestHeaders*)base)->released++;return 0;}
static void test_urls(void){
    g.isolated=1;char result[LA_PATH];
    const wchar_t *valid[]={
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/a..swf",
        L"https://game.huoying.qq.com:443/NarutoBeta11.39Build302/assets/a.bin?v=1&t=2&_=3",
        L"http://res.huoying.qq.com:80/NarutoBeta11.39Build302/config/a.xml?12345",
        L"http://127.0.0.1:43210/NarutoBeta11.39Build302/assets/%E4%B8%AD%E6%96%87%20item..bin",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/flash/archives/x.pkg",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/a%252eb.bin"};
    for(size_t i=0;i<sizeof(valid)/sizeof(*valid);i++)assert(url_path(valid[i],wcslen(valid[i]),result));
    assert(strstr(result,"a%2eb.bin"));
    const wchar_t *invalid[]={
        L"https://res.huoying.qq.com.evil/NarutoBeta11.39Build302/assets/a.bin",
        L"https://res.huoying.qq.com:444/NarutoBeta11.39Build302/assets/a.bin",
        L"https://user@res.huoying.qq.com/NarutoBeta11.39Build302/assets/a.bin",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/../a.bin",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/%2e%2e/a.bin",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/a%5cb.bin",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets%2ftest/a.bin",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/a%00b.bin",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/a.bin?token=123",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/a.bin?v=1&flPuzzle=2",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/a.bin?v=1&",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/a.bin?123&456",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/a.bin?v=1&123",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/flash/player/PlayerPlugin.swf",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/flash/other.pkg",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/miniGame/MiniGameEntry.swf",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/resource.cfg",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/config/crossdomain.xml",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/NUL.txt",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/x.",
        L"https://res.huoying.qq.com/NarutoBeta11.39Build302/assets/%ff.bin"};
    for(size_t i=0;i<sizeof(invalid)/sizeof(*invalid);i++)assert(!url_path(invalid[i],wcslen(invalid[i]),result));
    g.isolated=0;assert(!url_path(valid[3],wcslen(valid[3]),result));
    assert(valid_path("/NarutoBeta11.39Build302/assets/lingshexianrui..swf"));
    assert(!valid_path("/NarutoBeta11.39Build302/assets/a:stream"));
}
static void join(wchar_t *output,const wchar_t *root,const wchar_t *tail){assert(wcslen(root)+wcslen(tail)+2<LA_WPATH);swprintf(output,LA_WPATH,L"%ls\\%ls",root,tail);}
static void mkdir_at(const wchar_t *root,const wchar_t *tail){wchar_t path[LA_WPATH];join(path,root,tail);assert(CreateDirectoryW(path,NULL)||GetLastError()==ERROR_ALREADY_EXISTS);}
static void write_bytes(const wchar_t *root,const wchar_t *tail,const void *bytes,size_t size){wchar_t path[LA_WPATH];join(path,root,tail);FILE *file=_wfopen(path,L"wb");assert(file);assert(fwrite(bytes,1,size,file)==size);fclose(file);}
static void digest_hex(const unsigned char *bytes,size_t size,char out[65]){
    HCRYPTPROV provider;HCRYPTHASH hash;BYTE sum[32];DWORD length=32;
    assert(CryptAcquireContextW(&provider,NULL,NULL,PROV_RSA_AES,CRYPT_VERIFYCONTEXT));assert(CryptCreateHash(provider,CALG_SHA_256,0,0,&hash));assert(CryptHashData(hash,bytes,(DWORD)size,0));assert(CryptGetHashParam(hash,HP_HASHVAL,sum,&length,0));
    for(int i=0;i<32;i++)sprintf(out+i*2,"%02x",sum[i]);CryptDestroyHash(hash);CryptReleaseContext(provider,0);
}
static void wait_callback(TestCallback *cb){assert(WaitForSingleObject(cb->event,5000)==WAIT_OBJECT_0);for(int i=0;i<100&&cb->released!=1;i++)Sleep(1);assert(cb->continued==1&&cb->released==1);CloseHandle(cb->event);}
int main(void){
    test_urls();
    wchar_t temp[LA_WPATH],root[LA_WPATH],index[LA_WPATH];GetTempPathW(LA_WPATH,temp);
    swprintf(root,LA_WPATH,L"%lsFlashLite assets \x4e2d\x6587 %lu-%I64u",temp,GetCurrentProcessId(),(unsigned long long)GetTickCount64());assert(CreateDirectoryW(root,NULL));
    mkdir_at(root,L"files");mkdir_at(root,L"files\\NarutoBeta11.39Build302");mkdir_at(root,L"files\\NarutoBeta11.39Build302\\assets");mkdir_at(root,L"files\\NarutoBeta11.39Build302\\assets\\test");
    const unsigned char payload[]="original-local-bytes";const size_t size=sizeof(payload)-1;char sha[65];digest_hex(payload,size,sha);
    write_bytes(root,L"files\\NarutoBeta11.39Build302\\assets\\test\\bad.bin",payload,size);
    write_bytes(root,L"files\\NarutoBeta11.39Build302\\assets\\test\\wrong-size.bin",payload,size);
    write_bytes(root,L"files\\NarutoBeta11.39Build302\\assets\\test\\\x4e2d\x6587 item..bin",payload,size);
    join(index,root,L"local-assets-v1.tsv");FILE *f=_wfopen(index,L"wb");assert(f);
    fprintf(f,"FLASSET1\t3\n/NarutoBeta11.39Build302/assets/test/bad.bin\t%u\t%064d\tapplication/octet-stream\n",(unsigned)size,0);
    fprintf(f,"/NarutoBeta11.39Build302/assets/test/wrong-size.bin\t%u\t%s\tapplication/octet-stream\n",(unsigned)size+1,sha);
    fprintf(f,"/NarutoBeta11.39Build302/assets/test/\xe4\xb8\xad\xe6\x96\x87 item..bin\t%u\t%s\tapplication/octet-stream\n",(unsigned)size,sha);fclose(f);
    SetEnvironmentVariableW(L"FLASHLITE_LOCAL_ASSETS_ROOT",root);SetEnvironmentVariableW(L"FLASHLITE_LOCAL_ASSETS_INDEX",index);SetEnvironmentVariableW(L"FLASHLITE_LOCAL_ASSETS_ENABLED",L"0");
    fl_local_assets_init(root,root,free_string,1);FLLocalAssetStats stats;fl_local_assets_stats(&stats);assert(stats.index_ready&&stats.index_count==3&&!stats.enabled);assert(fl_local_assets_set_enabled(1));
    const wchar_t *good=L"http://127.0.0.1:1234/NarutoBeta11.39Build302/assets/test/%E4%B8%AD%E6%96%87%20item..bin?v=12";
    TestRequest request;request_init(&request,good);cef_resource_request_handler_t *handler=fl_local_assets_request(&request.api,0,0);assert(handler&&request.released==0);
    request.method=L"HEAD";assert(!fl_local_assets_request(&request.api,0,0));request.method=L"GET";request.range=L"bytes=1-3";assert(!fl_local_assets_request(&request.api,0,0));request.range=L"";
    TestCallback callback;callback_init(&callback);assert(handler->on_before_resource_load(handler,NULL,NULL,&request.api,&callback.api)==RV_CONTINUE_ASYNC);wait_callback(&callback);assert(request.released==1);
    cef_resource_handler_t *a=handler->get_resource_handler(handler,NULL,NULL,&request.api),*b=handler->get_resource_handler(handler,NULL,NULL,&request.api);assert(a&&b&&a!=b);
    TestHeaders headers={0};headers.api.set_status=header_status;headers.api.set_status_text=header_text;headers.api.set_mime_type=header_mime;headers.api.set_header_by_name=header_set;headers.api.base.release=header_release;int64 length=-1;
    a->get_response_headers(a,&headers.api,&length,NULL);assert(headers.status==200&&headers.cache==1&&headers.cors==1&&!headers.encoding&&headers.released==1&&(size_t)length==size&&!wcscmp(headers.mime,L"application/octet-stream"));
    unsigned char data[64]={0};int count;assert(a->read(a,data,3,&count,NULL)&&count==3&&!memcmp(data,payload,3));assert(b->read(b,data,3,&count,NULL)&&count==3&&!memcmp(data,payload,3));
    a->cancel(a);assert(!a->read(a,data,64,&count,NULL)&&count==0);assert(b->read(b,data,64,&count,NULL)&&count==(int)size-3&&!memcmp(data,payload+3,size-3));
    assert(!b->read(b,data,64,&count,NULL));
    AcquireSRWLockExclusive(&g.lock);g.budget=size;assert(!reserve_space(1));ReleaseSRWLockExclusive(&g.lock);
    assert(a->base.release(&a->base));assert(b->base.release(&b->base));
    AcquireSRWLockExclusive(&g.lock);assert(reserve_space(1));g.reserved--;assert(!g.cache_bytes);g.budget=16u*1024u*1024u;ReleaseSRWLockExclusive(&g.lock);
    const wchar_t *bad[]={L"http://127.0.0.1:1234/NarutoBeta11.39Build302/assets/test/bad.bin",L"http://127.0.0.1:1234/NarutoBeta11.39Build302/assets/test/wrong-size.bin"};
    for(size_t i=0;i<2;i++){request_init(&request,bad[i]);handler=fl_local_assets_request(&request.api,0,0);assert(handler);callback_init(&callback);assert(handler->on_before_resource_load(handler,NULL,NULL,&request.api,&callback.api)==RV_CONTINUE_ASYNC);wait_callback(&callback);assert(!handler->get_resource_handler(handler,NULL,NULL,&request.api));}
    fl_local_assets_stats(&stats);assert(stats.hits==2&&stats.errors==2&&stats.bytes_served==size+3&&stats.pending==0&&stats.misses>=2);
    assert(fl_local_assets_set_enabled(0));request_init(&request,good);assert(!fl_local_assets_request(&request.api,0,0));assert(fl_local_assets_set_enabled(1));
    assert(same_root(g.final_files)==0);assert(!same_root(L"C:\\escape\\file.bin"));
    fl_local_assets_flush_log();fl_local_assets_stop();fl_local_assets_clear();
    f=_wfopen(index,L"wb");assert(f);fputs("FLASSET1\t1\n/NarutoBeta11.39Build302/assets/../bad.bin\t1\t0000000000000000000000000000000000000000000000000000000000000000\tapplication/octet-stream\n",f);fclose(f);
    fl_local_assets_init(root,root,free_string,1);fl_local_assets_stats(&stats);assert(!stats.index_ready&&!stats.enabled&&!fl_local_assets_set_enabled(1));fl_local_assets_stop();fl_local_assets_clear();
    puts("PASS local-assets: URL/query/method/range, UTF8 paths, index validation, async refs, SHA/size fallback, cursors, pinned LRU, stop/clear");
    return 0;
}
