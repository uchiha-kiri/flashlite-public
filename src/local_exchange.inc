/* Only called for new exchange UI versions, never for game actions. A private
   anonymous section is the sole input/output. No loadable file is cached on disk. */
static SRWLOCK exchange_lock=SRWLOCK_INIT;
static FLWorldBackgroundResource exchange_cached;
static char exchange_key[65];

static int exchange_build(const wchar_t *root,const unsigned char *data,size_t length,
                          FLWorldBackgroundResource *out){
    wchar_t helper[MAX_PATH],command[MAX_PATH+80];
    if(!length||length>SWF_LIMIT||wcslen(root)+48>=MAX_PATH)return 0;
    swprintf(helper,MAX_PATH,L"%ls\\runtime\\automation\\FlashLiteAutomation.exe",root);
    SECURITY_ATTRIBUTES sa={sizeof(sa),NULL,TRUE};
    HANDLE map=CreateFileMappingW(INVALID_HANDLE_VALUE,&sa,PAGE_READWRITE,0,SWF_LIMIT+8,NULL);
    if(!map)return 0;
    unsigned char *view=MapViewOfFile(map,FILE_MAP_WRITE|FILE_MAP_READ,0,0,SWF_LIMIT+8);
    int ok=0,initialized=0;
    STARTUPINFOEXW si={0};si.StartupInfo.cb=sizeof(si);
    PROCESS_INFORMATION pi={0};
    SIZE_T bytes=0;
    if(!view)goto done;
    DWORD *header=(DWORD *)view;
    header[0]=(DWORD)length;header[1]=0;memcpy(view+8,data,length);
    InitializeProcThreadAttributeList(NULL,1,0,&bytes);
    if(!bytes||!(si.lpAttributeList=malloc(bytes)))goto done;
    if(!InitializeProcThreadAttributeList(si.lpAttributeList,1,0,&bytes))goto done;
    initialized=1;
    if(!UpdateProcThreadAttribute(si.lpAttributeList,0,PROC_THREAD_ATTRIBUTE_HANDLE_LIST,
                                  &map,sizeof(map),NULL,NULL))goto done;
    swprintf(command,ARRAYSIZE(command),L"\"%ls\" --local-exchange %llu",helper,(unsigned long long)(UINT_PTR)map);
    if(!CreateProcessW(helper,command,NULL,NULL,TRUE,CREATE_NO_WINDOW|EXTENDED_STARTUPINFO_PRESENT,
                       NULL,root,&si.StartupInfo,&pi))goto done;
    CloseHandle(pi.hThread);
    DWORD code=1;
    if(WaitForSingleObject(pi.hProcess,5500)==WAIT_OBJECT_0)GetExitCodeProcess(pi.hProcess,&code);
    else TerminateProcess(pi.hProcess,2);
    CloseHandle(pi.hProcess);
    if(code||header[1]!=1||header[0]<18||header[0]>SWF_LIMIT)goto done;
    DWORD size=header[0],declared;
    memcpy(&declared,view+12,4);
    if(memcmp(view+8,"FWS\r",4)||size!=declared)goto done;
    char digest[65];
    if(!sha256(view+8,size,digest))goto done;
    unsigned char *copy=malloc(size);
    if(!copy)goto done;
    memcpy(copy,view+8,size);
    ok=keep_blob(copy,size,digest,out);
done:
    if(initialized)DeleteProcThreadAttributeList(si.lpAttributeList);
    free(si.lpAttributeList);
    if(view)UnmapViewOfFile(view);
    CloseHandle(map);
    return ok;
}

static int exchange_local(const wchar_t *root,const unsigned char *data,size_t length,
                          const char *source,FLWorldBackgroundResource *out){
    int ok=0;
    AcquireSRWLockExclusive(&exchange_lock);
    if(exchange_cached.data&&!strcmp(exchange_key,source)){
        *out=exchange_cached;ok=1;
    }else if(data&&exchange_build(root,data,length,out)){
        exchange_cached=*out;memcpy(exchange_key,source,65);ok=1;
    }
    ReleaseSRWLockExclusive(&exchange_lock);
    return ok;
}
