#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>
#include <assert.h>
#include "../src/task_board.h"
int main(void){
 CreateDirectoryW(L"build\\task-board-fixture",NULL);CreateDirectoryW(L"build\\task-board-fixture\\automation",NULL);
 const char payload[]="{\"rows\":[{\"message\":\"');evil();//\\\\hello\"}]}";
 HANDLE f=CreateFileW(L"build\\task-board-fixture\\automation\\task-board.json",GENERIC_WRITE,0,NULL,CREATE_ALWAYS,0,NULL);assert(f!=INVALID_HANDLE_VALUE);DWORD n=0;WriteFile(f,payload,sizeof(payload)-1,&n,NULL);CloseHandle(f);
 wchar_t *s=fl_task_board_script(L"build\\task-board-fixture",2,L"[]");assert(s&&wcsstr(s,L"__flashliteTaskBoardV1"));
 assert(!wcsstr(s,L"');evil")&&wcsstr(s,L"\\u0027);evil();//\\u005c\\u005chello"));free(s);
 const wchar_t raw[]=L"A\x706b\x5f71'\\\r\n<\x2028\x2029\xd83d\xde00";
 const wchar_t expected[]=L"A\x706b\x5f71\\u0027\\u005c\\u000d\\u000a\\u003c\\u2028\\u2029\\ud83d\\ude00";
 wchar_t encoded[80]={0};
 assert(fl_board_string(NULL,raw,wcslen(raw))==wcslen(expected));
 assert(fl_board_string(encoded,raw,wcslen(raw))==wcslen(expected)&&!wcscmp(encoded,expected));
 s=fl_task_board_script(L"build\\missing-task-board-fixture",0,L"[]");assert(s&&wcsstr(s,L"JSON.parse('null')"));free(s);
 const wchar_t *root=L"build\\task-board-fixture",*receipt=L"build\\task-board-fixture\\automation\\activity-hub-cycle.json";
 DeleteFileW(L"build\\task-board-fixture\\automation\\completion-reset.json");
 DeleteFileW(receipt);
 unsigned today=fl_hub_day(),day=0,mask=0;
 fl_hub_receipt(root,today-1,31,0);assert(GetFileAttributesW(receipt)==INVALID_FILE_ATTRIBUTES);
 fl_hub_receipt(root,today,8,0);fl_hub_receipt(root,today,16|(1u<<21)|(7u<<24),0);fl_hub_receipt(root,today,8,0);
 char body[80]={0};f=CreateFileW(receipt,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);
 assert(f!=INVALID_HANDLE_VALUE && ReadFile(f,body,sizeof(body)-1,&n,NULL));CloseHandle(f);
 assert(sscanf(body,"{\"day\":%u,\"mask\":%u}",&day,&mask)==2&&day==today&&mask==(24|(1u<<21)|(7u<<24)));
 const wchar_t *snapshot=L"build\\task-board-fixture\\automation\\game-observation.json";
 DeleteFileW(snapshot);
 fl_daily_observation(root,today,100,2048u|4u,0);
 fl_daily_observation(root,today,100,8u,0);
 fl_daily_observation(root,today,101,16u,0);
 fl_daily_observation(root,today,100,4096u,0);
 f=CreateFileW(snapshot,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);
 assert(f!=INVALID_HANDLE_VALUE && ReadFile(f,body,sizeof(body)-1,&n,NULL));CloseHandle(f);body[n]=0;
 unsigned tick;
 assert(sscanf(body,"{\"day\":%u,\"tick\":%u,\"mask\":%u}",&day,&tick,&mask)==3&&day==today&&tick==101&&mask==(4u|8u|16u));
 const wchar_t *reset_path=L"build\\task-board-fixture\\automation\\completion-reset.json";
 f=CreateFileW(reset_path,GENERIC_WRITE,0,NULL,CREATE_ALWAYS,0,NULL);assert(f!=INVALID_HANDLE_VALUE);
 const char reset_json[]="{\"after\": 102}";WriteFile(f,reset_json,sizeof(reset_json)-1,&n,NULL);CloseHandle(f);
 assert(fl_completion_reset(root)==102);
 fl_hub_receipt(root,today,2,102);fl_hub_receipt(root,today,4,0);
 f=CreateFileW(receipt,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);assert(ReadFile(f,body,sizeof(body)-1,&n,NULL));CloseHandle(f);body[n]=0;
 unsigned generation=0;assert(sscanf(body,"{\"day\":%u,\"mask\":%u,\"reset\":%u}",&day,&mask,&generation)==3&&mask==2&&generation==102);
 fl_daily_observation(root,today,103,256,102);fl_daily_observation(root,today,104,4,0);
 f=CreateFileW(snapshot,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);assert(ReadFile(f,body,sizeof(body)-1,&n,NULL));CloseHandle(f);body[n]=0;
 assert(sscanf(body,"{\"day\":%u,\"tick\":%u,\"mask\":%u,\"reset\":%u}",&day,&tick,&mask,&generation)==4&&mask==256&&generation==102);
 puts("task-board encoding and per-cycle progress snapshots passed");return 0;
}
