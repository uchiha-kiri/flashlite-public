#include "telemetry_reader.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

/* Independent AMF3 decoder. Reference strings retain tokens, never URLs,
   trace text or credentials. Objects are counted without retaining contents.
   Limits bound both host memory and parser work for an opt-in connection. */
#define BUFFER_LIMIT (256*1024)
#define STRING_LIMIT 65536
#define TRAIT_LIMIT 256
#define FIELD_LIMIT 32
#define DEPTH_LIMIT 24
#define WORK_LIMIT 65536
enum {T_OTHER,T_EMPTY,T_RESPONSE,T_VALUE,T_SPAN,T_SPANVALUE,T_NAME,T_VALUE_KEY,
      T_ID,T_ERROR,T_COLLECT,T_USED,T_TOTAL};
typedef struct {unsigned short name,fields[FIELD_LIMIT];unsigned count,dynamic;} Trait;
typedef struct {int kind,token;double number;} Value;
typedef struct {int kind;double number;} Event;
struct FLTelemetryReader {
    unsigned char buffer[BUFFER_LIMIT];size_t used,pos;
    unsigned short strings[STRING_LIMIT];Trait traits[TRAIT_LIMIT];
    unsigned string_count,trait_count;uint32_t object_count;
    int error;unsigned work,event_count;Event events[32];
};
FLTelemetryReader *fl_tlm_create(void){return calloc(1,sizeof(FLTelemetryReader));}
void fl_tlm_destroy(FLTelemetryReader *r){if(r){memset(r,0,sizeof(*r));free(r);}}
static unsigned token(const unsigned char *s,size_t n){
    static const char *names[]={"","",".response",".value",".span",".spanValue","name","value","id","error",".gc.Collect",".mem.used",".mem.total"};
    if(!n)return T_EMPTY;
    for(unsigned i=2;i<sizeof(names)/sizeof(*names);i++)if(strlen(names[i])==n&&!memcmp(s,names[i],n))return i;
    return T_OTHER;
}
static unsigned byte(FLTelemetryReader *r){
    if(r->error)return 0;if(r->pos==r->used){r->error=1;return 0;}return r->buffer[r->pos++];
}
static uint32_t u29(FLTelemetryReader *r){
    uint32_t n=0;for(int i=0;i<3;i++){unsigned b=byte(r);n=(n<<7)|(b&127);if(!(b&128))return n;}
    return (n<<8)|byte(r);
}
static int skip(FLTelemetryReader *r,size_t n){
    if(n>BUFFER_LIMIT){r->error=2;return 0;}if(r->error)return 0;
    if(n>r->used-r->pos){r->error=1;return 0;}r->pos+=n;return 1;
}
static unsigned string(FLTelemetryReader *r){
    unsigned h=u29(r);if(r->error)return T_OTHER;
    if(!(h&1)){if((h>>1)>=r->string_count){r->error=2;return T_OTHER;}return r->strings[h>>1];}
    size_t n=h>>1,start=r->pos;if(!skip(r,n))return T_OTHER;
    unsigned t=token(r->buffer+start,n);if(!n)return t;
    if(r->string_count==STRING_LIMIT){r->error=2;return T_OTHER;}
    r->strings[r->string_count++]=(unsigned short)t;return t;
}
static double number(FLTelemetryReader *r){
    uint64_t bits=0;for(int i=0;i<8;i++)bits=(bits<<8)|byte(r);
    double d;memcpy(&d,&bits,sizeof(d));return d;
}
static void emit(FLTelemetryReader *r,int kind,double n){
    if(r->event_count==32){r->error=2;return;}
    r->events[r->event_count++]=(Event){kind,n};
}
static Value value(FLTelemetryReader *r,unsigned depth);
static void field(unsigned name,Value v,Value *metric,Value *amount,Value *id,Value *error){
    if(name==T_NAME)*metric=v;else if(name==T_VALUE_KEY)*amount=v;else if(name==T_ID)*id=v;else if(name==T_ERROR)*error=v;
}
static Value value(FLTelemetryReader *r,unsigned depth){
    Value v={0},ignored={0};
    if(r->error)return v;if(depth>DEPTH_LIMIT||++r->work>WORK_LIMIT){r->error=2;return v;}
    unsigned type=byte(r);v.kind=(int)type;
    if(type<=3){v.number=type==3;return v;}
    if(type==4){uint32_t n=u29(r);v.number=(n&0x10000000)?(double)(int32_t)(n|0xe0000000):(double)n;return v;}
    if(type==5){v.number=number(r);return v;}
    if(type==6){v.token=string(r);return v;}
    if(type<7||type>17){r->error=2;return v;}
    unsigned h=u29(r);if(r->error)return v;
    if(!(h&1)){if((h>>1)>=r->object_count)r->error=2;return v;}
    if(r->object_count==UINT32_MAX){r->error=2;return v;}r->object_count++;
    if(type==7||type==11||type==12){skip(r,h>>1);return v;}
    if(type==8){skip(r,8);return v;}
    if(type==9){
        unsigned key;while(!r->error&&(key=string(r))!=T_EMPTY){(void)key;value(r,depth+1);}
        for(unsigned i=0;i<(h>>1)&&!r->error;i++)value(r,depth+1);return v;
    }
    if(type==10){
        Trait t={0};
        if((h&3)==1){if((h>>2)>=r->trait_count){r->error=2;return v;}t=r->traits[h>>2];}
        else {
            if(h&4){r->error=2;return v;} /* externalizable needs a class-specific protocol */
            t.count=h>>4;t.dynamic=(h&8)!=0;
            if(t.count>FIELD_LIMIT||r->trait_count==TRAIT_LIMIT){r->error=2;return v;}
            t.name=string(r);for(unsigned i=0;i<t.count&&!r->error;i++)t.fields[i]=string(r);
            if(r->error)return v;r->traits[r->trait_count++]=t;
        }
        Value metric={0},amount={0},id={0},error={0};
        for(unsigned i=0;i<t.count&&!r->error;i++)field(t.fields[i],value(r,depth+1),&metric,&amount,&id,&error);
        if(t.dynamic){unsigned key;while(!r->error&&(key=string(r))!=T_EMPTY)field(key,value(r,depth+1),&metric,&amount,&id,&error);}
        if(r->error)return v;
        if((t.name==T_SPAN||t.name==T_SPANVALUE)&&metric.kind==6&&metric.token==T_COLLECT)emit(r,FL_TLM_COLLECT,1);
        if((t.name==T_VALUE||t.name==T_SPANVALUE)&&metric.kind==6&&(amount.kind==4||amount.kind==5)&&isfinite(amount.number)&&amount.number>=0&&amount.number<=1099511627776.0){
            if(metric.token==T_USED)emit(r,FL_TLM_MEM_USED,amount.number);
            if(metric.token==T_TOTAL)emit(r,FL_TLM_MEM_TOTAL,amount.number);
        }
        if(t.name==T_RESPONSE&&(id.kind==4||id.kind==5)&&isfinite(id.number)&&id.number>0&&id.number<=0xfffffff&&floor(id.number)==id.number&&error.kind!=0)
            emit(r,error.kind==1?FL_TLM_RESPONSE_OK:FL_TLM_RESPONSE_ERROR,id.number);
        return v;
    }
    unsigned n=h>>1;byte(r); /* fixed flag for vectors, weak-key flag for dictionary */
    if(type>=13&&type<=15){skip(r,(size_t)n*(type==15?8:4));return v;}
    if(type==16)string(r);
    for(unsigned i=0;i<n&&!r->error;i++){
        if(type==17)ignored=value(r,depth+1);
        ignored=value(r,depth+1);
    }
    (void)ignored;return v;
}
int fl_tlm_feed(FLTelemetryReader *r,const void *data,size_t length,FLTelemetryEvent callback,void *context){
    if(!r||r->error==2||length>BUFFER_LIMIT-r->used){if(r)r->error=2;return 0;}
    memcpy(r->buffer+r->used,data,length);r->used+=length;r->pos=0;
    size_t committed=0;
    while(r->pos<r->used){
        unsigned strings=r->string_count,traits=r->trait_count;uint32_t objects=r->object_count;
        r->work=r->event_count=0;r->error=0;value(r,0);
        if(r->error){
            r->string_count=strings;r->trait_count=traits;r->object_count=objects;r->pos=committed;
            if(r->error==2)return 0;break;
        }
        committed=r->pos;
        for(unsigned i=0;i<r->event_count;i++)if(callback)callback(context,r->events[i].kind,r->events[i].number);
    }
    if(committed){memmove(r->buffer,r->buffer+committed,r->used-committed);r->used-=committed;memset(r->buffer+r->used,0,committed);}
    r->pos=0;if(r->used==BUFFER_LIMIT){r->error=2;return 0;}return 1;
}
