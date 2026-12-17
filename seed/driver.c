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


static void arc(String *s, int retain) {
    if (!s->refs) return;
#ifdef ARNIE_ARC_STATS
    if (retain) ++arc_retains;
    else ++arc_releases;
#endif
    if (retain) {
        if (s->refs == SIZE_MAX) abort();
        ++s->refs;
    } else if (!--s->refs) {
#ifdef ARC_FREE
        ARC_FREE(s->bytes);
#endif
#ifdef ARNIE_ARC_STATS
        if (s->prev) s->prev->next = s->next;
        else arc_head = s->next;
        if (s->next) s->next->prev = s->prev;
        arc_bytes -= s->size;
#endif
#if defined(ARNIE_ARC_STATS) || defined(main)
        --arc_live;
#endif
        free(s);
    }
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
    return a->length == b->length && !memcmp(a->bytes,b->bytes,a->length);
}


#ifdef ARNIE_ARC_STATS
static String *build_string(const Part *parts, size_t count,
                            int line, int column, size_t start, size_t end) {
#else
#define build_string(parts,count,...) join_strings(parts,count)
static String *join_strings(const Part *parts, size_t count) {
#endif
    size_t length = 0;
    for (size_t i=0; i<count; ++i) {
        size_t n = parts[i].length;
        if (n > SIZE_MAX - length || n > INT64_MAX - length) abort();
        length += n;
    }
    if (length > SIZE_MAX - sizeof(String) - 1) abort();
    size_t size = sizeof(String) + length + 1;
    String *s = arnie_request(malloc(size),size);
    if (!s) abort();
    char *p = (char *)(s+1);
    size_t offset = 0;
    for (size_t i=0; i<count; ++i) {
        size_t n = parts[i].length;
        memcpy(p+offset,parts[i].bytes,n);
        offset += n;
    }
    p[offset] = 0;
    *s = (String){.refs=1,.bytes=p,.length=offset};
#ifdef ARNIE_ARC_STATS
    s->line = line;
    s->column = column;
    s->start = start;
    s->end = end;
    s->size = size;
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

static List list_append(List a, void *item, size_t width, int type) {
    if (a.length == INT64_MAX || (uint64_t)a.length >= SIZE_MAX/width) abort();
    size_t n = (size_t)a.length;
    Storage *s = a.store;
    size_t capacity = n < SIZE_MAX/width/2 ? 2*n+1 : n+1;
    // A sole remaining shorter prefix can still have initialized slots after it.
    if (s && s->refs == 1 && n == s->used) {
        if (n == s->capacity) {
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
        a = list_copy(a,0,a.length,capacity,width,type);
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
} ABoundary;
typedef ABoundary Enum0;
static void arcABoundary(ABoundary x,int mode){switch(x.tag){}}
static int eqABoundary(ABoundary x,ABoundary y){if(x.tag!=y.tag)return 0;switch(x.tag){default:return 1;}}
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

enum { tagAint = 0 };
enum { tagAbool = 1 };
static void element_arc(int type,void *item,int mode){switch(type){
case 0: break;
case 1: break;
default:abort();}}
typedef union { int64_t i; double f; String *p; AIoError AIoError;AIoError_63_ AIoError_63_;A_95__95_argument A_95__95_argument;A_95__95_data A_95__95_data;A_95__95_handle A_95__95_handle;ABoundary ABoundary;List list;} Cell;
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
static int64_t fn6(int64_t v1);
static void fn7(int64_t v1);
static int64_t fn8(int64_t v2,int64_t v1);
static int64_t fn9(int64_t v3,int64_t v2,int64_t v1);
static int64_t fn10(void);
static void fn11(String * v1);
static void fn12(int64_t v1);
static int64_t fn13(void);
static int64_t fn14(int64_t v1);
static int64_t fn15(void);
static int64_t fn0(int64_t v1) {
int64_t mark = ioSerial;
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
ioCleanup(mark);
return s0.i;
}
static int64_t fn1(int64_t v1) {
int64_t mark = ioSerial;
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
ioCleanup(mark);
return s0.i;
}
static int64_t fn2(int64_t v1) {
int64_t mark = ioSerial;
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
ioCleanup(mark);
return s0.i;
}
static int64_t fn3(int64_t v2,int64_t v1) {
int64_t mark = ioSerial;
block0: ;
Cell s0;
s0.i = v1;
s0.i = driverMark(s0.i);
s0.i = v2;
s0.i = driverFault(s0.i);
ioCleanup(mark);
return s0.i;
}
static int64_t fn4(int64_t v1) {
int64_t mark = ioSerial;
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
ioCleanup(mark);
return s0.i;
}
static int64_t fn5(int64_t v2,String * v1) {
int64_t mark = ioSerial;
arc(v1,1);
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
arc(v5,0);arc(v1,0);
ioCleanup(mark);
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
arc(v5,0);arc(v1,0);
ioCleanup(mark);
return s0.i;
}
static int64_t fn6(int64_t v1) {
int64_t mark = ioSerial;
block0: ;
Cell s0;
s0.i = v1;
s0.i = fn4(s0.i);
int64_t v4 = s0.i;
s0.i = v4;
s0.i = driverPeek(s0.i);
s0.i = fn0(s0.i);
s0.i = !s0.i;
if (s0.i) goto block1041; else goto block1042;
block1041: ;
s0.i = 0;
ioCleanup(mark);
return s0.i;
block1042: ;
goto block1043;
block1043: ;
goto block1100;
block1100: ;
s0.i = v4;
s0.i = driverPeek(s0.i);
s0.i = fn2(s0.i);
if (s0.i) goto block1101; else goto block1102;
block1101: ;
s0.i = v4;
Cell s1;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,44);
v4 = s0.i;
goto block1100;
block1102: ;
s0.i = v4;
s0.i = fn4(s0.i);
v4 = s0.i;
s0.i = v4;
s0.i = driverPeek(s0.i);
s1.i = 61LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block1212; else goto block1213;
block1213: ;
s0.i = 0;
goto block1214;
block1212: ;
s0.i = v4;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,46);
s0.i = driverPeek(s0.i);
s1.i = 61LL;
s0.i = s0.i != s1.i;
goto block1214;
block1214: ;
ioCleanup(mark);
return s0.i;
}
static void fn7(int64_t v1) {
int64_t mark = ioSerial;
block0: ;
Cell s0;
s0.i = v1;
s0.i = driverPut(s0.i);
ioCleanup(mark);
return;
}
static int64_t fn8(int64_t v2,int64_t v1) {
int64_t mark = ioSerial;
block0: ;
Cell s0;
s0.i = v2;
int64_t v4 = s0.i;
goto block1428;
block1428: ;
s0.i = v4;
s0.i = driverPeek(s0.i);
Cell s1;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block1429; else goto block1430;
block1429: ;
s0.i = v4;
s0.i = driverPeek(s0.i);
int64_t v15 = s0.i;
s0.i = v15;
fn7(s0.i);
s0.i = v4;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,58);
v4 = s0.i;
s0.i = v15;
s1.i = 34LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block1533; else goto block1534;
block1533: ;
s0.i = v4;
ioCleanup(mark);
return s0.i;
block1534: ;
goto block1535;
block1535: ;
s0.i = v15;
s1.i = 92LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block1584; else goto block1585;
block1585: ;
s0.i = 0;
goto block1586;
block1584: ;
s0.i = v4;
s0.i = driverPeek(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
goto block1586;
block1586: ;
if (s0.i) goto block1573; else goto block1574;
block1573: ;
s0.i = v4;
s0.i = driverPeek(s0.i);
fn7(s0.i);
s0.i = v4;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,63);
v4 = s0.i;
goto block1575;
block1574: ;
goto block1575;
block1575: ;
s0.i = v15;
s1.i = 123LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block1677; else goto block1678;
block1677: ;
s0.i = v1;
s1.i = 128LL;
s0.i = s0.i >= s1.i;
if (s0.i) goto block1701; else goto block1702;
block1701: ;
s0.i = 8LL;
s1.i = v4;
Cell s2;
s2.i = 1LL;
s1.i = calc('-',s1.i,s2.i,66);
s0.i = fn3(s0.i,s1.i);
ioCleanup(mark);
return s0.i;
block1702: ;
goto block1703;
block1703: ;
s0.i = v4;
s1.i = 0;
s2.i = v1;
Cell s3;
s3.i = 1LL;
s2.i = calc('+',s2.i,s3.i,67);
s0.i = fn9(s0.i,s1.i,s2.i);
v4 = s0.i;
s0.i = 125LL;
fn7(s0.i);
s0.i = v4;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,69);
v4 = s0.i;
goto block1679;
block1678: ;
goto block1679;
block1679: ;
goto block1428;
block1430: ;
s0.i = 6LL;
s1.i = v4;
s0.i = fn3(s0.i,s1.i);
ioCleanup(mark);
return s0.i;
}
static int64_t fn9(int64_t v3,int64_t v2,int64_t v1) {
int64_t mark = ioSerial;
block0: ;
Cell s0;
s0.i = v3;
Cell s1;
static String literal5 = {0,"\124\125\122\116\040",5}; s1.p = &literal5;
s0.i = fn5(s0.i,s1.p);
if (s0.i) goto block2009; else goto block2008;
block2009: ;
s0.i = 1;
goto block2010;
block2008: ;
s0.i = v3;
static String literal13 = {0,"\114\105\101\122\116",5}; s1.p = &literal13;
s0.i = fn5(s0.i,s1.p);
goto block2010;
block2010: ;
if (s0.i) goto block2037; else goto block2036;
block2037: ;
s0.i = 1;
goto block2038;
block2036: ;
s0.i = v3;
static String literal23 = {0,"\104\117\040",3}; s1.p = &literal23;
s0.i = fn5(s0.i,s1.p);
goto block2038;
block2038: ;
int64_t v27 = s0.i;
s0.ABoundary = (ABoundary){.tag=0,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp28 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
ABoundary v29 = s0.ABoundary;
arcABoundary(tmp28,0);
s0.i = 0LL;
int64_t v31 = s0.i;
s0.i = v3;
s0.i = fn4(s0.i);
int64_t v34 = s0.i;
goto block2152;
block2152: ;
s0.i = v34;
s0.i = driverPeek(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block2153; else goto block2154;
block2153: ;
s0.i = v34;
s0.i = driverPeek(s0.i);
int64_t v45 = s0.i;
s0.i = v1;
s1.i = 0LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block2232; else goto block2233;
block2233: ;
s0.i = 0;
goto block2234;
block2232: ;
s0.i = v31;
s1.i = 0LL;
s0.i = s0.i == s1.i;
goto block2234;
block2234: ;
if (s0.i) goto block2248; else goto block2249;
block2249: ;
s0.i = 0;
goto block2250;
block2248: ;
s0.i = v45;
s1.i = 125LL;
s0.i = s0.i == s1.i;
goto block2250;
block2250: ;
if (s0.i) goto block2221; else goto block2222;
block2221: ;
s0.i = v34;
arcABoundary(v29,0);
ioCleanup(mark);
return s0.i;
block2222: ;
goto block2223;
block2223: ;
s0.i = v45;
s1.i = 35LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block2293; else goto block2294;
block2293: ;
s0.i = v1;
s1.i = 0LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block2317; else goto block2318;
block2317: ;
s0.i = 7LL;
s1.i = v34;
s0.i = fn3(s0.i,s1.i);
arcABoundary(v29,0);
ioCleanup(mark);
return s0.i;
block2318: ;
goto block2319;
block2319: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=0,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp110 = s1.ABoundary;
s0.i = !eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp110,0);
if (s0.i) goto block2377; else goto block2378;
block2377: ;
s0.i = 32LL;
fn7(s0.i);
s0.i = 32LL;
fn7(s0.i);
goto block2379;
block2378: ;
goto block2379;
block2379: ;
goto block2452;
block2452: ;
s0.i = v34;
s0.i = driverPeek(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block2453; else goto block2454;
block2453: ;
s0.i = v34;
s0.i = driverPeek(s0.i);
fn7(s0.i);
s0.i = v34;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,89);
v34 = s0.i;
goto block2452;
block2454: ;
s0.i = v34;
arcABoundary(v29,0);
ioCleanup(mark);
return s0.i;
block2294: ;
goto block2295;
block2295: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=0,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp153 = s1.ABoundary;
s0.i = eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp153,0);
if (s0.i) goto block2585; else goto block2584;
block2585: ;
s0.i = 1;
goto block2586;
block2584: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=4,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp161 = s1.ABoundary;
s0.i = eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp161,0);
goto block2586;
block2586: ;
if (s0.i) goto block2609; else goto block2608;
block2609: ;
s0.i = 1;
goto block2610;
block2608: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=6,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp171 = s1.ABoundary;
s0.i = eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp171,0);
goto block2610;
block2610: ;
int64_t v175 = s0.i;
s0.ABoundary = (ABoundary){.tag=7,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp176 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
ABoundary v177 = s0.ABoundary;
arcABoundary(tmp176,0);
s0.i = v34;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,93);
int64_t v181 = s0.i;
s0.i = v181;
s0.i = driverPeek(s0.i);
int64_t v184 = s0.i;
s0.i = v45;
s0.i = fn2(s0.i);
if (s0.i) goto block2729; else goto block2730;
block2729: ;
goto block2756;
block2756: ;
s0.i = v181;
s0.i = driverPeek(s0.i);
s0.i = fn2(s0.i);
if (s0.i) goto block2785; else goto block2784;
block2785: ;
s0.i = 1;
goto block2786;
block2784: ;
s0.i = v181;
s0.i = driverPeek(s0.i);
s1.i = 39LL;
s0.i = s0.i == s1.i;
goto block2786;
block2786: ;
if (s0.i) goto block2757; else goto block2758;
block2757: ;
s0.i = v181;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,97);
v181 = s0.i;
goto block2756;
block2758: ;
s0.i = v181;
s1.i = v34;
s0.i = calc('-',s0.i,s1.i,98);
s1.i = 2LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block2872; else goto block2873;
block2873: ;
s0.i = 0;
goto block2874;
block2872: ;
s0.i = v34;
static String literal224 = {0,"\151\156",2}; s1.p = &literal224;
s0.i = fn5(s0.i,s1.p);
goto block2874;
block2874: ;
s0.i = !s0.i;
if (s0.i) goto block2845; else goto block2846;
block2845: ;
s0.ABoundary = (ABoundary){.tag=2,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp231 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
arcABoundary(v177,0);
v177 = s0.ABoundary;
arcABoundary(tmp231,0);
s0.i = v45;
s0.i = fn0(s0.i);
if (s0.i) goto block2957; else goto block2956;
block2957: ;
s0.i = 1;
goto block2958;
block2956: ;
s0.i = v45;
s1.i = 95LL;
s0.i = s0.i == s1.i;
goto block2958;
block2958: ;
if (s0.i) goto block2973; else goto block2972;
block2973: ;
s0.i = 1;
goto block2974;
block2972: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=6,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp252 = s1.ABoundary;
s0.i = eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp252,0);
goto block2974;
block2974: ;
if (s0.i) goto block2997; else goto block2996;
block2997: ;
s0.i = 1;
goto block2998;
block2996: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=0,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp262 = s1.ABoundary;
s0.i = eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp262,0);
if (s0.i) goto block3024; else goto block3025;
block3025: ;
s0.i = 0;
goto block3026;
block3024: ;
s0.i = v2;
goto block3026;
block3026: ;
goto block2998;
block2998: ;
if (s0.i) goto block2941; else goto block2942;
block2941: ;
s0.ABoundary = (ABoundary){.tag=1,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp276 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
arcABoundary(v177,0);
v177 = s0.ABoundary;
arcABoundary(tmp276,0);
goto block2943;
block2942: ;
goto block2943;
block2943: ;
s0.i = v45;
s0.i = fn1(s0.i);
if (s0.i) goto block3093; else goto block3092;
block3093: ;
s0.i = 1;
goto block3094;
block3092: ;
s0.i = v181;
s1.i = v34;
s0.i = calc('-',s0.i,s1.i,102);
s1.i = 11LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3120; else goto block3121;
block3121: ;
s0.i = 0;
goto block3122;
block3120: ;
s0.i = v34;
static String literal301 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; s1.p = &literal301;
s0.i = fn5(s0.i,s1.p);
goto block3122;
block3122: ;
goto block3094;
block3094: ;
if (s0.i) goto block3153; else goto block3152;
block3153: ;
s0.i = 1;
goto block3154;
block3152: ;
s0.i = v181;
s1.i = v34;
s0.i = calc('-',s0.i,s1.i,102);
s1.i = 8LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3180; else goto block3181;
block3181: ;
s0.i = 0;
goto block3182;
block3180: ;
s0.i = v34;
static String literal323 = {0,"\116\105\107\101\124\111\126\105",8}; s1.p = &literal323;
s0.i = fn5(s0.i,s1.p);
goto block3182;
block3182: ;
goto block3154;
block3154: ;
if (s0.i) goto block3077; else goto block3078;
block3077: ;
s0.ABoundary = (ABoundary){.tag=3,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp331 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
arcABoundary(v177,0);
v177 = s0.ABoundary;
arcABoundary(tmp331,0);
goto block3079;
block3078: ;
goto block3079;
block3079: ;
goto block2847;
block2846: ;
goto block2847;
block2847: ;
goto block2731;
block2730: ;
goto block2731;
block2731: ;
s0.i = v45;
s1.i = 46LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3261; else goto block3262;
block3261: ;
s0.i = 1;
v175 = s0.i;
s0.ABoundary = (ABoundary){.tag=6,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp353 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
arcABoundary(v177,0);
v177 = s0.ABoundary;
arcABoundary(tmp353,0);
goto block3263;
block3262: ;
goto block3263;
block3263: ;
s0.i = v45;
s1.i = 123LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3329; else goto block3330;
block3329: ;
s0.i = v31;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,108);
v31 = s0.i;
s0.ABoundary = (ABoundary){.tag=4,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp369 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
arcABoundary(v177,0);
v177 = s0.ABoundary;
arcABoundary(tmp369,0);
goto block3331;
block3330: ;
goto block3331;
block3331: ;
s0.i = v45;
s1.i = 125LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3397; else goto block3398;
block3397: ;
s0.i = v31;
s1.i = 1LL;
s0.i = calc('-',s0.i,s1.i,111);
v31 = s0.i;
goto block3399;
block3398: ;
goto block3399;
block3399: ;
s0.i = v45;
s1.i = 91LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3441; else goto block3442;
block3441: ;
s0.i = v175;
if (s0.i) goto block3473; else goto block3472;
block3473: ;
s0.i = 1;
goto block3474;
block3472: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=1,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp401 = s1.ABoundary;
s0.i = eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp401,0);
goto block3474;
block3474: ;
if (s0.i) goto block3497; else goto block3496;
block3497: ;
s0.i = 1;
goto block3498;
block3496: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=5,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp411 = s1.ABoundary;
s0.i = eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp411,0);
if (s0.i) goto block3524; else goto block3525;
block3525: ;
s0.i = 0;
goto block3526;
block3524: ;
s0.i = v27;
s0.i = !s0.i;
goto block3526;
block3526: ;
goto block3498;
block3498: ;
v175 = s0.i;
s0.ABoundary = (ABoundary){.tag=4,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp425 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
arcABoundary(v177,0);
v177 = s0.ABoundary;
arcABoundary(tmp425,0);
goto block3443;
block3442: ;
goto block3443;
block3443: ;
s0.i = v45;
s1.i = 40LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3577; else goto block3578;
block3577: ;
s0.i = v175;
if (s0.i) goto block3609; else goto block3608;
block3609: ;
s0.i = 1;
goto block3610;
block3608: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=1,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp444 = s1.ABoundary;
s0.i = eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp444,0);
goto block3610;
block3610: ;
if (s0.i) goto block3633; else goto block3632;
block3633: ;
s0.i = 1;
goto block3634;
block3632: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=2,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp454 = s1.ABoundary;
s0.i = eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp454,0);
if (s0.i) goto block3660; else goto block3661;
block3661: ;
s0.i = 0;
goto block3662;
block3660: ;
s0.i = v181;
s0.i = fn6(s0.i);
goto block3662;
block3662: ;
goto block3634;
block3634: ;
v175 = s0.i;
s0.ABoundary = (ABoundary){.tag=4,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp468 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
arcABoundary(v177,0);
v177 = s0.ABoundary;
arcABoundary(tmp468,0);
goto block3579;
block3578: ;
goto block3579;
block3579: ;
s0.i = v45;
s1.i = 41LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3733; else goto block3732;
block3733: ;
s0.i = 1;
goto block3734;
block3732: ;
s0.i = v45;
s1.i = 93LL;
s0.i = s0.i == s1.i;
goto block3734;
block3734: ;
if (s0.i) goto block3749; else goto block3748;
block3749: ;
s0.i = 1;
goto block3750;
block3748: ;
s0.i = v45;
s1.i = 125LL;
s0.i = s0.i == s1.i;
goto block3750;
block3750: ;
if (s0.i) goto block3721; else goto block3722;
block3721: ;
s0.i = 1;
v175 = s0.i;
s0.ABoundary = (ABoundary){.tag=5,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp502 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
arcABoundary(v177,0);
v177 = s0.ABoundary;
arcABoundary(tmp502,0);
goto block3723;
block3722: ;
goto block3723;
block3723: ;
s0.i = v45;
s1.i = 44LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3833; else goto block3832;
block3833: ;
s0.i = 1;
goto block3834;
block3832: ;
s0.i = v45;
s1.i = 58LL;
s0.i = s0.i == s1.i;
goto block3834;
block3834: ;
if (s0.i) goto block3849; else goto block3848;
block3849: ;
s0.i = 1;
goto block3850;
block3848: ;
s0.i = v45;
s1.i = 63LL;
s0.i = s0.i == s1.i;
goto block3850;
block3850: ;
if (s0.i) goto block3821; else goto block3822;
block3821: ;
s0.i = 1;
v175 = s0.i;
goto block3823;
block3822: ;
goto block3823;
block3823: ;
s0.i = v184;
s1.i = 61LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3912; else goto block3913;
block3913: ;
s0.i = 0;
goto block3914;
block3912: ;
s0.i = v45;
s1.i = 43LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block3933; else goto block3932;
block3933: ;
s0.i = 1;
goto block3934;
block3932: ;
s0.i = v45;
s1.i = 45LL;
s0.i = s0.i == s1.i;
goto block3934;
block3934: ;
if (s0.i) goto block3949; else goto block3948;
block3949: ;
s0.i = 1;
goto block3950;
block3948: ;
s0.i = v45;
s1.i = 42LL;
s0.i = s0.i == s1.i;
goto block3950;
block3950: ;
if (s0.i) goto block3965; else goto block3964;
block3965: ;
s0.i = 1;
goto block3966;
block3964: ;
s0.i = v45;
s1.i = 47LL;
s0.i = s0.i == s1.i;
goto block3966;
block3966: ;
if (s0.i) goto block3981; else goto block3980;
block3981: ;
s0.i = 1;
goto block3982;
block3980: ;
s0.i = v45;
s1.i = 61LL;
s0.i = s0.i == s1.i;
goto block3982;
block3982: ;
if (s0.i) goto block3997; else goto block3996;
block3997: ;
s0.i = 1;
goto block3998;
block3996: ;
s0.i = v45;
s1.i = 60LL;
s0.i = s0.i == s1.i;
goto block3998;
block3998: ;
if (s0.i) goto block4013; else goto block4012;
block4013: ;
s0.i = 1;
goto block4014;
block4012: ;
s0.i = v45;
s1.i = 62LL;
s0.i = s0.i == s1.i;
goto block4014;
block4014: ;
if (s0.i) goto block4029; else goto block4028;
block4029: ;
s0.i = 1;
goto block4030;
block4028: ;
s0.i = v45;
s1.i = 33LL;
s0.i = s0.i == s1.i;
goto block4030;
block4030: ;
goto block3914;
block3914: ;
if (s0.i) goto block4053; else goto block4052;
block4053: ;
s0.i = 1;
goto block4054;
block4052: ;
s0.i = v45;
s1.i = 38LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block4077; else goto block4076;
block4077: ;
s0.i = 1;
goto block4078;
block4076: ;
s0.i = v45;
s1.i = 124LL;
s0.i = s0.i == s1.i;
goto block4078;
block4078: ;
if (s0.i) goto block4096; else goto block4097;
block4097: ;
s0.i = 0;
goto block4098;
block4096: ;
s0.i = v184;
s1.i = v45;
s0.i = s0.i == s1.i;
goto block4098;
block4098: ;
goto block4054;
block4054: ;
if (s0.i) goto block3897; else goto block3898;
block3897: ;
s0.i = v181;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,124);
v181 = s0.i;
goto block3899;
block3898: ;
s0.i = v45;
s1.i = 33LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block4173; else goto block4172;
block4173: ;
s0.i = 1;
goto block4174;
block4172: ;
s0.i = v45;
s1.i = 45LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block4192; else goto block4193;
block4193: ;
s0.i = 0;
goto block4194;
block4192: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=3,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp678 = s1.ABoundary;
s0.i = !eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp678,0);
goto block4194;
block4194: ;
if (s0.i) goto block4216; else goto block4217;
block4217: ;
s0.i = 0;
goto block4218;
block4216: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=1,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp688 = s1.ABoundary;
s0.i = !eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp688,0);
goto block4218;
block4218: ;
if (s0.i) goto block4240; else goto block4241;
block4241: ;
s0.i = 0;
goto block4242;
block4240: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=5,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp698 = s1.ABoundary;
s0.i = !eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp698,0);
goto block4242;
block4242: ;
goto block4174;
block4174: ;
if (s0.i) goto block4161; else goto block4162;
block4161: ;
s0.ABoundary = (ABoundary){.tag=6,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp706 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
arcABoundary(v177,0);
v177 = s0.ABoundary;
arcABoundary(tmp706,0);
goto block4163;
block4162: ;
goto block4163;
block4163: ;
goto block3899;
block3899: ;
s0.i = v175;
s0.i = !s0.i;
if (s0.i) goto block4321; else goto block4320;
block4321: ;
s0.i = 1;
goto block4322;
block4320: ;
s0.ABoundary = v29;
s1.ABoundary = (ABoundary){.tag=6,};
arcABoundary(s1.ABoundary,1);
ABoundary tmp723 = s1.ABoundary;
s0.i = eqABoundary(s0.ABoundary,s1.ABoundary);
arcABoundary(tmp723,0);
if (s0.i) goto block4348; else goto block4349;
block4349: ;
s0.i = 0;
goto block4350;
block4348: ;
s0.i = v45;
s1.i = 45LL;
s0.i = s0.i == s1.i;
goto block4350;
block4350: ;
goto block4322;
block4322: ;
if (s0.i) goto block4313; else goto block4314;
block4313: ;
s0.i = 32LL;
fn7(s0.i);
goto block4315;
block4314: ;
goto block4315;
block4315: ;
goto block4404;
block4404: ;
s0.i = v34;
s1.i = v181;
s0.i = s0.i < s1.i;
if (s0.i) goto block4405; else goto block4406;
block4405: ;
s0.i = v34;
s0.i = driverPeek(s0.i);
fn7(s0.i);
s0.i = v34;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,132);
v34 = s0.i;
goto block4404;
block4406: ;
s0.i = v45;
s1.i = 34LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block4481; else goto block4482;
block4481: ;
s0.i = v34;
s1.i = v1;
s0.i = fn8(s0.i,s1.i);
v34 = s0.i;
s0.ABoundary = (ABoundary){.tag=3,};
arcABoundary(s0.ABoundary,1);
ABoundary tmp770 = s0.ABoundary;
arcABoundary(s0.ABoundary,1);
arcABoundary(v177,0);
v177 = s0.ABoundary;
arcABoundary(tmp770,0);
goto block4483;
block4482: ;
goto block4483;
block4483: ;
s0.ABoundary = v177;
arcABoundary(s0.ABoundary,1);
arcABoundary(v29,0);
v29 = s0.ABoundary;
s0.i = v34;
s0.i = fn4(s0.i);
v34 = s0.i;
arcABoundary(v177,0);
goto block2152;
block2154: ;
s0.i = v1;
s1.i = 0LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block4617; else goto block4618;
block4617: ;
s0.i = 7LL;
s1.i = v34;
s0.i = fn3(s0.i,s1.i);
arcABoundary(v29,0);
ioCleanup(mark);
return s0.i;
block4618: ;
goto block4619;
block4619: ;
s0.i = v34;
arcABoundary(v29,0);
ioCleanup(mark);
return s0.i;
}
static int64_t fn10(void) {
int64_t mark = ioSerial;
block0: ;
Cell s0;
s0.i = 0LL;
s0.list = list_append((List){0},&s0.i,sizeof(int64_t),tagAint);
List tmp2 = s0.list;
arcList(s0.list,1);
List v3 = s0.list;
arcList(tmp2,0);
s0.i = 0;
s0.list = list_append((List){0},&s0.i,sizeof(int64_t),tagAbool);
List tmp5 = s0.list;
arcList(s0.list,1);
List v6 = s0.list;
arcList(tmp5,0);
s0.i = 0;
int64_t v8 = s0.i;
s0.i = 0;
int64_t v10 = s0.i;
s0.i = 0;
int64_t v12 = s0.i;
s0.i = 1LL;
int64_t v14 = s0.i;
goto block4860;
block4860: ;
s0.i = driverLine();
Cell s1;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block4861; else goto block4862;
block4861: ;
s0.i = 0LL;
s0.i = driverPeek(s0.i);
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block4893; else goto block4894;
block4893: ;
s0.i = 1;
v10 = s0.i;
goto block4895;
block4894: ;
s0.i = 0LL;
int64_t v33 = s0.i;
goto block4980;
block4980: ;
s0.i = v33;
s0.i = driverPeek(s0.i);
s1.i = 32LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block4981; else goto block4982;
block4981: ;
s0.i = v33;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,155);
v33 = s0.i;
goto block4980;
block4982: ;
s0.i = v33;
s0.i = driverPeek(s0.i);
s1.i = 9LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block5037; else goto block5038;
block5037: ;
s0.i = 2LL;
s1.i = v33;
s0.i = fn3(s0.i,s1.i);
arcList(v6,0);arcList(v3,0);
ioCleanup(mark);
return s0.i;
block5038: ;
goto block5039;
block5039: ;
s0.i = v33;
s0.i = driverPeek(s0.i);
s1.i = 35LL;
s0.i = s0.i == s1.i;
int64_t v72 = s0.i;
s0.list = v3;
s0.i = s0.list.length;
s1.i = 1LL;
s0.i = calc('-',s0.i,s1.i,159);
int64_t v77 = s0.i;
goto block5196;
block5196: ;
s0.i = v77;
s1.i = 0LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block5208; else goto block5209;
block5209: ;
s0.i = 0;
goto block5210;
block5208: ;
s0.list = v3;
s1.i = v77;
if (s1.i < 0 || s1.i >= s0.list.length) {fprintf(stderr,"line 160: list range out of bounds\n");exit(1);}
s0.i = ((int64_t *)s0.list.store->items)[s1.i];
s1.i = v33;
s0.i = s0.i > s1.i;
goto block5210;
block5210: ;
if (s0.i) goto block5197; else goto block5198;
block5197: ;
s0.i = v77;
s1.i = 1LL;
s0.i = calc('-',s0.i,s1.i,161);
v77 = s0.i;
goto block5196;
block5198: ;
s0.i = v33;
s1.list = v3;
Cell s2;
s2.i = v77;
if (s2.i < 0 || s2.i >= s1.list.length) {fprintf(stderr,"line 162: list range out of bounds\n");exit(1);}
s1.i = ((int64_t *)s1.list.store->items)[s2.i];
s0.i = s0.i > s1.i;
if (s0.i) goto block5269; else goto block5270;
block5269: ;
s0.i = v72;
s0.i = !s0.i;
if (s0.i) goto block5312; else goto block5313;
block5313: ;
s0.i = 0;
goto block5314;
block5312: ;
s0.i = v77;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,163);
s1.list = v3;
s1.i = s1.list.length;
s0.i = s0.i < s1.i;
goto block5314;
block5314: ;
if (s0.i) goto block5305; else goto block5306;
block5305: ;
s0.i = 3LL;
s1.i = v33;
s0.i = fn3(s0.i,s1.i);
arcList(v6,0);arcList(v3,0);
ioCleanup(mark);
return s0.i;
block5306: ;
goto block5307;
block5307: ;
s0.i = v77;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,165);
v77 = s0.i;
s0.i = v77;
s1.i = 128LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block5421; else goto block5422;
block5421: ;
s0.i = 9LL;
s1.i = v33;
s0.i = fn3(s0.i,s1.i);
arcList(v6,0);arcList(v3,0);
ioCleanup(mark);
return s0.i;
block5422: ;
goto block5423;
block5423: ;
goto block5271;
block5270: ;
goto block5271;
block5271: ;
s0.i = driverHeader();
int64_t v173 = s0.i;
s0.i = v77;
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block5524; else goto block5525;
block5525: ;
s0.i = 0;
goto block5526;
block5524: ;
s0.i = v173;
s1.i = 1LL;
s0.i = s0.i == s1.i;
goto block5526;
block5526: ;
if (s0.i) goto block5513; else goto block5514;
block5513: ;
s0.i = 0LL;
v14 = s0.i;
goto block5515;
block5514: ;
goto block5515;
block5515: ;
s0.i = v8;
if (s0.i) goto block5576; else goto block5577;
block5577: ;
s0.i = 0;
goto block5578;
block5576: ;
s0.i = v10;
if (s0.i) goto block5589; else goto block5588;
block5589: ;
s0.i = 1;
goto block5590;
block5588: ;
s0.i = v77;
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block5608; else goto block5609;
block5609: ;
s0.i = 0;
goto block5610;
block5608: ;
s0.i = v12;
s0.i = !s0.i;
goto block5610;
block5610: ;
goto block5590;
block5590: ;
goto block5578;
block5578: ;
if (s0.i) goto block5573; else goto block5574;
block5573: ;
s0.i = 10LL;
fn7(s0.i);
goto block5575;
block5574: ;
goto block5575;
block5575: ;
s0.i = 0LL;
int64_t v232 = s0.i;
goto block5684;
block5684: ;
s0.i = v232;
s1.i = v77;
s2.i = 4LL;
s1.i = calc('*',s1.i,s2.i,174);
s0.i = s0.i < s1.i;
if (s0.i) goto block5685; else goto block5686;
block5685: ;
s0.i = 32LL;
fn7(s0.i);
s0.i = v232;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,176);
v232 = s0.i;
goto block5684;
block5686: ;
s0.i = v33;
s1.i = v77;
s2.i = 0LL;
s1.i = s1.i > s2.i;
if (s1.i) goto block5792; else goto block5793;
block5793: ;
s1.i = 0;
goto block5794;
block5792: ;
s1.list = v6;
s2.i = v77;
Cell s3;
s3.i = 1LL;
s2.i = calc('-',s2.i,s3.i,177);
if (s2.i < 0 || s2.i >= s1.list.length) {fprintf(stderr,"line 177: list range out of bounds\n");exit(1);}
s1.i = ((int64_t *)s1.list.store->items)[s2.i];
goto block5794;
block5794: ;
s2.i = 0LL;
s0.i = fn9(s0.i,s1.i,s2.i);
s0.i = 10LL;
fn7(s0.i);
s0.i = v72;
s0.i = !s0.i;
if (s0.i) goto block5861; else goto block5862;
block5861: ;
s0.i = v77;
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block5904; else goto block5905;
block5905: ;
s0.i = 0;
goto block5906;
block5904: ;
s0.i = v173;
s1.i = 2LL;
s0.i = s0.i == s1.i;
goto block5906;
block5906: ;
if (s0.i) goto block5925; else goto block5924;
block5925: ;
s0.i = 1;
goto block5926;
block5924: ;
s0.i = v77;
s1.i = 0LL;
s0.i = s0.i > s1.i;
if (s0.i) goto block5944; else goto block5945;
block5945: ;
s0.i = 0;
goto block5946;
block5944: ;
s0.i = v173;
s1.i = 3LL;
s0.i = s0.i == s1.i;
goto block5946;
block5946: ;
goto block5926;
block5926: ;
int64_t v308 = s0.i;
s0.list = v3;
s0.i = s0.list.length;
s1.i = v77;
s2.i = 1LL;
s1.i = calc('+',s1.i,s2.i,181);
s0.i = s0.i != s1.i;
if (s0.i) goto block6013; else goto block6012;
block6013: ;
s0.i = 1;
goto block6014;
block6012: ;
s0.list = v3;
s1.i = v77;
if (s1.i < 0 || s1.i >= s0.list.length) {fprintf(stderr,"line 181: list range out of bounds\n");exit(1);}
s0.i = ((int64_t *)s0.list.store->items)[s1.i];
s1.i = v33;
s0.i = s0.i != s1.i;
goto block6014;
block6014: ;
if (s0.i) goto block6041; else goto block6040;
block6041: ;
s0.i = 1;
goto block6042;
block6040: ;
s0.list = v6;
s1.i = v77;
if (s1.i < 0 || s1.i >= s0.list.length) {fprintf(stderr,"line 181: list range out of bounds\n");exit(1);}
s0.i = ((int64_t *)s0.list.store->items)[s1.i];
s1.i = v308;
s0.i = s0.i != s1.i;
goto block6042;
block6042: ;
if (s0.i) goto block5973; else goto block5974;
block5973: ;
s0.list = v3;
s1.i = 0LL;
s2.i = v77;
if (s1.i < 0 || s2.i < s1.i || s2.i > s0.list.length) {fprintf(stderr,"line 182: list range out of bounds\n");exit(1);}
s0.list = list_copy(s0.list,s1.i,s2.i,s2.i-s1.i,sizeof(int64_t),tagAint);
List tmp344 = s0.list;
s1.i = v33;
s0.list = list_append(s0.list,&s1.i,sizeof(int64_t),tagAint);
arcList(tmp344,0);
List tmp346 = s0.list;
arcList(s0.list,1);
arcList(v3,0);
v3 = s0.list;
arcList(tmp346,0);
s0.list = v6;
s1.i = 0LL;
s2.i = v77;
if (s1.i < 0 || s2.i < s1.i || s2.i > s0.list.length) {fprintf(stderr,"line 183: list range out of bounds\n");exit(1);}
s0.list = list_copy(s0.list,s1.i,s2.i,s2.i-s1.i,sizeof(int64_t),tagAbool);
List tmp352 = s0.list;
s1.i = v308;
s0.list = list_append(s0.list,&s1.i,sizeof(int64_t),tagAbool);
arcList(tmp352,0);
List tmp354 = s0.list;
arcList(s0.list,1);
arcList(v6,0);
v6 = s0.list;
arcList(tmp354,0);
goto block5975;
block5974: ;
goto block5975;
block5975: ;
goto block5863;
block5862: ;
goto block5863;
block5863: ;
s0.i = 1;
v8 = s0.i;
s0.i = 0;
v10 = s0.i;
s0.i = v72;
if (s0.i) goto block6256; else goto block6257;
block6257: ;
s0.i = 0;
goto block6258;
block6256: ;
s0.i = v77;
s1.i = 0LL;
s0.i = s0.i == s1.i;
goto block6258;
block6258: ;
v12 = s0.i;
goto block4895;
block4895: ;
goto block4860;
block4862: ;
s0.i = v14;
arcList(v6,0);arcList(v3,0);
ioCleanup(mark);
return s0.i;
}
static void fn11(String * v1) {
int64_t mark = ioSerial;
arc(v1,1);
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
arc(v1,0);
ioCleanup(mark);
return;
}
static void fn12(int64_t v1) {
int64_t mark = ioSerial;
block0: ;
Cell s0;
s0.i = v1;
s0.i = driverField(s0.i);
int64_t v4 = s0.i;
s0.i = v1;
Cell s1;
s1.i = 1LL;
s0.i = calc('+',s0.i,s1.i,195);
s0.i = driverField(s0.i);
int64_t v9 = s0.i;
s0.i = v1;
s1.i = 2LL;
s0.i = calc('+',s0.i,s1.i,196);
s0.i = driverField(s0.i);
int64_t v14 = s0.i;
s0.i = v1;
s1.i = 3LL;
s0.i = calc('+',s0.i,s1.i,197);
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
}),9,198,16,7597,7665);
String * tmp29 = s0.p;
fn11(s0.p);
arc(tmp29,0);
ioCleanup(mark);
return;
}
static int64_t fn13(void) {
int64_t mark = ioSerial;
block0: ;
Cell s0;
s0.i = 12LL;
s0.i = driverField(s0.i);
int64_t v3 = s0.i;
static String literal4 = {0,"\173\042\166\145\162\163\151\157\156\042\072\062\054\042\143\157\144\145\042\072\042\105",22}; s0.p = &literal4;
fn11(s0.p);
s0.i = v3;
Cell s1;
s1.i = 100LL;
s0.i = s0.i < s1.i;
if (s0.i) goto block6801; else goto block6802;
block6801: ;
static String literal11 = {0,"\060",1}; s0.p = &literal11;
fn11(s0.p);
goto block6803;
block6802: ;
goto block6803;
block6803: ;
s0.i = v3;
s1.i = 10LL;
s0.i = s0.i < s1.i;
if (s0.i) goto block6849; else goto block6850;
block6849: ;
static String literal22 = {0,"\060",1}; s0.p = &literal22;
fn11(s0.p);
goto block6851;
block6850: ;
goto block6851;
block6851: ;
static String literal28 = {0,"",0}; s0.p = &literal28;
s1.i = v3;
Cell s2;
static String literal30 = {0,"\042\054\042\146\151\154\145\042\072",9}; s2.p = &literal30;
s0.p = build_string(((Part[]){
view(s0.p),
decimal((char[21]){0},s1.i),
view(s2.p),
}),3,209,16,8006,8026);
String * tmp31 = s0.p;
fn11(s0.p);
arc(tmp31,0);
s0.i = 13LL;
s0.i = driverField(s0.i);
static String literal36 = {0,"\054",1}; s0.p = &literal36;
fn11(s0.p);
s0.i = 0LL;
fn12(s0.i);
static String literal40 = {0,"\054\042\155\145\163\163\141\147\145\042\072",11}; s0.p = &literal40;
fn11(s0.p);
s0.i = 14LL;
s0.i = driverField(s0.i);
static String literal45 = {0,"\054\042\162\145\154\141\164\145\144\042\072\133",12}; s0.p = &literal45;
fn11(s0.p);
s0.i = 4LL;
s0.i = driverField(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
int64_t v51 = s0.i;
s0.i = v51;
if (s0.i) goto block7129; else goto block7130;
block7129: ;
static String literal55 = {0,"\173",1}; s0.p = &literal55;
fn11(s0.p);
s0.i = 15LL;
s0.i = driverField(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block7165; else goto block7166;
block7165: ;
static String literal63 = {0,"\042\146\151\154\145\042\072",7}; s0.p = &literal63;
fn11(s0.p);
s0.i = 16LL;
s0.i = driverField(s0.i);
static String literal68 = {0,"\054",1}; s0.p = &literal68;
fn11(s0.p);
goto block7167;
block7166: ;
goto block7167;
block7167: ;
s0.i = 4LL;
fn12(s0.i);
static String literal76 = {0,"\175",1}; s0.p = &literal76;
fn11(s0.p);
goto block7131;
block7130: ;
goto block7131;
block7131: ;
s0.i = 8LL;
s0.i = driverField(s0.i);
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block7321; else goto block7322;
block7321: ;
s0.i = v51;
if (s0.i) goto block7357; else goto block7358;
block7357: ;
static String literal91 = {0,"\054",1}; s0.p = &literal91;
fn11(s0.p);
goto block7359;
block7358: ;
goto block7359;
block7359: ;
static String literal97 = {0,"\173",1}; s0.p = &literal97;
fn11(s0.p);
s0.i = 8LL;
fn12(s0.i);
static String literal101 = {0,"\175",1}; s0.p = &literal101;
fn11(s0.p);
goto block7323;
block7322: ;
goto block7323;
block7323: ;
static String literal107 = {0,"\135\054\042\145\170\160\145\143\164\145\144\042\072",13}; s0.p = &literal107;
fn11(s0.p);
s0.i = 17LL;
s0.i = driverField(s0.i);
static String literal112 = {0,"\054\042\162\145\143\145\151\166\145\144\042\072",12}; s0.p = &literal112;
fn11(s0.p);
s0.i = 18LL;
s0.i = driverField(s0.i);
static String literal117 = {0,"\054\042\163\165\147\147\145\163\164\151\157\156\042\072",14}; s0.p = &literal117;
fn11(s0.p);
s0.i = 19LL;
s0.i = driverField(s0.i);
static String literal122 = {0,"\175\012",2}; s0.p = &literal122;
fn11(s0.p);
s0.i = 1LL;
ioCleanup(mark);
return s0.i;
}
static int64_t fn14(int64_t v1) {
int64_t mark = ioSerial;
block0: ;
Cell s0;
s0.i = driverTemporary();
int64_t v3 = s0.i;
s0.i = v3;
Cell s1;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block7725; else goto block7726;
block7725: ;
s0.i = v3;
ioCleanup(mark);
return s0.i;
block7726: ;
goto block7727;
block7727: ;
s0.i = driverLink();
int64_t v17 = s0.i;
s0.i = v17;
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block7793; else goto block7794;
block7793: ;
s0.i = v1;
if (s0.i) goto block7817; else goto block7818;
block7817: ;
s0.i = driverExecute();
v17 = s0.i;
goto block7819;
block7818: ;
s0.i = driverCases();
v17 = s0.i;
goto block7819;
block7819: ;
goto block7795;
block7794: ;
goto block7795;
block7795: ;
s0.i = driverCleanup();
int64_t v39 = s0.i;
s0.i = v17;
s1.i = 0LL;
s0.i = s0.i == s1.i;
if (s0.i) goto block7933; else goto block7934;
block7933: ;
s0.i = v39;
ioCleanup(mark);
return s0.i;
block7934: ;
goto block7935;
block7935: ;
s0.i = v17;
ioCleanup(mark);
return s0.i;
}
static int64_t fn15(void) {
int64_t mark = ioSerial;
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
if (s0.i) goto block8061; else goto block8062;
block8061: ;
s0.i = 2LL;
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8062: ;
goto block8063;
block8063: ;
s0.p = v10;
static String literal23 = {0,"\162\145\156\144\145\162",6}; s1.p = &literal23;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8101; else goto block8102;
block8101: ;
s0.i = fn13();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8102: ;
goto block8103;
block8103: ;
s0.p = v10;
static String literal35 = {0,"\146\157\162\155\141\164",6}; s1.p = &literal35;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8149; else goto block8150;
block8149: ;
s0.i = fn10();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8150: ;
goto block8151;
block8151: ;
s0.p = v10;
static String literal47 = {0,"\146\155\164",3}; s1.p = &literal47;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8209; else goto block8208;
block8209: ;
s0.i = 1;
goto block8210;
block8208: ;
s0.p = v10;
static String literal55 = {0,"\146\155\164\055\144\162\151\166\145\162",10}; s1.p = &literal55;
s0.i = same(s0.p,s1.p);
goto block8210;
block8210: ;
if (s0.i) goto block8197; else goto block8198;
block8197: ;
s0.i = driverFormat();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8198: ;
goto block8199;
block8199: ;
s0.p = v10;
static String literal69 = {0,"\164\157\153\145\156\163",6}; s1.p = &literal69;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8273; else goto block8272;
block8273: ;
s0.i = 1;
goto block8274;
block8272: ;
s0.p = v10;
static String literal77 = {0,"\160\141\162\163\145",5}; s1.p = &literal77;
s0.i = same(s0.p,s1.p);
goto block8274;
block8274: ;
if (s0.i) goto block8289; else goto block8288;
block8289: ;
s0.i = 1;
goto block8290;
block8288: ;
s0.p = v10;
static String literal87 = {0,"\164\171\160\145\143\150\145\143\153",9}; s1.p = &literal87;
s0.i = same(s0.p,s1.p);
goto block8290;
block8290: ;
if (s0.i) goto block8261; else goto block8262;
block8261: ;
s0.i = driverScan();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8262: ;
goto block8263;
block8263: ;
s0.p = v10;
static String literal101 = {0,"\160\141\162\151\164\171",6}; s1.p = &literal101;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8341; else goto block8342;
block8341: ;
s0.i = driverParity();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8342: ;
goto block8343;
block8343: ;
s0.p = v10;
static String literal113 = {0,"\143\157\156\146\157\162\155\141\156\143\145",11}; s1.p = &literal113;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8389; else goto block8390;
block8389: ;
s0.i = driverConformance();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8390: ;
goto block8391;
block8391: ;
s0.p = v10;
static String literal125 = {0,"\162\165\156",3}; s1.p = &literal125;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8437; else goto block8438;
block8437: ;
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
if (s0.i) goto block8501; else goto block8502;
block8501: ;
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
if (s0.i) goto block8525; else goto block8526;
block8525: ;
s0.i = driverUsage();
arc(v138,0);arcAIoError_63_(v137,0);arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8526: ;
goto block8527;
block8527: ;
goto block8503;
block8502: ;
s0.p = v138;
static String literal161 = {0,"\055\055",2}; s1.p = &literal161;
s0.i = !same(s0.p,s1.p);
if (s0.i) goto block8597; else goto block8598;
block8597: ;
s0.i = driverUsage();
arc(v138,0);arcAIoError_63_(v137,0);arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8598: ;
goto block8599;
block8599: ;
goto block8503;
block8503: ;
arc(v138,0);arcAIoError_63_(v137,0);
goto block8439;
block8438: ;
goto block8439;
block8439: ;
s0.p = v10;
static String literal183 = {0,"\144\162\151\166\145\162\055\151\162",9}; s1.p = &literal183;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8653; else goto block8654;
block8653: ;
s0.i = driverIr();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8654: ;
goto block8655;
block8655: ;
s0.i = driverOpen();
int64_t v195 = s0.i;
s0.i = v195;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block8729; else goto block8730;
block8729: ;
s0.i = v195;
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8730: ;
goto block8731;
block8731: ;
s0.p = v10;
static String literal210 = {0,"\163\143\141\156\156\145\162\055\151\162",10}; s1.p = &literal210;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8781; else goto block8780;
block8781: ;
s0.i = 1;
goto block8782;
block8780: ;
s0.p = v10;
static String literal218 = {0,"\144\162\151\166\145\162\055\160\162\157\152\145\143\164\055\151\162",17}; s1.p = &literal218;
s0.i = same(s0.p,s1.p);
goto block8782;
block8782: ;
if (s0.i) goto block8769; else goto block8770;
block8769: ;
s0.i = driverIr();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8770: ;
goto block8771;
block8771: ;
s0.p = v10;
static String literal233 = {0,"\162\145\163\157\154\166\145",7}; s1.p = &literal233;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8845; else goto block8844;
block8845: ;
s0.i = 1;
goto block8846;
block8844: ;
s0.p = v10;
static String literal241 = {0,"\143\150\145\143\153\055\141\162\156\151\145",11}; s1.p = &literal241;
s0.i = same(s0.p,s1.p);
goto block8846;
block8846: ;
if (s0.i) goto block8861; else goto block8860;
block8861: ;
s0.i = 1;
goto block8862;
block8860: ;
s0.p = v10;
static String literal251 = {0,"\143\150\145\143\153\055\144\162\151\166\145\162",12}; s1.p = &literal251;
s0.i = same(s0.p,s1.p);
goto block8862;
block8862: ;
if (s0.i) goto block8833; else goto block8834;
block8833: ;
s0.i = driverResolve();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8834: ;
goto block8835;
block8835: ;
s0.p = v10;
static String literal266 = {0,"\144\145\163\143\162\151\142\145",8}; s1.p = &literal266;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block8925; else goto block8924;
block8925: ;
s0.i = 1;
goto block8926;
block8924: ;
s0.p = v10;
static String literal274 = {0,"\143\157\156\164\145\170\164",7}; s1.p = &literal274;
s0.i = same(s0.p,s1.p);
goto block8926;
block8926: ;
if (s0.i) goto block8913; else goto block8914;
block8913: ;
s0.i = driverCheck();
int64_t v281 = s0.i;
s0.i = v281;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block8981; else goto block8982;
block8981: ;
s0.i = v281;
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8982: ;
goto block8983;
block8983: ;
s0.i = driverInspect();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block8914: ;
goto block8915;
block8915: ;
s0.p = v10;
static String literal306 = {0,"\154\141\171\157\165\164",6}; s1.p = &literal306;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9045; else goto block9046;
block9045: ;
s0.i = driverCheck();
int64_t v311 = s0.i;
s0.i = v311;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9097; else goto block9098;
block9097: ;
s0.i = v311;
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9098: ;
goto block9099;
block9099: ;
s0.i = driverLayout();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9046: ;
goto block9047;
block9047: ;
s0.p = v10;
static String literal336 = {0,"\151\162",2}; s1.p = &literal336;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9173; else goto block9172;
block9173: ;
s0.i = 1;
goto block9174;
block9172: ;
s0.p = v10;
static String literal344 = {0,"\151\162\055\157\160\164",6}; s1.p = &literal344;
s0.i = same(s0.p,s1.p);
goto block9174;
block9174: ;
if (s0.i) goto block9189; else goto block9188;
block9189: ;
s0.i = 1;
goto block9190;
block9188: ;
s0.p = v10;
static String literal354 = {0,"\145\155\151\164\055\151\162",7}; s1.p = &literal354;
s0.i = same(s0.p,s1.p);
goto block9190;
block9190: ;
if (s0.i) goto block9161; else goto block9162;
block9161: ;
s0.i = driverCheck();
s0.i = driverIr();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9162: ;
goto block9163;
block9163: ;
s0.p = v10;
static String literal371 = {0,"\143\150\145\143\153",5}; s1.p = &literal371;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9269; else goto block9270;
block9269: ;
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
if (s0.i) goto block9361; else goto block9362;
block9361: ;
s0.i = v386;
arc(v384,0);arcAIoError_63_(v383,0);arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9362: ;
goto block9363;
block9363: ;
s0.i = v386;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9401; else goto block9402;
block9401: ;
s0.i = v386;
arc(v384,0);arcAIoError_63_(v383,0);arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9402: ;
goto block9403;
block9403: ;
s0.p = v384;
static String literal419 = {0,"\055\055\163\164\141\164\163",7}; s1.p = &literal419;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9441; else goto block9442;
block9441: ;
s0.i = driverStats();
arc(v384,0);arcAIoError_63_(v383,0);arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9442: ;
goto block9443;
block9443: ;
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
if (s0.i) goto block9541; else goto block9542;
block9541: ;
s0.i = 2LL;
arcAIoError_63_(v437,0);arc(v384,0);arcAIoError_63_(v383,0);arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9542: ;
goto block9543;
block9543: ;
s0.i = 0LL;
arcAIoError_63_(v437,0);arc(v384,0);arcAIoError_63_(v383,0);arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9270: ;
goto block9271;
block9271: ;
s0.p = v10;
static String literal467 = {0,"\164\145\163\164\055\151\162",7}; s1.p = &literal467;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9609; else goto block9608;
block9609: ;
s0.i = 1;
goto block9610;
block9608: ;
s0.p = v10;
static String literal475 = {0,"\142\145\156\143\150\055\151\162",8}; s1.p = &literal475;
s0.i = same(s0.p,s1.p);
goto block9610;
block9610: ;
if (s0.i) goto block9597; else goto block9598;
block9597: ;
s0.i = driverCheck();
int64_t v482 = s0.i;
s0.i = v482;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9665; else goto block9666;
block9665: ;
s0.i = v482;
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9666: ;
goto block9667;
block9667: ;
s0.i = driverIr();
int64_t v498 = s0.i;
s0.i = v498;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9733; else goto block9734;
block9733: ;
s0.i = v498;
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9734: ;
goto block9735;
block9735: ;
s0.i = 0;
s0.i = fn14(s0.i);
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9598: ;
goto block9599;
block9599: ;
s0.i = driverGenerate();
int64_t v526 = s0.i;
s0.i = v526;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9829; else goto block9830;
block9829: ;
s0.i = v526;
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9830: ;
goto block9831;
block9831: ;
s0.p = v10;
static String literal542 = {0,"\145\155\151\164\055\143",6}; s1.p = &literal542;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9881; else goto block9880;
block9881: ;
s0.i = 1;
goto block9882;
block9880: ;
s0.p = v10;
static String literal550 = {0,"\144\162\151\166\145\162\055\143",8}; s1.p = &literal550;
s0.i = same(s0.p,s1.p);
goto block9882;
block9882: ;
if (s0.i) goto block9869; else goto block9870;
block9869: ;
s0.i = driverPublish();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9870: ;
goto block9871;
block9871: ;
s0.p = v10;
static String literal566 = {0,"\142\165\151\154\144",5}; s1.p = &literal566;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block9933; else goto block9934;
block9933: ;
s0.i = driverDestination();
int64_t v571 = s0.i;
s0.i = v571;
s1.i = 0LL;
s0.i = s0.i != s1.i;
if (s0.i) goto block9985; else goto block9986;
block9985: ;
s0.i = v571;
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9986: ;
goto block9987;
block9987: ;
s0.i = driverLink();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block9934: ;
goto block9935;
block9935: ;
s0.p = v10;
static String literal598 = {0,"\145\170\160\154\141\151\156",7}; s1.p = &literal598;
s0.i = same(s0.p,s1.p);
if (s0.i) goto block10049; else goto block10050;
block10049: ;
s0.i = driverFlush();
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
block10050: ;
goto block10051;
block10051: ;
s0.p = v10;
static String literal612 = {0,"\162\165\156",3}; s1.p = &literal612;
s0.i = same(s0.p,s1.p);
s0.i = fn14(s0.i);
arc(v10,0);arcAIoError_63_(v9,0);
ioCleanup(mark);
return s0.i;
}
int main(int argc,char **argv){ioCount=argc-1; ioArgs=argv+1;
int64_t mark = ioSerial;
block0: ;
Cell s0;
s0.i = fn15();
ioStatus(s0.i);
ioCleanup(mark);
#if defined(ARNIE_LIST_STATS) && !defined(main)
fprintf(stderr,"LIST copied_bytes=%zu capacity_changes=%zu\n",list_copied_bytes,list_capacity_changes);
#endif
#ifdef ARNIE_ARC_STATS
if(arc_report()) return 1;
#endif
return ioExit;
}
