#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void element_arc(int,void *,int);
static void bounds(int line){fprintf(stderr,"line %d: byte range out of bounds%c",line,10);exit(1);}
// Shared with generated C. Keep checked arithmetic identical in both stages.
#include <stdint.h>
#include <float.h>
#include <math.h>
_Static_assert(FLT_RADIX == 2 && DBL_MANT_DIG == 53 && DBL_MAX_EXP == 1024 &&
               DBL_MIN_EXP == -1021 && sizeof(double) == 8, "binary64 required");
#pragma STDC FP_CONTRACT OFF


static int checked(char op, int64_t a, int64_t b, int64_t *out) {
    switch (op) {
        case '+': return __builtin_add_overflow(a, b, out);
        case '-': return __builtin_sub_overflow(a, b, out);
        case '*': return __builtin_mul_overflow(a, b, out);
        default:
            if (!b) return 2;
            if (a == INT64_MIN && b == -1) return 1;
            *out = op == '/' ? a / b : a % b;
            return 0;
    }
}


#include <stddef.h>
static int64_t utf8_length(const unsigned char *p, size_t n) {
    int64_t count = 0;
    const unsigned char *end = p+n;
    while (p < end) {
        ++count;
        unsigned char first = *p++;
        if (first < 128) continue;
        if (p == end || first < 0xc2 || first > 0xf4 ||
            (first == 0xe0 && *p < 0xa0) || (first == 0xed && *p >= 0xa0) ||
            (first == 0xf0 && *p < 0x90) || (first == 0xf4 && *p >= 0x90))
            return -1;
        int rest = first < 0xe0 ? 1 : first < 0xf0 ? 2 : 3;
        while (rest--) if (p == end || (*p++ & 0xc0) != 0x80) return -1;
    }
    return count;
}

// Embedded in generated C. A zero count denotes immortal static storage.
typedef struct String String;
struct String {
    size_t refs;
    const char *bytes;
    size_t length;
#ifdef ARNIE_ARC_STATS
    String *prev, *next;
    size_t size, start, end;
    int line, column;
#endif
};

// Embedders renaming main retain access to the two original private counters.
#if defined(ARNIE_ARC_STATS) || defined(main)
static size_t arc_live, arc_allocations;
#endif

#ifdef ARNIE_ARC_STATS
static size_t arc_bytes, arc_retains, arc_releases;
static String *arc_head;

static int arc_report(void) {
    for (String *s = arc_head; s; s = s->next)
        fprintf(stderr,"ARC leak %d:%d [%zu,%zu) refs=%zu bytes=%zu%c",
                s->line,s->column,s->start,s->end,s->refs,s->size,10);
    fprintf(stderr,"ARC allocations=%zu live=%zu live_bytes=%zu retains=%zu releases=%zu%c",
            arc_allocations,arc_live,arc_bytes,arc_retains,arc_releases,10);
    return arc_live != 0;
}
#endif

// A renamed entry point can report exported calls and successful storage
// requests to its embedding host. Ordinary programs have no observer.
#ifdef main
#define ARNIE_OBSERVER_NAME_(n) n ## _observe
#define ARNIE_OBSERVER_NAME(n) ARNIE_OBSERVER_NAME_(n)
#define ARNIE_OBSERVER ARNIE_OBSERVER_NAME(main)
void (*ARNIE_OBSERVER)(const char *,size_t) = NULL;
#define ARNIE_ENTER(fn) do { if (ARNIE_OBSERVER) ARNIE_OBSERVER(fn,0); } while (0)
static inline void *arnie_request(void *p,size_t n) {
    if (p && n && ARNIE_OBSERVER) ARNIE_OBSERVER(NULL,n);
    return p;
}
#else
#define ARNIE_ENTER(fn) ((void)0)
#define arnie_request(p,n) (p)
#endif


static void arc_owned(String *s, int retain) {
#ifdef ARNIE_ARC_STATS
    if (retain) ++arc_retains; else ++arc_releases;
#endif
    if (retain) {
        if (s->refs==SIZE_MAX) abort();
        ++s->refs;
        return;
    }
    if (--s->refs) return;
#ifdef ARC_FREE
    ARC_FREE(s->bytes);
#endif
#ifdef ARNIE_ARC_STATS
    String *p=s->prev, *n=s->next;
    if (p) p->next=n; else arc_head=n;
    if (n) n->prev=p;
    arc_bytes-=s->size;
#endif
#if defined(ARNIE_ARC_STATS) || defined(main)
    --arc_live;
#endif
    free(s);
}
static inline void arc(String *s, int retain) {
    if (s->refs) arc_owned(s,retain);
}


typedef struct { const char *bytes; size_t length; } Part;

static Part view(String *s) { return (Part){s->bytes,s->length}; }

static Part text_part(const char *s) { return (Part){s,strlen(s)}; }

static Part decimal(char *buf, int64_t n) {
    int len = snprintf(buf,21,"%lld",(long long)n);
    if (len < 0 || len >= 21) abort();
    return (Part){buf,(size_t)len};
}

static int same(String *a, String *b) {
    return a->length==b->length && (!a->length || a->bytes==b->bytes ||
        (*a->bytes==*b->bytes && !memcmp(a->bytes,b->bytes,a->length)));
}


#ifdef ARNIE_ARC_STATS
static String *build_string(const Part *parts, size_t count,
        int line,int column,size_t start,size_t end) {
#else
#define build_string(parts,count,...) join_strings(parts,count)
static String *join_strings(const Part *parts, size_t count) {
#endif
    size_t len=0, pos=0;
    for (size_t i=0; i<count; ++i) {
        size_t n = parts[i].length;
        if (n > SIZE_MAX - len || n > INT64_MAX - len) abort();
        len += n;
    }
    if (len > SIZE_MAX - sizeof(String) - 1) abort();
    size_t size = sizeof(String) + len + 1;
    String *s = arnie_request(malloc(size),size);
    if (!s) abort();
    char *p = (char *)(s+1);
    for (size_t i=0; i<count; ++i) {
        size_t n = parts[i].length;
        memcpy(p+pos,parts[i].bytes,n);
        pos += n;
    }
    p[pos] = 0;
    *s = (String){.refs=1,.bytes=p,.length=pos};
#ifdef ARNIE_ARC_STATS
    s->line=line; s->column=column;
    s->start=start; s->end=end; s->size=size;
    arc_bytes += size;
    s->next = arc_head;
    if (arc_head) arc_head->prev = s;
    arc_head = s;
#endif
#if defined(ARNIE_ARC_STATS) || defined(main)
    ++arc_live;
    ++arc_allocations;
#endif
    return s;
}

#define concat(a,b,...) build_string(((Part[]){view(a),view(b)}),2,__VA_ARGS__)

// Encoding and valid decoding share immutable storage with the caller.
static String *encode(String *s) {
    arc(s,1);
    return s;
}

static int64_t byte_length(String *s) { return (int64_t)s->length; }

static int64_t codepoints(String *s) {
    return utf8_length((const unsigned char *)s->bytes,s->length);
}

static int64_t at_byte(String *s, int64_t i, int line) {
    if (i < 0 || i >= byte_length(s)) bounds(line);
    return (unsigned char)s->bytes[i];
}


static Part float_part(char *buf, double x) {
    if (isnan(x)) return text_part("nan");
    if (isinf(x)) return text_part(x < 0 ? "-inf" : "inf");
    int n = snprintf(buf,32,"%.17g",x);
    if (n < 0 || n >= 32) abort();
    return (Part){buf,(size_t)n};
}

// Generated runtime. Values carry their own visible prefix length.
// Each initialized element belongs to exactly one backing allocation.
typedef struct {
    size_t refs, used, capacity, width;
    int type;
    unsigned char *items;
} Storage;
typedef struct { Storage *store; int64_t length; } List;

#ifdef ARNIE_LIST_STATS
static size_t list_copied_bytes, list_capacity_changes;
#endif

static void arcList(List a, int retain) {
    Storage *s = a.store;
    if (!s) return;
    if (retain) {
        if (s->refs == SIZE_MAX) abort();
        ++s->refs;
    } else if (!--s->refs) {
        while (s->used) element_arc(s->type,s->items + --s->used*s->width,0);
        free(s->items);
        free(s);
    }
}

static List list_copy(List a, int64_t lo, int64_t hi, size_t capacity, size_t width, int type) {
    if (!capacity) return (List){0};
    if (capacity > SIZE_MAX/width) abort();
    Storage *s = arnie_request(malloc(sizeof *s),sizeof *s);
    if (!s) abort();
    *s = (Storage){1,(size_t)(hi-lo),capacity,width,type,arnie_request(malloc(capacity*width),capacity*width)};
    if (!s->items) abort();
#ifdef ARNIE_LIST_STATS
    ++list_capacity_changes;
    list_copied_bytes += s->used*width;
#endif
    if (s->used) memcpy(s->items,a.store->items + lo*width,s->used*width);
    for (size_t i=0; i<s->used; ++i) element_arc(type,s->items+i*width,1);
    return (List){s,hi-lo};
}

// Limit unused space once the initialized prefix reaches 256 KiB.
// The caller has already checked that one more element fits.
static size_t list_growth(size_t n, size_t width) {
    size_t extra = n*width >= 256*1024 ? n/2 : n;
    return extra < SIZE_MAX/width-n ? n+extra+1 : n+1;
}

static List list_append(List a, void *item, size_t width, int type) {
    if (a.length == INT64_MAX || (uint64_t)a.length >= SIZE_MAX/width) abort();
    size_t n = (size_t)a.length;
    Storage *s = a.store;
    // A sole remaining shorter prefix can still have initialized slots after it.
    if (s && s->refs == 1 && n == s->used) {
        if (n == s->capacity) {
            size_t capacity = list_growth(n,width);
            unsigned char *items = arnie_request(realloc(s->items,capacity*width),capacity*width);
            if (!items) abort();
            s->items = items;
            s->capacity = capacity;
#ifdef ARNIE_LIST_STATS
            ++list_capacity_changes;
#endif
        }
        arcList(a,1);
    } else {
        a = list_copy(a,0,a.length,list_growth(n,width),width,type);
        s = a.store;
    }
    memcpy(s->items+n*width,item,width);
    element_arc(type,item,1);
    ++s->used;
    ++a.length;
    return a;
}

typedef struct {
uint8_t tag;
} AIoError;
static void arcAIoError(AIoError x,int mode){switch(x.tag){}}
static int eqAIoError(AIoError x,AIoError y){if(x.tag!=y.tag)return 0;switch(x.tag){default:return 1;}}
typedef struct {
AIoError Avalue;
int64_t Apresent;
} AIoError_63_;
static void arcAIoError_63_(AIoError_63_ x,int mode){
if(!x.Apresent)return;
arcAIoError(x.Avalue,mode);

}
typedef struct {
String * Ar0;
AIoError_63_ Ar1;
} A_95__95_argument;
static void arcA_95__95_argument(A_95__95_argument x,int mode){
arc(x.Ar0,mode);
arcAIoError_63_(x.Ar1,mode);
}
typedef struct {
String * Ar0;
AIoError_63_ Ar1;
} A_95__95_data;
static void arcA_95__95_data(A_95__95_data x,int mode){
arc(x.Ar0,mode);
arcAIoError_63_(x.Ar1,mode);
}
typedef struct {
int64_t Ar0;
AIoError_63_ Ar1;
} A_95__95_handle;
static void arcA_95__95_handle(A_95__95_handle x,int mode){

arcAIoError_63_(x.Ar1,mode);
}
typedef struct {
uint8_t tag;
} ABOUNDARY;
typedef ABOUNDARY Enum0;
static void arcABOUNDARY(ABOUNDARY x,int mode){switch(x.tag){}}
static int eqABOUNDARY(ABOUNDARY x,ABOUNDARY y){if(x.tag!=y.tag)return 0;switch(x.tag){default:return 1;}}
typedef AIoError_63_ OptIoError;
static const OptIoError ioArgumentError = {.Apresent=1,.Avalue.tag=0};
static const OptIoError ioEncodingError = {.Apresent=1,.Avalue.tag=1};
static const OptIoError ioPathError = {.Apresent=1,.Avalue.tag=2};
static const OptIoError ioOpenError = {.Apresent=1,.Avalue.tag=3};
static const OptIoError ioReadError = {.Apresent=1,.Avalue.tag=4};
static const OptIoError ioWriteError = {.Apresent=1,.Avalue.tag=5};
// Embedded after the language's generated IoError declaration.
#include <signal.h>
typedef struct { String *r0; OptIoError r1; } IoResult;
static int ioCount, ioExit;
static char **ioArgs;
static String ioEmpty = {.bytes=""};

static IoResult ioArgument(int64_t n) {
    if (n < 0 || n >= ioCount)
        return (IoResult){&ioEmpty,ioArgumentError};
    Part p = text_part(ioArgs[n]);
    if (utf8_length((const unsigned char *)p.bytes,p.length) < 0)
        return (IoResult){&ioEmpty,ioEncodingError};
    return (IoResult){build_string(&p,1,0,0,0,0),{0}};
}

static IoResult ioRead(String *path) {
    if (memchr(path->bytes,0,path->length))
        return (IoResult){&ioEmpty,ioPathError};
    FILE *file = fopen(path->bytes,"rb");
    if (!file) return (IoResult){&ioEmpty,ioOpenError};
    size_t used = 0, capacity = 8192;
    char *buffer = arnie_request(malloc(capacity),capacity);
    if (!buffer) abort();
    for (;;) {
        used += fread(buffer+used,1,capacity-used,file);
        if (used < capacity) break;
        if (capacity > SIZE_MAX/2) abort();
        capacity *= 2;
        buffer = arnie_request(realloc(buffer,capacity),capacity);
        if (!buffer) abort();
    }
    int failed = ferror(file) || !feof(file);
    if (fclose(file)) failed = 1;
    Part p = {buffer,used};
    String *data = failed ? &ioEmpty : build_string(&p,1,0,0,0,0);
    free(buffer);
    return (IoResult){data,failed ? ioReadError : (OptIoError){0}};
}

static OptIoError ioSend(FILE *file, String *data, int close_file) {
    int failed = fwrite(data->bytes,1,data->length,file) != data->length || ferror(file);
    if (close_file ? fclose(file) : fflush(file)) failed = 1;
    return failed ? ioWriteError : (OptIoError){0};
}
static OptIoError ioWrite(String *path, String *data) {
    if (memchr(path->bytes,0,path->length)) return ioPathError;
    FILE *file = fopen(path->bytes,"wb");
    return file ? ioSend(file,data,1) : ioOpenError;
}
static OptIoError ioStdout(String *data) { return ioSend(stdout,data,0); }
static OptIoError ioStderr(String *data) { return ioSend(stderr,data,0); }
static void ioStatus(int64_t code) { ioExit = code < 0 || code > 255 ? 1 : (int)code; }
// Newest first. Monotonic IDs keep stale handles from naming reopened files.
typedef struct Stream Stream;
struct Stream {
    Stream *next;
    FILE *file;
    int64_t id;
    int writing, failed;
};
typedef struct { int64_t r0; OptIoError r1; } IoHandle;
static Stream *streams;
static int64_t ioSerial;

static IoHandle ioOpen(String *path, int writing) {
    if (memchr(path->bytes,0,path->length)) return (IoHandle){0,ioPathError};
    if (ioSerial == INT64_MAX) return (IoHandle){0,ioOpenError};
    FILE *file = fopen(path->bytes,writing ? "wb" : "rb");
    if (!file) return (IoHandle){0,ioOpenError};
    Stream *s = arnie_request(malloc(sizeof *s),sizeof *s);
    if (!s) abort();
    *s = (Stream){streams,file,++ioSerial,writing,0};
    streams = s;
    return (IoHandle){s->id,{0}};
}
static IoHandle ioReader(String *path) { return ioOpen(path,0); }
static IoHandle ioWriter(String *path) { return ioOpen(path,1); }

static Stream **ioFind(int64_t id) {
    Stream **p = &streams;
    while (*p && (*p)->id != id) p = &(*p)->next;
    return p;
}

static IoResult ioReadChunk(int64_t id, int64_t count) {
    Stream *s = *ioFind(id);
    if (!s || s->writing || count < 0 || count > 65536)
        return (IoResult){&ioEmpty,ioArgumentError};
    char buffer[65536];
    size_t n = fread(buffer,1,(size_t)count,s->file);
    if (ferror(s->file) || (n < (size_t)count && !feof(s->file))) {
        s->failed = 1;
        return (IoResult){&ioEmpty,ioReadError};
    }
    Part part = {buffer,n};
    return (IoResult){n ? build_string(&part,1,0,0,0,0) : &ioEmpty,{0}};
}

static OptIoError ioWriteChunk(int64_t id, String *data) {
    Stream *s = *ioFind(id);
    if (!s || !s->writing) return ioArgumentError;
    if (s->failed || fwrite(data->bytes,1,data->length,s->file) != data->length || ferror(s->file))
        s->failed = 1;
    return s->failed ? ioWriteError : (OptIoError){0};
}

static OptIoError ioClose(int64_t id) {
    Stream **p = ioFind(id);
    Stream *s = *p;
    if (!s) return ioArgumentError;
    *p = s->next;
    int failed = fclose(s->file) || s->failed;
    OptIoError error = s->writing ? ioWriteError : ioReadError;
    free(s);
    return failed ? error : (OptIoError){0};
}

// Only explicit completion can return a close error to the caller.
static void ioCleanup(int64_t mark) {
    while (streams && streams->id > mark) {
#ifdef SIGPIPE
        void (*saved)(int) = signal(SIGPIPE,SIG_IGN);
#endif
        ioClose(streams->id);
#ifdef SIGPIPE
        if (saved != SIG_ERR) signal(SIGPIPE,saved);
#endif
    }
}

enum { tagAstring = 0 };
enum { tagAint = 1 };
enum { tagAbool = 2 };
static void element_arc(int type,void *item,int mode){switch(type){
case 0: arc(*(String * *)item,mode);break;
case 1: break;
case 2: break;
default:abort();}}
typedef union { int64_t i; double f; String *p; AIoError AIoError;AIoError_63_ AIoError_63_;A_95__95_argument A_95__95_argument;A_95__95_data A_95__95_data;A_95__95_handle A_95__95_handle;ABOUNDARY ABOUNDARY;List list;} Cell;
static int64_t calc(char op,int64_t a,int64_t b,int line){
int64_t out; int err=checked(op,a,b,&out);
if(err){fprintf(stderr,"line %d: %s\n",line,err==2?"division by zero":"integer overflow"); exit(1);}
return out;}
static int64_t fn0(int64_t v1);
static int64_t fn1(int64_t v1);
static int64_t fn2(int64_t v1);
static int64_t fn3(int64_t v2,int64_t v1);
static int64_t fn4(int64_t v1);
static int64_t fn5(int64_t v2,String * v1);
static void fn6(int64_t v1);
static int64_t fn7(int64_t v3,int64_t v2,List v1);
static int64_t fn8(int64_t v4,int64_t v3,int64_t v2,List v1);
static int64_t fn9(void);
static void fn10(String * v1);
static void fn11(int64_t v1);
static int64_t fn12(void);
static int64_t fn13(int64_t v1);
static int64_t fn14(void);
static int64_t fn0(int64_t v1) {
block0: ;
Cell s0;
s0.i = v1;
Cell s1;
s1.i = 97LL;
s0.i = s0.i >= s1.i;
if (s0.i) goto block140; else goto block141;
block141: ;
s0.i = 0;
goto block142;
block140: ;
s0.i = v1;
s1.i = 122LL;
s0.i = s0.i <= s1.i;
goto block142;
block142: ;
return s0.i;
}
static int64_t fn1(int64_t v1) {
block0: ;
Cell s0;
s0.i = v1;
Cell s1;
s1.i = 48LL;
s0.i = s0.i >= s1.i;
if (s0.i) goto block220; else goto block221;
block221: ;
s0.i = 0;
goto block222;
block220: ;
s0.i = v1;
s1.i = 57LL;
s0.i = s0.i <= s1.i;
goto block222;
block222: ;
return s0.i;
}
static int64_t fn2(int64_t v1) {
block0: ;
Cell s0;
s0.i = v1;
s0.i = fn0(s0.i);
if (s0.i) goto block305; else goto block304;
block305: ;
s0.i = 1;
goto block306;
block304: ;
s0.i = v1;
s0.i = fn1(s0.i);
goto block306;
block306: ;
if (s0.i) goto block325; else goto block324;
block325: ;
s0.i = 1;
goto block326;
block324: ;
s0.i = v1;
Cell s1;
s1.i = 95LL;
s0.i = s0.i == s1.i;
goto block326;
block326: ;
if (s0.i) goto block341; else goto block340;
block341: ;
s0.i = 1;
goto block342;
block340: ;
s0.i = v1;
s1.i = 65LL;
s0.i = s0.i >= s1.i;
if (s0.i) goto block360; else goto block361;
block361: ;
s0.i = 0;
goto block362;
block360: ;
s0.i = v1;
s1.i = 90LL;
s0.i = s0.i <= s1.i;
goto block362;
block362: ;
goto block342;
block342: ;
return s0.i;
}
static int64_t fn3(int64_t v2,int64_t v1) {
block0: ;
Cell s0;
s0.i = v1;
s0.i = driverMark(s0.i);
s0.i = v2;
s0.i = driverFault(s0.i);
return s0.i;
}
static int64_t fn4(int64_t v1) {
block0: ;
Cell s0;
s0.i = v1;
int64_t v3 = s0.i;
goto block576;
block576: ;
s0.i = v3;
s0.i = driverPeek(s0.i);
Cell s1;
s1.i = 32LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block601; else goto block600;
block601: ;
s0.i = 1;
goto block602;
block600: ;
s0.i = v3;
s0.i = driverPeek(s0.i);
s1.i = 9LL;
s0.i = s0.i == s1.i;
goto block602;
block602: ;
if (s0.i) goto block577; else goto block578;
block577: ;
s0.i = v3;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,27);
v3 = s0.i;
goto block576;
block578: ;
s0.i = v3;
return s0.i;
}
static int64_t fn5(int64_t v2,String * v1) {
block0: ;
Cell s0;
s0.p = v1;
s0.p = encode(s0.p);
String * tmp4 = s0.p;
arc(s0.p,1);
String * v5 = s0.p;
arc(tmp4,0);
s0.i = 0LL;
int64_t v7 = s0.i;
goto block796;
block796: ;
s0.i = v7;
Cell s1;
s1.p = v5;
s1.i = byte_length(s1.p);
s0.i = s0.i < s1.i;
if (s0.i) goto block797; else goto block798;
block797: ;
s0.i = v2;
s1.i = v7;
s0.i = calc('+',s0.i,s1.i,34);
s0.i = driverPeek(s0.i);
s1.p = v5;
Cell s2;
s2.i = v7;
s1.i = at_byte(s1.p,s2.i,34);
s0.i = s0.i != s1.i;
if (s0.i) goto block841; else goto block842;
block841: ;
s0.i = 0;
arc(v5,0);
return s0.i;
block842: ;
goto block843;
block843: ;
s0.i = v7;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,36);
v7 = s0.i;
goto block796;
block798: ;
s0.i = 1;
arc(v5,0);
return s0.i;
}
static void fn6(int64_t v1) {
block0: ;
Cell s0;
s0.i = v1;
s0.i = driverPut(s0.i);
return;
}
static int64_t fn7(int64_t v3,int64_t v2,List v1) {
block0: ;
Cell s0;
s0.i = v3;
int64_t v5 = s0.i;
goto block1156;
block1156: ;
s0.i = v5;
s0.i = driverPeek(s0.i);
Cell s1;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block1157; else goto block1158;
block1157: ;
s0.i = v5;
s0.i = driverPeek(s0.i);
int64_t v16 = s0.i;
s0.i = v16;
fn6(s0.i);
s0.i = v5;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,49);
v5 = s0.i;
s0.i = v16;
s1.i = 34LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block1261; else goto block1262;
block1261: ;
s0.i = v5;
return s0.i;
block1262: ;
goto block1263;
block1263: ;
s0.i = v16;
s1.i = 92LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block1312; else goto block1313;
block1313: ;
s0.i = 0;
goto block1314;
block1312: ;
s0.i = v5;
s0.i = driverPeek(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
goto block1314;
block1314: ;
if (s0.i) goto block1301; else goto block1302;
block1301: ;
s0.i = v5;
s0.i = driverPeek(s0.i);
fn6(s0.i);
s0.i = v5;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,54);
v5 = s0.i;
goto block1303;
block1302: ;
goto block1303;
block1303: ;
s0.i = v16;
s1.i = 123LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block1405; else goto block1406;
block1405: ;
s0.i = v2;
s1.i = 128LL;
s0.i = s0.i >= s1.i;
if (s0.i) goto block1429; else goto block1430;
block1429: ;
s0.i = 8LL;
s1.i = v5;
Cell s2;
s2.i = 1LL;
s1.i = calc('-',s1.i,s2.i,57);
s0.i = fn3(s0.i,s1.i);
return s0.i;
block1430: ;
goto block1431;
block1431: ;
s0.i = v5;
s1.i = 0;
s2.i = v2;
Cell s3;
s3.i = 1LL;
s2.i = calc('+',s2.i,s3.i,58);
s3.list = v1;
s0.i = fn8(s0.i,s1.i,s2.i,s3.list);
v5 = s0.i;
s0.i = 125LL;
fn6(s0.i);
s0.i = v5;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,60);
v5 = s0.i;
goto block1407;
block1406: ;
goto block1407;
block1407: ;
goto block1156;
block1158: ;
s0.i = 6LL;
s1.i = v5;
s0.i = fn3(s0.i,s1.i);
return s0.i;
}
static int64_t fn8(int64_t v4,int64_t v3,int64_t v2,List v1) {
block0: ;
Cell s0;
s0.i = v4;
Cell s1;
static String literal6 = {0,"\124\125\122\116\040\111\124\040\117\116\040",11}; s1.p = &literal6;
s0.i = fn5(s0.i,s1.p);
if (s0.i) goto block1769; else goto block1768;
block1769: ;
s0.i = 1;
goto block1770;
block1768: ;
s0.i = v4;
static String literal14 = {0,"\114\105\101\122\116\040\111\124\040\127\105\114\114\040",14}; s1.p = &literal14;
s0.i = fn5(s0.i,s1.p);
goto block1770;
block1770: ;
if (s0.i) goto block1797; else goto block1796;
block1797: ;
s0.i = 1;
goto block1798;
block1796: ;
s0.i = v4;
static String literal24 = {0,"\104\117\040\111\124\040",6}; s1.p = &literal24;
s0.i = fn5(s0.i,s1.p);
goto block1798;
block1798: ;
int64_t v28 = s0.i;
s0.ABOUNDARY = (ABOUNDARY){.tag=0,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp29 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY v30 = s0.ABOUNDARY;
arcABOUNDARY(tmp29,0);
s0.i = 0LL;
int64_t v32 = s0.i;
s0.i = v4;
s0.i = fn4(s0.i);
int64_t v35 = s0.i;
goto block1912;
block1912: ;
s0.i = v35;
s0.i = driverPeek(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block1913; else goto block1914;
block1913: ;
s0.i = v35;
s0.i = driverPeek(s0.i);
int64_t v46 = s0.i;
s0.i = v2;
s1.i = 0LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block1992; else goto block1993;
block1993: ;
s0.i = 0;
goto block1994;
block1992: ;
s0.i = v32;
s1.i = 0LL;
s0.i = s0.i == s1.i;
goto block1994;
block1994: ;
if (s0.i) goto block2008; else goto block2009;
block2009: ;
s0.i = 0;
goto block2010;
block2008: ;
s0.i = v46;
s1.i = 125LL;
s0.i = s0.i == s1.i;
goto block2010;
block2010: ;
if (s0.i) goto block1981; else goto block1982;
block1981: ;
s0.i = v35;
arcABOUNDARY(v30,0);
return s0.i;
block1982: ;
goto block1983;
block1983: ;
s0.i = v46;
s1.i = 35LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block2053; else goto block2054;
block2053: ;
s0.i = v2;
s1.i = 0LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block2077; else goto block2078;
block2077: ;
s0.i = 7LL;
s1.i = v35;
s0.i = fn3(s0.i,s1.i);
arcABOUNDARY(v30,0);
return s0.i;
block2078: ;
goto block2079;
block2079: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=0,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp113 = s1.ABOUNDARY;
s0.i = !eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp113,0);
if (s0.i) goto block2137; else goto block2138;
block2137: ;
s0.i = 32LL;
fn6(s0.i);
s0.i = 32LL;
fn6(s0.i);
goto block2139;
block2138: ;
goto block2139;
block2139: ;
goto block2212;
block2212: ;
s0.i = v35;
s0.i = driverPeek(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block2213; else goto block2214;
block2213: ;
s0.i = v35;
s0.i = driverPeek(s0.i);
fn6(s0.i);
s0.i = v35;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,80);
v35 = s0.i;
goto block2212;
block2214: ;
s0.i = v35;
arcABOUNDARY(v30,0);
return s0.i;
block2054: ;
goto block2055;
block2055: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=0,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp157 = s1.ABOUNDARY;
s0.i = eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp157,0);
if (s0.i) goto block2345; else goto block2344;
block2345: ;
s0.i = 1;
goto block2346;
block2344: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=4,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp165 = s1.ABOUNDARY;
s0.i = eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp165,0);
goto block2346;
block2346: ;
if (s0.i) goto block2369; else goto block2368;
block2369: ;
s0.i = 1;
goto block2370;
block2368: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=6,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp175 = s1.ABOUNDARY;
s0.i = eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp175,0);
goto block2370;
block2370: ;
int64_t v179 = s0.i;
s0.ABOUNDARY = (ABOUNDARY){.tag=7,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp180 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp180,0);
s0.i = v35;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,84);
int64_t v185 = s0.i;
s0.i = v185;
s0.i = driverPeek(s0.i);
int64_t v188 = s0.i;
s0.i = v46;
s0.i = fn2(s0.i);
if (s0.i) goto block2489; else goto block2490;
block2489: ;
goto block2516;
block2516: ;
s0.i = v185;
s0.i = driverPeek(s0.i);
s0.i = fn2(s0.i);
if (s0.i) goto block2545; else goto block2544;
block2545: ;
s0.i = 1;
goto block2546;
block2544: ;
s0.i = v185;
s0.i = driverPeek(s0.i);
s1.i = 39LL;
s0.i = s0.i == s1.i;
goto block2546;
block2546: ;
if (s0.i) goto block2517; else goto block2518;
block2517: ;
s0.i = v185;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,88);
v185 = s0.i;
goto block2516;
block2518: ;
s0.i = v185;
s1.i = v35;
s0.i = calc('-',s0.i,s1.i,89);
s1.i = 2LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block2632; else goto block2633;
block2633: ;
s0.i = 0;
goto block2634;
block2632: ;
s0.i = v35;
static String literal228 = {0,"\151\156",2}; s1.p = &literal228;
s0.i = fn5(s0.i,s1.p);
goto block2634;
block2634: ;
s0.i = !s0.i;
if (s0.i) goto block2605; else goto block2606;
block2605: ;
s0.ABOUNDARY = (ABOUNDARY){.tag=1,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp235 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp235,0);
s0.i = v46;
s0.i = fn1(s0.i);
if (s0.i) goto block2701; else goto block2702;
block2701: ;
s0.ABOUNDARY = (ABOUNDARY){.tag=3,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp242 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp242,0);
goto block2703;
block2702: ;
goto block2703;
block2703: ;
s0.i = v46;
s1.i = 65LL;
s0.i = s0.i >= s1.i;
if (s0.i) goto block2768; else goto block2769;
block2769: ;
s0.i = 0;
goto block2770;
block2768: ;
s0.i = v46;
s1.i = 90LL;
s0.i = s0.i <= s1.i;
goto block2770;
block2770: ;
if (s0.i) goto block2784; else goto block2785;
block2785: ;
s0.i = 0;
goto block2786;
block2784: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=6,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp268 = s1.ABOUNDARY;
s0.i = !eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp268,0);
goto block2786;
block2786: ;
if (s0.i) goto block2808; else goto block2809;
block2809: ;
s0.i = 0;
goto block2810;
block2808: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=0,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp278 = s1.ABOUNDARY;
s0.i = eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp278,0);
if (s0.i) goto block2840; else goto block2841;
block2841: ;
s0.i = 0;
goto block2842;
block2840: ;
s0.i = v3;
goto block2842;
block2842: ;
s0.i = !s0.i;
goto block2810;
block2810: ;
if (s0.i) goto block2757; else goto block2758;
block2757: ;
s0.list = v1;
arcList(s0.list,1);
List v294 = s0.list;
s0.i = 0LL;
int64_t v296 = s0.i;
goto block2864;
block2864: ;
s0.i = v296;
s1.list = v294;
s1.i = s1.list.length;
s0.i = s0.i < s1.i;
if (s0.i) goto block2865; else goto block2866;
block2865: ;
s0.list = v294;
s1.i = v296;
if (s1.i < 0 || s1.i >= s0.list.length) {fprintf(stderr,"line 95: list range out of bounds\n");exit(1);}
s0.p = ((String * *)s0.list.store->items)[s1.i];
arc(s0.p,1);
String * tmp307 = s0.p;
arc(s0.p,1);
String * v308 = s0.p;
arc(tmp307,0);
s0.i = v296;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,95);
v296 = s0.i;
s0.p = v308;
s0.p = encode(s0.p);
String * tmp314 = s0.p;
arc(s0.p,1);
String * v315 = s0.p;
arc(tmp314,0);
s0.i = v35;
s1.p = v315;
s1.i = byte_length(s1.p);
s0.i = calc('+',s0.i,s1.i,97);
int64_t v320 = s0.i;
s0.p = v315;
s1.i = 0LL;
s0.i = at_byte(s0.p,s1.i,98);
s1.i = v46;
s0.i = s0.i == s1.i;
if (s0.i) goto block3016; else goto block3017;
block3017: ;
s0.i = 0;
goto block3018;
block3016: ;
s0.i = v320;
s0.i = driverPeek(s0.i);
s0.i = fn2(s0.i);
s0.i = !s0.i;
goto block3018;
block3018: ;
if (s0.i) goto block3052; else goto block3053;
block3053: ;
s0.i = 0;
goto block3054;
block3052: ;
s0.i = v35;
s1.p = v308;
s0.i = fn5(s0.i,s1.p);
goto block3054;
block3054: ;
if (s0.i) goto block2977; else goto block2978;
block2977: ;
s0.i = v320;
v185 = s0.i;
s0.ABOUNDARY = (ABOUNDARY){.tag=2,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp351 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp351,0);
s0.p = v308;
static String literal355 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; s1.p = &literal355;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block3145; else goto block3144;
block3145: ;
s0.i = 1;
goto block3146;
block3144: ;
s0.p = v308;
static String literal363 = {0,"\116\105\107\101\124\111\126\105",8}; s1.p = &literal363;
s0.i = same(s0.p,s1.p);
goto block3146;
block3146: ;
if (s0.i) goto block3161; else goto block3160;
block3161: ;
s0.i = 1;
goto block3162;
block3160: ;
s0.p = v308;
static String literal373 = {0,"\116\117\040\103\110\101\116\103\105",9}; s1.p = &literal373;
s0.i = same(s0.p,s1.p);
goto block3162;
block3162: ;
if (s0.i) goto block3133; else goto block3134;
block3133: ;
s0.ABOUNDARY = (ABOUNDARY){.tag=3,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp379 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp379,0);
goto block3135;
block3134: ;
goto block3135;
block3135: ;
arc(v315,0);arc(v308,0);
goto block2866;
block2978: ;
goto block2979;
block2979: ;
arc(v315,0);arc(v308,0);
goto block2864;
block2866: ;
arcList(v294,0);
goto block2759;
block2758: ;
goto block2759;
block2759: ;
goto block2607;
block2606: ;
goto block2607;
block2607: ;
goto block2491;
block2490: ;
goto block2491;
block2491: ;
s0.i = v46;
s1.i = 46LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3245; else goto block3246;
block3245: ;
s0.i = 1;
v179 = s0.i;
s0.ABOUNDARY = (ABOUNDARY){.tag=6,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp419 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp419,0);
goto block3247;
block3246: ;
goto block3247;
block3247: ;
s0.i = v46;
s1.i = 123LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3313; else goto block3314;
block3313: ;
s0.i = v32;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,108);
v32 = s0.i;
s0.ABOUNDARY = (ABOUNDARY){.tag=4,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp435 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp435,0);
goto block3315;
block3314: ;
goto block3315;
block3315: ;
s0.i = v46;
s1.i = 125LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3381; else goto block3382;
block3381: ;
s0.i = v32;
s1.i = 1LL;
s0.i = calc('-',s0.i,s1.i,111);
v32 = s0.i;
goto block3383;
block3382: ;
goto block3383;
block3383: ;
s0.i = v46;
s1.i = 91LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3425; else goto block3426;
block3425: ;
s0.i = v179;
if (s0.i) goto block3457; else goto block3456;
block3457: ;
s0.i = 1;
goto block3458;
block3456: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=1,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp467 = s1.ABOUNDARY;
s0.i = eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp467,0);
goto block3458;
block3458: ;
if (s0.i) goto block3481; else goto block3480;
block3481: ;
s0.i = 1;
goto block3482;
block3480: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=5,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp477 = s1.ABOUNDARY;
s0.i = eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp477,0);
if (s0.i) goto block3508; else goto block3509;
block3509: ;
s0.i = 0;
goto block3510;
block3508: ;
s0.i = v28;
s0.i = !s0.i;
goto block3510;
block3510: ;
goto block3482;
block3482: ;
v179 = s0.i;
s0.ABOUNDARY = (ABOUNDARY){.tag=4,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp491 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp491,0);
goto block3427;
block3426: ;
goto block3427;
block3427: ;
s0.i = v46;
s1.i = 40LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3561; else goto block3562;
block3561: ;
s0.i = v179;
if (s0.i) goto block3593; else goto block3592;
block3593: ;
s0.i = 1;
goto block3594;
block3592: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=1,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp510 = s1.ABOUNDARY;
s0.i = eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp510,0);
goto block3594;
block3594: ;
v179 = s0.i;
s0.ABOUNDARY = (ABOUNDARY){.tag=4,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp515 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp515,0);
goto block3563;
block3562: ;
goto block3563;
block3563: ;
s0.i = v46;
s1.i = 41LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3665; else goto block3664;
block3665: ;
s0.i = 1;
goto block3666;
block3664: ;
s0.i = v46;
s1.i = 93LL;
s0.i = s0.i == s1.i;
goto block3666;
block3666: ;
if (s0.i) goto block3681; else goto block3680;
block3681: ;
s0.i = 1;
goto block3682;
block3680: ;
s0.i = v46;
s1.i = 125LL;
s0.i = s0.i == s1.i;
goto block3682;
block3682: ;
if (s0.i) goto block3653; else goto block3654;
block3653: ;
s0.i = 1;
v179 = s0.i;
s0.ABOUNDARY = (ABOUNDARY){.tag=5,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp549 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp549,0);
goto block3655;
block3654: ;
goto block3655;
block3655: ;
s0.i = v46;
s1.i = 44LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3765; else goto block3764;
block3765: ;
s0.i = 1;
goto block3766;
block3764: ;
s0.i = v46;
s1.i = 58LL;
s0.i = s0.i == s1.i;
goto block3766;
block3766: ;
if (s0.i) goto block3781; else goto block3780;
block3781: ;
s0.i = 1;
goto block3782;
block3780: ;
s0.i = v46;
s1.i = 63LL;
s0.i = s0.i == s1.i;
goto block3782;
block3782: ;
if (s0.i) goto block3753; else goto block3754;
block3753: ;
s0.i = 1;
v179 = s0.i;
goto block3755;
block3754: ;
goto block3755;
block3755: ;
s0.i = v188;
s1.i = 61LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3844; else goto block3845;
block3845: ;
s0.i = 0;
goto block3846;
block3844: ;
s0.i = v46;
s1.i = 43LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3865; else goto block3864;
block3865: ;
s0.i = 1;
goto block3866;
block3864: ;
s0.i = v46;
s1.i = 45LL;
s0.i = s0.i == s1.i;
goto block3866;
block3866: ;
if (s0.i) goto block3881; else goto block3880;
block3881: ;
s0.i = 1;
goto block3882;
block3880: ;
s0.i = v46;
s1.i = 42LL;
s0.i = s0.i == s1.i;
goto block3882;
block3882: ;
if (s0.i) goto block3897; else goto block3896;
block3897: ;
s0.i = 1;
goto block3898;
block3896: ;
s0.i = v46;
s1.i = 47LL;
s0.i = s0.i == s1.i;
goto block3898;
block3898: ;
if (s0.i) goto block3913; else goto block3912;
block3913: ;
s0.i = 1;
goto block3914;
block3912: ;
s0.i = v46;
s1.i = 61LL;
s0.i = s0.i == s1.i;
goto block3914;
block3914: ;
if (s0.i) goto block3929; else goto block3928;
block3929: ;
s0.i = 1;
goto block3930;
block3928: ;
s0.i = v46;
s1.i = 60LL;
s0.i = s0.i == s1.i;
goto block3930;
block3930: ;
if (s0.i) goto block3945; else goto block3944;
block3945: ;
s0.i = 1;
goto block3946;
block3944: ;
s0.i = v46;
s1.i = 62LL;
s0.i = s0.i == s1.i;
goto block3946;
block3946: ;
if (s0.i) goto block3961; else goto block3960;
block3961: ;
s0.i = 1;
goto block3962;
block3960: ;
s0.i = v46;
s1.i = 33LL;
s0.i = s0.i == s1.i;
goto block3962;
block3962: ;
goto block3846;
block3846: ;
if (s0.i) goto block3985; else goto block3984;
block3985: ;
s0.i = 1;
goto block3986;
block3984: ;
s0.i = v46;
s1.i = 38LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block4009; else goto block4008;
block4009: ;
s0.i = 1;
goto block4010;
block4008: ;
s0.i = v46;
s1.i = 124LL;
s0.i = s0.i == s1.i;
goto block4010;
block4010: ;
if (s0.i) goto block4028; else goto block4029;
block4029: ;
s0.i = 0;
goto block4030;
block4028: ;
s0.i = v188;
s1.i = v46;
s0.i = s0.i == s1.i;
goto block4030;
block4030: ;
goto block3986;
block3986: ;
if (s0.i) goto block3829; else goto block3830;
block3829: ;
s0.i = v185;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,124);
v185 = s0.i;
goto block3831;
block3830: ;
s0.i = v46;
s1.i = 33LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block4105; else goto block4104;
block4105: ;
s0.i = 1;
goto block4106;
block4104: ;
s0.i = v46;
s1.i = 45LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block4124; else goto block4125;
block4125: ;
s0.i = 0;
goto block4126;
block4124: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=3,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp725 = s1.ABOUNDARY;
s0.i = !eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp725,0);
goto block4126;
block4126: ;
if (s0.i) goto block4148; else goto block4149;
block4149: ;
s0.i = 0;
goto block4150;
block4148: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=1,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp735 = s1.ABOUNDARY;
s0.i = !eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp735,0);
goto block4150;
block4150: ;
if (s0.i) goto block4172; else goto block4173;
block4173: ;
s0.i = 0;
goto block4174;
block4172: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=5,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp745 = s1.ABOUNDARY;
s0.i = !eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp745,0);
goto block4174;
block4174: ;
goto block4106;
block4106: ;
if (s0.i) goto block4093; else goto block4094;
block4093: ;
s0.ABOUNDARY = (ABOUNDARY){.tag=6,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp753 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp753,0);
goto block4095;
block4094: ;
goto block4095;
block4095: ;
goto block3831;
block3831: ;
s0.i = v179;
s0.i = !s0.i;
if (s0.i) goto block4253; else goto block4252;
block4253: ;
s0.i = 1;
goto block4254;
block4252: ;
s0.ABOUNDARY = v30;
s1.ABOUNDARY = (ABOUNDARY){.tag=6,};
arcABOUNDARY(s1.ABOUNDARY,1);
ABOUNDARY tmp770 = s1.ABOUNDARY;
s0.i = eqABOUNDARY(s0.ABOUNDARY,s1.ABOUNDARY);
arcABOUNDARY(tmp770,0);
if (s0.i) goto block4280; else goto block4281;
block4281: ;
s0.i = 0;
goto block4282;
block4280: ;
s0.i = v46;
s1.i = 45LL;
s0.i = s0.i == s1.i;
goto block4282;
block4282: ;
goto block4254;
block4254: ;
if (s0.i) goto block4245; else goto block4246;
block4245: ;
s0.i = 32LL;
fn6(s0.i);
goto block4247;
block4246: ;
goto block4247;
block4247: ;
goto block4336;
block4336: ;
s0.i = v35;
s1.i = v185;
s0.i = s0.i < s1.i;
if (s0.i) goto block4337; else goto block4338;
block4337: ;
s0.i = v35;
s0.i = driverPeek(s0.i);
fn6(s0.i);
s0.i = v35;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,132);
v35 = s0.i;
goto block4336;
block4338: ;
s0.i = v46;
s1.i = 34LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block4413; else goto block4414;
block4413: ;
s0.i = v35;
s1.i = v2;
Cell s2;
s2.list = v1;
s0.i = fn7(s0.i,s1.i,s2.list);
v35 = s0.i;
s0.ABOUNDARY = (ABOUNDARY){.tag=3,};
arcABOUNDARY(s0.ABOUNDARY,1);
ABOUNDARY tmp818 = s0.ABOUNDARY;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v181,0);
v181 = s0.ABOUNDARY;
arcABOUNDARY(tmp818,0);
goto block4415;
block4414: ;
goto block4415;
block4415: ;
s0.ABOUNDARY = v181;
arcABOUNDARY(s0.ABOUNDARY,1);
arcABOUNDARY(v30,0);
v30 = s0.ABOUNDARY;
s0.i = v35;
s0.i = fn4(s0.i);
v35 = s0.i;
arcABOUNDARY(v181,0);
goto block1912;
block1914: ;
s0.i = v2;
s1.i = 0LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block4557; else goto block4558;
block4557: ;
s0.i = 7LL;
s1.i = v35;
s0.i = fn3(s0.i,s1.i);
arcABOUNDARY(v30,0);
return s0.i;
block4558: ;
goto block4559;
block4559: ;
s0.i = v35;
arcABOUNDARY(v30,0);
return s0.i;
}
static int64_t fn9(void) {
block0: ;
Cell s0;
static String literal1 = {0,"\111\124\047\123\040\123\110\117\127\124\111\115\105",13}; s0.p = &literal1;
s0.list = list_append((List){0},&s0.p,sizeof(String *),tagAstring);
List tmp2 = s0.list;
Cell s1;
static String literal3 = {0,"\111\040\110\101\126\105\040\104\105\124\101\111\114\105\104\040\106\111\114\105\123",21}; s1.p = &literal3;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp2,0);
List tmp4 = s0.list;
static String literal5 = {0,"\124\125\122\116\040\111\124\040\117\116",10}; s1.p = &literal5;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp4,0);
List tmp6 = s0.list;
static String literal7 = {0,"\114\105\101\122\116\040\111\124\040\127\105\114\114",13}; s1.p = &literal7;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp6,0);
List tmp8 = s0.list;
static String literal9 = {0,"\104\117\040\111\124",5}; s1.p = &literal9;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp8,0);
List tmp10 = s0.list;
static String literal11 = {0,"\124\101\113\105\040\111\124\040\102\101\103\113",12}; s1.p = &literal11;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp10,0);
List tmp12 = s0.list;
static String literal13 = {0,"\123\124\101\131\040\110\105\122\105",9}; s1.p = &literal13;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp12,0);
List tmp14 = s0.list;
static String literal15 = {0,"\114\111\121\125\111\104\040\115\105\124\101\114",12}; s1.p = &literal15;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp14,0);
List tmp16 = s0.list;
static String literal17 = {0,"\112\125\104\107\115\105\116\124\040\104\101\131\040\111\123\040\111\116\105\126\111\124\101\102\114\105",26}; s1.p = &literal17;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp16,0);
List tmp18 = s0.list;
static String literal19 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; s1.p = &literal19;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp18,0);
List tmp20 = s0.list;
static String literal21 = {0,"\116\105\107\101\124\111\126\105",8}; s1.p = &literal21;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp20,0);
List tmp22 = s0.list;
static String literal23 = {0,"\116\117\040\103\110\101\116\103\105",9}; s1.p = &literal23;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp22,0);
List tmp24 = s0.list;
static String literal25 = {0,"\127\110\101\124\040\111\106\040\124\110\111\123\040\111\123\040\101\040\104\122\105\101\115",23}; s1.p = &literal25;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp24,0);
List tmp26 = s0.list;
static String literal27 = {0,"\111\040\107\125\105\123\123\040\116\117\124",11}; s1.p = &literal27;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp26,0);
List tmp28 = s0.list;
static String literal29 = {0,"\110\117\127\040\104\117\040\111\040\114\117\117\113",13}; s1.p = &literal29;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp28,0);
List tmp30 = s0.list;
static String literal31 = {0,"\122\105\120\105\101\124",6}; s1.p = &literal31;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp30,0);
List tmp32 = s0.list;
static String literal33 = {0,"\101\102\117\122\124\040\115\111\123\123\111\117\116",13}; s1.p = &literal33;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp32,0);
List tmp34 = s0.list;
static String literal35 = {0,"\107\117\040\117\116",5}; s1.p = &literal35;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp34,0);
List tmp36 = s0.list;
static String literal37 = {0,"\127\110\101\124\047\123\040\111\116\040\124\110\111\123",14}; s1.p = &literal37;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp36,0);
List tmp38 = s0.list;
static String literal39 = {0,"\127\110\101\124\040\124\110\105\040\110\105\114\114\040\101\122\105\040\131\117\125",21}; s1.p = &literal39;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp38,0);
List tmp40 = s0.list;
static String literal41 = {0,"\124\122\125\123\124\040\115\105",8}; s1.p = &literal41;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp40,0);
List tmp42 = s0.list;
static String literal43 = {0,"\131\117\125\040\101\122\105\040\112\117\110\116\040\103\117\116\116\117\122",19}; s1.p = &literal43;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp42,0);
List tmp44 = s0.list;
static String literal45 = {0,"\110\105\040\110\101\104\040\124\117\040\123\120\114\111\124",15}; s1.p = &literal45;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp44,0);
List tmp46 = s0.list;
static String literal47 = {0,"\131\117\125\047\122\105\040\106\111\122\105\104",12}; s1.p = &literal47;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp46,0);
List tmp48 = s0.list;
static String literal49 = {0,"\124\101\114\113\040\124\117\040\124\110\105\040\110\101\116\104",16}; s1.p = &literal49;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp48,0);
List tmp50 = s0.list;
static String literal51 = {0,"\107\111\126\105\040\115\105\040\124\110\105\040\107\117\104\104\101\115\116\040\120\101\107\105",24}; s1.p = &literal51;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp50,0);
List tmp52 = s0.list;
static String literal53 = {0,"\110\101\123\124\101\040\114\101\040\126\111\123\124\101\054\040\102\101\102\131",20}; s1.p = &literal53;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp52,0);
List tmp54 = s0.list;
static String literal55 = {0,"\103\117\115\105\040\117\126\105\122\040\101\116\104\040\106\111\116\104\040\117\125\124",22}; s1.p = &literal55;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp54,0);
List tmp56 = s0.list;
static String literal57 = {0,"\116\117\040\106\105\101\122",7}; s1.p = &literal57;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp56,0);
List tmp58 = s0.list;
static String literal59 = {0,"\114\105\124\047\123\040\113\111\103\113\040\123\117\115\105\040\111\103\105",19}; s1.p = &literal59;
s0.list = list_append(s0.list,&s1.p,sizeof(String *),tagAstring);
arcList(tmp58,0);
List tmp60 = s0.list;
arcList(s0.list,1);
List v61 = s0.list;
arcList(tmp60,0);
s0.i = 0LL;
s0.list = list_append((List){0},&s0.i,sizeof(int64_t),tagAint);
List tmp63 = s0.list;
arcList(s0.list,1);
List v64 = s0.list;
arcList(tmp63,0);
s0.i = 0;
s0.list = list_append((List){0},&s0.i,sizeof(int64_t),tagAbool);
List tmp66 = s0.list;
arcList(s0.list,1);
List v67 = s0.list;
arcList(tmp66,0);
s0.i = 0;
int64_t v69 = s0.i;
s0.i = 0;
int64_t v71 = s0.i;
s0.i = 0;
int64_t v73 = s0.i;
s0.i = 1LL;
int64_t v75 = s0.i;
goto block5060;
block5060: ;
s0.i = driverLine();
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block5061; else goto block5062;
block5061: ;
s0.i = 0LL;
s0.i = driverPeek(s0.i);
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block5093; else goto block5094;
block5093: ;
s0.i = 1;
v71 = s0.i;
goto block5095;
block5094: ;
s0.i = 0LL;
int64_t v94 = s0.i;
goto block5180;
block5180: ;
s0.i = v94;
s0.i = driverPeek(s0.i);
s1.i = 32LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block5181; else goto block5182;
block5181: ;
s0.i = v94;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,156);
v94 = s0.i;
goto block5180;
block5182: ;
s0.i = v94;
s0.i = driverPeek(s0.i);
s1.i = 9LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block5237; else goto block5238;
block5237: ;
s0.i = 2LL;
s1.i = v94;
s0.i = fn3(s0.i,s1.i);
arcList(v67,0);arcList(v64,0);arcList(v61,0);
return s0.i;
block5238: ;
goto block5239;
block5239: ;
s0.i = v94;
s0.i = driverPeek(s0.i);
s1.i = 35LL;
s0.i = s0.i == s1.i;
int64_t v134 = s0.i;
s0.list = v64;
s0.i = s0.list.length;
s1.i = 1LL;
s0.i = calc('-',s0.i,s1.i,160);
int64_t v139 = s0.i;
goto block5396;
block5396: ;
s0.i = v139;
s1.i = 0LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block5408; else goto block5409;
block5409: ;
s0.i = 0;
goto block5410;
block5408: ;
s0.list = v64;
s1.i = v139;
if (s1.i < 0 || s1.i >= s0.list.length) {fprintf(stderr,"line 161: list range out of bounds\n");exit(1);}
s0.i = ((int64_t *)s0.list.store->items)[s1.i];
s1.i = v94;
s0.i = s0.i > s1.i;
goto block5410;
block5410: ;
if (s0.i) goto block5397; else goto block5398;
block5397: ;
s0.i = v139;
s1.i = 1LL;
s0.i = calc('-',s0.i,s1.i,162);
v139 = s0.i;
goto block5396;
block5398: ;
s0.i = v94;
s1.list = v64;
Cell s2;
s2.i = v139;
if (s2.i < 0 || s2.i >= s1.list.length) {fprintf(stderr,"line 163: list range out of bounds\n");exit(1);}
s1.i = ((int64_t *)s1.list.store->items)[s2.i];
s0.i = s0.i > s1.i;
if (s0.i) goto block5469; else goto block5470;
block5469: ;
s0.i = v134;
s0.i = !s0.i;
if (s0.i) goto block5512; else goto block5513;
block5513: ;
s0.i = 0;
goto block5514;
block5512: ;
s0.i = v139;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,164);
s1.list = v64;
s1.i = s1.list.length;
s0.i = s0.i < s1.i;
goto block5514;
block5514: ;
if (s0.i) goto block5505; else goto block5506;
block5505: ;
s0.i = 3LL;
s1.i = v94;
s0.i = fn3(s0.i,s1.i);
arcList(v67,0);arcList(v64,0);arcList(v61,0);
return s0.i;
block5506: ;
goto block5507;
block5507: ;
s0.i = v139;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,166);
v139 = s0.i;
s0.i = v139;
s1.i = 128LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block5621; else goto block5622;
block5621: ;
s0.i = 9LL;
s1.i = v94;
s0.i = fn3(s0.i,s1.i);
arcList(v67,0);arcList(v64,0);arcList(v61,0);
return s0.i;
block5622: ;
goto block5623;
block5623: ;
goto block5471;
block5470: ;
goto block5471;
block5471: ;
s0.i = driverHeader();
int64_t v237 = s0.i;
s0.i = v139;
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block5724; else goto block5725;
block5725: ;
s0.i = 0;
goto block5726;
block5724: ;
s0.i = v237;
s1.i = 1LL;
s0.i = s0.i == s1.i;
goto block5726;
block5726: ;
if (s0.i) goto block5713; else goto block5714;
block5713: ;
s0.i = 0LL;
v75 = s0.i;
goto block5715;
block5714: ;
goto block5715;
block5715: ;
s0.i = v69;
if (s0.i) goto block5776; else goto block5777;
block5777: ;
s0.i = 0;
goto block5778;
block5776: ;
s0.i = v71;
if (s0.i) goto block5789; else goto block5788;
block5789: ;
s0.i = 1;
goto block5790;
block5788: ;
s0.i = v139;
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block5808; else goto block5809;
block5809: ;
s0.i = 0;
goto block5810;
block5808: ;
s0.i = v73;
s0.i = !s0.i;
goto block5810;
block5810: ;
goto block5790;
block5790: ;
goto block5778;
block5778: ;
if (s0.i) goto block5773; else goto block5774;
block5773: ;
s0.i = 10LL;
fn6(s0.i);
goto block5775;
block5774: ;
goto block5775;
block5775: ;
s0.i = 0LL;
int64_t v296 = s0.i;
goto block5884;
block5884: ;
s0.i = v296;
s1.i = v139;
s2.i = 4LL;
s1.i = calc('*',s1.i,s2.i,175);
s0.i = s0.i < s1.i;
if (s0.i) goto block5885; else goto block5886;
block5885: ;
s0.i = 32LL;
fn6(s0.i);
s0.i = v296;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,177);
v296 = s0.i;
goto block5884;
block5886: ;
s0.i = v94;
s1.i = v139;
s2.i = 0LL;
s1.i = s1.i > s2.i;
if (s1.i) goto block5992; else goto block5993;
block5993: ;
s1.i = 0;
goto block5994;
block5992: ;
s1.list = v67;
s2.i = v139;
Cell s3;
s3.i = 1LL;
s2.i = calc('-',s2.i,s3.i,178);
if (s2.i < 0 || s2.i >= s1.list.length) {fprintf(stderr,"line 178: list range out of bounds\n");exit(1);}
s1.i = ((int64_t *)s1.list.store->items)[s2.i];
goto block5994;
block5994: ;
s2.i = 0LL;
s3.list = v61;
s0.i = fn8(s0.i,s1.i,s2.i,s3.list);
s0.i = 10LL;
fn6(s0.i);
s0.i = v134;
s0.i = !s0.i;
if (s0.i) goto block6069; else goto block6070;
block6069: ;
s0.i = v139;
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block6112; else goto block6113;
block6113: ;
s0.i = 0;
goto block6114;
block6112: ;
s0.i = v237;
s1.i = 2LL;
s0.i = s0.i == s1.i;
goto block6114;
block6114: ;
if (s0.i) goto block6133; else goto block6132;
block6133: ;
s0.i = 1;
goto block6134;
block6132: ;
s0.i = v139;
s1.i = 0LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block6152; else goto block6153;
block6153: ;
s0.i = 0;
goto block6154;
block6152: ;
s0.i = v237;
s1.i = 3LL;
s0.i = s0.i == s1.i;
goto block6154;
block6154: ;
goto block6134;
block6134: ;
int64_t v373 = s0.i;
s0.list = v64;
s0.i = s0.list.length;
s1.i = v139;
s2.i = 1LL;
s1.i = calc('+',s1.i,s2.i,182);
s0.i = s0.i != s1.i;
if (s0.i) goto block6221; else goto block6220;
block6221: ;
s0.i = 1;
goto block6222;
block6220: ;
s0.list = v64;
s1.i = v139;
if (s1.i < 0 || s1.i >= s0.list.length) {fprintf(stderr,"line 182: list range out of bounds\n");exit(1);}
s0.i = ((int64_t *)s0.list.store->items)[s1.i];
s1.i = v94;
s0.i = s0.i != s1.i;
goto block6222;
block6222: ;
if (s0.i) goto block6249; else goto block6248;
block6249: ;
s0.i = 1;
goto block6250;
block6248: ;
s0.list = v67;
s1.i = v139;
if (s1.i < 0 || s1.i >= s0.list.length) {fprintf(stderr,"line 182: list range out of bounds\n");exit(1);}
s0.i = ((int64_t *)s0.list.store->items)[s1.i];
s1.i = v373;
s0.i = s0.i != s1.i;
goto block6250;
block6250: ;
if (s0.i) goto block6181; else goto block6182;
block6181: ;
s0.list = v64;
s1.i = 0LL;
s2.i = v139;
if (s1.i < 0 || s2.i < s1.i || s2.i > s0.list.length) {fprintf(stderr,"line 183: list range out of bounds\n");exit(1);}
s0.list = list_copy(s0.list,s1.i,s2.i,s2.i-s1.i,sizeof(int64_t),tagAint);
List tmp409 = s0.list;
s1.i = v94;
s0.list = list_append(s0.list,&s1.i,sizeof(int64_t),tagAint);
arcList(tmp409,0);
List tmp411 = s0.list;
arcList(s0.list,1);
arcList(v64,0);
v64 = s0.list;
arcList(tmp411,0);
s0.list = v67;
s1.i = 0LL;
s2.i = v139;
if (s1.i < 0 || s2.i < s1.i || s2.i > s0.list.length) {fprintf(stderr,"line 184: list range out of bounds\n");exit(1);}
s0.list = list_copy(s0.list,s1.i,s2.i,s2.i-s1.i,sizeof(int64_t),tagAbool);
List tmp417 = s0.list;
s1.i = v373;
s0.list = list_append(s0.list,&s1.i,sizeof(int64_t),tagAbool);
arcList(tmp417,0);
List tmp419 = s0.list;
arcList(s0.list,1);
arcList(v67,0);
v67 = s0.list;
arcList(tmp419,0);
goto block6183;
block6182: ;
goto block6183;
block6183: ;
goto block6071;
block6070: ;
goto block6071;
block6071: ;
s0.i = 1;
v69 = s0.i;
s0.i = 0;
v71 = s0.i;
s0.i = v134;
if (s0.i) goto block6464; else goto block6465;
block6465: ;
s0.i = 0;
goto block6466;
block6464: ;
s0.i = v139;
s1.i = 0LL;
s0.i = s0.i == s1.i;
goto block6466;
block6466: ;
v73 = s0.i;
goto block5095;
block5095: ;
goto block5060;
block5062: ;
s0.i = v75;
arcList(v67,0);arcList(v64,0);arcList(v61,0);
return s0.i;
}
static void fn10(String * v1) {
block0: ;
Cell s0;
s0.p = v1;
s0.p = encode(s0.p);
String * tmp3 = s0.p;
#ifdef SIGPIPE
void (*saved4)(int) = signal(SIGPIPE,SIG_IGN);
#endif
s0.AIoError_63_ = ioStderr(s0.p);
#ifdef SIGPIPE
if(!s0.AIoError_63_.Apresent && saved4!=SIG_ERR)signal(SIGPIPE,saved4);
#endif
arc(tmp3,0);
AIoError_63_ tmp4 = s0.AIoError_63_;
arcAIoError_63_(tmp4,0);
return;
}
static void fn11(int64_t v1) {
block0: ;
Cell s0;
s0.i = v1;
s0.i = driverField(s0.i);
int64_t v4 = s0.i;
s0.i = v1;
Cell s1;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,196);
s0.i = driverField(s0.i);
int64_t v9 = s0.i;
s0.i = v1;
s1.i = 2LL;
s0.i = calc('+',s0.i,s1.i,197);
s0.i = driverField(s0.i);
int64_t v14 = s0.i;
s0.i = v1;
s1.i = 3LL;
s0.i = calc('+',s0.i,s1.i,198);
s0.i = driverField(s0.i);
int64_t v19 = s0.i;
static String literal20 = {0,"\042\154\151\156\145\042\072",7}; s0.p = &literal20;
s1.i = v4;
Cell s2;
static String literal22 = {0,"\054\042\143\157\154\165\155\156\042\072",10}; s2.p = &literal22;
Cell s3;
s3.i = v9;
Cell s4;
static String literal24 = {0,"\054\042\163\164\141\162\164\042\072",9}; s4.p = &literal24;
Cell s5;
s5.i = v14;
Cell s6;
static String literal26 = {0,"\054\042\145\156\144\042\072",7}; s6.p = &literal26;
Cell s7;
s7.i = v19;
Cell s8;
static String literal28 = {0,"",0}; s8.p = &literal28;
s0.p = build_string(((Part[]){
view(s0.p),
decimal((char[21]){0},s1.i),
view(s2.p),
decimal((char[21]){0},s3.i),
view(s4.p),
decimal((char[21]){0},s5.i),
view(s6.p),
decimal((char[21]){0},s7.i),
view(s8.p),
}),9,199,17,8489,8557);
String * tmp29 = s0.p;
fn10(s0.p);
arc(tmp29,0);
return;
}
static int64_t fn12(void) {
block0: ;
Cell s0;
s0.i = 12LL;
s0.i = driverField(s0.i);
int64_t v3 = s0.i;
static String literal4 = {0,"\173\042\166\145\162\163\151\157\156\042\072\062\054\042\143\157\144\145\042\072\042\105",22}; s0.p = &literal4;
fn10(s0.p);
s0.i = v3;
Cell s1;
s1.i = 100LL;
s0.i = s0.i < s1.i;
if (s0.i) goto block7009; else goto block7010;
block7009: ;
static String literal11 = {0,"\060",1}; s0.p = &literal11;
fn10(s0.p);
goto block7011;
block7010: ;
goto block7011;
block7011: ;
s0.i = v3;
s1.i = 10LL;
s0.i = s0.i < s1.i;
if (s0.i) goto block7057; else goto block7058;
block7057: ;
static String literal22 = {0,"\060",1}; s0.p = &literal22;
fn10(s0.p);
goto block7059;
block7058: ;
goto block7059;
block7059: ;
static String literal28 = {0,"",0}; s0.p = &literal28;
s1.i = v3;
Cell s2;
static String literal30 = {0,"\042\054\042\146\151\154\145\042\072",9}; s2.p = &literal30;
s0.p = build_string(((Part[]){
view(s0.p),
decimal((char[21]){0},s1.i),
view(s2.p),
}),3,210,17,8903,8923);
String * tmp31 = s0.p;
fn10(s0.p);
arc(tmp31,0);
s0.i = 13LL;
s0.i = driverField(s0.i);
static String literal36 = {0,"\054",1}; s0.p = &literal36;
fn10(s0.p);
s0.i = 0LL;
fn11(s0.i);
static String literal40 = {0,"\054\042\155\145\163\163\141\147\145\042\072",11}; s0.p = &literal40;
fn10(s0.p);
s0.i = 14LL;
s0.i = driverField(s0.i);
static String literal45 = {0,"\054\042\162\145\154\141\164\145\144\042\072\133",12}; s0.p = &literal45;
fn10(s0.p);
s0.i = 4LL;
s0.i = driverField(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
int64_t v51 = s0.i;
s0.i = v51;
if (s0.i) goto block7337; else goto block7338;
block7337: ;
static String literal55 = {0,"\173",1}; s0.p = &literal55;
fn10(s0.p);
s0.i = 15LL;
s0.i = driverField(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block7373; else goto block7374;
block7373: ;
static String literal63 = {0,"\042\146\151\154\145\042\072",7}; s0.p = &literal63;
fn10(s0.p);
s0.i = 16LL;
s0.i = driverField(s0.i);
static String literal68 = {0,"\054",1}; s0.p = &literal68;
fn10(s0.p);
goto block7375;
block7374: ;
goto block7375;
block7375: ;
s0.i = 4LL;
fn11(s0.i);
static String literal76 = {0,"\175",1}; s0.p = &literal76;
fn10(s0.p);
goto block7339;
block7338: ;
goto block7339;
block7339: ;
s0.i = 8LL;
s0.i = driverField(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block7529; else goto block7530;
block7529: ;
s0.i = v51;
if (s0.i) goto block7565; else goto block7566;
block7565: ;
static String literal91 = {0,"\054",1}; s0.p = &literal91;
fn10(s0.p);
goto block7567;
block7566: ;
goto block7567;
block7567: ;
static String literal97 = {0,"\173",1}; s0.p = &literal97;
fn10(s0.p);
s0.i = 8LL;
fn11(s0.i);
static String literal101 = {0,"\175",1}; s0.p = &literal101;
fn10(s0.p);
goto block7531;
block7530: ;
goto block7531;
block7531: ;
static String literal107 = {0,"\135\054\042\145\170\160\145\143\164\145\144\042\072",13}; s0.p = &literal107;
fn10(s0.p);
s0.i = 17LL;
s0.i = driverField(s0.i);
static String literal112 = {0,"\054\042\162\145\143\145\151\166\145\144\042\072",12}; s0.p = &literal112;
fn10(s0.p);
s0.i = 18LL;
s0.i = driverField(s0.i);
static String literal117 = {0,"\054\042\163\165\147\147\145\163\164\151\157\156\042\072",14}; s0.p = &literal117;
fn10(s0.p);
s0.i = 19LL;
s0.i = driverField(s0.i);
static String literal122 = {0,"\175\012",2}; s0.p = &literal122;
fn10(s0.p);
s0.i = 1LL;
return s0.i;
}
static int64_t fn13(int64_t v1) {
block0: ;
Cell s0;
s0.i = driverTemporary();
int64_t v3 = s0.i;
s0.i = v3;
Cell s1;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block7933; else goto block7934;
block7933: ;
s0.i = v3;
return s0.i;
block7934: ;
goto block7935;
block7935: ;
s0.i = driverLink();
int64_t v17 = s0.i;
s0.i = v17;
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block8001; else goto block8002;
block8001: ;
s0.i = v1;
if (s0.i) goto block8025; else goto block8026;
block8025: ;
s0.i = driverExecute();
v17 = s0.i;
goto block8027;
block8026: ;
s0.i = driverCases();
v17 = s0.i;
goto block8027;
block8027: ;
goto block8003;
block8002: ;
goto block8003;
block8003: ;
s0.i = driverCleanup();
int64_t v39 = s0.i;
s0.i = v17;
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block8141; else goto block8142;
block8141: ;
s0.i = v39;
return s0.i;
block8142: ;
goto block8143;
block8143: ;
s0.i = v17;
return s0.i;
}
static int64_t fn14(void) {
block0: ;
Cell s0;
s0.i = 0LL;
IoResult result2 = ioArgument(s0.i);
s0.A_95__95_argument = (A_95__95_argument){result2.r0,result2.r1};
A_95__95_argument tmp2 = s0.A_95__95_argument;
arcA_95__95_argument(s0.A_95__95_argument,1);
A_95__95_argument v3 = s0.A_95__95_argument;
arcA_95__95_argument(tmp2,0);
s0.A_95__95_argument = v3;
{String * projected = s0.A_95__95_argument.Ar0; s0.p = projected;}
arc(s0.p,1);
String * tmp5 = s0.p;
Cell s1;
s1.A_95__95_argument = v3;
{AIoError_63_ projected = s1.A_95__95_argument.Ar1; s1.AIoError_63_ = projected;}
arcAIoError_63_(s1.AIoError_63_,1);
AIoError_63_ tmp7 = s1.AIoError_63_;
arcAIoError_63_(s1.AIoError_63_,1);
arcA_95__95_argument(v3,0);
AIoError_63_ v9 = s1.AIoError_63_;
arcAIoError_63_(tmp7,0);
arc(s0.p,1);
String * v10 = s0.p;
arc(tmp5,0);
s0.AIoError_63_ = v9;
{int64_t projected = s0.AIoError_63_.Apresent; s0.i = projected;}
if (s0.i) goto block8269; else goto block8270;
block8269: ;
s0.i = 2LL;
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8270: ;
goto block8271;
block8271: ;
s0.p = v10;
static String literal23 = {0,"\162\145\156\144\145\162",6}; s1.p = &literal23;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8309; else goto block8310;
block8309: ;
s0.i = fn12();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8310: ;
goto block8311;
block8311: ;
s0.p = v10;
static String literal35 = {0,"\146\157\162\155\141\164",6}; s1.p = &literal35;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8357; else goto block8358;
block8357: ;
s0.i = fn9();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8358: ;
goto block8359;
block8359: ;
s0.p = v10;
static String literal47 = {0,"\146\155\164",3}; s1.p = &literal47;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8417; else goto block8416;
block8417: ;
s0.i = 1;
goto block8418;
block8416: ;
s0.p = v10;
static String literal55 = {0,"\146\155\164\055\144\162\151\166\145\162",10}; s1.p = &literal55;
s0.i = same(s0.p,s1.p);
goto block8418;
block8418: ;
if (s0.i) goto block8405; else goto block8406;
block8405: ;
s0.i = driverFormat();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8406: ;
goto block8407;
block8407: ;
s0.p = v10;
static String literal69 = {0,"\164\157\153\145\156\163",6}; s1.p = &literal69;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8481; else goto block8480;
block8481: ;
s0.i = 1;
goto block8482;
block8480: ;
s0.p = v10;
static String literal77 = {0,"\160\141\162\163\145",5}; s1.p = &literal77;
s0.i = same(s0.p,s1.p);
goto block8482;
block8482: ;
if (s0.i) goto block8497; else goto block8496;
block8497: ;
s0.i = 1;
goto block8498;
block8496: ;
s0.p = v10;
static String literal87 = {0,"\164\171\160\145\143\150\145\143\153",9}; s1.p = &literal87;
s0.i = same(s0.p,s1.p);
goto block8498;
block8498: ;
if (s0.i) goto block8469; else goto block8470;
block8469: ;
s0.i = driverScan();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8470: ;
goto block8471;
block8471: ;
s0.p = v10;
static String literal101 = {0,"\160\141\162\151\164\171",6}; s1.p = &literal101;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8549; else goto block8550;
block8549: ;
s0.i = driverParity();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8550: ;
goto block8551;
block8551: ;
s0.p = v10;
static String literal113 = {0,"\143\157\156\146\157\162\155\141\156\143\145",11}; s1.p = &literal113;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8597; else goto block8598;
block8597: ;
s0.i = driverConformance();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8598: ;
goto block8599;
block8599: ;
s0.p = v10;
static String literal125 = {0,"\162\165\156",3}; s1.p = &literal125;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8645; else goto block8646;
block8645: ;
s0.i = 2LL;
IoResult result130 = ioArgument(s0.i);
s0.A_95__95_argument = (A_95__95_argument){result130.r0,result130.r1};
A_95__95_argument tmp130 = s0.A_95__95_argument;
arcA_95__95_argument(s0.A_95__95_argument,1);
A_95__95_argument v131 = s0.A_95__95_argument;
arcA_95__95_argument(tmp130,0);
s0.A_95__95_argument = v131;
{String * projected = s0.A_95__95_argument.Ar0; s0.p = projected;}
arc(s0.p,1);
String * tmp133 = s0.p;
s1.A_95__95_argument = v131;
{AIoError_63_ projected = s1.A_95__95_argument.Ar1; s1.AIoError_63_ = projected;}
arcAIoError_63_(s1.AIoError_63_,1);
AIoError_63_ tmp135 = s1.AIoError_63_;
arcAIoError_63_(s1.AIoError_63_,1);
arcA_95__95_argument(v131,0);
AIoError_63_ v137 = s1.AIoError_63_;
arcAIoError_63_(tmp135,0);
arc(s0.p,1);
String * v138 = s0.p;
arc(tmp133,0);
s0.AIoError_63_ = v137;
{int64_t projected = s0.AIoError_63_.Apresent; s0.i = projected;}
if (s0.i) goto block8709; else goto block8710;
block8709: ;
s0.AIoError_63_ = v137;
{AIoError projected = s0.AIoError_63_.Avalue; s0.AIoError = projected;}
arcAIoError(s0.AIoError,1);
AIoError tmp144 = s0.AIoError;
s1.AIoError = (AIoError){.tag=0,};
arcAIoError(s1.AIoError,1);
AIoError tmp145 = s1.AIoError;
s0.i = !eqAIoError(s0.AIoError,s1.AIoError);
arcAIoError(tmp144,0);
arcAIoError(tmp145,0);
if (s0.i) goto block8733; else goto block8734;
block8733: ;
s0.i = driverUsage();
arc(v138,0);arcAIoError_63_(v137,0);arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8734: ;
goto block8735;
block8735: ;
goto block8711;
block8710: ;
s0.p = v138;
static String literal161 = {0,"\055\055",2}; s1.p = &literal161;
s0.i = !same(s0.p,s1.p);
if (s0.i) goto block8805; else goto block8806;
block8805: ;
s0.i = driverUsage();
arc(v138,0);arcAIoError_63_(v137,0);arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8806: ;
goto block8807;
block8807: ;
goto block8711;
block8711: ;
arc(v138,0);arcAIoError_63_(v137,0);
goto block8647;
block8646: ;
goto block8647;
block8647: ;
s0.p = v10;
static String literal183 = {0,"\144\162\151\166\145\162\055\151\162",9}; s1.p = &literal183;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8861; else goto block8862;
block8861: ;
s0.i = driverIr();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8862: ;
goto block8863;
block8863: ;
s0.i = driverOpen();
int64_t v195 = s0.i;
s0.i = v195;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block8937; else goto block8938;
block8937: ;
s0.i = v195;
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8938: ;
goto block8939;
block8939: ;
s0.p = v10;
static String literal210 = {0,"\163\143\141\156\156\145\162\055\151\162",10}; s1.p = &literal210;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8989; else goto block8988;
block8989: ;
s0.i = 1;
goto block8990;
block8988: ;
s0.p = v10;
static String literal218 = {0,"\144\162\151\166\145\162\055\160\162\157\152\145\143\164\055\151\162",17}; s1.p = &literal218;
s0.i = same(s0.p,s1.p);
goto block8990;
block8990: ;
if (s0.i) goto block8977; else goto block8978;
block8977: ;
s0.i = driverIr();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block8978: ;
goto block8979;
block8979: ;
s0.p = v10;
static String literal233 = {0,"\162\145\163\157\154\166\145",7}; s1.p = &literal233;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9053; else goto block9052;
block9053: ;
s0.i = 1;
goto block9054;
block9052: ;
s0.p = v10;
static String literal241 = {0,"\143\150\145\143\153\055\141\162\156\151\145",11}; s1.p = &literal241;
s0.i = same(s0.p,s1.p);
goto block9054;
block9054: ;
if (s0.i) goto block9069; else goto block9068;
block9069: ;
s0.i = 1;
goto block9070;
block9068: ;
s0.p = v10;
static String literal251 = {0,"\143\150\145\143\153\055\144\162\151\166\145\162",12}; s1.p = &literal251;
s0.i = same(s0.p,s1.p);
goto block9070;
block9070: ;
if (s0.i) goto block9041; else goto block9042;
block9041: ;
s0.i = driverResolve();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9042: ;
goto block9043;
block9043: ;
s0.p = v10;
static String literal266 = {0,"\144\145\163\143\162\151\142\145",8}; s1.p = &literal266;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9133; else goto block9132;
block9133: ;
s0.i = 1;
goto block9134;
block9132: ;
s0.p = v10;
static String literal274 = {0,"\143\157\156\164\145\170\164",7}; s1.p = &literal274;
s0.i = same(s0.p,s1.p);
goto block9134;
block9134: ;
if (s0.i) goto block9121; else goto block9122;
block9121: ;
s0.i = driverCheck();
int64_t v281 = s0.i;
s0.i = v281;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9189; else goto block9190;
block9189: ;
s0.i = v281;
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9190: ;
goto block9191;
block9191: ;
s0.i = driverInspect();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9122: ;
goto block9123;
block9123: ;
s0.p = v10;
static String literal306 = {0,"\154\141\171\157\165\164",6}; s1.p = &literal306;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9253; else goto block9254;
block9253: ;
s0.i = driverCheck();
int64_t v311 = s0.i;
s0.i = v311;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9305; else goto block9306;
block9305: ;
s0.i = v311;
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9306: ;
goto block9307;
block9307: ;
s0.i = driverLayout();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9254: ;
goto block9255;
block9255: ;
s0.p = v10;
static String literal336 = {0,"\151\162",2}; s1.p = &literal336;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9381; else goto block9380;
block9381: ;
s0.i = 1;
goto block9382;
block9380: ;
s0.p = v10;
static String literal344 = {0,"\151\162\055\157\160\164",6}; s1.p = &literal344;
s0.i = same(s0.p,s1.p);
goto block9382;
block9382: ;
if (s0.i) goto block9397; else goto block9396;
block9397: ;
s0.i = 1;
goto block9398;
block9396: ;
s0.p = v10;
static String literal354 = {0,"\145\155\151\164\055\151\162",7}; s1.p = &literal354;
s0.i = same(s0.p,s1.p);
goto block9398;
block9398: ;
if (s0.i) goto block9369; else goto block9370;
block9369: ;
s0.i = driverCheck();
s0.i = driverIr();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9370: ;
goto block9371;
block9371: ;
s0.p = v10;
static String literal371 = {0,"\143\150\145\143\153",5}; s1.p = &literal371;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9477; else goto block9478;
block9477: ;
s0.i = 2LL;
IoResult result376 = ioArgument(s0.i);
s0.A_95__95_argument = (A_95__95_argument){result376.r0,result376.r1};
A_95__95_argument tmp376 = s0.A_95__95_argument;
arcA_95__95_argument(s0.A_95__95_argument,1);
A_95__95_argument v377 = s0.A_95__95_argument;
arcA_95__95_argument(tmp376,0);
s0.A_95__95_argument = v377;
{String * projected = s0.A_95__95_argument.Ar0; s0.p = projected;}
arc(s0.p,1);
String * tmp379 = s0.p;
s1.A_95__95_argument = v377;
{AIoError_63_ projected = s1.A_95__95_argument.Ar1; s1.AIoError_63_ = projected;}
arcAIoError_63_(s1.AIoError_63_,1);
AIoError_63_ tmp381 = s1.AIoError_63_;
arcAIoError_63_(s1.AIoError_63_,1);
arcA_95__95_argument(v377,0);
AIoError_63_ v383 = s1.AIoError_63_;
arcAIoError_63_(tmp381,0);
arc(s0.p,1);
String * v384 = s0.p;
arc(tmp379,0);
s0.i = driverCheck();
int64_t v386 = s0.i;
s0.AIoError_63_ = v383;
{int64_t projected = s0.AIoError_63_.Apresent; s0.i = projected;}
if (s0.i) goto block9569; else goto block9570;
block9569: ;
s0.i = v386;
arc(v384,0);arcAIoError_63_(v383,0);arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9570: ;
goto block9571;
block9571: ;
s0.i = v386;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9609; else goto block9610;
block9609: ;
s0.i = v386;
arc(v384,0);arcAIoError_63_(v383,0);arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9610: ;
goto block9611;
block9611: ;
s0.p = v384;
static String literal419 = {0,"\055\055\163\164\141\164\163",7}; s1.p = &literal419;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9649; else goto block9650;
block9649: ;
s0.i = driverStats();
arc(v384,0);arcAIoError_63_(v383,0);arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9650: ;
goto block9651;
block9651: ;
static String literal434 = {0,"\173\042\166\145\162\163\151\157\156\042\072\062\054\042\145\162\162\157\162\163\042\072\133\135\175\012",26}; s0.p = &literal434;
s0.p = encode(s0.p);
String * tmp435 = s0.p;
#ifdef SIGPIPE
void (*saved436)(int) = signal(SIGPIPE,SIG_IGN);
#endif
s0.AIoError_63_ = ioStdout(s0.p);
#ifdef SIGPIPE
if(!s0.AIoError_63_.Apresent && saved436!=SIG_ERR)signal(SIGPIPE,saved436);
#endif
arc(tmp435,0);
AIoError_63_ tmp436 = s0.AIoError_63_;
arcAIoError_63_(s0.AIoError_63_,1);
AIoError_63_ v437 = s0.AIoError_63_;
arcAIoError_63_(tmp436,0);
s0.AIoError_63_ = v437;
{int64_t projected = s0.AIoError_63_.Apresent; s0.i = projected;}
if (s0.i) goto block9749; else goto block9750;
block9749: ;
s0.i = 2LL;
arcAIoError_63_(v437,0);arc(v384,0);arcAIoError_63_(v383,0);arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9750: ;
goto block9751;
block9751: ;
s0.i = 0LL;
arcAIoError_63_(v437,0);arc(v384,0);arcAIoError_63_(v383,0);arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9478: ;
goto block9479;
block9479: ;
s0.p = v10;
static String literal467 = {0,"\164\145\163\164\055\151\162",7}; s1.p = &literal467;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9817; else goto block9816;
block9817: ;
s0.i = 1;
goto block9818;
block9816: ;
s0.p = v10;
static String literal475 = {0,"\142\145\156\143\150\055\151\162",8}; s1.p = &literal475;
s0.i = same(s0.p,s1.p);
goto block9818;
block9818: ;
if (s0.i) goto block9805; else goto block9806;
block9805: ;
s0.i = driverCheck();
int64_t v482 = s0.i;
s0.i = v482;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9873; else goto block9874;
block9873: ;
s0.i = v482;
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9874: ;
goto block9875;
block9875: ;
s0.i = driverIr();
int64_t v498 = s0.i;
s0.i = v498;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9941; else goto block9942;
block9941: ;
s0.i = v498;
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9942: ;
goto block9943;
block9943: ;
s0.i = 0;
s0.i = fn13(s0.i);
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block9806: ;
goto block9807;
block9807: ;
s0.i = driverGenerate();
int64_t v526 = s0.i;
s0.i = v526;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block10037; else goto block10038;
block10037: ;
s0.i = v526;
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block10038: ;
goto block10039;
block10039: ;
s0.p = v10;
static String literal542 = {0,"\145\155\151\164\055\143",6}; s1.p = &literal542;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block10089; else goto block10088;
block10089: ;
s0.i = 1;
goto block10090;
block10088: ;
s0.p = v10;
static String literal550 = {0,"\144\162\151\166\145\162\055\143",8}; s1.p = &literal550;
s0.i = same(s0.p,s1.p);
goto block10090;
block10090: ;
if (s0.i) goto block10077; else goto block10078;
block10077: ;
s0.i = driverPublish();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block10078: ;
goto block10079;
block10079: ;
s0.p = v10;
static String literal566 = {0,"\142\165\151\154\144",5}; s1.p = &literal566;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block10141; else goto block10142;
block10141: ;
s0.i = driverDestination();
int64_t v571 = s0.i;
s0.i = v571;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block10193; else goto block10194;
block10193: ;
s0.i = v571;
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block10194: ;
goto block10195;
block10195: ;
s0.i = driverLink();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block10142: ;
goto block10143;
block10143: ;
s0.p = v10;
static String literal598 = {0,"\145\170\160\154\141\151\156",7}; s1.p = &literal598;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block10257; else goto block10258;
block10257: ;
s0.i = driverFlush();
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
block10258: ;
goto block10259;
block10259: ;
s0.p = v10;
static String literal612 = {0,"\162\165\156",3}; s1.p = &literal612;
s0.i = same(s0.p,s1.p);
s0.i = fn13(s0.i);
arc(v10,0);arcAIoError_63_(v9,0);
return s0.i;
}
int main(int argc,char **argv){ioCount=argc-1; ioArgs=argv+1;
block0: ;
Cell s0;
s0.i = fn14();
ioStatus(s0.i);
#if defined(ARNIE_LIST_STATS) && !defined(main)
fprintf(stderr,"LIST copied_bytes=%zu capacity_changes=%zu\n",list_copied_bytes,list_capacity_changes);
#endif
#ifdef ARNIE_ARC_STATS
if(arc_report()) return 1;
#endif
return ioExit;
}
