"""Windows CNG ECDSA P-256 verification; no private keys in the helper."""
import ctypes as c
import hashlib
from module_trust import PUBLIC,BASELINE

def verify(payload,sig):
    if len(sig)!=64: return False
    api=c.WinDLL('bcrypt.dll',winmode=0x800)
    alg=c.c_void_p()
    key=c.c_void_p()
    digest=hashlib.sha256(payload).digest()
    if api.BCryptOpenAlgorithmProvider(c.byref(alg),'ECDSA_P256',None,0):return False
    try:
        if api.BCryptImportKeyPair(alg,None,'ECCPUBLICBLOB',c.byref(key),PUBLIC,len(PUBLIC),0):return False
        return api.BCryptVerifySignature(key,None,digest,len(digest),sig,len(sig),0)==0
    finally:
        if key:api.BCryptDestroyKey(key)
        api.BCryptCloseAlgorithmProvider(alg,0)

def pair_message(stem,recipe,digest):
    return f'FlashLite/v1 {BASELINE} {stem} {recipe} {digest} reviewed'.encode('ascii')
