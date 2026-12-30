#ifndef FLASHLITE_NATIVE_GATES_H
#define FLASHLITE_NATIVE_GATES_H
#include "world_background.h"
/* Requires the shared resource handler's trusted-host validation. */
int fl_native_gates_resource(const wchar_t *url,FLWorldBackgroundResource *result);
int fl_broadcast_resource(const wchar_t *url,FLWorldBackgroundResource *result);
#endif
