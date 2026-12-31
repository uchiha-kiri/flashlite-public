/* Integration probe for the real, packaged helper. Use official offline resources. */
#include "../src/native_compat.c"
#include <assert.h>

int wmain(int argc, wchar_t **argv){
    assert(argc==4);
    FILE *f=_wfopen(argv[2],L"rb");
    assert(f);
    unsigned char *data=malloc(SWF_LIMIT);
    assert(data);
    size_t len=fread(data,1,SWF_LIMIT,f);fclose(f);
    char source[65],output[65];
    assert(sha256(data,len,source));
    FLWorldBackgroundResource a={0},b={0};
    ULONGLONG start=GetTickCount64();
    assert(exchange_local(argv[1],data,len,source,&a));
    printf("cold %llu ms\n",GetTickCount64()-start);
    assert(a.data && sha256(a.data,a.size,output));
    printf("result %s\n",output);
    char expected[65];assert(wcstombs(expected,argv[3],65)==64);
    assert(!strcmp(output,expected));
    assert(exchange_local(argv[1],NULL,0,source,&b) && b.data==a.data);
    assert(!exchange_local(argv[1],data,64,"broken",&b));
    assert(exchange_local(argv[1],NULL,0,source,&b) && b.data==a.data);
    free(data);
    puts("Frozen exchange worker, shared result and invalid-input rejection OK");
    return 0;
}
