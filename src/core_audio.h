#ifndef FLASHLITE_CORE_AUDIO_H
#define FLASHLITE_CORE_AUDIO_H
#include <windows.h>
#include <objbase.h>
/* Minimal, ABI-ordered Windows Core Audio interfaces for the old MinGW SDK.
   Signatures/order checked against Microsoft's audiopolicy.h/mmdeviceapi.h.
   Unused methods retain their vtable slots; they are never called. */
#define FL_COM_BASE HRESULT (WINAPI *query)(void*,REFIID,void**); ULONG (WINAPI *addref)(void*); ULONG (WINAPI *release)(void*)
typedef void (WINAPI *FLUnused)(void);
typedef struct {FL_COM_BASE;HRESULT(WINAPI *endpoints)(void*,int,DWORD,void**);} FLEnumeratorV;
typedef struct {FL_COM_BASE;HRESULT(WINAPI *count)(void*,UINT*);HRESULT(WINAPI *item)(void*,UINT,void**);} FLDevicesV;
typedef struct {FL_COM_BASE;HRESULT(WINAPI *activate)(void*,REFIID,DWORD,void*,void**);} FLDeviceV;
typedef struct {FL_COM_BASE;FLUnused unused[2];HRESULT(WINAPI *sessions)(void*,void**);} FLManagerV;
typedef struct {FL_COM_BASE;HRESULT(WINAPI *count)(void*,int*);HRESULT(WINAPI *item)(void*,int,void**);} FLSessionsV;
typedef struct {FL_COM_BASE;FLUnused unused[11];HRESULT(WINAPI *pid)(void*,DWORD*);} FLSessionV;
typedef struct {FL_COM_BASE;HRESULT(WINAPI *set_volume)(void*,float,const GUID*);HRESULT(WINAPI *get_volume)(void*,float*);HRESULT(WINAPI *set_mute)(void*,BOOL,const GUID*);HRESULT(WINAPI *get_mute)(void*,BOOL*);} FLVolumeV;
typedef struct {const FLEnumeratorV *v;} FLEnumerator;
typedef struct {const FLDevicesV *v;} FLDevices;
typedef struct {const FLDeviceV *v;} FLDevice;
typedef struct {const FLManagerV *v;} FLManager;
typedef struct {const FLSessionsV *v;} FLSessions;
typedef struct {const FLSessionV *v;} FLSession;
typedef struct {const FLVolumeV *v;} FLVolume;
static const GUID FL_CLSID_DEVICE={0xbcde0395,0xe52f,0x467c,{0x8e,0x3d,0xc4,0x57,0x92,0x91,0x69,0x2e}};
static const GUID FL_IID_ENUMERATOR={0xa95664d2,0x9614,0x4f35,{0xa7,0x46,0xde,0x8d,0xb6,0x36,0x17,0xe6}};
static const GUID FL_IID_MANAGER={0x77aa99a0,0x1bd6,0x484f,{0x8b,0xc7,0x2c,0x65,0x4c,0x9a,0x9b,0x6f}};
static const GUID FL_IID_SESSION={0xbfb7ff88,0x7239,0x4fc9,{0x8f,0xa2,0x07,0xc9,0x50,0xbe,0x9c,0x6d}};
static const GUID FL_IID_VOLUME={0x87ce5498,0x68d6,0x44e5,{0x92,0x15,0x6d,0xa4,0x7e,0xf8,0x83,0xd8}};
typedef void (*FLAudioVisitor)(DWORD pid,FLVolume *volume,void *context);
HRESULT fl_audio_sessions(FLAudioVisitor visit,void *context);
int fl_audio_apply(DWORD root,DWORD active_account,int percent,int muted);
#endif
