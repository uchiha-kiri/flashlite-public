#ifndef FLASHLITE_TELEMETRY_READER_H
#define FLASHLITE_TELEMETRY_READER_H
#include <stddef.h>
typedef struct FLTelemetryReader FLTelemetryReader;
enum {FL_TLM_COLLECT=1,FL_TLM_MEM_USED,FL_TLM_MEM_TOTAL,FL_TLM_RESPONSE_OK,FL_TLM_RESPONSE_ERROR};
typedef void (*FLTelemetryEvent)(void *context,int event,double value);
FLTelemetryReader *fl_tlm_create(void);
void fl_tlm_destroy(FLTelemetryReader *reader);
/* Bounded streaming decoder. Only allowlisted numeric metadata leaves it.
   Returns zero on unsupported/malformed/oversized input; never resynchronizes
   by scanning raw bytes, which could misidentify text as a GC event. */
int fl_tlm_feed(FLTelemetryReader *reader,const void *data,size_t length,FLTelemetryEvent callback,void *context);
#endif
