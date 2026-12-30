#include <stdio.h>
#include <wchar.h>
#include <string.h>
/* Binding includes build baseline, original source digest, variant and recipe.
   A replacement .sha256 file alone can never authorize new executable bytes. */
#include <bcrypt.h>
#include "module_trust.h"
static int trusted_pair(const BYTE *signature,const wchar_t *module,int filtered,
                        const char *source,const char *recipe,const char *actual){
    char row[512],message[640];
    int n=snprintf(row,sizeof(row),"%s.%ls%s %s %s",source,module,filtered?".filtered":"",recipe,actual);
    if(n<0||n>=(int)sizeof(row))return 0;
    if(!signature){
        for(size_t i=0;i<ARRAYSIZE(fl_shipped);i++)if(!strcmp(row,fl_shipped[i]))return 1;
        return 0;
    }
    n=snprintf(message,sizeof(message),"FlashLite/v1 %s %s reviewed",FL_UPDATE_BASE,row);
    if(n<0||n>=(int)sizeof(message))return 0;
    BYTE digest[32];
    BCRYPT_ALG_HANDLE hash=NULL,sign=NULL;BCRYPT_KEY_HANDLE key=NULL;
    BCRYPT_HASH_HANDLE ctx=NULL;
    int ok=BCryptOpenAlgorithmProvider(&hash,BCRYPT_SHA256_ALGORITHM,NULL,0)==0
        && BCryptCreateHash(hash,&ctx,NULL,0,NULL,0,0)==0
        && BCryptHashData(ctx,(PUCHAR)message,(ULONG)n,0)==0
        && BCryptFinishHash(ctx,digest,sizeof(digest),0)==0
        && BCryptOpenAlgorithmProvider(&sign,BCRYPT_ECDSA_P256_ALGORITHM,NULL,0)==0
        && BCryptImportKeyPair(sign,NULL,BCRYPT_ECCPUBLIC_BLOB,&key,(PUCHAR)fl_update_key,sizeof(fl_update_key),0)==0
        && BCryptVerifySignature(key,NULL,digest,sizeof(digest),(PUCHAR)signature,64,0)==0;
    if(key)BCryptDestroyKey(key);
    if(sign)BCryptCloseAlgorithmProvider(sign,0);
    if(ctx)BCryptDestroyHash(ctx);
    if(hash)BCryptCloseAlgorithmProvider(hash,0);
    return ok;
}
