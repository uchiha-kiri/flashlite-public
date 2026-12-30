#include "../../src/shell.c"
const size_t blur_debug_offsets[]={sizeof(AccountSlot),offsetof(AccountSlot,view),offsetof(AccountSlot,state),offsetof(AccountSlot,ready),offsetof(AccountSlot,status)+offsetof(FLShellStatus,flash),offsetof(AccountSlot,status)+offsetof(FLShellStatus,url)};
