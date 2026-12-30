#ifndef FLASHLITE_FRAME_METRICS_H
#define FLASHLITE_FRAME_METRICS_H
#include <stdint.h>

enum {FL_FRAME_GAP,FL_FRAME_WAIT,FL_FRAME_API,FL_FRAME_INTERVAL,FL_FRAME_PHASES};
enum {FL_FRAME_BUCKETS=20};
/* Upper bounds in real microseconds; the final bucket is unbounded. */
static const uint64_t fl_frame_limits[FL_FRAME_BUCKETS]={
    1000,2000,4000,8000,12000,16000,20000,25000,33000,50000,
    75000,100000,150000,250000,500000,1000000,2000000,5000000,10000000,UINT64_MAX};
typedef struct {uint64_t count,total_us,buckets[FL_FRAME_BUCKETS];} FLFrameHistogram;
typedef struct {FLFrameHistogram phase[FL_FRAME_PHASES];uint64_t submissions,errors;} FLFrameTotals;
typedef struct {uint64_t samples,over_50ms,over_100ms;double mean_ms,p95_upper_ms;} FLFramePhase;
static inline void fl_frame_hist_add(FLFrameHistogram *h,uint64_t us){
    h->count++;h->total_us+=us;
    for(int i=0;i<FL_FRAME_BUCKETS;i++)if(us<=fl_frame_limits[i]){h->buckets[i]++;break;}
}
static inline FLFramePhase fl_frame_hist_delta(const FLFrameHistogram *now,const FLFrameHistogram *old){
    FLFramePhase r={0};if(now->count<old->count||now->total_us<old->total_us)return r;
    r.samples=now->count-old->count;if(!r.samples)return r;
    r.mean_ms=(now->total_us-old->total_us)/(1000.0*r.samples);
    uint64_t n=0,target=r.samples-r.samples/20;int found=0;
    for(int i=0;i<FL_FRAME_BUCKETS;i++){
        if(now->buckets[i]<old->buckets[i]){FLFramePhase empty={0};return empty;}
        uint64_t d=now->buckets[i]-old->buckets[i];n+=d;
        if(i>=10)r.over_50ms+=d;if(i>=12)r.over_100ms+=d;
        if(!found&&n>=target){r.p95_upper_ms=i==FL_FRAME_BUCKETS-1?-1:fl_frame_limits[i]/1000.0;found=1;}
    }return r;
}
#endif
