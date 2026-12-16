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
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int64_t calc(char op,int64_t a,int64_t b,int line){
  int64_t out; int err=checked(op,a,b,&out);
  if(err){fprintf(stderr,"line %d: %s\n",line,err==2?"division by zero":"integer overflow"); exit(1);}
  return out;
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
    String *s = malloc(size);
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
static void bounds(int line){fprintf(stderr,"line %d: byte range out of bounds%c",line,10); exit(1);}
static void element_arc(int,void *,int);
#ifdef ARNIE_MAP_STATS
static size_t growths, probes, max_probe;
static void map_report(void) {
    fprintf(stderr,"growths=%zu probes=%zu max_probe=%zu\n",growths,probes,max_probe);
}
static void map_growth(void) {
    if (!growths && atexit(map_report)) abort();
    ++growths;
}
static void map_probe(size_t n) {
    probes += n;
    if (n > max_probe) max_probe = n;
}
#else
#define map_growth() ((void)0)
#define map_probe(n) ((void)0)
#endif
// Dense insertion order is independent of the linear-probing index.
// Zero denotes a free bucket. Other entries are one-based dense positions.
typedef struct {
    size_t refs, used, capacity, width;
    int type;
    String **keys;
    unsigned char *items;
    size_t *slots;
} Table;
typedef struct { Table *store; int64_t length; } Map;

static void arcMap(Map m, int retain) {
    Table *s = m.store;
    if (!s) return;
    if (retain) {
        if (s->refs == SIZE_MAX) abort();
        ++s->refs;
    } else if (!--s->refs) {
        while (s->used) {
            size_t i = --s->used;
            element_arc(s->type,s->items+i*s->width,0);
            arc(s->keys[i],0);
        }
        free(s->keys);
        free(s->items);
        free(s->slots);
        free(s);
    }
}

static size_t map_bucket(Table *s, String *key) {
    size_t hash = 5381, mask = 2*s->capacity-1;
    for (size_t i=0; i<key->length; ++i) hash = hash*33 + (unsigned char)key->bytes[i];
    size_t b = hash & mask;
    while (s->slots[b] && !same(s->keys[s->slots[b]-1],key)) b = (b+1) & mask;
    map_probe(((b-hash) & mask)+1);
    return b;
}

static size_t map_find(Map m, String *key) {
    if (!m.length) return 0;
    size_t pos = m.store->slots[map_bucket(m.store,key)];
    return pos <= (size_t)m.length ? pos : 0;
}

static int map_get(Map m, String *key, void *out) {
    size_t pos = map_find(m,key);
    if (pos) memcpy(out,m.store->items+(pos-1)*m.store->width,m.store->width);
    return pos != 0;
}

static Map map_copy(Map m, size_t skip, size_t capacity, size_t width, int type) {
    if (capacity > SIZE_MAX/width || capacity > SIZE_MAX/sizeof(String *) ||
        capacity > SIZE_MAX/sizeof(size_t)/2) abort();
    if (!m.store || capacity > m.store->capacity) map_growth();
    Table *s = malloc(sizeof *s);
    if (!s) abort();
    size_t count = (size_t)m.length - (skip != 0);
    *s = (Table){1,count,capacity,width,type,malloc(capacity*sizeof(String *)),
                 malloc(capacity*width),calloc(2*capacity,sizeof(size_t))};
    if (!s->keys || !s->items || !s->slots) abort();
    size_t prefix = skip ? skip-1 : count;
    if (prefix) memcpy(s->items,m.store->items,prefix*width);
    if (prefix < count)
        memcpy(s->items+prefix*width,m.store->items+skip*width,(count-prefix)*width);
    for (size_t i=0; i<s->used; ++i) {
        String *key = s->keys[i] = m.store->keys[i+(i>=prefix)];
        arc(key,1);
        element_arc(type,s->items+i*width,1);
        s->slots[map_bucket(s,key)] = i+1;
    }
    return (Map){s,(int64_t)count};
}

static Map map_delete(Map m, String *key) {
    size_t pos = map_find(m,key);
    if (!pos) {
        arcMap(m,1);
        return m;
    }
    if (m.length == 1) return (Map){0};
    Table *s = m.store;
    return map_copy(m,pos,s->capacity,s->width,s->type);
}

static Map map_put(Map m, String *key, void *item, size_t width, int type) {
    size_t pos = map_find(m,key);
    if (!pos && m.length == INT64_MAX) abort();
    Table *s = m.store;
    // Only an append can leave the input prefix unchanged in the same table.
    if (!pos && s && s->refs == 1 && s->used == (size_t)m.length && s->used < s->capacity) {
        arcMap(m,1);
    } else {
        size_t capacity = 4;
        while (capacity < (size_t)m.length + !pos) {
            if (capacity > SIZE_MAX/2) abort();
            capacity *= 2;
        }
        m = map_copy(m,0,capacity,width,type);
        s = m.store;
    }
    if (pos) {
        element_arc(type,s->items+(pos-1)*width,0);
    } else {
        arc(key,1);
        s->keys[s->used] = key;
        pos = ++s->used;
        s->slots[map_bucket(s,key)] = pos;
        ++m.length;
    }
    memcpy(s->items+(pos-1)*width,item,width);
    element_arc(type,item,1);
    return m;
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
    Storage *s = malloc(sizeof *s);
    if (!s) abort();
    *s = (Storage){1,(size_t)(hi-lo),capacity,width,type,malloc(capacity*width)};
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
            unsigned char *items = realloc(s->items,capacity*width);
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
typedef struct { int present; int64_t value; } OptInt;
typedef struct { int present; int64_t value; } OptBool;
typedef struct { int present; String * value; } OptString;
typedef struct { int present; String * value; } OptBytes;
typedef struct { int present; double value; } OptFloat;
typedef struct {
String * f0;
int64_t f1;
int64_t f2;
} Record4;
static void arcRecord4(Record4 v,int retain){
arc(v.f0,retain);
}
typedef struct { int present; Record4 value; } OptRecord4;
typedef struct {
String * f0;
String * f1;
String * f2;
List f3;
int64_t f4;
} Record6;
static void arcRecord6(Record6 v,int retain){
arcList(v.f3,retain);
arc(v.f2,retain);
arc(v.f1,retain);
arc(v.f0,retain);
}
typedef struct { int present; Record6 value; } OptRecord6;
typedef struct {
Record6 f0;
Map f1;
int64_t f2;
int64_t f3;
} Record0;
static void arcRecord0(Record0 v,int retain){
arcMap(v.f1,retain);
arcRecord6(v.f0,retain);
}
typedef struct { int present; Record0 value; } OptRecord0;
typedef struct {
Record6 f0;
String * f1;
String * f2;
Map f3;
} Record1;
static void arcRecord1(Record1 v,int retain){
arcMap(v.f3,retain);
arc(v.f2,retain);
arc(v.f1,retain);
arcRecord6(v.f0,retain);
}
typedef struct { int present; Record1 value; } OptRecord1;
typedef struct {
String * f0;
String * f1;
} Record2;
static void arcRecord2(Record2 v,int retain){
arc(v.f1,retain);
arc(v.f0,retain);
}
typedef struct { int present; Record2 value; } OptRecord2;
typedef struct {
String * f0;
String * f1;
String * f2;
String * f3;
int64_t f4;
int64_t f5;
String * f6;
} Record9;
static void arcRecord9(Record9 v,int retain){
arc(v.f6,retain);
arc(v.f3,retain);
arc(v.f2,retain);
arc(v.f1,retain);
arc(v.f0,retain);
}
typedef struct { int present; Record9 value; } OptRecord9;
typedef struct {
int64_t f0;
String * f1;
String * f2;
String * f3;
List f4;
} Record3;
static void arcRecord3(Record3 v,int retain){
arcList(v.f4,retain);
arc(v.f3,retain);
arc(v.f2,retain);
arc(v.f1,retain);
}
typedef struct { int present; Record3 value; } OptRecord3;
typedef struct {
List f0;
int64_t f1;
int64_t f2;
String * f3;
int64_t f4;
int64_t f5;
} Record5;
static void arcRecord5(Record5 v,int retain){
arc(v.f3,retain);
arcList(v.f0,retain);
}
typedef struct { int present; Record5 value; } OptRecord5;
typedef struct {
String * f0;
int64_t f1;
String * f2;
int64_t f3;
} Record7;
static void arcRecord7(Record7 v,int retain){
arc(v.f2,retain);
arc(v.f0,retain);
}
typedef struct { int present; Record7 value; } OptRecord7;
typedef struct {
String * f0;
int64_t f1;
int64_t f2;
} Record8;
static void arcRecord8(Record8 v,int retain){
arc(v.f0,retain);
}
typedef struct { int present; Record8 value; } OptRecord8;
typedef struct {
uint8_t tag;
} IoError;
static inline int equalIoError(IoError a, IoError b) {
if (a.tag != b.tag) return 0;
switch (a.tag) {
default: return 1;
}
}
typedef struct { int present; IoError value; } OptIoError;
static void element_arc(int type,void *item,int retain){switch(type){
case 2: case 3: arc(*(String **)item,retain); break;
case 6: arcRecord0(*(Record0 *)item,retain); break;
case 7: arcRecord1(*(Record1 *)item,retain); break;
case 8: arcRecord2(*(Record2 *)item,retain); break;
case 9: arcRecord3(*(Record3 *)item,retain); break;
case 10: arcRecord4(*(Record4 *)item,retain); break;
case 11: arcRecord5(*(Record5 *)item,retain); break;
case 12: arcRecord6(*(Record6 *)item,retain); break;
case 13: arcRecord7(*(Record7 *)item,retain); break;
case 14: arcRecord8(*(Record8 *)item,retain); break;
case 15: arcRecord9(*(Record9 *)item,retain); break;
}}
// Encoding and valid decoding share immutable storage with the caller.
static String *encode(String *s) {
    arc(s,1);
    return s;
}
static int64_t byte_length(String *s) { return (int64_t)s->length; }
static int64_t codepoints(String *s) {
    return utf8_length((const unsigned char *)s->bytes,s->length);
}
static OptString decode(String *s) {
    if (codepoints(s) < 0) return (OptString){0};
    return (OptString){1,encode(s)};
}

static int64_t at_byte(String *s, int64_t i, int line) {
    if (i < 0 || i >= byte_length(s)) bounds(line);
    return (unsigned char)s->bytes[i];
}

#define SITE int line, int column, size_t start, size_t end
static String *slice(String *s, int64_t lo, int64_t hi, int at, SITE) {
    if (lo < 0 || hi < lo || hi > byte_length(s)) bounds(at);
    Part part = {s->bytes+lo,(size_t)(hi-lo)};
    return build_string(&part,1,line,column,start,end);
}
static String *octet(int64_t n, int at, SITE) {
    if (n < 0 || n > 255) bounds(at);
    unsigned char c = (unsigned char)n;
    Part part = {(const char *)&c,1};
    return build_string(&part,1,line,column,start,end);
}
static String *from_int(int64_t n, SITE) {
    char buf[21];
    Part part = decimal(buf,n);
    return build_string(&part,1,line,column,start,end);
}
// Compiler and native programs retain the C startup locale.
static Part float_part(char *buf, double x) {
    if (isnan(x)) return text_part("nan");
    if (isinf(x)) return text_part(x < 0 ? "-inf" : "inf");
    int n = snprintf(buf,32,"%.17g",x);
    if (n < 0 || n >= 32) abort();
    return (Part){buf,(size_t)n};
}
static String *from_float(double x, SITE) {
    char buf[32];
    Part part = float_part(buf,x);
    return build_string(&part,1,line,column,start,end);
}
#undef SITE

static double to_float(int64_t n) { return (double)n; }
static OptInt to_int(double x) {
    // INT64_MAX rounds up to 2^63. Check the exclusive bound before casting.
    if (x >= -0x1p63 && x < 0x1p63) return (OptInt){1,(int64_t)x};
    return (OptInt){0};
}

static OptInt parse_int(String *s) {
    int negative = s->length && s->bytes[0] == '-';
    if (s->length == (size_t)negative) return (OptInt){0};
    int64_t n = 0;
    for (size_t i=negative; i<s->length; ++i) {
        int d = s->bytes[i]-'0';
        if (d < 0 || d > 9 || __builtin_mul_overflow(n,10,&n) ||
            __builtin_add_overflow(n,negative ? -d : d,&n)) return (OptInt){0};
    }
    return (OptInt){1,n};
}
static const OptIoError ioArgumentError = {1,{0}};
static const OptIoError ioEncodingError = {1,{1}};
static const OptIoError ioPathError = {1,{2}};
static const OptIoError ioOpenError = {1,{3}};
static const OptIoError ioReadError = {1,{4}};
static const OptIoError ioWriteError = {1,{5}};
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
    char *buffer = malloc(capacity);
    if (!buffer) abort();
    for (;;) {
        used += fread(buffer+used,1,capacity-used,file);
        if (used < capacity) break;
        if (capacity > SIZE_MAX/2) abort();
        buffer = realloc(buffer,capacity *= 2);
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
    Stream *s = malloc(sizeof *s);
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
static int64_t fn0(String *,int64_t);
static int64_t fn1(int64_t);
static int64_t fn2(int64_t);
static int64_t fn3(int64_t);
static int64_t fn4(String *,int64_t,String *);
static int64_t fn5(String *,int64_t,List);
static int64_t fn6(int64_t,String *);
typedef struct {
int64_t r0;
String * r1;
} Results7;
static Results7 fn7(String *,int64_t,int64_t);
static int64_t fn8(String *,int64_t);
static int64_t fn9(String *,int64_t);
static String * fn10(String *,int64_t,int64_t);
static int64_t fn11(String *,int64_t);
typedef struct {
List r0;
int64_t r1;
} Results12;
static Results12 fn12(String *,int64_t);
typedef struct {
List r0;
int64_t r1;
} Results13;
static Results13 fn13(String *,List,int64_t);
static int64_t fn14(void);
static int64_t fn15(void);
static int64_t fn16(Record6,int64_t,int64_t,String *);
static String * fn17(Map,String *);
static int64_t fn18(Record6,int64_t,int64_t,String *);
static int64_t fn19(String *);
static int64_t fn20(String *,String *);
static Map fn21(Record6,int64_t,int64_t,Map,int64_t);
static String * fn22(Record0,Map,int64_t,int64_t,String *,int64_t);
static Map fn23(Map,String *,String *);
static Map fn24(Map,Map,Map);
typedef struct {
Map r0;
int64_t r1;
} Results25;
static Results25 fn25(Record0,Map,int64_t,int64_t);
static int64_t fn26(Record6,Map,int64_t);
typedef struct {
int64_t r0;
int64_t r1;
Map r2;
} Results27;
static Results27 fn27(Record0,Map,int64_t,int64_t);
static int64_t fn28(Record6);
static Record9 fn29(Record6,int64_t,int64_t,String *,String *,String *,String *);
static String * fn30(String *);
static String * fn31(int64_t,String *);
static String * fn32(Record3,String *);
typedef struct {
String * r0;
int64_t r1;
} Results33;
static Results33 fn33(String *);
static void fn34(Record9,int64_t,String *);
static int64_t fn35(String *);
static String * fn36(String *,int64_t);
static int64_t fn37(Record3,int64_t);
static void fn38(Record9,int64_t,int64_t);
static void fn39(String *,String *);
static void fn40(Record3,Map,int64_t);
static int64_t fn41(List);
static List fn42(List,List,int64_t);
static Record9 fn43(String *,String *);
static int64_t fn44(Record6,int64_t,int64_t);
typedef struct {
List r0;
String * r1;
} Results45;
static Results45 fn45(Record1,Map,int64_t,int64_t,List,int64_t,int64_t);
typedef struct {
List r0;
int64_t r1;
int64_t r2;
} Results46;
static Results46 fn46(Record1,int64_t,Map,List,List,int64_t,int64_t);
static int64_t fn47(List,int64_t,int64_t);
static List fn48(List);
static int64_t fn49(Record6,int64_t,int64_t);
static String * fn50(Record5,int64_t);
static String * fn51(Record5);
static Record5 fn52(Record5);
static Record5 fn53(Record5,String *);
static Record5 fn54(Record5,String *);
static Record5 fn55(Record5,Record5,String *);
static Record5 fn56(Record5);
static int64_t fn57(String *);
static int64_t fn58(String *);
static Record5 fn59(Record5,String *,int64_t);
static Record5 fn60(Record5,int64_t);
static Record5 fn61(Record5,int64_t,int64_t);
static Record5 fn62(Record5);
static Record5 fn63(Record5);
static Record5 fn64(Record5,int64_t);
static Record5 fn65(Record5,int64_t);
static Record5 fn66(Record5,int64_t);
static Record5 fn67(Record5);
static Record5 fn68(Record5);
static Record5 fn69(Record5);
static Record5 fn70(Record5,int64_t);
static Record5 fn71(Record5,String *,int64_t);
static Record5 fn72(Record5);
static Record5 fn73(Record5,String *,int64_t);
static Record5 fn74(Record5);
static int64_t fn75(List,int64_t);
static String * fn76(Record6,int64_t);
static String * fn77(Record6,int64_t);
static String * fn78(Record6,int64_t);
static int64_t fn79(Record6,int64_t,String *);
static int64_t fn80(Record6,int64_t);
static String * fn81(Record6,int64_t,int64_t);
static String * fn82(String *);
static int64_t fn83(String *,String *);
typedef struct {
Map r0;
int64_t r1;
} Results84;
static Results84 fn84(Record6,Map);
static int64_t fn85(List);
static Record9 fn86(String *,String *,String *,String *);
static Record9 fn87(String *,int64_t,int64_t);
static Record9 fn88(int64_t);
static int64_t fn89(String *);
static String * fn90(String *,String *);
static int64_t fn91(String *);
static int64_t fn92(Record9,String *);
static int64_t fn93(List,String *,String *);
static int64_t fn94(String *,String *);
static String * fn95(Map,String *);
static int64_t fn0(String * v1,int64_t v2) {
arc(v1,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v3 = byte_length(v1);
int64_t v4 = v2 >= v3;
if (v4) {
int64_t v5 = -1LL;
ioCleanup(ioMark);
arc(v1,0);
return v5;
}
int64_t v6 = at_byte(v1,v2,6);
ioCleanup(ioMark);
arc(v1,0);
return v6;
}
static int64_t fn1(int64_t v7) {
int64_t ioMark = ioSerial;
restart: ;
int64_t v8 = 48LL;
int64_t v9 = v7 >= v8;
int64_t v10 = v9; if (v10) {
int64_t v11 = 57LL;
int64_t v12 = v7 <= v11;
v10 = v12; }
ioCleanup(ioMark);
return v10;
}
static int64_t fn2(int64_t v13) {
int64_t ioMark = ioSerial;
restart: ;
int64_t v14 = 65LL;
int64_t v15 = v13 >= v14;
int64_t v16 = v15; if (v16) {
int64_t v17 = 90LL;
int64_t v18 = v13 <= v17;
v16 = v18; }
int64_t v19 = v16; if (!v19) {
int64_t v20 = 97LL;
int64_t v21 = v13 >= v20;
int64_t v22 = v21; if (v22) {
int64_t v23 = 122LL;
int64_t v24 = v13 <= v23;
v22 = v24; }
v19 = v22; }
ioCleanup(ioMark);
return v19;
}
static int64_t fn3(int64_t v25) {
int64_t ioMark = ioSerial;
restart: ;
int64_t v26 = fn2(v25);
int64_t v27 = v26; if (!v27) {
int64_t v28 = fn1(v25);
v27 = v28; }
int64_t v29 = v27; if (!v29) {
int64_t v30 = 95LL;
int64_t v31 = v25 == v30;
v29 = v31; }
ioCleanup(ioMark);
return v29;
}
static int64_t fn4(String * v32,int64_t v33,String * v34) {
arc(v32,1);
arc(v34,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v35 = 0LL;
int64_t v36 = v35;
for (;;) {
int64_t v37 = byte_length(v34);
int64_t v38 = v36 < v37;
if (!v38) break;
int64_t v39 = calc('+',v33,v36,20);
int64_t v40 = fn0(v32,v39);
int64_t v41 = at_byte(v34,v36,20);
int64_t v42 = v40 != v41;
if (v42) {
int64_t v43 = 0LL;
ioCleanup(ioMark);
arc(v34,0);
arc(v32,0);
return v43;
}
int64_t v44 = 1LL;
int64_t v45 = calc('+',v36,v44,22);
v36 = v45;
}
int64_t v46 = calc('+',v33,v36,23);
int64_t v47 = fn0(v32,v46);
int64_t v48 = fn3(v47);
int64_t v49 = !v48;
ioCleanup(ioMark);
arc(v34,0);
arc(v32,0);
return v49;
}
static int64_t fn5(String * v50,int64_t v51,List v52) {
arc(v50,1);
arcList(v52,1);
int64_t ioMark = ioSerial;
restart: ;
List v53 = v52;
arcList(v53,1);
for (int64_t v54=0; v54<v53.length; ++v54) {
String * v55; memcpy(&v55,v53.store->items+v54*sizeof v55,sizeof v55);
arc(v55,1);
int64_t v56 = fn4(v50,v51,v55);
if (v56) {
int64_t v57 = byte_length(v55);
int64_t v58 = calc('+',v51,v57,28);
ioCleanup(ioMark);
arc(v55,0);
arcList(v53,0);
arcList(v52,0);
arc(v50,0);
return v58;
}
arc(v55,0);
}
arcList(v53,0);
ioCleanup(ioMark);
arcList(v52,0);
arc(v50,0);
return v51;
}
static int64_t fn6(int64_t v59,String * v60) {
arc(v60,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v61 = 0LL;
int64_t v62 = v61;
for (;;) {
int64_t v63 = byte_length(v60);
int64_t v64 = v62 < v63;
if (!v64) break;
int64_t v65 = at_byte(v60,v62,34);
int64_t v66 = v65 == v59;
if (v66) {
int64_t v67 = 1LL;
ioCleanup(ioMark);
arc(v60,0);
return v67;
}
int64_t v68 = 1LL;
int64_t v69 = calc('+',v62,v68,36);
v62 = v69;
}
int64_t v70 = 0LL;
ioCleanup(ioMark);
arc(v60,0);
return v70;
}
static Results7 fn7(String * v71,int64_t v72,int64_t v73) {
arc(v71,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v74 = 128LL;
int64_t v75 = v73 > v74;
if (v75) {
Results7 result76;
result76.r0 = v72;
static String literal77 = {0,"\144\145\160\164\150",5}; String *v77 = &literal77;
arc(v77,1);
ioCleanup(ioMark);
arc(v71,0);
result76.r1 = v77;
return result76;
}
int64_t v78 = 1LL;
int64_t v79 = calc('+',v72,v78,43);
int64_t v80 = v79;
int64_t v81 = 0LL;
int64_t v82 = v81;
for (;;) {
int64_t v83 = byte_length(v71);
int64_t v84 = v80 < v83;
if (!v84) break;
int64_t v85 = at_byte(v71,v80,46);
int64_t v86 = v85;
int64_t v87 = 10LL;
int64_t v88 = v86 == v87;
int64_t v89 = v88; if (!v89) {
int64_t v90 = 13LL;
int64_t v91 = v86 == v90;
v89 = v91; }
if (v89) {
Results7 result92;
result92.r0 = v72;
static String literal93 = {0,"\163\164\162\151\156\147",6}; String *v93 = &literal93;
arc(v93,1);
ioCleanup(ioMark);
arc(v71,0);
result92.r1 = v93;
return result92;
}
int64_t v94 = 92LL;
int64_t v95 = v86 == v94;
if (v95) {
int64_t v96 = 1LL;
int64_t v97 = calc('+',v80,v96,50);
v80 = v97;
int64_t v98 = fn0(v71,v80);
static String literal99 = {0,"\134\042\156\162\164\173\175",7}; String *v99 = &literal99;
String *v100 = encode(v99);
int64_t v101 = fn6(v98,v100);
int64_t v102 = !v101;
arc(v100,0);
if (v102) {
Results7 result103;
result103.r0 = v72;
static String literal104 = {0,"\145\163\143\141\160\145",6}; String *v104 = &literal104;
arc(v104,1);
ioCleanup(ioMark);
arc(v71,0);
result103.r1 = v104;
return result103;
}
int64_t v105 = 1LL;
int64_t v106 = calc('+',v80,v105,53);
v80 = v106;
continue;
}
int64_t v107 = 34LL;
int64_t v108 = v86 == v107;
if (v108) {
int64_t v109 = 0LL;
int64_t v110 = v82 == v109;
if (v110) {
Results7 result111;
int64_t v112 = 1LL;
int64_t v113 = calc('+',v80,v112,57);
result111.r0 = v113;
static String literal114 = {0,"",0}; String *v114 = &literal114;
arc(v114,1);
ioCleanup(ioMark);
arc(v71,0);
result111.r1 = v114;
return result111;
}
int64_t v115 = 1LL;
int64_t v116 = calc('+',v73,v115,58);
Results7 v117 = fn7(v71,v80,v116);
int64_t v118 = v117.r0;
String * v119 = v117.r1;
static String literal120 = {0,"",0}; String *v120 = &literal120;
int64_t v121 = !same(v119,v120);
if (v121) {
Results7 result122;
result122.r0 = v72;
arc(v119,1);
ioCleanup(ioMark);
arc(v119,0);
arc(v71,0);
result122.r1 = v119;
return result122;
}
v80 = v118;
arc(v119,0);
continue;
}
int64_t v123 = 123LL;
int64_t v124 = v86 == v123;
if (v124) {
int64_t v125 = 0LL;
int64_t v126 = v82 == v125;
int64_t v127 = v126; if (v127) {
int64_t v128 = 1LL;
int64_t v129 = calc('+',v80,v128,64);
int64_t v130 = fn8(v71,v129);
int64_t v131 = fn0(v71,v130);
int64_t v132 = 125LL;
int64_t v133 = v131 == v132;
v127 = v133; }
if (v127) {
Results7 result134;
result134.r0 = v72;
static String literal135 = {0,"\142\162\141\143\145",5}; String *v135 = &literal135;
arc(v135,1);
ioCleanup(ioMark);
arc(v71,0);
result134.r1 = v135;
return result134;
}
int64_t v136 = 1LL;
int64_t v137 = calc('+',v82,v136,66);
v82 = v137;
}
int64_t v138 = 125LL;
int64_t v139 = v86 == v138;
if (v139) {
int64_t v140 = 0LL;
int64_t v141 = v82 == v140;
if (v141) {
Results7 result142;
result142.r0 = v72;
static String literal143 = {0,"\142\162\141\143\145",5}; String *v143 = &literal143;
arc(v143,1);
ioCleanup(ioMark);
arc(v71,0);
result142.r1 = v143;
return result142;
}
int64_t v144 = 1LL;
int64_t v145 = calc('-',v82,v144,70);
v82 = v145;
}
int64_t v146 = 1LL;
int64_t v147 = calc('+',v80,v146,71);
v80 = v147;
}
Results7 result148;
result148.r0 = v72;
static String literal149 = {0,"\163\164\162\151\156\147",6}; String *v149 = &literal149;
arc(v149,1);
ioCleanup(ioMark);
arc(v71,0);
result148.r1 = v149;
return result148;
}
static int64_t fn8(String * v150,int64_t v151) {
arc(v150,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v152 = v151;
for (;;) {
int64_t v153 = fn0(v150,v152);
int64_t v154 = 32LL;
int64_t v155 = v153 == v154;
if (!v155) break;
int64_t v156 = 1LL;
int64_t v157 = calc('+',v152,v156,77);
v152 = v157;
}
ioCleanup(ioMark);
arc(v150,0);
return v152;
}
static int64_t fn9(String * v158,int64_t v159) {
arc(v158,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v160 = fn8(v158,v159);
int64_t v161 = v160;
int64_t v162 = fn0(v158,v161);
int64_t v163 = 46LL;
int64_t v164 = v162 == v163;
int64_t v165 = v164; if (v165) {
int64_t v166 = 1LL;
int64_t v167 = calc('+',v161,v166,82);
int64_t v168 = fn0(v158,v167);
int64_t v169 = 46LL;
int64_t v170 = v168 != v169;
v165 = v170; }
ioCleanup(ioMark);
arc(v158,0);
return v165;
}
static String * fn10(String * v171,int64_t v172,int64_t v173) {
arc(v171,1);
int64_t ioMark = ioSerial;
restart: ;
String *v174 = slice(v171,v172,v173,85,85,36,2990,3019);
OptString v175 = decode(v174);
OptString v176 = v175;
if (v176.present) arc(v176.value,1);
if (v175.present) arc(v175.value,0);
arc(v174,0);
int64_t v177 = v176.present;
if (v177) {
String * v178 = v176.value;
arc(v178,1);
ioCleanup(ioMark);
if (v176.present) arc(v176.value,0);
arc(v171,0);
return v178;
}
static String literal179 = {0,"",0}; String *v179 = &literal179;
arc(v179,1);
ioCleanup(ioMark);
if (v176.present) arc(v176.value,0);
arc(v171,0);
return v179;
}
static int64_t fn11(String * v180,int64_t v181) {
arc(v180,1);
int64_t ioMark = ioSerial;
restart: ;
Part part182 = view(v180);
static String literal183 = {0,"\040\141\164\040\142\171\164\145\040",9}; String *v183 = &literal183;
Part part184 = view(v183);
char tmp185[21]; Part part185 = decimal(tmp185,v181);
static String literal186 = {0,"\012",1}; String *v186 = &literal186;
Part part187 = view(v186);
Part parts188[] = {part182,part184,part185,part187,}; String *v188 = build_string(parts188,4,91,41,3210,3237);
String *v189 = encode(v188);
#ifdef SIGPIPE
void (*handler190)(int) = signal(SIGPIPE,SIG_IGN);
#endif
OptIoError v190 = ioStderr(v189);
#ifdef SIGPIPE
if(!v190.present && handler190!=SIG_ERR) signal(SIGPIPE,handler190);
#endif
(void)v190;
arc(v189,0);
arc(v188,0);
int64_t v191 = 1LL;
ioCleanup(ioMark);
arc(v180,0);
return v191;
}
static Results12 fn12(String * v192,int64_t v193) {
arc(v192,1);
int64_t ioMark = ioSerial;
restart: ;
List v194 = {0};
List v195 = v194;
arcList(v195,1);
arcList(v194,0);
OptString v196 = decode(v192);
int64_t v197 = !v196.present;
if (v196.present) arc(v196.value,0);
if (v197) {
Results12 result198;
arcList(v195,1);
result198.r0 = v195;
static String literal199 = {0,"\165\164\146\070",4}; String *v199 = &literal199;
int64_t v200 = 0LL;
int64_t v201 = fn11(v199,v200);
ioCleanup(ioMark);
arcList(v195,0);
arc(v192,0);
result198.r1 = v201;
return result198;
}
int64_t v202 = byte_length(v192);
int64_t v203 = v202;
int64_t v204 = 0LL;
int64_t v205 = v204;
for (;;) {
int64_t v206 = v205 < v203;
if (!v206) break;
int64_t v207 = at_byte(v192,v205,101);
int64_t v208 = 0LL;
int64_t v209 = v207 == v208;
if (v209) {
Results12 result210;
arcList(v195,1);
result210.r0 = v195;
static String literal211 = {0,"\156\165\154",3}; String *v211 = &literal211;
int64_t v212 = 0LL;
int64_t v213 = fn11(v211,v212);
ioCleanup(ioMark);
arcList(v195,0);
arc(v192,0);
result210.r1 = v213;
return result210;
}
int64_t v214 = 1LL;
int64_t v215 = calc('+',v205,v214,103);
v205 = v215;
}
List v216 = {0};
List v217 = v216;
arcList(v217,1);
arcList(v216,0);
static String literal219 = {0,"\111\124\047\123\040\123\110\117\127\124\111\115\105",13}; String *v219 = &literal219;
String *v220 = encode(v219);
List v218 = list_append(v217,&v220,sizeof v220,3);
arcList(v218,1);
arcList(v217,0);
v217 = v218;
arcList(v218,0);
arc(v220,0);
static String literal222 = {0,"\111\040\110\101\126\105\040\104\105\124\101\111\114\105\104\040\106\111\114\105\123",21}; String *v222 = &literal222;
String *v223 = encode(v222);
List v221 = list_append(v217,&v223,sizeof v223,3);
arcList(v221,1);
arcList(v217,0);
v217 = v221;
arcList(v221,0);
arc(v223,0);
static String literal225 = {0,"\124\125\122\116\040\111\124\040\117\116",10}; String *v225 = &literal225;
String *v226 = encode(v225);
List v224 = list_append(v217,&v226,sizeof v226,3);
arcList(v224,1);
arcList(v217,0);
v217 = v224;
arcList(v224,0);
arc(v226,0);
static String literal228 = {0,"\114\105\101\122\116\040\111\124\040\127\105\114\114",13}; String *v228 = &literal228;
String *v229 = encode(v228);
List v227 = list_append(v217,&v229,sizeof v229,3);
arcList(v227,1);
arcList(v217,0);
v217 = v227;
arcList(v227,0);
arc(v229,0);
static String literal231 = {0,"\104\117\040\111\124",5}; String *v231 = &literal231;
String *v232 = encode(v231);
List v230 = list_append(v217,&v232,sizeof v232,3);
arcList(v230,1);
arcList(v217,0);
v217 = v230;
arcList(v230,0);
arc(v232,0);
static String literal234 = {0,"\124\101\113\105\040\111\124\040\102\101\103\113",12}; String *v234 = &literal234;
String *v235 = encode(v234);
List v233 = list_append(v217,&v235,sizeof v235,3);
arcList(v233,1);
arcList(v217,0);
v217 = v233;
arcList(v233,0);
arc(v235,0);
static String literal237 = {0,"\123\124\101\131\040\110\105\122\105",9}; String *v237 = &literal237;
String *v238 = encode(v237);
List v236 = list_append(v217,&v238,sizeof v238,3);
arcList(v236,1);
arcList(v217,0);
v217 = v236;
arcList(v236,0);
arc(v238,0);
static String literal240 = {0,"\114\111\121\125\111\104\040\115\105\124\101\114",12}; String *v240 = &literal240;
String *v241 = encode(v240);
List v239 = list_append(v217,&v241,sizeof v241,3);
arcList(v239,1);
arcList(v217,0);
v217 = v239;
arcList(v239,0);
arc(v241,0);
static String literal243 = {0,"\112\125\104\107\115\105\116\124\040\104\101\131\040\111\123\040\111\116\105\126\111\124\101\102\114\105",26}; String *v243 = &literal243;
String *v244 = encode(v243);
List v242 = list_append(v217,&v244,sizeof v244,3);
arcList(v242,1);
arcList(v217,0);
v217 = v242;
arcList(v242,0);
arc(v244,0);
static String literal246 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; String *v246 = &literal246;
String *v247 = encode(v246);
List v245 = list_append(v217,&v247,sizeof v247,3);
arcList(v245,1);
arcList(v217,0);
v217 = v245;
arcList(v245,0);
arc(v247,0);
static String literal249 = {0,"\116\105\107\101\124\111\126\105",8}; String *v249 = &literal249;
String *v250 = encode(v249);
List v248 = list_append(v217,&v250,sizeof v250,3);
arcList(v248,1);
arcList(v217,0);
v217 = v248;
arcList(v248,0);
arc(v250,0);
static String literal252 = {0,"\116\117\040\103\110\101\116\103\105",9}; String *v252 = &literal252;
String *v253 = encode(v252);
List v251 = list_append(v217,&v253,sizeof v253,3);
arcList(v251,1);
arcList(v217,0);
v217 = v251;
arcList(v251,0);
arc(v253,0);
static String literal255 = {0,"\127\110\101\124\040\111\106\040\124\110\111\123\040\111\123\040\101\040\104\122\105\101\115",23}; String *v255 = &literal255;
String *v256 = encode(v255);
List v254 = list_append(v217,&v256,sizeof v256,3);
arcList(v254,1);
arcList(v217,0);
v217 = v254;
arcList(v254,0);
arc(v256,0);
static String literal258 = {0,"\111\040\107\125\105\123\123\040\116\117\124",11}; String *v258 = &literal258;
String *v259 = encode(v258);
List v257 = list_append(v217,&v259,sizeof v259,3);
arcList(v257,1);
arcList(v217,0);
v217 = v257;
arcList(v257,0);
arc(v259,0);
static String literal261 = {0,"\110\117\127\040\104\117\040\111\040\114\117\117\113",13}; String *v261 = &literal261;
String *v262 = encode(v261);
List v260 = list_append(v217,&v262,sizeof v262,3);
arcList(v260,1);
arcList(v217,0);
v217 = v260;
arcList(v260,0);
arc(v262,0);
static String literal264 = {0,"\122\105\120\105\101\124",6}; String *v264 = &literal264;
String *v265 = encode(v264);
List v263 = list_append(v217,&v265,sizeof v265,3);
arcList(v263,1);
arcList(v217,0);
v217 = v263;
arcList(v263,0);
arc(v265,0);
static String literal267 = {0,"\101\102\117\122\124\040\115\111\123\123\111\117\116",13}; String *v267 = &literal267;
String *v268 = encode(v267);
List v266 = list_append(v217,&v268,sizeof v268,3);
arcList(v266,1);
arcList(v217,0);
v217 = v266;
arcList(v266,0);
arc(v268,0);
static String literal270 = {0,"\107\117\040\117\116",5}; String *v270 = &literal270;
String *v271 = encode(v270);
List v269 = list_append(v217,&v271,sizeof v271,3);
arcList(v269,1);
arcList(v217,0);
v217 = v269;
arcList(v269,0);
arc(v271,0);
static String literal273 = {0,"\127\110\101\124\047\123\040\111\116\040\124\110\111\123",14}; String *v273 = &literal273;
String *v274 = encode(v273);
List v272 = list_append(v217,&v274,sizeof v274,3);
arcList(v272,1);
arcList(v217,0);
v217 = v272;
arcList(v272,0);
arc(v274,0);
static String literal276 = {0,"\127\110\101\124\040\124\110\105\040\110\105\114\114\040\101\122\105\040\131\117\125",21}; String *v276 = &literal276;
String *v277 = encode(v276);
List v275 = list_append(v217,&v277,sizeof v277,3);
arcList(v275,1);
arcList(v217,0);
v217 = v275;
arcList(v275,0);
arc(v277,0);
static String literal279 = {0,"\124\122\125\123\124\040\115\105",8}; String *v279 = &literal279;
String *v280 = encode(v279);
List v278 = list_append(v217,&v280,sizeof v280,3);
arcList(v278,1);
arcList(v217,0);
v217 = v278;
arcList(v278,0);
arc(v280,0);
static String literal282 = {0,"\131\117\125\040\101\122\105\040\112\117\110\116\040\103\117\116\116\117\122",19}; String *v282 = &literal282;
String *v283 = encode(v282);
List v281 = list_append(v217,&v283,sizeof v283,3);
arcList(v281,1);
arcList(v217,0);
v217 = v281;
arcList(v281,0);
arc(v283,0);
static String literal285 = {0,"\110\105\040\110\101\104\040\124\117\040\123\120\114\111\124",15}; String *v285 = &literal285;
String *v286 = encode(v285);
List v284 = list_append(v217,&v286,sizeof v286,3);
arcList(v284,1);
arcList(v217,0);
v217 = v284;
arcList(v284,0);
arc(v286,0);
static String literal288 = {0,"\131\117\125\047\122\105\040\106\111\122\105\104",12}; String *v288 = &literal288;
String *v289 = encode(v288);
List v287 = list_append(v217,&v289,sizeof v289,3);
arcList(v287,1);
arcList(v217,0);
v217 = v287;
arcList(v287,0);
arc(v289,0);
static String literal291 = {0,"\124\101\114\113\040\124\117\040\124\110\105\040\110\101\116\104",16}; String *v291 = &literal291;
String *v292 = encode(v291);
List v290 = list_append(v217,&v292,sizeof v292,3);
arcList(v290,1);
arcList(v217,0);
v217 = v290;
arcList(v290,0);
arc(v292,0);
static String literal294 = {0,"\107\111\126\105\040\115\105\040\124\110\105\040\107\117\104\104\101\115\116\040\120\101\107\105",24}; String *v294 = &literal294;
String *v295 = encode(v294);
List v293 = list_append(v217,&v295,sizeof v295,3);
arcList(v293,1);
arcList(v217,0);
v217 = v293;
arcList(v293,0);
arc(v295,0);
static String literal297 = {0,"\110\101\123\124\101\040\114\101\040\126\111\123\124\101\054\040\102\101\102\131",20}; String *v297 = &literal297;
String *v298 = encode(v297);
List v296 = list_append(v217,&v298,sizeof v298,3);
arcList(v296,1);
arcList(v217,0);
v217 = v296;
arcList(v296,0);
arc(v298,0);
static String literal300 = {0,"\103\117\115\105\040\117\126\105\122\040\101\116\104\040\106\111\116\104\040\117\125\124",22}; String *v300 = &literal300;
String *v301 = encode(v300);
List v299 = list_append(v217,&v301,sizeof v301,3);
arcList(v299,1);
arcList(v217,0);
v217 = v299;
arcList(v299,0);
arc(v301,0);
static String literal303 = {0,"\116\117\040\106\105\101\122",7}; String *v303 = &literal303;
String *v304 = encode(v303);
List v302 = list_append(v217,&v304,sizeof v304,3);
arcList(v302,1);
arcList(v217,0);
v217 = v302;
arcList(v302,0);
arc(v304,0);
static String literal306 = {0,"\114\105\124\047\123\040\113\111\103\113\040\123\117\115\105\040\111\103\105",19}; String *v306 = &literal306;
String *v307 = encode(v306);
List v305 = list_append(v217,&v307,sizeof v307,3);
arcList(v305,1);
arcList(v217,0);
v217 = v305;
arcList(v305,0);
arc(v307,0);
static String literal309 = {0,"\151\156\164",3}; String *v309 = &literal309;
String *v310 = encode(v309);
List v308 = list_append(v217,&v310,sizeof v310,3);
arcList(v308,1);
arcList(v217,0);
v217 = v308;
arcList(v308,0);
arc(v310,0);
static String literal312 = {0,"\146\154\157\141\164",5}; String *v312 = &literal312;
String *v313 = encode(v312);
List v311 = list_append(v217,&v313,sizeof v313,3);
arcList(v311,1);
arcList(v217,0);
v217 = v311;
arcList(v311,0);
arc(v313,0);
static String literal315 = {0,"\142\157\157\154",4}; String *v315 = &literal315;
String *v316 = encode(v315);
List v314 = list_append(v217,&v316,sizeof v316,3);
arcList(v314,1);
arcList(v217,0);
v217 = v314;
arcList(v314,0);
arc(v316,0);
static String literal318 = {0,"\163\164\162\151\156\147",6}; String *v318 = &literal318;
String *v319 = encode(v318);
List v317 = list_append(v217,&v319,sizeof v319,3);
arcList(v317,1);
arcList(v217,0);
v217 = v317;
arcList(v317,0);
arc(v319,0);
static String literal321 = {0,"\142\171\164\145\163",5}; String *v321 = &literal321;
String *v322 = encode(v321);
List v320 = list_append(v217,&v322,sizeof v322,3);
arcList(v320,1);
arcList(v217,0);
v217 = v320;
arcList(v320,0);
arc(v322,0);
static String literal324 = {0,"\166\157\151\144",4}; String *v324 = &literal324;
String *v325 = encode(v324);
List v323 = list_append(v217,&v325,sizeof v325,3);
arcList(v323,1);
arcList(v217,0);
v217 = v323;
arcList(v323,0);
arc(v325,0);
static String literal327 = {0,"\163\145\154\146",4}; String *v327 = &literal327;
String *v328 = encode(v327);
List v326 = list_append(v217,&v328,sizeof v328,3);
arcList(v326,1);
arcList(v217,0);
v217 = v326;
arcList(v326,0);
arc(v328,0);
static String literal330 = {0,"\151\156",2}; String *v330 = &literal330;
String *v331 = encode(v330);
List v329 = list_append(v217,&v331,sizeof v331,3);
arcList(v329,1);
arcList(v217,0);
v217 = v329;
arcList(v329,0);
arc(v331,0);
static String literal333 = {0,"\146\157\162",3}; String *v333 = &literal333;
String *v334 = encode(v333);
List v332 = list_append(v217,&v334,sizeof v334,3);
arcList(v332,1);
arcList(v217,0);
v217 = v332;
arcList(v332,0);
arc(v334,0);
int64_t v335 = 1LL;
int64_t v336 = v335;
int64_t v337 = 0LL;
int64_t v338 = v337;
int64_t v339 = 1LL;
int64_t v340 = v339;
int64_t v341 = 0LL;
int64_t v342 = v341;
List v343 = {0};
List v344 = v343;
arcList(v344,1);
arcList(v343,0);
int64_t v345 = 0LL;
int64_t v346 = v345;
int64_t v347 = 0LL;
v205 = v347;
for (;;) {
int64_t v348 = v205 < v203;
if (!v348) break;
int64_t v349 = v205;
int64_t v350 = at_byte(v192,v205,153);
int64_t v351 = v350;
int64_t v352 = 32LL;
int64_t v353 = v351 == v352;
if (v353) {
int64_t v354 = fn8(v192,v205);
v205 = v354;
if (v340) {
int64_t v355 = calc('-',v205,v349,157);
v342 = v355;
}
int64_t v356 = !v193;
if (v356) {
static String literal357 = {0,"\123\120\101\103\105\040",6}; String *v357 = &literal357;
Part part358 = view(v357);
char tmp359[21]; Part part359 = decimal(tmp359,v349);
static String literal360 = {0,"\040",1}; String *v360 = &literal360;
Part part361 = view(v360);
char tmp362[21]; Part part362 = decimal(tmp362,v205);
Part parts363[] = {part358,part359,part361,part362,}; String *v363 = build_string(parts363,4,159,34,6604,6623);
fwrite(v363->bytes,1,v363->length,stdout); putchar(10);
arc(v363,0);
}
continue;
}
int64_t v364 = 9LL;
int64_t v365 = v351 == v364;
if (v365) {
Results12 result366;
arcList(v195,1);
result366.r0 = v195;
static String literal367 = {0,"\151\156\144\145\156\164",6}; String *v367 = &literal367;
int64_t v368 = fn11(v367,v205);
ioCleanup(ioMark);
arcList(v344,0);
arcList(v217,0);
arcList(v195,0);
arc(v192,0);
result366.r1 = v368;
return result366;
}
int64_t v369 = 35LL;
int64_t v370 = v351 == v369;
if (v370) {
for (;;) {
int64_t v371 = v205 < v203;
int64_t v372 = v371; if (v372) {
int64_t v373 = fn0(v192,v205);
int64_t v374 = 10LL;
int64_t v375 = v373 != v374;
v372 = v375; }
int64_t v376 = v372; if (v376) {
int64_t v377 = fn0(v192,v205);
int64_t v378 = 13LL;
int64_t v379 = v377 != v378;
v376 = v379; }
if (!v376) break;
int64_t v380 = 1LL;
int64_t v381 = calc('+',v205,v380,165);
v205 = v381;
}
int64_t v382 = !v193;
if (v382) {
static String literal383 = {0,"\103\117\115\115\105\116\124\040",8}; String *v383 = &literal383;
Part part384 = view(v383);
char tmp385[21]; Part part385 = decimal(tmp385,v349);
static String literal386 = {0,"\040",1}; String *v386 = &literal386;
Part part387 = view(v386);
char tmp388[21]; Part part388 = decimal(tmp388,v205);
Part parts389[] = {part384,part385,part387,part388,}; String *v389 = build_string(parts389,4,167,34,6947,6968);
fwrite(v389->bytes,1,v389->length,stdout); putchar(10);
arc(v389,0);
}
continue;
}
int64_t v390 = 10LL;
int64_t v391 = v351 == v390;
int64_t v392 = v391; if (!v392) {
int64_t v393 = 13LL;
int64_t v394 = v351 == v393;
v392 = v394; }
if (v392) {
int64_t v395 = 13LL;
int64_t v396 = v351 == v395;
if (v396) {
int64_t v397 = 1LL;
int64_t v398 = calc('+',v205,v397,171);
int64_t v399 = fn0(v192,v398);
int64_t v400 = 10LL;
int64_t v401 = v399 != v400;
if (v401) {
Results12 result402;
arcList(v195,1);
result402.r0 = v195;
static String literal403 = {0,"\156\145\167\154\151\156\145",7}; String *v403 = &literal403;
int64_t v404 = fn11(v403,v205);
ioCleanup(ioMark);
arcList(v344,0);
arcList(v217,0);
arcList(v195,0);
arc(v192,0);
result402.r1 = v404;
return result402;
}
int64_t v405 = 1LL;
int64_t v406 = calc('+',v205,v405,173);
v205 = v406;
}
int64_t v407 = 1LL;
int64_t v408 = calc('+',v205,v407,174);
v205 = v408;
int64_t v409 = v340; if (!v409) {
int64_t v410 = v344.length;
int64_t v411 = 0LL;
int64_t v412 = v410 > v411;
v409 = v412; }
int64_t v413 = v409; if (!v413) {
int64_t v414 = fn9(v192,v205);
v413 = v414; }
if (v413) {
int64_t v415 = !v193;
if (v415) {
static String literal416 = {0,"\102\122\105\101\113\040",6}; String *v416 = &literal416;
Part part417 = view(v416);
char tmp418[21]; Part part418 = decimal(tmp418,v349);
static String literal419 = {0,"\040",1}; String *v419 = &literal419;
Part part420 = view(v419);
char tmp421[21]; Part part421 = decimal(tmp421,v205);
Part parts422[] = {part417,part418,part420,part421,}; String *v422 = build_string(parts422,4,177,38,7418,7437);
fwrite(v422->bytes,1,v422->length,stdout); putchar(10);
arc(v422,0);
}
}
else {
if (v193) {
static String literal424 = {0,"\116\114",2}; String *v424 = &literal424;
Record4 v425 = {v424,v349,v205};
List v423 = list_append(v195,&v425,sizeof v425,10);
arcList(v423,1);
arcList(v195,0);
v195 = v423;
arcList(v423,0);
}
else {
static String literal426 = {0,"\116\114\040",3}; String *v426 = &literal426;
Part part427 = view(v426);
char tmp428[21]; Part part428 = decimal(tmp428,v349);
static String literal429 = {0,"\040",1}; String *v429 = &literal429;
Part part430 = view(v429);
char tmp431[21]; Part part431 = decimal(tmp431,v205);
Part parts432[] = {part427,part428,part430,part431,}; String *v432 = build_string(parts432,4,182,38,7674,7690);
fwrite(v432->bytes,1,v432->length,stdout); putchar(10);
arc(v432,0);
}
int64_t v433 = 1LL;
v340 = v433;
}
int64_t v434 = 0LL;
v342 = v434;
continue;
}
if (v340) {
int64_t v435 = 4LL;
int64_t v436 = calc('%',v342,v435,187);
int64_t v437 = 0LL;
int64_t v438 = v436 != v437;
int64_t v439 = v438; if (!v439) {
int64_t v440 = 4LL;
int64_t v441 = calc('+',v338,v440,187);
int64_t v442 = v342 > v441;
v439 = v442; }
int64_t v443 = v439; if (!v443) {
int64_t v444 = v336; if (v444) {
int64_t v445 = 0LL;
int64_t v446 = v342 > v445;
v444 = v446; }
v443 = v444; }
if (v443) {
Results12 result447;
arcList(v195,1);
result447.r0 = v195;
static String literal448 = {0,"\151\156\144\145\156\164",6}; String *v448 = &literal448;
int64_t v449 = calc('-',v349,v342,188);
int64_t v450 = fn11(v448,v449);
ioCleanup(ioMark);
arcList(v344,0);
arcList(v217,0);
arcList(v195,0);
arc(v192,0);
result447.r1 = v450;
return result447;
}
int64_t v451 = v342 > v338;
if (v451) {
if (v193) {
static String literal453 = {0,"\111\116\104\105\116\124",6}; String *v453 = &literal453;
Record4 v454 = {v453,v205,v205};
List v452 = list_append(v195,&v454,sizeof v454,10);
arcList(v452,1);
arcList(v195,0);
v195 = v452;
arcList(v452,0);
}
else {
static String literal455 = {0,"\111\116\104\105\116\124\040",7}; String *v455 = &literal455;
Part part456 = view(v455);
char tmp457[21]; Part part457 = decimal(tmp457,v205);
static String literal458 = {0,"\040",1}; String *v458 = &literal458;
Part part459 = view(v458);
char tmp460[21]; Part part460 = decimal(tmp460,v205);
Part parts461[] = {part456,part457,part459,part460,}; String *v461 = build_string(parts461,4,193,38,8230,8246);
fwrite(v461->bytes,1,v461->length,stdout); putchar(10);
arc(v461,0);
}
int64_t v462 = 4LL;
int64_t v463 = calc('+',v338,v462,194);
v338 = v463;
}
for (;;) {
int64_t v464 = v342 < v338;
if (!v464) break;
if (v193) {
static String literal466 = {0,"\104\105\104\105\116\124",6}; String *v466 = &literal466;
Record4 v467 = {v466,v205,v205};
List v465 = list_append(v195,&v467,sizeof v467,10);
arcList(v465,1);
arcList(v195,0);
v195 = v465;
arcList(v465,0);
}
else {
static String literal468 = {0,"\104\105\104\105\116\124\040",7}; String *v468 = &literal468;
Part part469 = view(v468);
char tmp470[21]; Part part470 = decimal(tmp470,v205);
static String literal471 = {0,"\040",1}; String *v471 = &literal471;
Part part472 = view(v471);
char tmp473[21]; Part part473 = decimal(tmp473,v205);
Part parts474[] = {part469,part470,part472,part473,}; String *v474 = build_string(parts474,4,199,38,8519,8535);
fwrite(v474->bytes,1,v474->length,stdout); putchar(10);
arc(v474,0);
}
int64_t v475 = 4LL;
int64_t v476 = calc('-',v338,v475,200);
v338 = v476;
}
int64_t v477 = 0LL;
v336 = v477;
int64_t v478 = 0LL;
v340 = v478;
}
int64_t v479 = fn2(v351);
if (v479) {
int64_t v480 = fn5(v192,v349,v217);
v205 = v480;
int64_t v481 = v205 > v349;
if (v481) {
if (v193) {
String * v483 = fn10(v192,v349,v205);
Record4 v484 = {v483,v349,v205};
List v482 = list_append(v195,&v484,sizeof v484,10);
arcList(v482,1);
arcList(v195,0);
v195 = v482;
arcList(v482,0);
arc(v483,0);
}
else {
static String literal485 = {0,"\113\105\131\127\117\122\104\040",8}; String *v485 = &literal485;
Part part486 = view(v485);
char tmp487[21]; Part part487 = decimal(tmp487,v349);
static String literal488 = {0,"\040",1}; String *v488 = &literal488;
Part part489 = view(v488);
char tmp490[21]; Part part490 = decimal(tmp490,v205);
Part parts491[] = {part486,part487,part489,part490,}; String *v491 = build_string(parts491,4,209,38,8985,9006);
fwrite(v491->bytes,1,v491->length,stdout); putchar(10);
arc(v491,0);
}
}
else {
for (;;) {
int64_t v492 = fn0(v192,v205);
int64_t v493 = fn3(v492);
if (!v493) break;
int64_t v494 = 1LL;
int64_t v495 = calc('+',v205,v494,212);
v205 = v495;
}
if (v193) {
static String literal497 = {0,"\116\101\115\105",4}; String *v497 = &literal497;
Record4 v498 = {v497,v349,v205};
List v496 = list_append(v195,&v498,sizeof v498,10);
arcList(v496,1);
arcList(v195,0);
v195 = v496;
arcList(v496,0);
}
else {
static String literal499 = {0,"\116\101\115\105\040",5}; String *v499 = &literal499;
Part part500 = view(v499);
char tmp501[21]; Part part501 = decimal(tmp501,v349);
static String literal502 = {0,"\040",1}; String *v502 = &literal502;
Part part503 = view(v502);
char tmp504[21]; Part part504 = decimal(tmp504,v205);
Part parts505[] = {part500,part501,part503,part504,}; String *v505 = build_string(parts505,4,216,38,9315,9333);
fwrite(v505->bytes,1,v505->length,stdout); putchar(10);
arc(v505,0);
}
}
continue;
}
int64_t v506 = fn1(v351);
if (v506) {
for (;;) {
int64_t v507 = fn0(v192,v205);
int64_t v508 = fn1(v507);
if (!v508) break;
int64_t v509 = 1LL;
int64_t v510 = calc('+',v205,v509,220);
v205 = v510;
}
int64_t v511 = fn0(v192,v205);
int64_t v512 = 46LL;
int64_t v513 = v511 == v512;
int64_t v514 = v513; if (v514) {
int64_t v515 = 1LL;
int64_t v516 = calc('+',v205,v515,221);
int64_t v517 = fn0(v192,v516);
int64_t v518 = fn1(v517);
v514 = v518; }
if (v514) {
int64_t v519 = 1LL;
int64_t v520 = calc('+',v205,v519,222);
v205 = v520;
for (;;) {
int64_t v521 = fn0(v192,v205);
int64_t v522 = fn1(v521);
if (!v522) break;
int64_t v523 = 1LL;
int64_t v524 = calc('+',v205,v523,224);
v205 = v524;
}
if (v193) {
static String literal526 = {0,"\106\114\117\101\124",5}; String *v526 = &literal526;
Record4 v527 = {v526,v349,v205};
List v525 = list_append(v195,&v527,sizeof v527,10);
arcList(v525,1);
arcList(v195,0);
v195 = v525;
arcList(v525,0);
}
else {
static String literal528 = {0,"\106\114\117\101\124\040",6}; String *v528 = &literal528;
Part part529 = view(v528);
char tmp530[21]; Part part530 = decimal(tmp530,v349);
static String literal531 = {0,"\040",1}; String *v531 = &literal531;
Part part532 = view(v531);
char tmp533[21]; Part part533 = decimal(tmp533,v205);
Part parts534[] = {part529,part530,part532,part533,}; String *v534 = build_string(parts534,4,228,38,9849,9868);
fwrite(v534->bytes,1,v534->length,stdout); putchar(10);
arc(v534,0);
}
}
else {
if (v193) {
static String literal536 = {0,"\111\116\124",3}; String *v536 = &literal536;
Record4 v537 = {v536,v349,v205};
List v535 = list_append(v195,&v537,sizeof v537,10);
arcList(v535,1);
arcList(v195,0);
v195 = v535;
arcList(v535,0);
}
else {
static String literal538 = {0,"\111\116\124\040",4}; String *v538 = &literal538;
Part part539 = view(v538);
char tmp540[21]; Part part540 = decimal(tmp540,v349);
static String literal541 = {0,"\040",1}; String *v541 = &literal541;
Part part542 = view(v541);
char tmp543[21]; Part part543 = decimal(tmp543,v205);
Part parts544[] = {part539,part540,part542,part543,}; String *v544 = build_string(parts544,4,233,38,10106,10123);
fwrite(v544->bytes,1,v544->length,stdout); putchar(10);
arc(v544,0);
}
}
continue;
}
int64_t v545 = 34LL;
int64_t v546 = v351 == v545;
if (v546) {
int64_t v547 = 1LL;
Results7 v548 = fn7(v192,v349,v547);
int64_t v549 = v548.r0;
String * v550 = v548.r1;
static String literal551 = {0,"",0}; String *v551 = &literal551;
int64_t v552 = !same(v550,v551);
if (v552) {
Results12 result553;
arcList(v195,1);
result553.r0 = v195;
int64_t v554 = fn11(v550,v349);
ioCleanup(ioMark);
arc(v550,0);
arcList(v344,0);
arcList(v217,0);
arcList(v195,0);
arc(v192,0);
result553.r1 = v554;
return result553;
}
v205 = v549;
if (v193) {
static String literal556 = {0,"\123\124\122\111\116\107",6}; String *v556 = &literal556;
Record4 v557 = {v556,v349,v205};
List v555 = list_append(v195,&v557,sizeof v557,10);
arcList(v555,1);
arcList(v195,0);
v195 = v555;
arcList(v555,0);
}
else {
static String literal558 = {0,"\123\124\122\111\116\107\040",7}; String *v558 = &literal558;
Part part559 = view(v558);
char tmp560[21]; Part part560 = decimal(tmp560,v349);
static String literal561 = {0,"\040",1}; String *v561 = &literal561;
Part part562 = view(v561);
char tmp563[21]; Part part563 = decimal(tmp563,v205);
Part parts564[] = {part559,part560,part562,part563,}; String *v564 = build_string(parts564,4,243,34,10570,10590);
fwrite(v564->bytes,1,v564->length,stdout); putchar(10);
arc(v564,0);
}
arc(v550,0);
continue;
}
int64_t v565 = 1LL;
int64_t v566 = calc('+',v205,v565,245);
int64_t v567 = fn0(v192,v566);
int64_t v568 = v567;
int64_t v569 = v344.length;
int64_t v570 = v569;
static String literal571 = {0,"\050\133\173",3}; String *v571 = &literal571;
String *v572 = encode(v571);
int64_t v573 = fn6(v351,v572);
arc(v572,0);
if (v573) {
int64_t v574 = 0LL;
int64_t v575 = v570 == v574;
if (v575) {
v346 = v205;
}
int64_t v576 = 128LL;
int64_t v577 = v570 >= v576;
if (v577) {
Results12 result578;
arcList(v195,1);
result578.r0 = v195;
static String literal579 = {0,"\144\145\160\164\150",5}; String *v579 = &literal579;
int64_t v580 = fn11(v579,v205);
ioCleanup(ioMark);
arcList(v344,0);
arcList(v217,0);
arcList(v195,0);
arc(v192,0);
result578.r1 = v580;
return result578;
}
List v581 = list_append(v344,&v351,sizeof v351,0);
arcList(v581,1);
arcList(v344,0);
v344 = v581;
arcList(v581,0);
}
static String literal582 = {0,"\051\135\175",3}; String *v582 = &literal582;
String *v583 = encode(v582);
int64_t v584 = fn6(v351,v583);
arc(v583,0);
if (v584) {
int64_t v585 = 0LL;
int64_t v586 = v570 == v585;
if (v586) {
Results12 result587;
arcList(v195,1);
result587.r0 = v195;
static String literal588 = {0,"\144\145\154\151\155\151\164\145\162",9}; String *v588 = &literal588;
int64_t v589 = fn11(v588,v205);
ioCleanup(ioMark);
arcList(v344,0);
arcList(v217,0);
arcList(v195,0);
arc(v192,0);
result587.r1 = v589;
return result587;
}
int64_t v590 = 1LL;
int64_t v591 = calc('-',v570,v590,256);
if (v591 < 0 || v591 >= v344.length) {fprintf(stderr,"line 256: list range out of bounds%c",10); exit(1);}
int64_t v592; memcpy(&v592,v344.store->items+v591*sizeof v592,sizeof v592);
int64_t v593 = v592;
int64_t v594 = 41LL;
int64_t v595 = v351 == v594;
int64_t v596 = v595; if (v596) {
int64_t v597 = 40LL;
int64_t v598 = v593 != v597;
v596 = v598; }
int64_t v599 = v596; if (!v599) {
int64_t v600 = 41LL;
int64_t v601 = v351 != v600;
int64_t v602 = v601; if (v602) {
int64_t v603 = 2LL;
int64_t v604 = calc('-',v351,v603,257);
int64_t v605 = v593 != v604;
v602 = v605; }
v599 = v602; }
if (v599) {
Results12 result606;
arcList(v195,1);
result606.r0 = v195;
static String literal607 = {0,"\144\145\154\151\155\151\164\145\162",9}; String *v607 = &literal607;
int64_t v608 = fn11(v607,v346);
ioCleanup(ioMark);
arcList(v344,0);
arcList(v217,0);
arcList(v195,0);
arc(v192,0);
result606.r1 = v608;
return result606;
}
int64_t v609 = 0LL;
int64_t v610 = 1LL;
int64_t v611 = calc('-',v570,v610,259);
if (v609 < 0 || v611 < v609 || v611 > v344.length) {fprintf(stderr,"line 259: list range out of bounds%c",10); exit(1);}
List v612 = list_copy(v344,v609,v611,v611-v609,sizeof(int64_t),0);
arcList(v612,1);
arcList(v344,0);
v344 = v612;
arcList(v612,0);
}
int64_t v613 = 61LL;
int64_t v614 = v568 == v613;
int64_t v615 = v614; if (v615) {
static String literal616 = {0,"\053\055\052\057\041\075\074\076",8}; String *v616 = &literal616;
String *v617 = encode(v616);
int64_t v618 = fn6(v351,v617);
arc(v617,0);
v615 = v618; }
int64_t v619 = v615; if (!v619) {
int64_t v620 = 61LL;
int64_t v621 = v351 == v620;
int64_t v622 = v621; if (v622) {
int64_t v623 = 62LL;
int64_t v624 = v568 == v623;
v622 = v624; }
v619 = v622; }
int64_t v625 = v619; if (!v625) {
int64_t v626 = v351 == v568;
int64_t v627 = v626; if (v627) {
static String literal628 = {0,"\056\046\174",3}; String *v628 = &literal628;
String *v629 = encode(v628);
int64_t v630 = fn6(v351,v629);
arc(v629,0);
v627 = v630; }
v625 = v627; }
if (v625) {
int64_t v631 = 2LL;
int64_t v632 = calc('+',v205,v631,261);
v205 = v632;
}
else {
static String literal633 = {0,"\050\051\133\135\173\175\056\054\072\077\137\053\055\052\057\045\041\075\074\076",20}; String *v633 = &literal633;
String *v634 = encode(v633);
int64_t v635 = fn6(v351,v634);
int64_t v636 = !v635;
arc(v634,0);
if (v636) {
Results12 result637;
arcList(v195,1);
result637.r0 = v195;
static String literal638 = {0,"\143\150\141\162\141\143\164\145\162",9}; String *v638 = &literal638;
int64_t v639 = fn11(v638,v205);
ioCleanup(ioMark);
arcList(v344,0);
arcList(v217,0);
arcList(v195,0);
arc(v192,0);
result637.r1 = v639;
return result637;
}
int64_t v640 = 1LL;
int64_t v641 = calc('+',v205,v640,265);
v205 = v641;
}
if (v193) {
String * v643 = fn10(v192,v349,v205);
Record4 v644 = {v643,v349,v205};
List v642 = list_append(v195,&v644,sizeof v644,10);
arcList(v642,1);
arcList(v195,0);
v195 = v642;
arcList(v642,0);
arc(v643,0);
}
else {
static String literal645 = {0,"\117\120\040",3}; String *v645 = &literal645;
Part part646 = view(v645);
char tmp647[21]; Part part647 = decimal(tmp647,v349);
static String literal648 = {0,"\040",1}; String *v648 = &literal648;
Part part649 = view(v648);
char tmp650[21]; Part part650 = decimal(tmp650,v205);
Part parts651[] = {part646,part647,part649,part650,}; String *v651 = build_string(parts651,4,269,30,11953,11969);
fwrite(v651->bytes,1,v651->length,stdout); putchar(10);
arc(v651,0);
}
}
int64_t v652 = v344.length;
int64_t v653 = 0LL;
int64_t v654 = v652 > v653;
if (v654) {
Results12 result655;
arcList(v195,1);
result655.r0 = v195;
static String literal656 = {0,"\144\145\154\151\155\151\164\145\162",9}; String *v656 = &literal656;
int64_t v657 = fn11(v656,v346);
ioCleanup(ioMark);
arcList(v344,0);
arcList(v217,0);
arcList(v195,0);
arc(v192,0);
result655.r1 = v657;
return result655;
}
int64_t v658 = !v340;
if (v658) {
if (v193) {
static String literal660 = {0,"\116\114",2}; String *v660 = &literal660;
Record4 v661 = {v660,v203,v203};
List v659 = list_append(v195,&v661,sizeof v661,10);
arcList(v659,1);
arcList(v195,0);
v195 = v659;
arcList(v659,0);
}
else {
static String literal662 = {0,"\116\114\040",3}; String *v662 = &literal662;
Part part663 = view(v662);
char tmp664[21]; Part part664 = decimal(tmp664,v203);
static String literal665 = {0,"\040",1}; String *v665 = &literal665;
Part part666 = view(v665);
char tmp667[21]; Part part667 = decimal(tmp667,v203);
Part parts668[] = {part663,part664,part666,part667,}; String *v668 = build_string(parts668,4,276,30,12294,12312);
fwrite(v668->bytes,1,v668->length,stdout); putchar(10);
arc(v668,0);
}
}
for (;;) {
int64_t v669 = 0LL;
int64_t v670 = v338 > v669;
if (!v670) break;
if (v193) {
static String literal672 = {0,"\104\105\104\105\116\124",6}; String *v672 = &literal672;
Record4 v673 = {v672,v203,v203};
List v671 = list_append(v195,&v673,sizeof v673,10);
arcList(v671,1);
arcList(v195,0);
v195 = v671;
arcList(v671,0);
}
else {
static String literal674 = {0,"\104\105\104\105\116\124\040",7}; String *v674 = &literal674;
Part part675 = view(v674);
char tmp676[21]; Part part676 = decimal(tmp676,v203);
static String literal677 = {0,"\040",1}; String *v677 = &literal677;
Part part678 = view(v677);
char tmp679[21]; Part part679 = decimal(tmp679,v203);
Part parts680[] = {part675,part676,part678,part679,}; String *v680 = build_string(parts680,4,281,30,12520,12542);
fwrite(v680->bytes,1,v680->length,stdout); putchar(10);
arc(v680,0);
}
int64_t v681 = 4LL;
int64_t v682 = calc('-',v338,v681,282);
v338 = v682;
}
if (v193) {
static String literal684 = {0,"\105\117\106",3}; String *v684 = &literal684;
Record4 v685 = {v684,v203,v203};
List v683 = list_append(v195,&v685,sizeof v685,10);
arcList(v683,1);
arcList(v195,0);
v195 = v683;
arcList(v683,0);
}
else {
static String literal686 = {0,"\105\117\106\040",4}; String *v686 = &literal686;
Part part687 = view(v686);
char tmp688[21]; Part part688 = decimal(tmp688,v203);
static String literal689 = {0,"\040",1}; String *v689 = &literal689;
Part part690 = view(v689);
char tmp691[21]; Part part691 = decimal(tmp691,v203);
Part parts692[] = {part687,part688,part690,part691,}; String *v692 = build_string(parts692,4,286,26,12729,12748);
fwrite(v692->bytes,1,v692->length,stdout); putchar(10);
arc(v692,0);
}
Results12 result693;
arcList(v195,1);
result693.r0 = v195;
int64_t v694 = 0LL;
ioCleanup(ioMark);
arcList(v344,0);
arcList(v217,0);
arcList(v195,0);
arc(v192,0);
result693.r1 = v694;
return result693;
}
static Results13 fn13(String * v695,List v696,int64_t v697) {
arc(v695,1);
arcList(v696,1);
int64_t ioMark = ioSerial;
restart: ;
List v698 = {0};
List v699 = v698;
arcList(v699,1);
arcList(v698,0);
List v700 = v696;
arcList(v700,1);
for (int64_t v701=0; v701<v700.length; ++v701) {
Record4 v702; memcpy(&v702,v700.store->items+v701*sizeof v702,sizeof v702);
arcRecord4(v702,1);
int64_t v703 = 0LL;
int64_t v704 = v697 > v703;
int64_t v705 = v704; if (v705) {
String * v706 = v702.f0;
static String literal707 = {0,"\116\114",2}; String *v707 = &literal707;
int64_t v708 = same(v706,v707);
int64_t v709 = v708; if (!v709) {
String * v710 = v702.f0;
static String literal711 = {0,"\105\117\106",3}; String *v711 = &literal711;
int64_t v712 = same(v710,v711);
v709 = v712; }
v705 = v709; }
if (v705) {
arcRecord4(v702,0);
continue;
}
String * v714 = v702.f0;
int64_t v715 = v702.f1;
int64_t v716 = calc('+',v715,v697,295);
int64_t v717 = v702.f2;
int64_t v718 = calc('+',v717,v697,295);
Record4 v719 = {v714,v716,v718};
List v713 = list_append(v699,&v719,sizeof v719,10);
arcList(v713,1);
arcList(v699,0);
v699 = v713;
arcList(v713,0);
String * v720 = v702.f0;
static String literal721 = {0,"\123\124\122\111\116\107",6}; String *v721 = &literal721;
int64_t v722 = !same(v720,v721);
if (v722) {
arcRecord4(v702,0);
continue;
}
int64_t v723 = v702.f1;
int64_t v724 = 1LL;
int64_t v725 = calc('+',v723,v724,298);
int64_t v726 = v725;
int64_t v727 = 0LL;
int64_t v728 = v727;
int64_t v729 = v726;
for (;;) {
int64_t v730 = v702.f2;
int64_t v731 = 1LL;
int64_t v732 = calc('-',v730,v731,301);
int64_t v733 = v726 < v732;
if (!v733) break;
int64_t v734 = fn0(v695,v726);
int64_t v735 = v734;
int64_t v736 = 92LL;
int64_t v737 = v735 == v736;
if (v737) {
int64_t v738 = 2LL;
int64_t v739 = calc('+',v726,v738,304);
v726 = v739;
continue;
}
int64_t v740 = 34LL;
int64_t v741 = v735 == v740;
if (v741) {
int64_t v742 = 1LL;
Results7 v743 = fn7(v695,v726,v742);
int64_t v744 = v743.r0;
String * v745 = v743.r1;
arc(v745,0);
v726 = v744;
continue;
}
int64_t v746 = 123LL;
int64_t v747 = v735 == v746;
if (v747) {
int64_t v748 = 0LL;
int64_t v749 = v728 == v748;
if (v749) {
int64_t v750 = 1LL;
int64_t v751 = calc('+',v726,v750,312);
int64_t v752 = fn8(v695,v751);
v729 = v752;
}
int64_t v753 = 1LL;
int64_t v754 = calc('+',v728,v753,313);
v728 = v754;
}
int64_t v755 = 125LL;
int64_t v756 = v735 == v755;
if (v756) {
int64_t v757 = 1LL;
int64_t v758 = calc('-',v728,v757,315);
v728 = v758;
int64_t v759 = 0LL;
int64_t v760 = v728 == v759;
if (v760) {
String *v761 = slice(v695,v729,v726,317,317,42,14041,14068);
String * v762 = v761;
arc(v762,1);
arc(v761,0);
int64_t v763 = 1LL;
Results12 v764 = fn12(v762,v763);
List v765 = v764.r0;
int64_t v766 = v764.r1;
int64_t v767 = 0LL;
int64_t v768 = v766 != v767;
if (v768) {
Results13 result769;
arcList(v699,1);
result769.r0 = v699;
ioCleanup(ioMark);
arcList(v765,0);
arc(v762,0);
arcRecord4(v702,0);
arcList(v700,0);
arcList(v699,0);
arcList(v696,0);
arc(v695,0);
result769.r1 = v766;
return result769;
}
int64_t v770 = calc('+',v697,v729,321);
Results13 v771 = fn13(v762,v765,v770);
List v772 = v771.r0;
int64_t v773 = v771.r1;
int64_t v774 = 0LL;
int64_t v775 = v773 != v774;
if (v775) {
Results13 result776;
arcList(v699,1);
result776.r0 = v699;
ioCleanup(ioMark);
arcList(v772,0);
arcList(v765,0);
arc(v762,0);
arcRecord4(v702,0);
arcList(v700,0);
arcList(v699,0);
arcList(v696,0);
arc(v695,0);
result776.r1 = v773;
return result776;
}
List v777 = v772;
arcList(v777,1);
for (int64_t v778=0; v778<v777.length; ++v778) {
Record4 v779; memcpy(&v779,v777.store->items+v778*sizeof v779,sizeof v779);
arcRecord4(v779,1);
List v780 = list_append(v699,&v779,sizeof v779,10);
arcList(v780,1);
arcList(v699,0);
v699 = v780;
arcList(v780,0);
arcRecord4(v779,0);
}
arcList(v777,0);
arcList(v772,0);
arcList(v765,0);
arc(v762,0);
}
}
int64_t v781 = 1LL;
int64_t v782 = calc('+',v726,v781,326);
v726 = v782;
}
arcRecord4(v702,0);
}
arcList(v700,0);
Results13 result783;
arcList(v699,1);
result783.r0 = v699;
int64_t v784 = 0LL;
ioCleanup(ioMark);
arcList(v699,0);
arcList(v696,0);
arc(v695,0);
result783.r1 = v784;
return result783;
}
static int64_t fn14(void) {
int64_t ioMark = ioSerial;
restart: ;
List v785 = {0};
List v786 = v785;
arcList(v786,1);
arcList(v785,0);
int64_t v787 = 1LL;
int64_t v788 = v787;
for (;;) {
IoResult v789 = ioArgument(v788);
String * v790 = v789.r0;
OptIoError v791 = v789.r1;
int64_t v792 = v791.present;
if (v792) {
arc(v790,0);
goto exit793;
}
int64_t v794 = 1LL;
int64_t v795 = calc('+',v788,v794,336);
IoResult v796 = ioArgument(v795);
String * v797 = v796.r0;
OptIoError v798 = v796.r1;
int64_t v799 = v798.present;
if (v799) {
int64_t v800 = 2LL;
ioCleanup(ioMark);
arc(v797,0);
arc(v790,0);
arcList(v786,0);
return v800;
}
IoResult v801 = ioRead(v797);
String * v802 = v801.r0;
OptIoError v803 = v801.r1;
int64_t v804 = v803.present;
if (v804) {
int64_t v805 = 2LL;
ioCleanup(ioMark);
arc(v802,0);
arc(v797,0);
arc(v790,0);
arcList(v786,0);
return v805;
}
int64_t v806 = 1LL;
Results12 v807 = fn12(v802,v806);
List v808 = v807.r0;
int64_t v809 = v807.r1;
int64_t v810 = 0LL;
int64_t v811 = v809 != v810;
int64_t v812 = v811; if (!v812) {
int64_t v813 = 0LL;
int64_t v814 = fn75(v808,v813);
int64_t v815 = 0LL;
int64_t v816 = v814 != v815;
v812 = v816; }
if (v812) {
int64_t v817 = 1LL;
ioCleanup(ioMark);
arcList(v808,0);
arc(v802,0);
arc(v797,0);
arc(v790,0);
arcList(v786,0);
return v817;
}
int64_t v818 = 0LL;
Results13 v819 = fn13(v802,v808,v818);
List v820 = v819.r0;
int64_t v821 = v819.r1;
int64_t v822 = 0LL;
int64_t v823 = v821 != v822;
if (v823) {
ioCleanup(ioMark);
arcList(v820,0);
arcList(v808,0);
arc(v802,0);
arc(v797,0);
arc(v790,0);
arcList(v786,0);
return v821;
}
int64_t v825 = v786.length;
Record6 v826 = {v790,v797,v802,v820,v825};
List v824 = list_append(v786,&v826,sizeof v826,12);
arcList(v824,1);
arcList(v786,0);
v786 = v824;
arcList(v824,0);
int64_t v827 = 2LL;
int64_t v828 = calc('+',v788,v827,349);
v788 = v828;
arcList(v820,0);
arcList(v808,0);
arc(v802,0);
arc(v797,0);
arc(v790,0);
}
exit793: ;
int64_t v829 = fn85(v786);
ioCleanup(ioMark);
arcList(v786,0);
return v829;
}
static int64_t fn15(void) {
int64_t ioMark = ioSerial;
restart: ;
int64_t v830 = 0LL;
IoResult v831 = ioArgument(v830);
String * v832 = v831.r0;
OptIoError v833 = v831.r1;
int64_t v834 = v833.present;
if (v834) {
int64_t v835 = 2LL;
ioCleanup(ioMark);
arc(v832,0);
return v835;
}
int64_t v836 = 1LL;
IoResult v837 = ioArgument(v836);
String * v838 = v837.r0;
OptIoError v839 = v837.r1;
int64_t v840 = !v839.present;
if (v840) {
static String literal841 = {0,"\162\145\163\157\154\166\145",7}; String *v841 = &literal841;
int64_t v842 = same(v832,v841);
int64_t v843 = v842; if (v843) {
static String literal844 = {0,"\056",1}; String *v844 = &literal844;
int64_t v845 = same(v838,v844);
v843 = v845; }
if (v843) {
int64_t v846 = fn14();
ioCleanup(ioMark);
arc(v838,0);
arc(v832,0);
return v846;
}
}
IoResult v847 = ioRead(v832);
String * v848 = v847.r0;
OptIoError v849 = v847.r1;
int64_t v850 = v849.present;
if (v850) {
static String literal851 = {0,"\143\141\156\156\157\164\040\162\145\141\144\040\163\157\165\162\143\145\012",19}; String *v851 = &literal851;
String *v852 = encode(v851);
#ifdef SIGPIPE
void (*handler853)(int) = signal(SIGPIPE,SIG_IGN);
#endif
OptIoError v853 = ioStderr(v852);
#ifdef SIGPIPE
if(!v853.present && handler853!=SIG_ERR) signal(SIGPIPE,handler853);
#endif
(void)v853;
arc(v852,0);
int64_t v854 = 2LL;
ioCleanup(ioMark);
arc(v848,0);
arc(v838,0);
arc(v832,0);
return v854;
}
int64_t v855 = !v839.present;
if (v855) {
static String literal856 = {0,"\145\155\151\164\055\151\162",7}; String *v856 = &literal856;
int64_t v857 = same(v838,v856);
int64_t v858 = v857; if (!v858) {
static String literal859 = {0,"\151\162",2}; String *v859 = &literal859;
int64_t v860 = same(v838,v859);
v858 = v860; }
int64_t v861 = v858; if (!v861) {
static String literal862 = {0,"\151\162\055\157\160\164",6}; String *v862 = &literal862;
int64_t v863 = same(v838,v862);
v861 = v863; }
int64_t v864 = v861; if (!v864) {
static String literal865 = {0,"\160\141\162\163\145",5}; String *v865 = &literal865;
int64_t v866 = same(v838,v865);
v864 = v866; }
int64_t v867 = v864; if (!v867) {
static String literal868 = {0,"\164\171\160\145\143\150\145\143\153",9}; String *v868 = &literal868;
int64_t v869 = same(v838,v868);
v867 = v869; }
if (v867) {
int64_t v870 = 1LL;
Results12 v871 = fn12(v848,v870);
List v872 = v871.r0;
int64_t v873 = v871.r1;
int64_t v874 = 0LL;
int64_t v875 = v873 != v874;
if (v875) {
ioCleanup(ioMark);
arcList(v872,0);
arc(v848,0);
arc(v838,0);
arc(v832,0);
return v873;
}
static String literal876 = {0,"\145\155\151\164\055\151\162",7}; String *v876 = &literal876;
int64_t v877 = same(v838,v876);
int64_t v878 = v877; if (!v878) {
static String literal879 = {0,"\151\162",2}; String *v879 = &literal879;
int64_t v880 = same(v838,v879);
v878 = v880; }
int64_t v881 = v878; if (!v881) {
static String literal882 = {0,"\151\162\055\157\160\164",6}; String *v882 = &literal882;
int64_t v883 = same(v838,v882);
v881 = v883; }
if (v881) {
static String literal884 = {0,"\056",1}; String *v884 = &literal884;
int64_t v885 = 0LL;
Record6 v886 = {v884,v832,v848,v872,v885};
static String literal887 = {0,"\151\162\055\157\160\164",6}; String *v887 = &literal887;
int64_t v888 = same(v838,v887);
static String literal889 = {0,"\145\155\151\164\055\151\162",7}; String *v889 = &literal889;
int64_t v890 = same(v838,v889);
int64_t v891 = fn49(v886,v888,v890);
ioCleanup(ioMark);
arcList(v872,0);
arc(v848,0);
arc(v838,0);
arc(v832,0);
return v891;
}
static String literal892 = {0,"\164\171\160\145\143\150\145\143\153",9}; String *v892 = &literal892;
int64_t v893 = same(v838,v892);
if (v893) {
int64_t v894 = 0LL;
int64_t v895 = fn75(v872,v894);
int64_t v896 = 0LL;
int64_t v897 = v895 != v896;
if (v897) {
int64_t v898 = 1LL;
ioCleanup(ioMark);
arcList(v872,0);
arc(v848,0);
arc(v838,0);
arc(v832,0);
return v898;
}
static String literal899 = {0,"\056",1}; String *v899 = &literal899;
int64_t v900 = 0LL;
Record6 v901 = {v899,v832,v848,v872,v900};
int64_t v902 = fn28(v901);
ioCleanup(ioMark);
arcList(v872,0);
arc(v848,0);
arc(v838,0);
arc(v832,0);
return v902;
}
int64_t v903 = 1LL;
int64_t v904 = fn75(v872,v903);
ioCleanup(ioMark);
arcList(v872,0);
arc(v848,0);
arc(v838,0);
arc(v832,0);
return v904;
}
}
int64_t v905 = 0LL;
Results12 v906 = fn12(v848,v905);
List v907 = v906.r0;
arcList(v907,0);
int64_t v908 = v906.r1;
ioCleanup(ioMark);
arc(v848,0);
arc(v838,0);
arc(v832,0);
return v908;
}
int main(int argc,char **argv){ioCount=argc-1;ioArgs=argv+1;
int64_t ioMark = ioSerial;
int64_t v909 = fn15();
ioStatus(v909);
ioCleanup(ioMark);
#ifdef ARNIE_LIST_STATS
fprintf(stderr,"LIST copied_bytes=%zu capacity_changes=%zu%c",list_copied_bytes,list_capacity_changes,10);
#endif
#ifdef ARNIE_ARC_STATS
if(arc_report())return 1;
#endif
return ioExit;
return 0;
}
static int64_t fn16(Record6 v1,int64_t v2,int64_t v3,String * v4) {
arcRecord6(v1,1);
arc(v4,1);
int64_t ioMark = ioSerial;
restart: ;
List v5 = v1.f3;
if (v2 < 0 || v2 >= v5.length) {fprintf(stderr,"line 388: list range out of bounds%c",10); exit(1);}
Record4 v6; memcpy(&v6,v5.store->items+v2*sizeof v6,sizeof v6);
int64_t v7 = v6.f1;
int64_t v8 = v7;
int64_t v9 = v2 == v3;
int64_t v10 = v9; if (v10) {
int64_t v11 = 1LL;
int64_t v12 = calc('-',v2,v11,389);
String * v13 = fn76(v1,v12);
static String literal14 = {0,"\054",1}; String *v14 = &literal14;
int64_t v15 = same(v13,v14);
arc(v13,0);
v10 = v15; }
if (v10) {
List v16 = v1.f3;
int64_t v17 = 1LL;
int64_t v18 = calc('-',v2,v17,390);
if (v18 < 0 || v18 >= v16.length) {fprintf(stderr,"line 390: list range out of bounds%c",10); exit(1);}
Record4 v19; memcpy(&v19,v16.store->items+v18*sizeof v19,sizeof v19);
int64_t v20 = v19.f2;
v8 = v20;
}
int64_t v21 = v8;
int64_t v22 = v3 > v2;
if (v22) {
List v23 = v1.f3;
int64_t v24 = 1LL;
int64_t v25 = calc('-',v3,v24,393);
if (v25 < 0 || v25 >= v23.length) {fprintf(stderr,"line 393: list range out of bounds%c",10); exit(1);}
Record4 v26; memcpy(&v26,v23.store->items+v25*sizeof v26,sizeof v26);
int64_t v27 = v26.f2;
v21 = v27;
}
static String literal28 = {0,"\173\042\143\157\144\145\042\072\042",9}; String *v28 = &literal28;
Part part29 = view(v28);
Part part30 = view(v4);
static String literal31 = {0,"\042\054\042\163\164\141\162\164\042\072",10}; String *v31 = &literal31;
Part part32 = view(v31);
char tmp33[21]; Part part33 = decimal(tmp33,v8);
static String literal34 = {0,"\054\042\145\156\144\042\072",7}; String *v34 = &literal34;
Part part35 = view(v34);
char tmp36[21]; Part part36 = decimal(tmp36,v21);
static String literal37 = {0,"\175\012",2}; String *v37 = &literal37;
Part part38 = view(v37);
Part parts39[] = {part29,part30,part32,part33,part35,part36,part38,}; String *v39 = build_string(parts39,7,394,41,468,530);
String *v40 = encode(v39);
#ifdef SIGPIPE
void (*handler41)(int) = signal(SIGPIPE,SIG_IGN);
#endif
OptIoError v41 = ioStderr(v40);
#ifdef SIGPIPE
if(!v41.present && handler41!=SIG_ERR) signal(SIGPIPE,handler41);
#endif
(void)v41;
arc(v40,0);
arc(v39,0);
int64_t v42 = -1LL;
ioCleanup(ioMark);
arc(v4,0);
arcRecord6(v1,0);
return v42;
}
static String * fn17(Map v43,String * v44) {
arcMap(v43,1);
arc(v44,1);
int64_t ioMark = ioSerial;
restart: ;
OptString v45 = {0}; v45.present = map_get(v43,v44,&v45.value);
OptString v46 = v45;
if (v46.present) arc(v46.value,1);
int64_t v47 = v46.present;
if (v47) {
String * v48 = v46.value;
arc(v48,1);
ioCleanup(ioMark);
if (v46.present) arc(v46.value,0);
arc(v44,0);
arcMap(v43,0);
return v48;
}
static String literal49 = {0,"",0}; String *v49 = &literal49;
arc(v49,1);
ioCleanup(ioMark);
if (v46.present) arc(v46.value,0);
arc(v44,0);
arcMap(v43,0);
return v49;
}
static int64_t fn18(Record6 v50,int64_t v51,int64_t v52,String * v53) {
arcRecord6(v50,1);
arc(v53,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v54 = v51;
int64_t v55 = 0LL;
int64_t v56 = v55;
for (;;) {
int64_t v57 = v54 < v52;
if (!v57) break;
String * v58 = fn76(v50,v54);
String * v59 = v58;
arc(v59,1);
arc(v58,0);
int64_t v60 = 0LL;
int64_t v61 = v56 == v60;
int64_t v62 = v61; if (v62) {
int64_t v63 = same(v59,v53);
v62 = v63; }
if (v62) {
ioCleanup(ioMark);
arc(v59,0);
arc(v53,0);
arcRecord6(v50,0);
return v54;
}
static String literal64 = {0,"\050",1}; String *v64 = &literal64;
int64_t v65 = same(v59,v64);
int64_t v66 = v65; if (!v66) {
static String literal67 = {0,"\133",1}; String *v67 = &literal67;
int64_t v68 = same(v59,v67);
v66 = v68; }
int64_t v69 = v66; if (!v69) {
static String literal70 = {0,"\173",1}; String *v70 = &literal70;
int64_t v71 = same(v59,v70);
v69 = v71; }
if (v69) {
int64_t v72 = 1LL;
int64_t v73 = calc('+',v56,v72,412);
v56 = v73;
}
static String literal74 = {0,"\051",1}; String *v74 = &literal74;
int64_t v75 = same(v59,v74);
int64_t v76 = v75; if (!v76) {
static String literal77 = {0,"\135",1}; String *v77 = &literal77;
int64_t v78 = same(v59,v77);
v76 = v78; }
int64_t v79 = v76; if (!v79) {
static String literal80 = {0,"\175",1}; String *v80 = &literal80;
int64_t v81 = same(v59,v80);
v79 = v81; }
if (v79) {
int64_t v82 = 1LL;
int64_t v83 = calc('-',v56,v82,414);
v56 = v83;
}
int64_t v84 = 1LL;
int64_t v85 = calc('+',v54,v84,415);
v54 = v85;
arc(v59,0);
}
ioCleanup(ioMark);
arc(v53,0);
arcRecord6(v50,0);
return v52;
}
static int64_t fn19(String * v86) {
arc(v86,1);
int64_t ioMark = ioSerial;
restart: ;
String *v87 = encode(v86);
String * v88 = v87;
arc(v88,1);
arc(v87,0);
int64_t v89 = byte_length(v88);
int64_t v90 = v89;
int64_t v91 = 0LL;
int64_t v92 = v90 > v91;
int64_t v93 = v92; if (v93) {
int64_t v94 = 1LL;
int64_t v95 = calc('-',v90,v94,421);
int64_t v96 = at_byte(v88,v95,421);
int64_t v97 = 63LL;
int64_t v98 = v96 == v97;
v93 = v98; }
ioCleanup(ioMark);
arc(v88,0);
arc(v86,0);
return v93;
}
static int64_t fn20(String * v99,String * v100) {
arc(v99,1);
arc(v100,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal101 = {0,"",0}; String *v101 = &literal101;
int64_t v102 = same(v100,v101);
int64_t v103 = v102; if (!v103) {
int64_t v104 = same(v99,v100);
v103 = v104; }
int64_t v105 = v103; if (!v105) {
Part part106 = view(v99);
static String literal107 = {0,"\077",1}; String *v107 = &literal107;
Part part108 = view(v107);
Part parts109[] = {part106,part108,}; String *v109 = build_string(parts109,2,424,82,1608,1619);
int64_t v110 = same(v100,v109);
arc(v109,0);
v105 = v110; }
int64_t v111 = v105; if (!v111) {
static String literal112 = {0,"\116\117\040\103\110\101\116\103\105",9}; String *v112 = &literal112;
int64_t v113 = same(v99,v112);
int64_t v114 = v113; if (v114) {
int64_t v115 = fn19(v100);
v114 = v115; }
v111 = v114; }
ioCleanup(ioMark);
arc(v100,0);
arc(v99,0);
return v111;
}
static Map fn21(Record6 v116,int64_t v117,int64_t v118,Map v119,int64_t v120) {
arcRecord6(v116,1);
arcMap(v119,1);
int64_t ioMark = ioSerial;
restart: ;
String * v121 = fn76(v116,v117);
static String literal122 = {0,"\041",1}; String *v122 = &literal122;
int64_t v123 = same(v121,v122);
arc(v121,0);
if (v123) {
int64_t v124 = 1LL;
int64_t v125 = calc('+',v117,v124,428);
int64_t v126 = !v120;
Record6 v127 = v116;
int64_t v128 = v125;
int64_t v129 = v118;
Map v130 = v119;
int64_t v131 = v126;
arcRecord6(v127,1);
arcMap(v130,1);
ioCleanup(ioMark);
arcMap(v119,0);
arcRecord6(v116,0);
v116 = v127;
v117 = v128;
v118 = v129;
v119 = v130;
v120 = v131;
goto restart;
}
String * v132 = fn76(v116,v117);
static String literal133 = {0,"\050",1}; String *v133 = &literal133;
int64_t v134 = same(v132,v133);
int64_t v135 = v134; if (v135) {
int64_t v136 = 1LL;
int64_t v137 = calc('-',v118,v136,429);
String * v138 = fn76(v116,v137);
static String literal139 = {0,"\051",1}; String *v139 = &literal139;
int64_t v140 = same(v138,v139);
arc(v138,0);
v135 = v140; }
arc(v132,0);
if (v135) {
int64_t v141 = 1LL;
int64_t v142 = calc('+',v117,v141,430);
int64_t v143 = 1LL;
int64_t v144 = calc('-',v118,v143,430);
Record6 v145 = v116;
int64_t v146 = v142;
int64_t v147 = v144;
Map v148 = v119;
int64_t v149 = v120;
arcRecord6(v145,1);
arcMap(v148,1);
ioCleanup(ioMark);
arcMap(v119,0);
arcRecord6(v116,0);
v116 = v145;
v117 = v146;
v118 = v147;
v119 = v148;
v120 = v149;
goto restart;
}
int64_t v150 = 1LL;
int64_t v151 = calc('+',v117,v150,431);
String * v152 = fn76(v116,v151);
String * v153 = v152;
arc(v153,1);
arc(v152,0);
int64_t v154 = calc('-',v118,v117,432);
int64_t v155 = 3LL;
int64_t v156 = v154 != v155;
int64_t v157 = v156; if (!v157) {
static String literal158 = {0,"\075\075",2}; String *v158 = &literal158;
int64_t v159 = !same(v153,v158);
int64_t v160 = v159; if (v160) {
static String literal161 = {0,"\041\075",2}; String *v161 = &literal161;
int64_t v162 = !same(v153,v161);
v160 = v162; }
v157 = v160; }
if (v157) {
arcMap(v119,1);
ioCleanup(ioMark);
arc(v153,0);
arcMap(v119,0);
arcRecord6(v116,0);
return v119;
}
static String literal163 = {0,"",0}; String *v163 = &literal163;
String * v164 = v163;
arc(v164,1);
String * v165 = fn76(v116,v117);
static String literal166 = {0,"\116\117\040\103\110\101\116\103\105",9}; String *v166 = &literal166;
int64_t v167 = same(v165,v166);
arc(v165,0);
if (v167) {
int64_t v168 = 2LL;
int64_t v169 = calc('+',v117,v168,436);
String * v170 = fn77(v116,v169);
arc(v170,1);
arc(v164,0);
v164 = v170;
arc(v170,0);
}
int64_t v171 = 2LL;
int64_t v172 = calc('+',v117,v171,437);
String * v173 = fn76(v116,v172);
static String literal174 = {0,"\116\117\040\103\110\101\116\103\105",9}; String *v174 = &literal174;
int64_t v175 = same(v173,v174);
arc(v173,0);
if (v175) {
String * v176 = fn77(v116,v117);
arc(v176,1);
arc(v164,0);
v164 = v176;
arc(v176,0);
}
static String literal177 = {0,"",0}; String *v177 = &literal177;
int64_t v178 = same(v164,v177);
if (v178) {
arcMap(v119,1);
ioCleanup(ioMark);
arc(v164,0);
arc(v153,0);
arcMap(v119,0);
arcRecord6(v116,0);
return v119;
}
static String literal179 = {0,"\160\145\156\144\151\156\147\040",8}; String *v179 = &literal179;
Part part180 = view(v179);
Part part181 = view(v164);
Part parts182[] = {part180,part181,}; String *v182 = build_string(parts182,2,441,45,2535,2552);
Map v183 = map_delete(v119,v182);
Map v184 = v183;
arcMap(v184,1);
arcMap(v183,0);
arc(v182,0);
static String literal185 = {0,"\075\075",2}; String *v185 = &literal185;
int64_t v186 = same(v153,v185);
int64_t v187 = v186 == v120;
if (v187) {
static String literal188 = {0,"\146\141\143\164\040",5}; String *v188 = &literal188;
Part part189 = view(v188);
Part part190 = view(v164);
Part parts191[] = {part189,part190,}; String *v191 = build_string(parts191,2,443,39,2640,2654);
static String literal192 = {0,"\141\142\163\145\156\164",6}; String *v192 = &literal192;
Map v193 = map_put(v184,v191,&v192,sizeof v192,2);
arcMap(v193,1);
ioCleanup(ioMark);
arcMap(v193,0);
arc(v191,0);
arcMap(v184,0);
arc(v164,0);
arc(v153,0);
arcMap(v119,0);
arcRecord6(v116,0);
return v193;
}
static String literal194 = {0,"\146\141\143\164\040",5}; String *v194 = &literal194;
Part part195 = view(v194);
Part part196 = view(v164);
Part parts197[] = {part195,part196,}; String *v197 = build_string(parts197,2,444,35,2700,2714);
static String literal198 = {0,"\160\162\145\163\145\156\164",7}; String *v198 = &literal198;
Map v199 = map_put(v184,v197,&v198,sizeof v198,2);
arcMap(v199,1);
ioCleanup(ioMark);
arcMap(v199,0);
arc(v197,0);
arcMap(v184,0);
arc(v164,0);
arc(v153,0);
arcMap(v119,0);
arcRecord6(v116,0);
return v199;
}
static String * fn22(Record0 v200,Map v201,int64_t v202,int64_t v203,String * v204,int64_t v205) {
arcRecord0(v200,1);
arcMap(v201,1);
arc(v204,1);
int64_t ioMark = ioSerial;
restart: ;
Record6 v206 = v200.f0;
Record6 v207 = v206;
arcRecord6(v207,1);
int64_t v208 = v202 >= v203;
int64_t v209 = v208; if (!v209) {
int64_t v210 = 128LL;
int64_t v211 = v205 > v210;
v209 = v211; }
if (v209) {
int64_t v212 = 1LL;
int64_t v213 = calc('+',v202,v212,449);
static String literal214 = {0,"\105\060\060\070",4}; String *v214 = &literal214;
int64_t v215 = fn16(v207,v202,v213,v214);
(void)v215;
static String literal216 = {0,"",0}; String *v216 = &literal216;
arc(v216,1);
ioCleanup(ioMark);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v216;
}
String * v217 = fn76(v207,v202);
String * v218 = v217;
arc(v218,1);
arc(v217,0);
String * v219 = fn77(v207,v202);
String * v220 = v219;
arc(v220,1);
arc(v219,0);
List v221 = {0};
static String literal222 = {0,"\174\174",2}; String *v222 = &literal222;
List v223 = list_append(v221,&v222,sizeof v222,2);
arcList(v221,0);
static String literal224 = {0,"\046\046",2}; String *v224 = &literal224;
List v225 = list_append(v223,&v224,sizeof v224,2);
arcList(v223,0);
static String literal226 = {0,"\075\075",2}; String *v226 = &literal226;
List v227 = list_append(v225,&v226,sizeof v226,2);
arcList(v225,0);
static String literal228 = {0,"\041\075",2}; String *v228 = &literal228;
List v229 = list_append(v227,&v228,sizeof v228,2);
arcList(v227,0);
static String literal230 = {0,"\074",1}; String *v230 = &literal230;
List v231 = list_append(v229,&v230,sizeof v230,2);
arcList(v229,0);
static String literal232 = {0,"\076",1}; String *v232 = &literal232;
List v233 = list_append(v231,&v232,sizeof v232,2);
arcList(v231,0);
static String literal234 = {0,"\074\075",2}; String *v234 = &literal234;
List v235 = list_append(v233,&v234,sizeof v234,2);
arcList(v233,0);
static String literal236 = {0,"\076\075",2}; String *v236 = &literal236;
List v237 = list_append(v235,&v236,sizeof v236,2);
arcList(v235,0);
static String literal238 = {0,"\053",1}; String *v238 = &literal238;
List v239 = list_append(v237,&v238,sizeof v238,2);
arcList(v237,0);
static String literal240 = {0,"\055",1}; String *v240 = &literal240;
List v241 = list_append(v239,&v240,sizeof v240,2);
arcList(v239,0);
static String literal242 = {0,"\052",1}; String *v242 = &literal242;
List v243 = list_append(v241,&v242,sizeof v242,2);
arcList(v241,0);
static String literal244 = {0,"\057",1}; String *v244 = &literal244;
List v245 = list_append(v243,&v244,sizeof v244,2);
arcList(v243,0);
static String literal246 = {0,"\045",1}; String *v246 = &literal246;
List v247 = list_append(v245,&v246,sizeof v246,2);
arcList(v245,0);
List v248 = v247;
arcList(v248,1);
arcList(v247,0);
List v249 = v248;
arcList(v249,1);
for (int64_t v250=0; v250<v249.length; ++v250) {
String * v251; memcpy(&v251,v249.store->items+v250*sizeof v251,sizeof v251);
arc(v251,1);
int64_t v252 = fn18(v207,v202,v203,v251);
int64_t v253 = v252;
int64_t v254 = v253 > v202;
int64_t v255 = v254; if (v255) {
int64_t v256 = v253 < v203;
v255 = v256; }
if (v255) {
static String literal257 = {0,"\174\174",2}; String *v257 = &literal257;
int64_t v258 = same(v251,v257);
int64_t v259 = v258; if (!v259) {
static String literal260 = {0,"\046\046",2}; String *v260 = &literal260;
int64_t v261 = same(v251,v260);
v259 = v261; }
int64_t v262 = v259;
static String literal263 = {0,"\075\075",2}; String *v263 = &literal263;
int64_t v264 = same(v251,v263);
int64_t v265 = v264; if (!v265) {
static String literal266 = {0,"\041\075",2}; String *v266 = &literal266;
int64_t v267 = same(v251,v266);
v265 = v267; }
int64_t v268 = v265;
static String literal269 = {0,"",0}; String *v269 = &literal269;
String * v270 = v269;
arc(v270,1);
if (v262) {
static String literal271 = {0,"\142\157\157\154",4}; String *v271 = &literal271;
arc(v271,1);
arc(v270,0);
v270 = v271;
}
int64_t v272 = v268; if (v272) {
int64_t v273 = 1LL;
int64_t v274 = calc('+',v253,v273,462);
String * v275 = fn76(v207,v274);
static String literal276 = {0,"\116\117\040\103\110\101\116\103\105",9}; String *v276 = &literal276;
int64_t v277 = same(v275,v276);
arc(v275,0);
v272 = v277; }
if (v272) {
static String literal278 = {0,"\157\160\164\151\157\156\141\154",8}; String *v278 = &literal278;
arc(v278,1);
arc(v270,0);
v270 = v278;
}
int64_t v279 = 1LL;
int64_t v280 = calc('+',v205,v279,464);
String * v281 = fn22(v200,v201,v202,v253,v270,v280);
String * v282 = v281;
arc(v282,1);
arc(v281,0);
static String literal283 = {0,"",0}; String *v283 = &literal283;
int64_t v284 = same(v282,v283);
if (v284) {
static String literal285 = {0,"",0}; String *v285 = &literal285;
arc(v285,1);
ioCleanup(ioMark);
arc(v282,0);
arc(v270,0);
arc(v251,0);
arcList(v249,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v285;
}
static String literal286 = {0,"\053",1}; String *v286 = &literal286;
int64_t v287 = same(v251,v286);
int64_t v288 = v287; if (!v288) {
static String literal289 = {0,"\055",1}; String *v289 = &literal289;
int64_t v290 = same(v251,v289);
v288 = v290; }
int64_t v291 = v288; if (!v291) {
static String literal292 = {0,"\052",1}; String *v292 = &literal292;
int64_t v293 = same(v251,v292);
v291 = v293; }
int64_t v294 = v291; if (!v294) {
static String literal295 = {0,"\057",1}; String *v295 = &literal295;
int64_t v296 = same(v251,v295);
v294 = v296; }
int64_t v297 = v294; if (!v297) {
static String literal298 = {0,"\045",1}; String *v298 = &literal298;
int64_t v299 = same(v251,v298);
v297 = v299; }
int64_t v300 = v297;
int64_t v301 = v300; if (v301) {
static String literal302 = {0,"\151\156\164",3}; String *v302 = &literal302;
int64_t v303 = !same(v282,v302);
v301 = v303; }
int64_t v304 = v301; if (v304) {
static String literal305 = {0,"\146\154\157\141\164",5}; String *v305 = &literal305;
int64_t v306 = !same(v282,v305);
v304 = v306; }
int64_t v307 = v304; if (!v307) {
int64_t v308 = v262; if (v308) {
static String literal309 = {0,"\142\157\157\154",4}; String *v309 = &literal309;
int64_t v310 = !same(v282,v309);
v308 = v310; }
v307 = v308; }
if (v307) {
static String literal311 = {0,"\105\060\061\060",4}; String *v311 = &literal311;
int64_t v312 = fn16(v207,v202,v253,v311);
(void)v312;
static String literal313 = {0,"",0}; String *v313 = &literal313;
arc(v313,1);
ioCleanup(ioMark);
arc(v282,0);
arc(v270,0);
arc(v251,0);
arcList(v249,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v313;
}
Map v314 = v201;
arcMap(v314,1);
if (v262) {
static String literal315 = {0,"\046\046",2}; String *v315 = &literal315;
int64_t v316 = same(v251,v315);
Map v317 = fn21(v207,v202,v253,v201,v316);
arcMap(v317,1);
arcMap(v314,0);
v314 = v317;
arcMap(v317,0);
}
int64_t v318 = 1LL;
int64_t v319 = calc('+',v253,v318,474);
int64_t v320 = 1LL;
int64_t v321 = calc('+',v205,v320,474);
String * v322 = fn22(v200,v314,v319,v203,v282,v321);
String * v323 = v322;
arc(v323,1);
arc(v322,0);
static String literal324 = {0,"",0}; String *v324 = &literal324;
int64_t v325 = same(v323,v324);
if (v325) {
static String literal326 = {0,"",0}; String *v326 = &literal326;
arc(v326,1);
ioCleanup(ioMark);
arc(v323,0);
arcMap(v314,0);
arc(v282,0);
arc(v270,0);
arc(v251,0);
arcList(v249,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v326;
}
int64_t v327 = v262; if (v327) {
static String literal328 = {0,"\142\157\157\154",4}; String *v328 = &literal328;
int64_t v329 = !same(v282,v328);
v327 = v329; }
int64_t v330 = v327; if (!v330) {
static String literal331 = {0,"\116\117\040\103\110\101\116\103\105",9}; String *v331 = &literal331;
int64_t v332 = !same(v282,v331);
int64_t v333 = v332; if (v333) {
int64_t v334 = fn20(v323,v282);
int64_t v335 = !v334;
v333 = v335; }
v330 = v333; }
if (v330) {
int64_t v336 = 1LL;
int64_t v337 = calc('+',v253,v336,478);
static String literal338 = {0,"\105\060\061\060",4}; String *v338 = &literal338;
int64_t v339 = fn16(v207,v337,v203,v338);
(void)v339;
static String literal340 = {0,"",0}; String *v340 = &literal340;
arc(v340,1);
ioCleanup(ioMark);
arc(v323,0);
arcMap(v314,0);
arc(v282,0);
arc(v270,0);
arc(v251,0);
arcList(v249,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v340;
}
if (v300) {
arc(v282,1);
ioCleanup(ioMark);
arc(v323,0);
arcMap(v314,0);
arc(v282,0);
arc(v270,0);
arc(v251,0);
arcList(v249,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v282;
}
static String literal341 = {0,"\142\157\157\154",4}; String *v341 = &literal341;
arc(v341,1);
ioCleanup(ioMark);
arc(v323,0);
arcMap(v314,0);
arc(v282,0);
arc(v270,0);
arc(v251,0);
arcList(v249,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v341;
}
arc(v251,0);
}
arcList(v249,0);
static String literal342 = {0,"\050",1}; String *v342 = &literal342;
int64_t v343 = same(v218,v342);
if (v343) {
int64_t v344 = 1LL;
int64_t v345 = calc('+',v202,v344,484);
int64_t v346 = 1LL;
int64_t v347 = calc('-',v203,v346,484);
int64_t v348 = 1LL;
int64_t v349 = calc('+',v205,v348,484);
Record0 v350 = v200;
Map v351 = v201;
int64_t v352 = v345;
int64_t v353 = v347;
String * v354 = v204;
int64_t v355 = v349;
arcRecord0(v350,1);
arcMap(v351,1);
arc(v354,1);
ioCleanup(ioMark);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
v200 = v350;
v201 = v351;
v202 = v352;
v203 = v353;
v204 = v354;
v205 = v355;
goto restart;
}
static String literal356 = {0,"\055",1}; String *v356 = &literal356;
int64_t v357 = same(v218,v356);
int64_t v358 = v357; if (!v358) {
static String literal359 = {0,"\041",1}; String *v359 = &literal359;
int64_t v360 = same(v218,v359);
v358 = v360; }
if (v358) {
int64_t v361 = 1LL;
int64_t v362 = calc('+',v202,v361,486);
int64_t v363 = 1LL;
int64_t v364 = calc('+',v205,v363,486);
String * v365 = fn22(v200,v201,v362,v203,v204,v364);
String * v366 = v365;
arc(v366,1);
arc(v365,0);
static String literal367 = {0,"",0}; String *v367 = &literal367;
int64_t v368 = !same(v366,v367);
int64_t v369 = v368; if (v369) {
static String literal370 = {0,"\041",1}; String *v370 = &literal370;
int64_t v371 = same(v218,v370);
int64_t v372 = v371; if (v372) {
static String literal373 = {0,"\142\157\157\154",4}; String *v373 = &literal373;
int64_t v374 = !same(v366,v373);
v372 = v374; }
int64_t v375 = v372; if (!v375) {
static String literal376 = {0,"\055",1}; String *v376 = &literal376;
int64_t v377 = same(v218,v376);
int64_t v378 = v377; if (v378) {
static String literal379 = {0,"\151\156\164",3}; String *v379 = &literal379;
int64_t v380 = !same(v366,v379);
v378 = v380; }
int64_t v381 = v378; if (v381) {
static String literal382 = {0,"\146\154\157\141\164",5}; String *v382 = &literal382;
int64_t v383 = !same(v366,v382);
v381 = v383; }
v375 = v381; }
v369 = v375; }
if (v369) {
int64_t v384 = 1LL;
int64_t v385 = calc('+',v202,v384,488);
static String literal386 = {0,"\105\060\061\060",4}; String *v386 = &literal386;
int64_t v387 = fn16(v207,v385,v203,v386);
(void)v387;
static String literal388 = {0,"",0}; String *v388 = &literal388;
arc(v388,1);
ioCleanup(ioMark);
arc(v366,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v388;
}
arc(v366,1);
ioCleanup(ioMark);
arc(v366,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v366;
}
static String literal389 = {0,"\111\116\124",3}; String *v389 = &literal389;
int64_t v390 = same(v218,v389);
if (v390) {
static String literal391 = {0,"\151\156\164",3}; String *v391 = &literal391;
arc(v391,1);
ioCleanup(ioMark);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v391;
}
static String literal392 = {0,"\106\114\117\101\124",5}; String *v392 = &literal392;
int64_t v393 = same(v218,v392);
if (v393) {
static String literal394 = {0,"\146\154\157\141\164",5}; String *v394 = &literal394;
arc(v394,1);
ioCleanup(ioMark);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v394;
}
static String literal395 = {0,"\123\124\122\111\116\107",6}; String *v395 = &literal395;
int64_t v396 = same(v218,v395);
if (v396) {
static String literal397 = {0,"\163\164\162\151\156\147",6}; String *v397 = &literal397;
arc(v397,1);
ioCleanup(ioMark);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v397;
}
static String literal398 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; String *v398 = &literal398;
int64_t v399 = same(v218,v398);
int64_t v400 = v399; if (!v400) {
static String literal401 = {0,"\116\105\107\101\124\111\126\105",8}; String *v401 = &literal401;
int64_t v402 = same(v218,v401);
v400 = v402; }
if (v400) {
static String literal403 = {0,"\142\157\157\154",4}; String *v403 = &literal403;
arc(v403,1);
ioCleanup(ioMark);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v403;
}
static String literal404 = {0,"\116\117\040\103\110\101\116\103\105",9}; String *v404 = &literal404;
int64_t v405 = same(v218,v404);
if (v405) {
arc(v218,1);
ioCleanup(ioMark);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v218;
}
int64_t v406 = 1LL;
int64_t v407 = calc('+',v202,v406,501);
String * v408 = fn76(v207,v407);
static String literal409 = {0,"\056",1}; String *v409 = &literal409;
int64_t v410 = same(v408,v409);
arc(v408,0);
if (v410) {
arc(v220,1);
ioCleanup(ioMark);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v220;
}
int64_t v411 = 1LL;
int64_t v412 = calc('+',v202,v411,503);
String * v413 = fn76(v207,v412);
static String literal414 = {0,"\050",1}; String *v414 = &literal414;
int64_t v415 = same(v413,v414);
arc(v413,0);
if (v415) {
Map v416 = v200.f1;
OptInt v417 = {0}; v417.present = map_get(v416,v220,&v417.value);
OptInt v418 = v417;
int64_t v419 = !v418.present;
if (v419) {
int64_t v420 = 1LL;
int64_t v421 = calc('+',v202,v420,506);
static String literal422 = {0,"\105\060\060\067",4}; String *v422 = &literal422;
int64_t v423 = fn16(v207,v202,v421,v422);
(void)v423;
static String literal424 = {0,"",0}; String *v424 = &literal424;
arc(v424,1);
ioCleanup(ioMark);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v424;
}
int64_t v425 = v200.f3;
int64_t v426 = !v425;
int64_t v427 = v426; if (v427) {
int64_t v428 = 2LL;
int64_t v429 = v418.value;
int64_t v430 = calc('-',v429,v428,508);
String * v431 = fn76(v207,v430);
static String literal432 = {0,"\104\117\040\111\124",5}; String *v432 = &literal432;
int64_t v433 = same(v431,v432);
arc(v431,0);
v427 = v433; }
if (v427) {
int64_t v434 = 2LL;
int64_t v435 = calc('+',v202,v434,509);
static String literal436 = {0,"\105\060\061\070",4}; String *v436 = &literal436;
int64_t v437 = fn16(v207,v202,v435,v436);
(void)v437;
static String literal438 = {0,"",0}; String *v438 = &literal438;
arc(v438,1);
ioCleanup(ioMark);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v438;
}
int64_t v439 = 2LL;
int64_t v440 = v418.value;
int64_t v441 = calc('+',v440,v439,511);
int64_t v442 = v441;
int64_t v443 = v418.value;
int64_t v444 = fn80(v207,v443);
static String literal445 = {0,"\051",1}; String *v445 = &literal445;
int64_t v446 = fn18(v207,v442,v444,v445);
int64_t v447 = v446;
int64_t v448 = 2LL;
int64_t v449 = calc('+',v202,v448,513);
int64_t v450 = v449;
for (;;) {
int64_t v451 = 1LL;
int64_t v452 = calc('-',v203,v451,514);
int64_t v453 = v450 < v452;
int64_t v454 = v453; if (v454) {
int64_t v455 = v442 < v447;
v454 = v455; }
if (!v454) break;
int64_t v456 = 1LL;
int64_t v457 = calc('-',v203,v456,515);
static String literal458 = {0,"\054",1}; String *v458 = &literal458;
int64_t v459 = fn18(v207,v450,v457,v458);
int64_t v460 = v459;
static String literal461 = {0,"\054",1}; String *v461 = &literal461;
int64_t v462 = fn18(v207,v442,v447,v461);
int64_t v463 = v462;
int64_t v464 = 2LL;
int64_t v465 = calc('+',v442,v464,517);
String * v466 = fn81(v207,v465,v463);
String * v467 = v466;
arc(v467,1);
arc(v466,0);
int64_t v468 = 1LL;
int64_t v469 = calc('+',v205,v468,518);
String * v470 = fn22(v200,v201,v450,v460,v467,v469);
String * v471 = v470;
arc(v471,1);
arc(v470,0);
static String literal472 = {0,"",0}; String *v472 = &literal472;
int64_t v473 = same(v471,v472);
if (v473) {
static String literal474 = {0,"",0}; String *v474 = &literal474;
arc(v474,1);
ioCleanup(ioMark);
arc(v471,0);
arc(v467,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v474;
}
int64_t v475 = fn20(v471,v467);
int64_t v476 = !v475;
if (v476) {
static String literal477 = {0,"\105\060\061\060",4}; String *v477 = &literal477;
int64_t v478 = fn16(v207,v450,v460,v477);
(void)v478;
static String literal479 = {0,"",0}; String *v479 = &literal479;
arc(v479,1);
ioCleanup(ioMark);
arc(v471,0);
arc(v467,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v479;
}
int64_t v480 = 1LL;
int64_t v481 = calc('+',v460,v480,524);
v450 = v481;
int64_t v482 = 1LL;
int64_t v483 = calc('+',v463,v482,525);
v442 = v483;
arc(v471,0);
arc(v467,0);
}
int64_t v484 = 1LL;
int64_t v485 = calc('-',v203,v484,526);
int64_t v486 = v450 < v485;
int64_t v487 = v486; if (!v487) {
int64_t v488 = v442 < v447;
v487 = v488; }
if (v487) {
int64_t v489 = 1LL;
int64_t v490 = calc('+',v202,v489,527);
static String literal491 = {0,"\105\060\062\061",4}; String *v491 = &literal491;
int64_t v492 = fn16(v207,v202,v490,v491);
(void)v492;
static String literal493 = {0,"",0}; String *v493 = &literal493;
arc(v493,1);
ioCleanup(ioMark);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v493;
}
int64_t v494 = 1LL;
int64_t v495 = calc('+',v447,v494,529);
int64_t v496 = v418.value;
int64_t v497 = fn80(v207,v496);
String * v498 = fn81(v207,v495,v497);
arc(v498,1);
ioCleanup(ioMark);
arc(v498,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v498;
}
static String literal499 = {0,"\147\165\141\162\144\040",6}; String *v499 = &literal499;
Part part500 = view(v499);
Part part501 = view(v220);
Part parts502[] = {part500,part501,}; String *v502 = build_string(parts502,2,530,35,7039,7054);
String * v503 = fn17(v201,v502);
String * v504 = v503;
arc(v504,1);
arc(v503,0);
arc(v502,0);
static String literal505 = {0,"",0}; String *v505 = &literal505;
int64_t v506 = !same(v504,v505);
int64_t v507 = v506; if (v507) {
static String literal508 = {0,"\146\141\143\164\040",5}; String *v508 = &literal508;
Part part509 = view(v508);
Part part510 = view(v504);
Part parts511[] = {part509,part510,}; String *v511 = build_string(parts511,2,531,56,7111,7125);
String * v512 = fn17(v201,v511);
static String literal513 = {0,"\141\142\163\145\156\164",6}; String *v513 = &literal513;
int64_t v514 = !same(v512,v513);
arc(v512,0);
arc(v511,0);
v507 = v514; }
if (v507) {
int64_t v515 = 1LL;
int64_t v516 = calc('+',v202,v515,532);
static String literal517 = {0,"\105\060\061\060",4}; String *v517 = &literal517;
int64_t v518 = fn16(v207,v202,v516,v517);
(void)v518;
static String literal519 = {0,"",0}; String *v519 = &literal519;
arc(v519,1);
ioCleanup(ioMark);
arc(v504,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v519;
}
String * v520 = fn17(v201,v220);
String * v521 = v520;
arc(v521,1);
arc(v520,0);
static String literal522 = {0,"",0}; String *v522 = &literal522;
int64_t v523 = same(v521,v522);
if (v523) {
int64_t v524 = 1LL;
int64_t v525 = calc('+',v202,v524,536);
static String literal526 = {0,"\105\060\060\067",4}; String *v526 = &literal526;
int64_t v527 = fn16(v207,v202,v525,v526);
(void)v527;
static String literal528 = {0,"",0}; String *v528 = &literal528;
arc(v528,1);
ioCleanup(ioMark);
arc(v521,0);
arc(v504,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v528;
}
static String literal529 = {0,"\142\141\163\145\040",5}; String *v529 = &literal529;
Part part530 = view(v529);
Part part531 = view(v220);
Part parts532[] = {part530,part531,}; String *v532 = build_string(parts532,2,538,34,7395,7409);
String * v533 = fn17(v201,v532);
String * v534 = v533;
arc(v534,1);
arc(v533,0);
arc(v532,0);
static String literal535 = {0,"",0}; String *v535 = &literal535;
int64_t v536 = !same(v534,v535);
int64_t v537 = v536; if (v537) {
int64_t v538 = !same(v204,v521);
v537 = v538; }
int64_t v539 = v537; if (v539) {
static String literal540 = {0,"\157\160\164\151\157\156\141\154",8}; String *v540 = &literal540;
int64_t v541 = !same(v204,v540);
v539 = v541; }
int64_t v542 = v539; if (v542) {
static String literal543 = {0,"\116\117\040\103\110\101\116\103\105",9}; String *v543 = &literal543;
int64_t v544 = !same(v204,v543);
v542 = v544; }
if (v542) {
static String literal545 = {0,"\146\141\143\164\040",5}; String *v545 = &literal545;
Part part546 = view(v545);
Part part547 = view(v220);
Part parts548[] = {part546,part547,}; String *v548 = build_string(parts548,2,540,45,7552,7566);
String * v549 = fn17(v201,v548);
static String literal550 = {0,"\160\162\145\163\145\156\164",7}; String *v550 = &literal550;
int64_t v551 = !same(v549,v550);
arc(v549,0);
arc(v548,0);
if (v551) {
int64_t v552 = 1LL;
int64_t v553 = calc('+',v202,v552,541);
static String literal554 = {0,"\105\060\061\060",4}; String *v554 = &literal554;
int64_t v555 = fn16(v207,v202,v553,v554);
(void)v555;
static String literal556 = {0,"",0}; String *v556 = &literal556;
arc(v556,1);
ioCleanup(ioMark);
arc(v534,0);
arc(v521,0);
arc(v504,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v556;
}
arc(v534,1);
ioCleanup(ioMark);
arc(v534,0);
arc(v521,0);
arc(v504,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v534;
}
arc(v521,1);
ioCleanup(ioMark);
arc(v534,0);
arc(v521,0);
arc(v504,0);
arcList(v248,0);
arc(v220,0);
arc(v218,0);
arcRecord6(v207,0);
arc(v204,0);
arcMap(v201,0);
arcRecord0(v200,0);
return v521;
}
static Map fn23(Map v557,String * v558,String * v559) {
arcMap(v557,1);
arc(v558,1);
arc(v559,1);
int64_t ioMark = ioSerial;
restart: ;
Map v560 = map_put(v557,v558,&v559,sizeof v559,2);
Map v561 = v560;
arcMap(v561,1);
arcMap(v560,0);
String *v562 = encode(v559);
String * v563 = v562;
arc(v563,1);
arc(v562,0);
int64_t v564 = byte_length(v563);
int64_t v565 = v564;
int64_t v566 = 0LL;
int64_t v567 = v565 > v566;
int64_t v568 = v567; if (v568) {
int64_t v569 = 1LL;
int64_t v570 = calc('-',v565,v569,550);
int64_t v571 = at_byte(v563,v570,550);
int64_t v572 = 63LL;
int64_t v573 = v571 == v572;
v568 = v573; }
if (v568) {
int64_t v574 = 0LL;
int64_t v575 = 1LL;
int64_t v576 = calc('-',v565,v575,551);
String *v577 = slice(v563,v574,v576,551,551,40,8025,8052);
OptString v578 = decode(v577);
OptString v579 = v578;
if (v579.present) arc(v579.value,1);
if (v578.present) arc(v578.value,0);
arc(v577,0);
int64_t v580 = v579.present;
if (v580) {
static String literal581 = {0,"\142\141\163\145\040",5}; String *v581 = &literal581;
Part part582 = view(v581);
Part part583 = view(v558);
Part parts584[] = {part582,part583,}; String *v584 = build_string(parts584,2,553,38,8141,8155);
String * v585 = v579.value;
Map v586 = map_put(v561,v584,&v585,sizeof v585,2);
arcMap(v586,1);
arcMap(v561,0);
v561 = v586;
arcMap(v586,0);
arc(v584,0);
}
if (v579.present) arc(v579.value,0);
}
arcMap(v561,1);
ioCleanup(ioMark);
arc(v563,0);
arcMap(v561,0);
arc(v559,0);
arc(v558,0);
arcMap(v557,0);
return v561;
}
static Map fn24(Map v587,Map v588,Map v589) {
arcMap(v587,1);
arcMap(v588,1);
arcMap(v589,1);
int64_t ioMark = ioSerial;
restart: ;
Map v590 = v587;
arcMap(v590,1);
Map v591 = v587;
arcMap(v591,1);
for (int64_t v592=0; v592<v591.length; ++v592) {
String *v593 = v591.store->keys[v592];
arc(v593,1);
String * v594; memcpy(&v594,v591.store->items+v592*sizeof v594,sizeof v594);
arc(v594,1);
(void)v594;
static String literal595 = {0,"\146\141\143\164\040",5}; String *v595 = &literal595;
Part part596 = view(v595);
Part part597 = view(v593);
Part parts598[] = {part596,part597,}; String *v598 = build_string(parts598,2,561,36,8517,8529);
String * v599 = fn17(v588,v598);
String * v600 = v599;
arc(v600,1);
arc(v599,0);
arc(v598,0);
static String literal601 = {0,"\146\141\143\164\040",5}; String *v601 = &literal601;
Part part602 = view(v601);
Part part603 = view(v593);
Part parts604[] = {part602,part603,}; String *v604 = build_string(parts604,2,562,37,8567,8579);
String * v605 = fn17(v589,v604);
String * v606 = v605;
arc(v606,1);
arc(v605,0);
arc(v604,0);
static String literal607 = {0,"\146\141\143\164\040",5}; String *v607 = &literal607;
Part part608 = view(v607);
Part part609 = view(v593);
Part parts610[] = {part608,part609,}; String *v610 = build_string(parts610,2,563,37,8617,8629);
Map v611 = map_delete(v590,v610);
arcMap(v611,1);
arcMap(v590,0);
v590 = v611;
arcMap(v611,0);
arc(v610,0);
int64_t v612 = same(v600,v606);
int64_t v613 = v612; if (v613) {
static String literal614 = {0,"",0}; String *v614 = &literal614;
int64_t v615 = !same(v600,v614);
v613 = v615; }
if (v613) {
static String literal616 = {0,"\146\141\143\164\040",5}; String *v616 = &literal616;
Part part617 = view(v616);
Part part618 = view(v593);
Part parts619[] = {part617,part618,}; String *v619 = build_string(parts619,2,565,38,8718,8730);
Map v620 = map_put(v590,v619,&v600,sizeof v600,2);
arcMap(v620,1);
arcMap(v590,0);
v590 = v620;
arcMap(v620,0);
arc(v619,0);
}
OptString v621 = {0}; v621.present = map_get(v588,v593,&v621.value);
int64_t v622 = !v621.present;
int64_t v623 = v622; if (v623) {
OptString v624 = {0}; v624.present = map_get(v589,v593,&v624.value);
int64_t v625 = !v624.present;
v623 = v625; }
if (v623) {
Map v626 = map_delete(v590,v593);
arcMap(v626,1);
arcMap(v590,0);
v590 = v626;
arcMap(v626,0);
}
arc(v606,0);
arc(v600,0);
arc(v594,0);
arc(v593,0);
}
arcMap(v591,0);
arcMap(v590,1);
ioCleanup(ioMark);
arcMap(v590,0);
arcMap(v589,0);
arcMap(v588,0);
arcMap(v587,0);
return v590;
}
static Results25 fn25(Record0 v627,Map v628,int64_t v629,int64_t v630) {
arcRecord0(v627,1);
arcMap(v628,1);
int64_t ioMark = ioSerial;
restart: ;
Record6 v631 = v627.f0;
Record6 v632 = v631;
arcRecord6(v632,1);
static String literal633 = {0,"\075",1}; String *v633 = &literal633;
int64_t v634 = fn18(v632,v629,v630,v633);
int64_t v635 = v634;
static String literal636 = {0,"\157\160\164\151\157\156\141\154",8}; String *v636 = &literal636;
String * v637 = v636;
arc(v637,1);
int64_t v638 = 1LL;
int64_t v639 = calc('+',v629,v638,574);
String * v640 = fn76(v632,v639);
static String literal641 = {0,"\072",1}; String *v641 = &literal641;
int64_t v642 = same(v640,v641);
arc(v640,0);
if (v642) {
int64_t v643 = 2LL;
int64_t v644 = calc('+',v629,v643,575);
String * v645 = fn81(v632,v644,v635);
arc(v645,1);
arc(v637,0);
v637 = v645;
arc(v645,0);
}
int64_t v646 = 1LL;
int64_t v647 = calc('+',v635,v646,576);
int64_t v648 = 0LL;
String * v649 = fn22(v627,v628,v647,v630,v637,v648);
String * v650 = v649;
arc(v650,1);
arc(v649,0);
static String literal651 = {0,"",0}; String *v651 = &literal651;
int64_t v652 = same(v650,v651);
if (v652) {
Results25 result653;
arcMap(v628,1);
result653.r0 = v628;
int64_t v654 = -1LL;
ioCleanup(ioMark);
arc(v650,0);
arc(v637,0);
arcRecord6(v632,0);
arcMap(v628,0);
arcRecord0(v627,0);
result653.r1 = v654;
return result653;
}
Map v655 = v628;
arcMap(v655,1);
int64_t v656 = v629;
int64_t v657 = 0LL;
int64_t v658 = v657;
int64_t v659 = 0LL;
int64_t v660 = v659;
static String literal661 = {0,"",0}; String *v661 = &literal661;
String * v662 = v661;
arc(v662,1);
Map v663 = v627.f1;
int64_t v664 = 1LL;
int64_t v665 = calc('+',v635,v664,584);
String * v666 = fn77(v632,v665);
OptInt v667 = {0}; v667.present = map_get(v663,v666,&v667.value);
OptInt v668 = v667;
arc(v666,0);
int64_t v669 = v668.present;
if (v669) {
int64_t v670 = v668.value;
int64_t v671 = fn80(v632,v670);
int64_t v672 = 1LL;
int64_t v673 = calc('-',v671,v672,586);
v660 = v673;
int64_t v674 = 2LL;
int64_t v675 = v668.value;
int64_t v676 = calc('+',v675,v674,587);
static String literal677 = {0,"\051",1}; String *v677 = &literal677;
int64_t v678 = fn18(v632,v676,v660,v677);
int64_t v679 = 1LL;
int64_t v680 = calc('+',v678,v679,587);
int64_t v681 = v680;
String * v682 = fn76(v632,v681);
static String literal683 = {0,"\050",1}; String *v683 = &literal683;
int64_t v684 = same(v682,v683);
arc(v682,0);
if (v684) {
int64_t v685 = 1LL;
int64_t v686 = calc('+',v681,v685,589);
v658 = v686;
int64_t v687 = 1LL;
int64_t v688 = calc('-',v660,v687,590);
String * v689 = fn76(v632,v688);
static String literal690 = {0,"\077",1}; String *v690 = &literal690;
int64_t v691 = same(v689,v690);
int64_t v692 = v691; if (v692) {
Map v693 = v627.f1;
static String literal694 = {0,"\145\156\165\155\040",5}; String *v694 = &literal694;
Part part695 = view(v694);
int64_t v696 = 2LL;
int64_t v697 = calc('-',v660,v696,590);
String * v698 = fn77(v632,v697);
Part part699 = view(v698);
Part parts700[] = {part695,part699,}; String *v700 = build_string(parts700,2,590,86,9837,9866);
OptInt v701 = {0}; v701.present = map_get(v693,v700,&v701.value);
int64_t v702 = v701.present;
arc(v700,0);
arc(v698,0);
v692 = v702; }
arc(v689,0);
if (v692) {
int64_t v703 = v629;
for (;;) {
static String literal704 = {0,"\054",1}; String *v704 = &literal704;
int64_t v705 = fn18(v632,v703,v635,v704);
int64_t v706 = v705 < v635;
if (!v706) break;
static String literal707 = {0,"\054",1}; String *v707 = &literal707;
int64_t v708 = fn18(v632,v703,v635,v707);
int64_t v709 = 1LL;
int64_t v710 = calc('+',v708,v709,593);
v703 = v710;
}
String * v711 = fn77(v632,v703);
arc(v711,1);
arc(v662,0);
v662 = v711;
arc(v711,0);
}
}
}
static String literal712 = {0,"\137",1}; String *v712 = &literal712;
int64_t v713 = same(v662,v712);
if (v713) {
int64_t v714 = v629;
for (;;) {
int64_t v715 = v714 < v635;
if (!v715) break;
String * v716 = fn77(v632,v714);
static String literal717 = {0,"\137",1}; String *v717 = &literal717;
int64_t v718 = !same(v716,v717);
arc(v716,0);
if (v718) {
Results25 result719;
arcMap(v628,1);
result719.r0 = v628;
int64_t v720 = 1LL;
int64_t v721 = calc('-',v635,v720,599);
static String literal722 = {0,"\105\060\062\060",4}; String *v722 = &literal722;
int64_t v723 = fn16(v632,v721,v635,v722);
ioCleanup(ioMark);
arc(v662,0);
arcMap(v655,0);
arc(v650,0);
arc(v637,0);
arcRecord6(v632,0);
arcMap(v628,0);
arcRecord0(v627,0);
result719.r1 = v723;
return result719;
}
static String literal724 = {0,"\054",1}; String *v724 = &literal724;
int64_t v725 = fn18(v632,v714,v635,v724);
int64_t v726 = 1LL;
int64_t v727 = calc('+',v725,v726,600);
v714 = v727;
}
}
for (;;) {
int64_t v728 = v656 < v635;
if (!v728) break;
String * v729 = fn77(v632,v656);
String * v730 = v729;
arc(v730,1);
arc(v729,0);
static String literal731 = {0,"\054",1}; String *v731 = &literal731;
int64_t v732 = fn18(v632,v656,v635,v731);
int64_t v733 = v732;
String * v734 = v650;
arc(v734,1);
int64_t v735 = 0LL;
int64_t v736 = v658 > v735;
if (v736) {
static String literal737 = {0,"\054",1}; String *v737 = &literal737;
int64_t v738 = fn18(v632,v658,v660,v737);
int64_t v739 = v738;
int64_t v740 = v739 == v660;
int64_t v741 = v733 == v635;
int64_t v742 = v740 != v741;
int64_t v743 = v742; if (!v743) {
int64_t v744 = v658 >= v660;
v743 = v744; }
if (v743) {
Results25 result745;
arcMap(v628,1);
result745.r0 = v628;
int64_t v746 = 1LL;
int64_t v747 = calc('+',v635,v746,608);
static String literal748 = {0,"\105\060\062\061",4}; String *v748 = &literal748;
int64_t v749 = fn16(v632,v747,v630,v748);
ioCleanup(ioMark);
arc(v734,0);
arc(v730,0);
arc(v662,0);
arcMap(v655,0);
arc(v650,0);
arc(v637,0);
arcRecord6(v632,0);
arcMap(v628,0);
arcRecord0(v627,0);
result745.r1 = v749;
return result745;
}
String * v750 = fn81(v632,v658,v739);
arc(v750,1);
arc(v734,0);
v734 = v750;
arc(v750,0);
int64_t v751 = 1LL;
int64_t v752 = calc('+',v739,v751,610);
v658 = v752;
}
int64_t v753 = 1LL;
int64_t v754 = calc('+',v656,v753,611);
int64_t v755 = v733 > v754;
if (v755) {
int64_t v756 = 2LL;
int64_t v757 = calc('+',v656,v756,612);
String * v758 = fn81(v632,v757,v733);
String * v759 = v758;
arc(v759,1);
arc(v758,0);
int64_t v760 = fn20(v734,v759);
int64_t v761 = !v760;
if (v761) {
Results25 result762;
arcMap(v628,1);
result762.r0 = v628;
int64_t v763 = 1LL;
int64_t v764 = calc('+',v635,v763,614);
static String literal765 = {0,"\105\060\061\060",4}; String *v765 = &literal765;
int64_t v766 = fn16(v632,v764,v630,v765);
ioCleanup(ioMark);
arc(v759,0);
arc(v734,0);
arc(v730,0);
arc(v662,0);
arcMap(v655,0);
arc(v650,0);
arc(v637,0);
arcRecord6(v632,0);
arcMap(v628,0);
arcRecord0(v627,0);
result762.r1 = v766;
return result762;
}
arc(v759,1);
arc(v734,0);
v734 = v759;
arc(v759,0);
}
static String literal767 = {0,"\137",1}; String *v767 = &literal767;
int64_t v768 = !same(v730,v767);
if (v768) {
Map v769 = fn23(v655,v730,v734);
arcMap(v769,1);
arcMap(v655,0);
v655 = v769;
arcMap(v769,0);
int64_t v770 = 1LL;
int64_t v771 = calc('-',v629,v770,618);
String * v772 = fn76(v632,v771);
static String literal773 = {0,"\114\111\121\125\111\104\040\115\105\124\101\114",12}; String *v773 = &literal773;
int64_t v774 = same(v772,v773);
arc(v772,0);
if (v774) {
static String literal775 = {0,"\155\165\164\141\142\154\145\040",8}; String *v775 = &literal775;
Part part776 = view(v775);
Part part777 = view(v730);
Part parts778[] = {part776,part777,}; String *v778 = build_string(parts778,2,619,36,11274,11291);
Map v779 = map_put(v655,v778,&v730,sizeof v730,2);
arcMap(v779,1);
arcMap(v655,0);
v655 = v779;
arcMap(v779,0);
arc(v778,0);
}
int64_t v780 = same(v662,v730);
if (v780) {
static String literal781 = {0,"\160\145\156\144\151\156\147\040",8}; String *v781 = &literal781;
Part part782 = view(v781);
Part part783 = view(v730);
Part parts784[] = {part782,part783,}; String *v784 = build_string(parts784,2,621,36,11386,11403);
char tmp785[21]; Part part785 = decimal(tmp785,v656);
Part parts786[] = {part785,}; String *v786 = build_string(parts786,1,621,55,11405,11412);
Map v787 = map_put(v655,v784,&v786,sizeof v786,2);
arcMap(v787,1);
arcMap(v655,0);
v655 = v787;
arcMap(v787,0);
arc(v786,0);
arc(v784,0);
}
static String literal788 = {0,"",0}; String *v788 = &literal788;
int64_t v789 = !same(v662,v788);
int64_t v790 = v789; if (v790) {
int64_t v791 = !same(v662,v730);
v790 = v791; }
if (v790) {
static String literal792 = {0,"\147\165\141\162\144\040",6}; String *v792 = &literal792;
Part part793 = view(v792);
Part part794 = view(v730);
Part parts795[] = {part793,part794,}; String *v795 = build_string(parts795,2,623,36,11515,11530);
Map v796 = map_put(v655,v795,&v662,sizeof v662,2);
arcMap(v796,1);
arcMap(v655,0);
v655 = v796;
arcMap(v796,0);
arc(v795,0);
}
}
int64_t v797 = 1LL;
int64_t v798 = calc('+',v733,v797,624);
v656 = v798;
arc(v734,0);
arc(v730,0);
}
Results25 result799;
arcMap(v655,1);
result799.r0 = v655;
int64_t v800 = 0LL;
ioCleanup(ioMark);
arc(v662,0);
arcMap(v655,0);
arc(v650,0);
arc(v637,0);
arcRecord6(v632,0);
arcMap(v628,0);
arcRecord0(v627,0);
result799.r1 = v800;
return result799;
}
static int64_t fn26(Record6 v801,Map v802,int64_t v803) {
arcRecord6(v801,1);
arcMap(v802,1);
int64_t ioMark = ioSerial;
restart: ;
Map v804 = v802;
arcMap(v804,1);
for (int64_t v805=0; v805<v804.length; ++v805) {
String *v806 = v804.store->keys[v805];
arc(v806,1);
String * v807; memcpy(&v807,v804.store->items+v805*sizeof v807,sizeof v807);
arc(v807,1);
(void)v807;
static String literal808 = {0,"\160\145\156\144\151\156\147\040",8}; String *v808 = &literal808;
Part part809 = view(v808);
Part part810 = view(v806);
Part parts811[] = {part809,part810,}; String *v811 = build_string(parts811,2,630,49,11774,11791);
String * v812 = fn17(v802,v811);
OptInt v813 = parse_int(v812);
OptInt v814 = v813;
arc(v812,0);
arc(v811,0);
int64_t v815 = v814.present;
if (v815) {
int64_t v816 = v814.value;
int64_t v817 = v816 >= v803;
if (v817) {
int64_t v818 = v814.value;
int64_t v819 = 1LL;
int64_t v820 = v814.value;
int64_t v821 = calc('+',v820,v819,633);
static String literal822 = {0,"\105\060\062\060",4}; String *v822 = &literal822;
int64_t v823 = fn16(v801,v818,v821,v822);
ioCleanup(ioMark);
arc(v807,0);
arc(v806,0);
arcMap(v804,0);
arcMap(v802,0);
arcRecord6(v801,0);
return v823;
}
}
arc(v807,0);
arc(v806,0);
}
arcMap(v804,0);
int64_t v824 = 0LL;
ioCleanup(ioMark);
arcMap(v802,0);
arcRecord6(v801,0);
return v824;
}
static Results27 fn27(Record0 v825,Map v826,int64_t v827,int64_t v828) {
arcRecord0(v825,1);
arcMap(v826,1);
int64_t ioMark = ioSerial;
restart: ;
Record6 v829 = v825.f0;
Record6 v830 = v829;
arcRecord6(v830,1);
Map v831 = v826;
arcMap(v831,1);
int64_t v832 = v827;
int64_t v833 = 0LL;
int64_t v834 = v833;
for (;;) {
String * v835 = fn76(v830,v832);
static String literal836 = {0,"\104\105\104\105\116\124",6}; String *v836 = &literal836;
int64_t v837 = !same(v835,v836);
int64_t v838 = v837; if (v838) {
String * v839 = fn76(v830,v832);
static String literal840 = {0,"\105\117\106",3}; String *v840 = &literal840;
int64_t v841 = !same(v839,v840);
arc(v839,0);
v838 = v841; }
arc(v835,0);
if (!v838) break;
int64_t v842 = fn80(v830,v832);
int64_t v843 = v842;
String * v844 = fn76(v830,v832);
String * v845 = v844;
arc(v845,1);
arc(v844,0);
if (v834) {
Results27 result846;
static String literal847 = {0,"\105\060\061\065",4}; String *v847 = &literal847;
int64_t v848 = fn16(v830,v832,v843,v847);
result846.r0 = v848;
result846.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result846.r2 = v831;
return result846;
}
static String literal849 = {0,"\127\110\101\124\040\111\106\040\124\110\111\123\040\111\123\040\101\040\104\122\105\101\115",23}; String *v849 = &literal849;
int64_t v850 = same(v845,v849);
int64_t v851 = v850; if (!v851) {
static String literal852 = {0,"\122\105\120\105\101\124",6}; String *v852 = &literal852;
int64_t v853 = same(v845,v852);
v851 = v853; }
if (v851) {
int64_t v854 = 1LL;
int64_t v855 = calc('+',v832,v854,647);
int64_t v856 = v855 < v843;
if (v856) {
int64_t v857 = 1LL;
int64_t v858 = calc('+',v832,v857,648);
static String literal859 = {0,"\142\157\157\154",4}; String *v859 = &literal859;
int64_t v860 = 0LL;
String * v861 = fn22(v825,v831,v858,v843,v859,v860);
String * v862 = v861;
arc(v862,1);
arc(v861,0);
static String literal863 = {0,"",0}; String *v863 = &literal863;
int64_t v864 = same(v862,v863);
if (v864) {
Results27 result865;
int64_t v866 = -1LL;
result865.r0 = v866;
result865.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v862,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result865.r2 = v831;
return result865;
}
static String literal867 = {0,"\142\157\157\154",4}; String *v867 = &literal867;
int64_t v868 = !same(v862,v867);
if (v868) {
Results27 result869;
int64_t v870 = 1LL;
int64_t v871 = calc('+',v832,v870,652);
static String literal872 = {0,"\105\060\061\060",4}; String *v872 = &literal872;
int64_t v873 = fn16(v830,v871,v843,v872);
result869.r0 = v873;
result869.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v862,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result869.r2 = v831;
return result869;
}
arc(v862,0);
}
int64_t v874 = v828;
static String literal875 = {0,"\122\105\120\105\101\124",6}; String *v875 = &literal875;
int64_t v876 = same(v845,v875);
if (v876) {
int64_t v877 = 2LL;
int64_t v878 = calc('+',v843,v877,655);
v874 = v878;
}
int64_t v879 = 1LL;
int64_t v880 = calc('+',v832,v879,656);
int64_t v881 = 1LL;
Map v882 = fn21(v830,v880,v843,v831,v881);
int64_t v883 = 2LL;
int64_t v884 = calc('+',v843,v883,656);
Results27 v885 = fn27(v825,v882,v884,v874);
int64_t v886 = v885.r0;
int64_t v887 = v885.r1;
Map v888 = v885.r2;
arcMap(v882,0);
int64_t v889 = 0LL;
int64_t v890 = v886 < v889;
if (v890) {
Results27 result891;
int64_t v892 = -1LL;
result891.r0 = v892;
result891.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arcMap(v888,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result891.r2 = v831;
return result891;
}
static String literal893 = {0,"\122\105\120\105\101\124",6}; String *v893 = &literal893;
int64_t v894 = same(v845,v893);
if (v894) {
int64_t v895 = 1LL;
int64_t v896 = calc('+',v832,v895,660);
int64_t v897 = v896 == v843;
int64_t v898 = v897; if (v898) {
static String literal899 = {0,"\101\102\117\122\124\040\115\111\123\123\111\117\116",13}; String *v899 = &literal899;
int64_t v900 = fn18(v830,v843,v886,v899);
int64_t v901 = v900 == v886;
v898 = v901; }
v834 = v898;
v832 = v886;
arcMap(v888,0);
arc(v845,0);
continue;
}
int64_t v902 = 1LL;
int64_t v903 = calc('+',v832,v902,663);
int64_t v904 = 0LL;
Map v905 = fn21(v830,v903,v843,v831,v904);
Map v906 = v905;
arcMap(v906,1);
arcMap(v905,0);
v832 = v886;
int64_t v907 = 0LL;
int64_t v908 = v907;
String * v909 = fn76(v830,v832);
static String literal910 = {0,"\111\040\107\125\105\123\123\040\116\117\124",11}; String *v910 = &literal910;
int64_t v911 = same(v909,v910);
arc(v909,0);
if (v911) {
int64_t v912 = 3LL;
int64_t v913 = calc('+',v832,v912,667);
Results27 v914 = fn27(v825,v906,v913,v828);
int64_t v915 = v914.r0;
int64_t v916 = v914.r1;
Map v917 = v914.r2;
int64_t v918 = 0LL;
int64_t v919 = v915 < v918;
if (v919) {
Results27 result920;
int64_t v921 = -1LL;
result920.r0 = v921;
result920.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arcMap(v917,0);
arcMap(v906,0);
arcMap(v888,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result920.r2 = v831;
return result920;
}
arcMap(v917,1);
arcMap(v906,0);
v906 = v917;
v908 = v916;
v832 = v915;
arcMap(v917,0);
}
int64_t v922 = v887; if (v922) {
v922 = v908; }
v834 = v922;
if (v887) {
arcMap(v906,1);
arcMap(v831,0);
v831 = v906;
}
else {
if (v908) {
arcMap(v888,1);
arcMap(v831,0);
v831 = v888;
}
else {
Map v923 = fn24(v831,v888,v906);
arcMap(v923,1);
arcMap(v831,0);
v831 = v923;
arcMap(v923,0);
}
}
arcMap(v906,0);
arcMap(v888,0);
arc(v845,0);
continue;
}
static String literal924 = {0,"\110\117\127\040\104\117\040\111\040\114\117\117\113",13}; String *v924 = &literal924;
int64_t v925 = same(v845,v924);
if (v925) {
int64_t v926 = 1LL;
int64_t v927 = calc('+',v832,v926,683);
static String literal928 = {0,"",0}; String *v928 = &literal928;
int64_t v929 = 0LL;
String * v930 = fn22(v825,v831,v927,v843,v928,v929);
String * v931 = v930;
arc(v931,1);
arc(v930,0);
static String literal932 = {0,"",0}; String *v932 = &literal932;
int64_t v933 = same(v931,v932);
if (v933) {
Results27 result934;
int64_t v935 = -1LL;
result934.r0 = v935;
result934.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v931,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result934.r2 = v831;
return result934;
}
Map v936 = {0};
Map v937 = v936;
arcMap(v937,1);
arcMap(v936,0);
int64_t v938 = 2LL;
int64_t v939 = calc('+',v843,v938,687);
int64_t v940 = v939;
int64_t v941 = 1LL;
v834 = v941;
Map v942 = v831;
arcMap(v942,1);
for (;;) {
String * v943 = fn76(v830,v940);
static String literal944 = {0,"\104\105\104\105\116\124",6}; String *v944 = &literal944;
int64_t v945 = !same(v943,v944);
arc(v943,0);
if (!v945) break;
String * v946 = fn77(v830,v940);
String * v947 = v946;
arc(v947,1);
arc(v946,0);
Map v948 = v825.f1;
Part part949 = view(v931);
static String literal950 = {0,"\056",1}; String *v950 = &literal950;
Part part951 = view(v950);
Part part952 = view(v947);
Part parts953[] = {part949,part951,part952,}; String *v953 = build_string(parts953,3,692,48,14682,14697);
OptInt v954 = {0}; v954.present = map_get(v948,v953,&v954.value);
OptInt v955 = v954;
arc(v953,0);
int64_t v956 = !v955.present;
if (v956) {
Results27 result957;
int64_t v958 = 1LL;
int64_t v959 = calc('+',v940,v958,694);
static String literal960 = {0,"\105\060\062\064",4}; String *v960 = &literal960;
int64_t v961 = fn16(v830,v940,v959,v960);
result957.r0 = v961;
result957.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v947,0);
arcMap(v942,0);
arcMap(v937,0);
arc(v931,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result957.r2 = v831;
return result957;
}
OptInt v962 = {0}; v962.present = map_get(v937,v947,&v962.value);
int64_t v963 = v962.present;
if (v963) {
Results27 result964;
int64_t v965 = 1LL;
int64_t v966 = calc('+',v940,v965,696);
static String literal967 = {0,"\105\060\060\071",4}; String *v967 = &literal967;
int64_t v968 = fn16(v830,v940,v966,v967);
result964.r0 = v968;
result964.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v947,0);
arcMap(v942,0);
arcMap(v937,0);
arc(v931,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result964.r2 = v831;
return result964;
}
Map v969 = map_put(v937,v947,&v940,sizeof v940,0);
arcMap(v969,1);
arcMap(v937,0);
v937 = v969;
arcMap(v969,0);
int64_t v970 = fn80(v830,v940);
int64_t v971 = v970;
Map v972 = v831;
arcMap(v972,1);
int64_t v973 = 2LL;
int64_t v974 = calc('+',v940,v973,700);
int64_t v975 = v974;
int64_t v976 = 2LL;
int64_t v977 = v955.value;
int64_t v978 = calc('+',v977,v976,701);
int64_t v979 = v978;
for (;;) {
int64_t v980 = 1LL;
int64_t v981 = calc('-',v971,v980,702);
int64_t v982 = v975 < v981;
int64_t v983 = v982; if (v983) {
int64_t v984 = v955.value;
int64_t v985 = fn80(v830,v984);
int64_t v986 = 1LL;
int64_t v987 = calc('-',v985,v986,702);
int64_t v988 = v979 < v987;
v983 = v988; }
if (!v983) break;
String * v989 = fn77(v830,v975);
String * v990 = fn77(v830,v979);
Map v991 = fn23(v972,v989,v990);
arcMap(v991,1);
arcMap(v972,0);
v972 = v991;
arcMap(v991,0);
arc(v990,0);
arc(v989,0);
static String literal992 = {0,"\054",1}; String *v992 = &literal992;
int64_t v993 = fn18(v830,v975,v971,v992);
int64_t v994 = 1LL;
int64_t v995 = calc('+',v993,v994,704);
v975 = v995;
int64_t v996 = 2LL;
int64_t v997 = calc('+',v979,v996,705);
v979 = v997;
}
int64_t v998 = 2LL;
int64_t v999 = calc('+',v971,v998,706);
Results27 v1000 = fn27(v825,v972,v999,v828);
int64_t v1001 = v1000.r0;
int64_t v1002 = v1000.r1;
Map v1003 = v1000.r2;
int64_t v1004 = 0LL;
int64_t v1005 = v1001 < v1004;
if (v1005) {
Results27 result1006;
int64_t v1007 = -1LL;
result1006.r0 = v1007;
result1006.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arcMap(v1003,0);
arcMap(v972,0);
arc(v947,0);
arcMap(v942,0);
arcMap(v937,0);
arc(v931,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1006.r2 = v831;
return result1006;
}
int64_t v1008 = !v1002;
if (v1008) {
if (v834) {
arcMap(v1003,1);
arcMap(v942,0);
v942 = v1003;
}
else {
Map v1009 = fn24(v831,v942,v1003);
arcMap(v1009,1);
arcMap(v942,0);
v942 = v1009;
arcMap(v1009,0);
}
int64_t v1010 = 0LL;
v834 = v1010;
}
v940 = v1001;
arcMap(v1003,0);
arcMap(v972,0);
arc(v947,0);
}
Map v1011 = v825.f1;
static String literal1012 = {0,"\145\156\165\155\040",5}; String *v1012 = &literal1012;
Part part1013 = view(v1012);
Part part1014 = view(v931);
Part parts1015[] = {part1013,part1014,}; String *v1015 = build_string(parts1015,2,716,46,15976,15986);
OptInt v1016 = {0}; v1016.present = map_get(v1011,v1015,&v1016.value);
OptInt v1017 = v1016;
arc(v1015,0);
int64_t v1018 = !v1017.present;
int64_t v1019 = v1018; if (!v1019) {
int64_t v1020 = v937.length;
int64_t v1021 = v1017.value;
int64_t v1022 = v1020 != v1021;
v1019 = v1022; }
if (v1019) {
Results27 result1023;
int64_t v1024 = 1LL;
int64_t v1025 = calc('+',v832,v1024,718);
static String literal1026 = {0,"\105\060\062\064",4}; String *v1026 = &literal1026;
int64_t v1027 = fn16(v830,v1025,v843,v1026);
result1023.r0 = v1027;
result1023.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arcMap(v942,0);
arcMap(v937,0);
arc(v931,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1023.r2 = v831;
return result1023;
}
Map v1028 = fn24(v831,v942,v942);
arcMap(v1028,1);
arcMap(v831,0);
v831 = v1028;
arcMap(v1028,0);
int64_t v1029 = 1LL;
int64_t v1030 = calc('+',v940,v1029,720);
v832 = v1030;
arcMap(v942,0);
arcMap(v937,0);
arc(v931,0);
arc(v845,0);
continue;
}
static String literal1031 = {0,"\123\124\101\131\040\110\105\122\105",9}; String *v1031 = &literal1031;
int64_t v1032 = same(v845,v1031);
int64_t v1033 = v1032; if (!v1033) {
static String literal1034 = {0,"\114\111\121\125\111\104\040\115\105\124\101\114",12}; String *v1034 = &literal1034;
int64_t v1035 = same(v845,v1034);
v1033 = v1035; }
if (v1033) {
int64_t v1036 = 1LL;
int64_t v1037 = calc('+',v832,v1036,723);
Results25 v1038 = fn25(v825,v831,v1037,v843);
Map v1039 = v1038.r0;
int64_t v1040 = v1038.r1;
int64_t v1041 = 0LL;
int64_t v1042 = v1040 < v1041;
if (v1042) {
Results27 result1043;
int64_t v1044 = -1LL;
result1043.r0 = v1044;
result1043.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arcMap(v1039,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1043.r2 = v831;
return result1043;
}
arcMap(v1039,1);
arcMap(v831,0);
v831 = v1039;
int64_t v1045 = 1LL;
int64_t v1046 = calc('+',v843,v1045,727);
v832 = v1046;
arcMap(v1039,0);
arc(v845,0);
continue;
}
static String literal1047 = {0,"\124\101\113\105\040\111\124\040\102\101\103\113",12}; String *v1047 = &literal1047;
int64_t v1048 = same(v845,v1047);
if (v1048) {
int64_t v1049 = 1LL;
v834 = v1049;
int64_t v1050 = 1LL;
int64_t v1051 = calc('+',v832,v1050,731);
int64_t v1052 = v1051;
int64_t v1053 = v825.f2;
int64_t v1054 = v1053;
String * v1055 = fn76(v830,v1054);
String * v1056 = v1055;
arc(v1056,1);
arc(v1055,0);
static String literal1057 = {0,"\111\124\047\123\040\123\110\117\127\124\111\115\105",13}; String *v1057 = &literal1057;
int64_t v1058 = same(v1056,v1057);
int64_t v1059 = v1058; if (!v1059) {
static String literal1060 = {0,"\166\157\151\144",4}; String *v1060 = &literal1060;
int64_t v1061 = same(v1056,v1060);
int64_t v1062 = v1052 == v843;
int64_t v1063 = v1061 != v1062;
v1059 = v1063; }
if (v1059) {
Results27 result1064;
int64_t v1065 = 1LL;
int64_t v1066 = calc('+',v832,v1065,735);
static String literal1067 = {0,"\105\060\062\062",4}; String *v1067 = &literal1067;
int64_t v1068 = fn16(v830,v832,v1066,v1067);
result1064.r0 = v1068;
result1064.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1056,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1064.r2 = v831;
return result1064;
}
int64_t v1069 = fn80(v830,v1054);
int64_t v1070 = v1069;
String * v1071 = fn76(v830,v1054);
static String literal1072 = {0,"\050",1}; String *v1072 = &literal1072;
int64_t v1073 = same(v1071,v1072);
arc(v1071,0);
if (v1073) {
int64_t v1074 = 1LL;
int64_t v1075 = calc('+',v1054,v1074,738);
v1054 = v1075;
int64_t v1076 = 1LL;
int64_t v1077 = calc('-',v1070,v1076,739);
v1070 = v1077;
}
for (;;) {
int64_t v1078 = v1052 < v843;
if (!v1078) break;
static String literal1079 = {0,"\054",1}; String *v1079 = &literal1079;
int64_t v1080 = fn18(v830,v1052,v843,v1079);
int64_t v1081 = v1080;
static String literal1082 = {0,"\054",1}; String *v1082 = &literal1082;
int64_t v1083 = fn18(v830,v1054,v1070,v1082);
int64_t v1084 = v1083;
static String literal1085 = {0,"\051",1}; String *v1085 = &literal1085;
int64_t v1086 = fn18(v830,v1054,v1084,v1085);
String * v1087 = fn81(v830,v1054,v1086);
String * v1088 = v1087;
arc(v1088,1);
arc(v1087,0);
int64_t v1089 = 0LL;
String * v1090 = fn22(v825,v831,v1052,v1081,v1088,v1089);
String * v1091 = v1090;
arc(v1091,1);
arc(v1090,0);
static String literal1092 = {0,"",0}; String *v1092 = &literal1092;
int64_t v1093 = same(v1091,v1092);
if (v1093) {
Results27 result1094;
int64_t v1095 = -1LL;
result1094.r0 = v1095;
result1094.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1091,0);
arc(v1088,0);
arc(v1056,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1094.r2 = v831;
return result1094;
}
static String literal1096 = {0,"\116\117\040\103\110\101\116\103\105",9}; String *v1096 = &literal1096;
int64_t v1097 = same(v1091,v1096);
int64_t v1098 = v1097; if (v1098) {
int64_t v1099 = fn19(v1088);
int64_t v1100 = !v1099;
v1098 = v1100; }
if (v1098) {
Results27 result1101;
static String literal1102 = {0,"\105\060\061\060",4}; String *v1102 = &literal1102;
int64_t v1103 = fn16(v830,v1052,v1081,v1102);
result1101.r0 = v1103;
result1101.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1091,0);
arc(v1088,0);
arc(v1056,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1101.r2 = v831;
return result1101;
}
int64_t v1104 = fn20(v1091,v1088);
int64_t v1105 = !v1104;
if (v1105) {
Results27 result1106;
static String literal1107 = {0,"\105\060\062\062",4}; String *v1107 = &literal1107;
int64_t v1108 = fn16(v830,v1052,v1081,v1107);
result1106.r0 = v1108;
result1106.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1091,0);
arc(v1088,0);
arc(v1056,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1106.r2 = v831;
return result1106;
}
int64_t v1109 = v1084 == v1070;
int64_t v1110 = v1109; if (v1110) {
int64_t v1111 = v1081 < v843;
v1110 = v1111; }
if (v1110) {
Results27 result1112;
int64_t v1113 = 1LL;
int64_t v1114 = calc('+',v1081,v1113,752);
int64_t v1115 = 1LL;
int64_t v1116 = calc('+',v1081,v1115,752);
static String literal1117 = {0,"\105\060\062\062",4}; String *v1117 = &literal1117;
int64_t v1118 = fn16(v830,v1114,v1116,v1117);
result1112.r0 = v1118;
result1112.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1091,0);
arc(v1088,0);
arc(v1056,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1112.r2 = v831;
return result1112;
}
int64_t v1119 = v1084 < v1070;
int64_t v1120 = v1119; if (v1120) {
int64_t v1121 = v1081 == v843;
v1120 = v1121; }
if (v1120) {
Results27 result1122;
static String literal1123 = {0,"\105\060\062\062",4}; String *v1123 = &literal1123;
int64_t v1124 = fn16(v830,v843,v843,v1123);
result1122.r0 = v1124;
result1122.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1091,0);
arc(v1088,0);
arc(v1056,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1122.r2 = v831;
return result1122;
}
int64_t v1125 = v1081 == v843;
int64_t v1126 = v1125; if (v1126) {
int64_t v1127 = 1LL;
int64_t v1128 = calc('+',v1052,v1127,755);
int64_t v1129 = v1081 == v1128;
v1126 = v1129; }
if (v1126) {
static String literal1130 = {0,"\160\145\156\144\151\156\147\040",8}; String *v1130 = &literal1130;
Part part1131 = view(v1130);
String * v1132 = fn77(v830,v1052);
Part part1133 = view(v1132);
Part parts1134[] = {part1131,part1133,}; String *v1134 = build_string(parts1134,2,756,43,18239,18265);
Map v1135 = map_delete(v831,v1134);
arcMap(v1135,1);
arcMap(v831,0);
v831 = v1135;
arcMap(v1135,0);
arc(v1134,0);
arc(v1132,0);
}
int64_t v1136 = 1LL;
int64_t v1137 = calc('+',v1084,v1136,757);
v1054 = v1137;
int64_t v1138 = 1LL;
int64_t v1139 = calc('+',v1081,v1138,758);
v1052 = v1139;
arc(v1091,0);
arc(v1088,0);
}
int64_t v1140 = 0LL;
int64_t v1141 = fn26(v830,v831,v1140);
int64_t v1142 = 0LL;
int64_t v1143 = v1141 < v1142;
if (v1143) {
Results27 result1144;
int64_t v1145 = -1LL;
result1144.r0 = v1145;
result1144.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1056,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1144.r2 = v831;
return result1144;
}
int64_t v1146 = 1LL;
int64_t v1147 = calc('+',v843,v1146,761);
v832 = v1147;
arc(v1056,0);
arc(v845,0);
continue;
}
static String literal1148 = {0,"\107\117\040\117\116",5}; String *v1148 = &literal1148;
int64_t v1149 = same(v845,v1148);
int64_t v1150 = v1149; if (!v1150) {
static String literal1151 = {0,"\101\102\117\122\124\040\115\111\123\123\111\117\116",13}; String *v1151 = &literal1151;
int64_t v1152 = same(v845,v1151);
v1150 = v1152; }
if (v1150) {
int64_t v1153 = 0LL;
int64_t v1154 = v828 == v1153;
if (v1154) {
Results27 result1155;
int64_t v1156 = 1LL;
int64_t v1157 = calc('+',v832,v1156,765);
static String literal1158 = {0,"\105\060\061\066",4}; String *v1158 = &literal1158;
int64_t v1159 = fn16(v830,v832,v1157,v1158);
result1155.r0 = v1159;
result1155.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1155.r2 = v831;
return result1155;
}
int64_t v1160 = fn26(v830,v831,v828);
int64_t v1161 = 0LL;
int64_t v1162 = v1160 < v1161;
if (v1162) {
Results27 result1163;
int64_t v1164 = -1LL;
result1163.r0 = v1164;
result1163.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1163.r2 = v831;
return result1163;
}
int64_t v1165 = 1LL;
v834 = v1165;
int64_t v1166 = 1LL;
int64_t v1167 = calc('+',v843,v1166,769);
v832 = v1167;
arc(v845,0);
continue;
}
int64_t v1168 = v832;
static String literal1169 = {0,"",0}; String *v1169 = &literal1169;
String * v1170 = v1169;
arc(v1170,1);
String * v1171 = fn77(v830,v832);
String * v1172 = v1171;
arc(v1172,1);
arc(v1171,0);
static String literal1173 = {0,"\124\101\114\113\040\124\117\040\124\110\105\040\110\101\116\104",16}; String *v1173 = &literal1173;
int64_t v1174 = same(v845,v1173);
if (v1174) {
int64_t v1175 = v825.f3;
int64_t v1176 = !v1175;
if (v1176) {
Results27 result1177;
int64_t v1178 = 1LL;
int64_t v1179 = calc('+',v832,v1178,776);
static String literal1180 = {0,"\105\060\061\070",4}; String *v1180 = &literal1180;
int64_t v1181 = fn16(v830,v832,v1179,v1180);
result1177.r0 = v1181;
result1177.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1172,0);
arc(v1170,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1177.r2 = v831;
return result1177;
}
int64_t v1182 = 1LL;
int64_t v1183 = calc('+',v1168,v1182,777);
v1168 = v1183;
}
int64_t v1184 = 1LL;
int64_t v1185 = calc('+',v832,v1184,778);
String * v1186 = fn76(v830,v1185);
static String literal1187 = {0,"\075",1}; String *v1187 = &literal1187;
int64_t v1188 = same(v1186,v1187);
arc(v1186,0);
if (v1188) {
OptString v1189 = {0}; v1189.present = map_get(v831,v1172,&v1189.value);
int64_t v1190 = !v1189.present;
if (v1190) {
Results27 result1191;
int64_t v1192 = 1LL;
int64_t v1193 = calc('+',v832,v1192,780);
static String literal1194 = {0,"\105\060\060\067",4}; String *v1194 = &literal1194;
int64_t v1195 = fn16(v830,v832,v1193,v1194);
result1191.r0 = v1195;
result1191.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1172,0);
arc(v1170,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1191.r2 = v831;
return result1191;
}
static String literal1196 = {0,"\155\165\164\141\142\154\145\040",8}; String *v1196 = &literal1196;
Part part1197 = view(v1196);
Part part1198 = view(v1172);
Part parts1199[] = {part1197,part1198,}; String *v1199 = build_string(parts1199,2,781,41,19385,19402);
OptString v1200 = {0}; v1200.present = map_get(v831,v1199,&v1200.value);
int64_t v1201 = !v1200.present;
arc(v1199,0);
if (v1201) {
Results27 result1202;
int64_t v1203 = 1LL;
int64_t v1204 = calc('+',v832,v1203,782);
static String literal1205 = {0,"\105\060\061\063",4}; String *v1205 = &literal1205;
int64_t v1206 = fn16(v830,v832,v1204,v1205);
result1202.r0 = v1206;
result1202.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1172,0);
arc(v1170,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1202.r2 = v831;
return result1202;
}
String * v1207 = fn17(v831,v1172);
arc(v1207,1);
arc(v1170,0);
v1170 = v1207;
arc(v1207,0);
int64_t v1208 = 2LL;
int64_t v1209 = calc('+',v1168,v1208,784);
v1168 = v1209;
}
int64_t v1210 = 0LL;
String * v1211 = fn22(v825,v831,v1168,v843,v1170,v1210);
String * v1212 = v1211;
arc(v1212,1);
arc(v1211,0);
static String literal1213 = {0,"",0}; String *v1213 = &literal1213;
int64_t v1214 = same(v1212,v1213);
if (v1214) {
Results27 result1215;
int64_t v1216 = -1LL;
result1215.r0 = v1216;
result1215.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1212,0);
arc(v1172,0);
arc(v1170,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1215.r2 = v831;
return result1215;
}
int64_t v1217 = v1168 == v832;
int64_t v1218 = v1217; if (v1218) {
int64_t v1219 = 1LL;
int64_t v1220 = calc('+',v832,v1219,788);
String * v1221 = fn76(v830,v1220);
static String literal1222 = {0,"\050",1}; String *v1222 = &literal1222;
int64_t v1223 = same(v1221,v1222);
arc(v1221,0);
v1218 = v1223; }
int64_t v1224 = v1218; if (v1224) {
static String literal1225 = {0,"\166\157\151\144",4}; String *v1225 = &literal1225;
int64_t v1226 = !same(v1212,v1225);
v1224 = v1226; }
if (v1224) {
Results27 result1227;
int64_t v1228 = 1LL;
int64_t v1229 = calc('+',v832,v1228,789);
static String literal1230 = {0,"\105\060\062\060",4}; String *v1230 = &literal1230;
int64_t v1231 = fn16(v830,v832,v1229,v1230);
result1227.r0 = v1231;
result1227.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1212,0);
arc(v1172,0);
arc(v1170,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1227.r2 = v831;
return result1227;
}
int64_t v1232 = fn20(v1212,v1170);
int64_t v1233 = !v1232;
if (v1233) {
Results27 result1234;
static String literal1235 = {0,"\105\060\061\060",4}; String *v1235 = &literal1235;
int64_t v1236 = fn16(v830,v1168,v843,v1235);
result1234.r0 = v1236;
result1234.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arc(v1212,0);
arc(v1172,0);
arc(v1170,0);
arc(v845,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1234.r2 = v831;
return result1234;
}
static String literal1237 = {0,"",0}; String *v1237 = &literal1237;
int64_t v1238 = !same(v1170,v1237);
if (v1238) {
static String literal1239 = {0,"\146\141\143\164\040",5}; String *v1239 = &literal1239;
Part part1240 = view(v1239);
Part part1241 = view(v1172);
Part parts1242[] = {part1240,part1241,}; String *v1242 = build_string(parts1242,2,793,35,20057,20071);
Map v1243 = map_delete(v831,v1242);
arcMap(v1243,1);
arcMap(v831,0);
v831 = v1243;
arcMap(v1243,0);
arc(v1242,0);
}
int64_t v1244 = 1LL;
int64_t v1245 = calc('+',v843,v1244,794);
v832 = v1245;
arc(v1212,0);
arc(v1172,0);
arc(v1170,0);
arc(v845,0);
}
int64_t v1246 = !v834;
int64_t v1247 = v1246; if (v1247) {
int64_t v1248 = fn26(v830,v831,v827);
int64_t v1249 = 0LL;
int64_t v1250 = v1248 < v1249;
v1247 = v1250; }
if (v1247) {
Results27 result1251;
int64_t v1252 = -1LL;
result1251.r0 = v1252;
result1251.r1 = v834;
arcMap(v831,1);
ioCleanup(ioMark);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1251.r2 = v831;
return result1251;
}
Results27 result1253;
int64_t v1254 = 1LL;
int64_t v1255 = calc('+',v832,v1254,797);
result1253.r0 = v1255;
result1253.r1 = v834;
Map v1256 = fn24(v826,v831,v831);
arcMap(v1256,1);
ioCleanup(ioMark);
arcMap(v1256,0);
arcMap(v831,0);
arcRecord6(v830,0);
arcMap(v826,0);
arcRecord0(v825,0);
result1253.r2 = v1256;
return result1253;
}
static int64_t fn28(Record6 v1257) {
arcRecord6(v1257,1);
int64_t ioMark = ioSerial;
restart: ;
Map v1258 = {0};
Map v1259 = v1258;
arcMap(v1259,1);
arcMap(v1258,0);
List v1260 = {0};
List v1261 = v1260;
arcList(v1261,1);
arcList(v1260,0);
List v1262 = v1257.f3;
List v1263 = v1262;
arcList(v1263,1);
for (int64_t v1264=0; v1264<v1263.length; ++v1264) {
Record4 v1265; memcpy(&v1265,v1263.store->items+v1264*sizeof v1265,sizeof v1265);
arcRecord4(v1265,1);
String * v1266 = v1265.f0;
static String literal1267 = {0,"\114\105\101\122\116\040\111\124\040\127\105\114\114",13}; String *v1267 = &literal1267;
int64_t v1268 = same(v1266,v1267);
if (v1268) {
int64_t v1269 = 1LL;
int64_t v1270 = calc('+',v1264,v1269,805);
String * v1271 = fn77(v1257,v1270);
int64_t v1272 = 1LL;
int64_t v1273 = calc('+',v1264,v1272,805);
Map v1274 = map_put(v1259,v1271,&v1273,sizeof v1273,0);
arcMap(v1274,1);
arcMap(v1259,0);
v1259 = v1274;
arcMap(v1274,0);
arc(v1271,0);
List v1275 = list_append(v1261,&v1264,sizeof v1264,0);
arcList(v1275,1);
arcList(v1261,0);
v1261 = v1275;
arcList(v1275,0);
}
String * v1276 = v1265.f0;
static String literal1277 = {0,"\111\124\047\123\040\123\110\117\127\124\111\115\105",13}; String *v1277 = &literal1277;
int64_t v1278 = same(v1276,v1277);
if (v1278) {
List v1279 = list_append(v1261,&v1264,sizeof v1264,0);
arcList(v1279,1);
arcList(v1261,0);
v1261 = v1279;
arcList(v1279,0);
}
String * v1280 = v1265.f0;
static String literal1281 = {0,"\127\110\101\124\040\124\110\105\040\110\105\114\114\040\101\122\105\040\131\117\125",21}; String *v1281 = &literal1281;
int64_t v1282 = same(v1280,v1281);
if (v1282) {
int64_t v1283 = 1LL;
int64_t v1284 = calc('+',v1264,v1283,810);
String * v1285 = fn77(v1257,v1284);
String * v1286 = v1285;
arc(v1286,1);
arc(v1285,0);
int64_t v1287 = fn80(v1257,v1264);
int64_t v1288 = 2LL;
int64_t v1289 = calc('+',v1287,v1288,811);
int64_t v1290 = v1289;
int64_t v1291 = 0LL;
int64_t v1292 = v1291;
for (;;) {
String * v1293 = fn76(v1257,v1290);
static String literal1294 = {0,"\104\105\104\105\116\124",6}; String *v1294 = &literal1294;
int64_t v1295 = !same(v1293,v1294);
arc(v1293,0);
if (!v1295) break;
Part part1296 = view(v1286);
static String literal1297 = {0,"\056",1}; String *v1297 = &literal1297;
Part part1298 = view(v1297);
String * v1299 = fn77(v1257,v1290);
Part part1300 = view(v1299);
Part parts1301[] = {part1296,part1298,part1300,}; String *v1301 = build_string(parts1301,3,814,54,21049,21073);
Map v1302 = map_put(v1259,v1301,&v1290,sizeof v1290,0);
arcMap(v1302,1);
arcMap(v1259,0);
v1259 = v1302;
arcMap(v1302,0);
arc(v1301,0);
arc(v1299,0);
int64_t v1303 = 1LL;
int64_t v1304 = calc('+',v1292,v1303,815);
v1292 = v1304;
int64_t v1305 = fn80(v1257,v1290);
int64_t v1306 = 1LL;
int64_t v1307 = calc('+',v1305,v1306,816);
v1290 = v1307;
}
static String literal1308 = {0,"\145\156\165\155\040",5}; String *v1308 = &literal1308;
Part part1309 = view(v1308);
Part part1310 = view(v1286);
Part parts1311[] = {part1309,part1310,}; String *v1311 = build_string(parts1311,2,817,50,21192,21206);
Map v1312 = map_put(v1259,v1311,&v1292,sizeof v1292,0);
arcMap(v1312,1);
arcMap(v1259,0);
v1259 = v1312;
arcMap(v1312,0);
arc(v1311,0);
arc(v1286,0);
}
arcRecord4(v1265,0);
}
arcList(v1263,0);
List v1313 = v1261;
arcList(v1313,1);
for (int64_t v1314=0; v1314<v1313.length; ++v1314) {
int64_t v1315; memcpy(&v1315,v1313.store->items+v1314*sizeof v1315,sizeof v1315);
String * v1316 = fn76(v1257,v1315);
static String literal1317 = {0,"\111\124\047\123\040\123\110\117\127\124\111\115\105",13}; String *v1317 = &literal1317;
int64_t v1318 = same(v1316,v1317);
int64_t v1319 = v1318;
arc(v1316,0);
int64_t v1320 = v1319; if (!v1320) {
int64_t v1321 = 1LL;
int64_t v1322 = calc('-',v1315,v1321,820);
String * v1323 = fn76(v1257,v1322);
static String literal1324 = {0,"\104\117\040\111\124",5}; String *v1324 = &literal1324;
int64_t v1325 = same(v1323,v1324);
arc(v1323,0);
v1320 = v1325; }
int64_t v1326 = v1320;
Map v1327 = {0};
Map v1328 = v1327;
arcMap(v1328,1);
arcMap(v1327,0);
int64_t v1329 = fn80(v1257,v1315);
int64_t v1330 = v1329;
int64_t v1331 = v1315;
int64_t v1332 = !v1319;
if (v1332) {
int64_t v1333 = 3LL;
int64_t v1334 = calc('+',v1315,v1333,825);
int64_t v1335 = v1334;
static String literal1336 = {0,"\051",1}; String *v1336 = &literal1336;
int64_t v1337 = fn18(v1257,v1335,v1330,v1336);
int64_t v1338 = v1337;
for (;;) {
int64_t v1339 = v1335 < v1338;
if (!v1339) break;
static String literal1340 = {0,"\054",1}; String *v1340 = &literal1340;
int64_t v1341 = fn18(v1257,v1335,v1338,v1340);
int64_t v1342 = v1341;
String * v1343 = fn77(v1257,v1335);
int64_t v1344 = 2LL;
int64_t v1345 = calc('+',v1335,v1344,829);
String * v1346 = fn81(v1257,v1345,v1342);
Map v1347 = fn23(v1328,v1343,v1346);
arcMap(v1347,1);
arcMap(v1328,0);
v1328 = v1347;
arcMap(v1347,0);
arc(v1346,0);
arc(v1343,0);
int64_t v1348 = 1LL;
int64_t v1349 = calc('+',v1342,v1348,830);
v1335 = v1349;
}
int64_t v1350 = 1LL;
int64_t v1351 = calc('+',v1338,v1350,831);
v1331 = v1351;
}
Record0 v1352 = {v1257,v1259,v1331,v1326};
Record0 v1353 = v1352;
arcRecord0(v1353,1);
int64_t v1354 = 2LL;
int64_t v1355 = calc('+',v1330,v1354,833);
int64_t v1356 = 0LL;
Results27 v1357 = fn27(v1353,v1328,v1355,v1356);
int64_t v1358 = v1357.r0;
int64_t v1359 = v1357.r1;
Map v1360 = v1357.r2;
arcMap(v1360,0);
int64_t v1361 = 0LL;
int64_t v1362 = v1358 < v1361;
if (v1362) {
int64_t v1363 = 1LL;
ioCleanup(ioMark);
arcRecord0(v1353,0);
arcMap(v1328,0);
arcList(v1313,0);
arcList(v1261,0);
arcMap(v1259,0);
arcRecord6(v1257,0);
return v1363;
}
int64_t v1364 = !v1319;
int64_t v1365 = v1364; if (v1365) {
int64_t v1366 = !v1359;
v1365 = v1366; }
if (v1365) {
int64_t v1367 = 1LL;
int64_t v1368 = calc('+',v1315,v1367,837);
int64_t v1369 = 2LL;
int64_t v1370 = calc('+',v1315,v1369,837);
static String literal1371 = {0,"\105\060\062\062",4}; String *v1371 = &literal1371;
int64_t v1372 = fn16(v1257,v1368,v1370,v1371);
(void)v1372;
int64_t v1373 = 1LL;
ioCleanup(ioMark);
arcRecord0(v1353,0);
arcMap(v1328,0);
arcList(v1313,0);
arcList(v1261,0);
arcMap(v1259,0);
arcRecord6(v1257,0);
return v1373;
}
arcRecord0(v1353,0);
arcMap(v1328,0);
}
arcList(v1313,0);
Map v1374 = {0};
Map v1375 = v1374;
arcMap(v1375,1);
arcMap(v1374,0);
int64_t v1376 = 1LL;
int64_t v1377 = v1376;
for (;;) {
if (!v1377) break;
int64_t v1378 = 0LL;
v1377 = v1378;
List v1379 = v1261;
arcList(v1379,1);
for (int64_t v1380=0; v1380<v1379.length; ++v1380) {
int64_t v1381; memcpy(&v1381,v1379.store->items+v1380*sizeof v1381,sizeof v1381);
int64_t v1382 = 1LL;
int64_t v1383 = calc('-',v1381,v1382,845);
String * v1384 = fn76(v1257,v1383);
static String literal1385 = {0,"\104\117\040\111\124",5}; String *v1385 = &literal1385;
int64_t v1386 = !same(v1384,v1385);
int64_t v1387 = v1386; if (!v1387) {
int64_t v1388 = 1LL;
int64_t v1389 = calc('+',v1381,v1388,845);
String * v1390 = fn77(v1257,v1389);
OptInt v1391 = {0}; v1391.present = map_get(v1375,v1390,&v1391.value);
int64_t v1392 = v1391.present;
arc(v1390,0);
v1387 = v1392; }
arc(v1384,0);
if (v1387) {
continue;
}
int64_t v1393 = fn80(v1257,v1381);
int64_t v1394 = 2LL;
int64_t v1395 = calc('+',v1393,v1394,847);
int64_t v1396 = v1395;
int64_t v1397 = 1LL;
int64_t v1398 = v1397;
for (;;) {
int64_t v1399 = 0LL;
int64_t v1400 = v1398 > v1399;
if (!v1400) break;
String * v1401 = fn76(v1257,v1396);
String * v1402 = v1401;
arc(v1402,1);
arc(v1401,0);
static String literal1403 = {0,"\111\116\104\105\116\124",6}; String *v1403 = &literal1403;
int64_t v1404 = same(v1402,v1403);
if (v1404) {
int64_t v1405 = 1LL;
int64_t v1406 = calc('+',v1398,v1405,852);
v1398 = v1406;
}
static String literal1407 = {0,"\104\105\104\105\116\124",6}; String *v1407 = &literal1407;
int64_t v1408 = same(v1402,v1407);
if (v1408) {
int64_t v1409 = 1LL;
int64_t v1410 = calc('-',v1398,v1409,854);
v1398 = v1410;
}
static String literal1411 = {0,"\124\101\114\113\040\124\117\040\124\110\105\040\110\101\116\104",16}; String *v1411 = &literal1411;
int64_t v1412 = same(v1402,v1411);
int64_t v1413 = v1412; if (!v1413) {
static String literal1414 = {0,"\116\101\115\105",4}; String *v1414 = &literal1414;
int64_t v1415 = same(v1402,v1414);
int64_t v1416 = v1415; if (v1416) {
int64_t v1417 = 1LL;
int64_t v1418 = calc('+',v1396,v1417,855);
String * v1419 = fn76(v1257,v1418);
static String literal1420 = {0,"\050",1}; String *v1420 = &literal1420;
int64_t v1421 = same(v1419,v1420);
arc(v1419,0);
v1416 = v1421; }
int64_t v1422 = v1416; if (v1422) {
String * v1423 = fn77(v1257,v1396);
OptInt v1424 = {0}; v1424.present = map_get(v1375,v1423,&v1424.value);
int64_t v1425 = v1424.present;
arc(v1423,0);
v1422 = v1425; }
v1413 = v1422; }
if (v1413) {
int64_t v1426 = 1LL;
int64_t v1427 = calc('+',v1381,v1426,856);
String * v1428 = fn77(v1257,v1427);
Map v1429 = map_put(v1375,v1428,&v1381,sizeof v1381,0);
arcMap(v1429,1);
arcMap(v1375,0);
v1375 = v1429;
arcMap(v1429,0);
arc(v1428,0);
int64_t v1430 = 1LL;
v1377 = v1430;
arc(v1402,0);
goto exit1431;
}
int64_t v1432 = 1LL;
int64_t v1433 = calc('+',v1396,v1432,859);
v1396 = v1433;
arc(v1402,0);
}
exit1431: ;
}
arcList(v1379,0);
}
List v1434 = v1261;
arcList(v1434,1);
for (int64_t v1435=0; v1435<v1434.length; ++v1435) {
int64_t v1436; memcpy(&v1436,v1434.store->items+v1435*sizeof v1436,sizeof v1436);
int64_t v1437 = 1LL;
int64_t v1438 = calc('-',v1436,v1437,861);
String * v1439 = fn76(v1257,v1438);
static String literal1440 = {0,"\104\117\040\111\124",5}; String *v1440 = &literal1440;
int64_t v1441 = same(v1439,v1440);
int64_t v1442 = v1441; if (v1442) {
int64_t v1443 = 1LL;
int64_t v1444 = calc('+',v1436,v1443,861);
String * v1445 = fn77(v1257,v1444);
OptInt v1446 = {0}; v1446.present = map_get(v1375,v1445,&v1446.value);
int64_t v1447 = !v1446.present;
arc(v1445,0);
v1442 = v1447; }
arc(v1439,0);
if (v1442) {
int64_t v1448 = 1LL;
int64_t v1449 = calc('+',v1436,v1448,862);
int64_t v1450 = 2LL;
int64_t v1451 = calc('+',v1436,v1450,862);
static String literal1452 = {0,"\105\060\062\063",4}; String *v1452 = &literal1452;
int64_t v1453 = fn16(v1257,v1449,v1451,v1452);
(void)v1453;
int64_t v1454 = 1LL;
ioCleanup(ioMark);
arcList(v1434,0);
arcMap(v1375,0);
arcList(v1261,0);
arcMap(v1259,0);
arcRecord6(v1257,0);
return v1454;
}
}
arcList(v1434,0);
int64_t v1455 = 0LL;
ioCleanup(ioMark);
arcMap(v1375,0);
arcList(v1261,0);
arcMap(v1259,0);
arcRecord6(v1257,0);
return v1455;
}
static Record9 fn29(Record6 v1456,int64_t v1457,int64_t v1458,String * v1459,String * v1460,String * v1461,String * v1462) {
arcRecord6(v1456,1);
arc(v1459,1);
arc(v1460,1);
arc(v1461,1);
arc(v1462,1);
int64_t ioMark = ioSerial;
restart: ;
List v1463 = v1456.f3;
if (v1457 < 0 || v1457 >= v1463.length) {fprintf(stderr,"line 867: list range out of bounds%c",10); exit(1);}
Record4 v1464; memcpy(&v1464,v1463.store->items+v1457*sizeof v1464,sizeof v1464);
int64_t v1465 = v1464.f1;
int64_t v1466 = v1465;
int64_t v1467 = 1LL;
int64_t v1468 = v1467;
int64_t v1469 = 1LL;
int64_t v1470 = v1469;
int64_t v1471 = 0LL;
int64_t v1472 = v1471;
for (;;) {
int64_t v1473 = v1472 < v1466;
if (!v1473) break;
int64_t v1474 = 1LL;
int64_t v1475 = calc('+',v1470,v1474,872);
v1470 = v1475;
String * v1476 = v1456.f2;
int64_t v1477 = at_byte(v1476,v1472,873);
int64_t v1478 = 10LL;
int64_t v1479 = v1477 == v1478;
if (v1479) {
int64_t v1480 = 1LL;
int64_t v1481 = calc('+',v1468,v1480,874);
v1468 = v1481;
int64_t v1482 = 1LL;
v1470 = v1482;
}
int64_t v1483 = 1LL;
int64_t v1484 = calc('+',v1472,v1483,876);
v1472 = v1484;
}
char tmp1485[21]; Part part1485 = decimal(tmp1485,v1468);
Part parts1486[] = {part1485,}; String *v1486 = build_string(parts1486,1,877,25,491,499);
String * v1487 = v1486;
arc(v1487,1);
arc(v1486,0);
static String literal1488 = {0,"\163\164\162\151\156\147\056\143\157\156\143\141\164",13}; String *v1488 = &literal1488;
int64_t v1489 = same(v1460,v1488);
if (v1489) {
char tmp1490[21]; Part part1490 = decimal(tmp1490,v1468);
static String literal1491 = {0,"\054",1}; String *v1491 = &literal1491;
Part part1492 = view(v1491);
char tmp1493[21]; Part part1493 = decimal(tmp1493,v1470);
static String literal1494 = {0,"\054",1}; String *v1494 = &literal1494;
Part part1495 = view(v1494);
char tmp1496[21]; Part part1496 = decimal(tmp1496,v1466);
static String literal1497 = {0,"\054",1}; String *v1497 = &literal1497;
Part part1498 = view(v1497);
List v1499 = v1456.f3;
if (v1458 < 0 || v1458 >= v1499.length) {fprintf(stderr,"line 879: list range out of bounds%c",10); exit(1);}
Record4 v1500; memcpy(&v1500,v1499.store->items+v1458*sizeof v1500,sizeof v1500);
int64_t v1501 = v1500.f2;
char tmp1502[21]; Part part1502 = decimal(tmp1502,v1501);
Part parts1503[] = {part1490,part1492,part1493,part1495,part1496,part1498,part1502,}; String *v1503 = build_string(parts1503,7,879,16,568,614);
arc(v1503,1);
arc(v1487,0);
v1487 = v1503;
arc(v1503,0);
}
int64_t v1504 = -1LL;
int64_t v1505 = -1LL;
Record9 v1506 = {v1459,v1460,v1461,v1462,v1504,v1505,v1487};
arcRecord9(v1506,1);
ioCleanup(ioMark);
arc(v1487,0);
arc(v1462,0);
arc(v1461,0);
arc(v1460,0);
arc(v1459,0);
arcRecord6(v1456,0);
return v1506;
}
static String * fn30(String * v1507) {
arc(v1507,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal1508 = {0,"\040\166\157\151\144",5}; String *v1508 = &literal1508;
int64_t v1509 = same(v1507,v1508);
if (v1509) {
static String literal1510 = {0,"\166\157\151\144",4}; String *v1510 = &literal1510;
arc(v1510,1);
ioCleanup(ioMark);
arc(v1507,0);
return v1510;
}
int64_t v1511 = fn89(v1507);
if (v1511) {
static String literal1512 = {0,"\123\164\162\151\156\147\040\052",8}; String *v1512 = &literal1512;
arc(v1512,1);
ioCleanup(ioMark);
arc(v1507,0);
return v1512;
}
static String literal1513 = {0,"\040\146\154\157\141\164",6}; String *v1513 = &literal1513;
int64_t v1514 = same(v1507,v1513);
if (v1514) {
static String literal1515 = {0,"\144\157\165\142\154\145",6}; String *v1515 = &literal1515;
arc(v1515,1);
ioCleanup(ioMark);
arc(v1507,0);
return v1515;
}
static String literal1516 = {0,"\151\156\164\066\064\137\164",7}; String *v1516 = &literal1516;
arc(v1516,1);
ioCleanup(ioMark);
arc(v1507,0);
return v1516;
}
static String * fn31(int64_t v1517,String * v1518) {
arc(v1518,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v1519 = fn89(v1518);
if (v1519) {
static String literal1520 = {0,"\163",1}; String *v1520 = &literal1520;
Part part1521 = view(v1520);
char tmp1522[21]; Part part1522 = decimal(tmp1522,v1517);
static String literal1523 = {0,"\056\160",2}; String *v1523 = &literal1523;
Part part1524 = view(v1523);
Part parts1525[] = {part1521,part1522,part1524,}; String *v1525 = build_string(parts1525,3,893,22,1111,1119);
arc(v1525,1);
ioCleanup(ioMark);
arc(v1525,0);
arc(v1518,0);
return v1525;
}
static String literal1526 = {0,"\040\146\154\157\141\164",6}; String *v1526 = &literal1526;
int64_t v1527 = same(v1518,v1526);
if (v1527) {
static String literal1528 = {0,"\163",1}; String *v1528 = &literal1528;
Part part1529 = view(v1528);
char tmp1530[21]; Part part1530 = decimal(tmp1530,v1517);
static String literal1531 = {0,"\056\146",2}; String *v1531 = &literal1531;
Part part1532 = view(v1531);
Part parts1533[] = {part1529,part1530,part1532,}; String *v1533 = build_string(parts1533,3,895,22,1183,1191);
arc(v1533,1);
ioCleanup(ioMark);
arc(v1533,0);
arc(v1518,0);
return v1533;
}
static String literal1534 = {0,"\163",1}; String *v1534 = &literal1534;
Part part1535 = view(v1534);
char tmp1536[21]; Part part1536 = decimal(tmp1536,v1517);
static String literal1537 = {0,"\056\151",2}; String *v1537 = &literal1537;
Part part1538 = view(v1537);
Part parts1539[] = {part1535,part1536,part1538,}; String *v1539 = build_string(parts1539,3,896,18,1209,1217);
arc(v1539,1);
ioCleanup(ioMark);
arc(v1539,0);
arc(v1518,0);
return v1539;
}
static String * fn32(Record3 v1540,String * v1541) {
arcRecord3(v1540,1);
arc(v1541,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal1542 = {0,"",0}; String *v1542 = &literal1542;
String * v1543 = v1542;
arc(v1543,1);
int64_t v1544 = 1LL;
int64_t v1545 = v1544;
for (;;) {
List v1546 = v1540.f4;
int64_t v1547 = v1546.length;
int64_t v1548 = v1545 < v1547;
int64_t v1549 = v1548; if (v1549) {
List v1550 = v1540.f4;
if (v1545 < 0 || v1545 >= v1550.length) {fprintf(stderr,"line 901: list range out of bounds%c",10); exit(1);}
Record9 v1551; memcpy(&v1551,v1550.store->items+v1545*sizeof v1551,sizeof v1551);
String * v1552 = v1551.f0;
static String literal1553 = {0,"\160\141\162\141\155",5}; String *v1553 = &literal1553;
int64_t v1554 = same(v1552,v1553);
v1549 = v1554; }
if (!v1549) break;
int64_t v1555 = 1LL;
int64_t v1556 = v1545 > v1555;
if (v1556) {
static String literal1557 = {0,"\054",1}; String *v1557 = &literal1557;
Part part1558 = view(v1557);
Part part1559 = view(v1543);
Part parts1560[] = {part1558,part1559,}; String *v1560 = build_string(parts1560,2,903,20,1446,1455);
arc(v1560,1);
arc(v1543,0);
v1543 = v1560;
arc(v1560,0);
}
List v1561 = v1540.f4;
if (v1545 < 0 || v1545 >= v1561.length) {fprintf(stderr,"line 904: list range out of bounds%c",10); exit(1);}
Record9 v1562; memcpy(&v1562,v1561.store->items+v1545*sizeof v1562,sizeof v1562);
String * v1563 = v1562.f3;
String * v1564 = fn30(v1563);
Part part1565 = view(v1564);
static String literal1566 = {0,"\040\166",2}; String *v1566 = &literal1566;
Part part1567 = view(v1566);
char tmp1568[21]; Part part1568 = decimal(tmp1568,v1545);
Part part1569 = view(v1543);
Part parts1570[] = {part1565,part1567,part1568,part1569,}; String *v1570 = build_string(parts1570,4,904,16,1471,1507);
arc(v1570,1);
arc(v1543,0);
v1543 = v1570;
arc(v1570,0);
arc(v1564,0);
int64_t v1571 = 1LL;
int64_t v1572 = calc('+',v1545,v1571,905);
v1545 = v1572;
}
static String literal1573 = {0,"",0}; String *v1573 = &literal1573;
int64_t v1574 = same(v1543,v1573);
if (v1574) {
static String literal1575 = {0,"\166\157\151\144",4}; String *v1575 = &literal1575;
arc(v1575,1);
arc(v1543,0);
v1543 = v1575;
}
static String literal1576 = {0,"\163\164\141\164\151\143\040",7}; String *v1576 = &literal1576;
Part part1577 = view(v1576);
static String literal1578 = {0,"\040",1}; String *v1578 = &literal1578;
Part part1579 = view(v1578);
String * v1580 = v1540.f2;
Part part1581 = view(v1580);
Part parts1582[] = {part1579,part1581,}; String *v1582 = build_string(parts1582,2,908,33,1616,1629);
String * v1583 = fn30(v1582);
Part part1584 = view(v1583);
static String literal1585 = {0,"\040",1}; String *v1585 = &literal1585;
Part part1586 = view(v1585);
Part part1587 = view(v1541);
static String literal1588 = {0,"\050",1}; String *v1588 = &literal1588;
Part part1589 = view(v1588);
Part part1590 = view(v1543);
static String literal1591 = {0,"\051",1}; String *v1591 = &literal1591;
Part part1592 = view(v1591);
Part parts1593[] = {part1577,part1584,part1586,part1587,part1589,part1590,part1592,}; String *v1593 = build_string(parts1593,7,908,18,1601,1649);
arc(v1593,1);
ioCleanup(ioMark);
arc(v1593,0);
arc(v1583,0);
arc(v1582,0);
arc(v1543,0);
arc(v1541,0);
arcRecord3(v1540,0);
return v1593;
}
static Results33 fn33(String * v1594) {
arc(v1594,1);
int64_t ioMark = ioSerial;
restart: ;
String *v1595 = encode(v1594);
String * v1596 = v1595;
arc(v1596,1);
arc(v1595,0);
int64_t v1597 = 1LL;
int64_t v1598 = v1597;
int64_t v1599 = 0LL;
int64_t v1600 = v1599;
static String literal1601 = {0,"",0}; String *v1601 = &literal1601;
String * v1602 = v1601;
arc(v1602,1);
for (;;) {
int64_t v1603 = byte_length(v1596);
int64_t v1604 = 1LL;
int64_t v1605 = calc('-',v1603,v1604,916);
int64_t v1606 = v1598 < v1605;
if (!v1606) break;
int64_t v1607 = at_byte(v1596,v1598,917);
int64_t v1608 = v1607;
int64_t v1609 = 1LL;
int64_t v1610 = calc('+',v1598,v1609,918);
v1598 = v1610;
int64_t v1611 = 92LL;
int64_t v1612 = v1608 == v1611;
if (v1612) {
int64_t v1613 = at_byte(v1596,v1598,920);
v1608 = v1613;
int64_t v1614 = 1LL;
int64_t v1615 = calc('+',v1598,v1614,921);
v1598 = v1615;
int64_t v1616 = 110LL;
int64_t v1617 = v1608 == v1616;
if (v1617) {
int64_t v1618 = 10LL;
v1608 = v1618;
}
int64_t v1619 = 114LL;
int64_t v1620 = v1608 == v1619;
if (v1620) {
int64_t v1621 = 13LL;
v1608 = v1621;
}
int64_t v1622 = 116LL;
int64_t v1623 = v1608 == v1622;
if (v1623) {
int64_t v1624 = 9LL;
v1608 = v1624;
}
}
Part part1625 = view(v1602);
static String literal1626 = {0,"\134",1}; String *v1626 = &literal1626;
Part part1627 = view(v1626);
int64_t v1628 = 64LL;
int64_t v1629 = calc('/',v1608,v1628,928);
char tmp1630[21]; Part part1630 = decimal(tmp1630,v1629);
int64_t v1631 = 8LL;
int64_t v1632 = calc('/',v1608,v1631,928);
int64_t v1633 = 8LL;
int64_t v1634 = calc('%',v1632,v1633,928);
char tmp1635[21]; Part part1635 = decimal(tmp1635,v1634);
int64_t v1636 = 8LL;
int64_t v1637 = calc('%',v1608,v1636,928);
char tmp1638[21]; Part part1638 = decimal(tmp1638,v1637);
Part parts1639[] = {part1625,part1627,part1630,part1635,part1638,}; String *v1639 = build_string(parts1639,5,928,15,2298,2333);
arc(v1639,1);
arc(v1602,0);
v1602 = v1639;
arc(v1639,0);
int64_t v1640 = 1LL;
int64_t v1641 = calc('+',v1600,v1640,929);
v1600 = v1641;
}
Results33 result1642;
arc(v1602,1);
result1642.r0 = v1602;
ioCleanup(ioMark);
arc(v1602,0);
arc(v1596,0);
arc(v1594,0);
result1642.r1 = v1600;
return result1642;
}
static void fn34(Record9 v1643,int64_t v1644,String * v1645) {
arcRecord9(v1643,1);
arc(v1645,1);
int64_t ioMark = ioSerial;
restart: ;
String * v1646 = v1643.f1;
String * v1647 = v1646;
arc(v1647,1);
String * v1648 = v1643.f3;
static String literal1649 = {0,"\040\163\164\162\151\156\147",7}; String *v1649 = &literal1649;
int64_t v1650 = same(v1648,v1649);
if (v1650) {
Results33 v1651 = fn33(v1647);
String * v1652 = v1651.r0;
int64_t v1653 = v1651.r1;
static String literal1654 = {0,"\163\164\141\164\151\143\040\123\164\162\151\156\147\040\154\151\164\145\162\141\154",21}; String *v1654 = &literal1654;
Part part1655 = view(v1654);
char tmp1656[21]; Part part1656 = decimal(tmp1656,v1644);
static String literal1657 = {0,"\040\075\040\173\060\054\042",7}; String *v1657 = &literal1657;
Part part1658 = view(v1657);
Part part1659 = view(v1652);
static String literal1660 = {0,"\042\054",2}; String *v1660 = &literal1660;
Part part1661 = view(v1660);
char tmp1662[21]; Part part1662 = decimal(tmp1662,v1653);
static String literal1663 = {0,"\175\073\040",3}; String *v1663 = &literal1663;
Part part1664 = view(v1663);
Part part1665 = view(v1645);
static String literal1666 = {0,"\040\075\040\046\154\151\164\145\162\141\154",11}; String *v1666 = &literal1666;
Part part1667 = view(v1666);
char tmp1668[21]; Part part1668 = decimal(tmp1668,v1644);
static String literal1669 = {0,"\073",1}; String *v1669 = &literal1669;
Part part1670 = view(v1669);
Part parts1671[] = {part1655,part1656,part1658,part1659,part1661,part1662,part1664,part1665,part1667,part1668,part1670,}; String *v1671 = build_string(parts1671,11,936,26,2604,2681);
fwrite(v1671->bytes,1,v1671->length,stdout); putchar(10);
arc(v1671,0);
ioCleanup(ioMark);
arc(v1652,0);
arc(v1647,0);
arc(v1645,0);
arcRecord9(v1643,0);
return;
}
String * v1672 = v1643.f3;
static String literal1673 = {0,"\040\142\157\157\154",5}; String *v1673 = &literal1673;
int64_t v1674 = same(v1672,v1673);
if (v1674) {
int64_t v1675 = 0LL;
int64_t v1676 = v1675;
static String literal1677 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; String *v1677 = &literal1677;
int64_t v1678 = same(v1647,v1677);
if (v1678) {
int64_t v1679 = 1LL;
v1676 = v1679;
}
Part part1680 = view(v1645);
static String literal1681 = {0,"\040\075\040",3}; String *v1681 = &literal1681;
Part part1682 = view(v1681);
char tmp1683[21]; Part part1683 = decimal(tmp1683,v1676);
static String literal1684 = {0,"\073",1}; String *v1684 = &literal1684;
Part part1685 = view(v1684);
Part parts1686[] = {part1680,part1682,part1683,part1685,}; String *v1686 = build_string(parts1686,4,942,26,2874,2889);
fwrite(v1686->bytes,1,v1686->length,stdout); putchar(10);
arc(v1686,0);
ioCleanup(ioMark);
arc(v1647,0);
arc(v1645,0);
arcRecord9(v1643,0);
return;
}
String * v1687 = v1643.f3;
static String literal1688 = {0,"\040\146\154\157\141\164",6}; String *v1688 = &literal1688;
int64_t v1689 = same(v1687,v1688);
if (v1689) {
Part part1690 = view(v1645);
static String literal1691 = {0,"\040\075\040",3}; String *v1691 = &literal1691;
Part part1692 = view(v1691);
Part part1693 = view(v1647);
static String literal1694 = {0,"\073",1}; String *v1694 = &literal1694;
Part part1695 = view(v1694);
Part parts1696[] = {part1690,part1692,part1693,part1695,}; String *v1696 = build_string(parts1696,4,945,26,2985,3002);
fwrite(v1696->bytes,1,v1696->length,stdout); putchar(10);
arc(v1696,0);
ioCleanup(ioMark);
arc(v1647,0);
arc(v1645,0);
arcRecord9(v1643,0);
return;
}
String *v1697 = encode(v1647);
String * v1698 = v1697;
arc(v1698,1);
arc(v1697,0);
int64_t v1699 = 0LL;
int64_t v1700 = v1699;
for (;;) {
int64_t v1701 = 1LL;
int64_t v1702 = calc('+',v1700,v1701,949);
int64_t v1703 = byte_length(v1698);
int64_t v1704 = v1702 < v1703;
int64_t v1705 = v1704; if (v1705) {
int64_t v1706 = at_byte(v1698,v1700,949);
int64_t v1707 = 48LL;
int64_t v1708 = v1706 == v1707;
v1705 = v1708; }
if (!v1705) break;
int64_t v1709 = 1LL;
int64_t v1710 = calc('+',v1700,v1709,950);
v1700 = v1710;
}
int64_t v1711 = byte_length(v1698);
String *v1712 = slice(v1698,v1700,v1711,951,951,38,3219,3263);
OptString v1713 = decode(v1712);
OptString v1714 = v1713;
if (v1714.present) arc(v1714.value,1);
if (v1713.present) arc(v1713.value,0);
arc(v1712,0);
int64_t v1715 = v1714.present;
if (v1715) {
static String literal1716 = {0,"\071\062\062\063\063\067\062\060\063\066\070\065\064\067\067\065\070\060\070",19}; String *v1716 = &literal1716;
String * v1717 = v1714.value;
int64_t v1718 = same(v1717,v1716);
if (v1718) {
Part part1719 = view(v1645);
static String literal1720 = {0,"\040\075\040\111\116\124\066\064\137\115\111\116\073",13}; String *v1720 = &literal1720;
Part part1721 = view(v1720);
Part parts1722[] = {part1719,part1721,}; String *v1722 = build_string(parts1722,2,954,30,3406,3427);
fwrite(v1722->bytes,1,v1722->length,stdout); putchar(10);
arc(v1722,0);
}
else {
Part part1723 = view(v1645);
static String literal1724 = {0,"\040\075\040",3}; String *v1724 = &literal1724;
Part part1725 = view(v1724);
String * v1726 = v1714.value;
Part part1727 = view(v1726);
static String literal1728 = {0,"\114\114\073",3}; String *v1728 = &literal1728;
Part part1729 = view(v1728);
Part parts1730[] = {part1723,part1725,part1727,part1729,}; String *v1730 = build_string(parts1730,4,956,30,3477,3499);
fwrite(v1730->bytes,1,v1730->length,stdout); putchar(10);
arc(v1730,0);
}
}
ioCleanup(ioMark);
if (v1714.present) arc(v1714.value,0);
arc(v1698,0);
arc(v1647,0);
arc(v1645,0);
arcRecord9(v1643,0);
return;
}
static int64_t fn35(String * v1731) {
arc(v1731,1);
int64_t ioMark = ioSerial;
restart: ;
String *v1732 = encode(v1731);
String * v1733 = v1732;
arc(v1733,1);
arc(v1732,0);
int64_t v1734 = 0LL;
int64_t v1735 = v1734;
int64_t v1736 = 0LL;
int64_t v1737 = v1736;
for (;;) {
int64_t v1738 = byte_length(v1733);
int64_t v1739 = v1737 < v1738;
if (!v1739) break;
int64_t v1740 = at_byte(v1733,v1737,965);
int64_t v1741 = 32LL;
int64_t v1742 = v1740 == v1741;
if (v1742) {
int64_t v1743 = 1LL;
int64_t v1744 = calc('+',v1735,v1743,966);
v1735 = v1744;
}
int64_t v1745 = 1LL;
int64_t v1746 = calc('+',v1737,v1745,967);
v1737 = v1746;
}
ioCleanup(ioMark);
arc(v1733,0);
arc(v1731,0);
return v1735;
}
static String * fn36(String * v1747,int64_t v1748) {
arc(v1747,1);
int64_t ioMark = ioSerial;
restart: ;
String *v1749 = encode(v1747);
String * v1750 = v1749;
arc(v1750,1);
arc(v1749,0);
int64_t v1751 = 0LL;
int64_t v1752 = v1751;
int64_t v1753 = 1LL;
int64_t v1754 = v1753;
static String literal1755 = {0,"",0}; String *v1755 = &literal1755;
String * v1756 = v1755;
arc(v1756,1);
int64_t v1757 = v1748;
for (;;) {
int64_t v1758 = byte_length(v1750);
int64_t v1759 = v1754 <= v1758;
if (!v1759) break;
int64_t v1760 = byte_length(v1750);
int64_t v1761 = v1754 == v1760;
int64_t v1762 = v1761; if (!v1762) {
int64_t v1763 = at_byte(v1750,v1754,977);
int64_t v1764 = 32LL;
int64_t v1765 = v1763 == v1764;
v1762 = v1765; }
if (v1762) {
String *v1766 = slice(v1750,v1752,v1754,978,978,41,4160,4187);
OptString v1767 = decode(v1766);
OptString v1768 = v1767;
if (v1768.present) arc(v1768.value,1);
if (v1767.present) arc(v1767.value,0);
arc(v1766,0);
int64_t v1769 = v1768.present;
if (v1769) {
int64_t v1770 = v1757 > v1748;
if (v1770) {
Part part1771 = view(v1756);
static String literal1772 = {0,"\054",1}; String *v1772 = &literal1772;
Part part1773 = view(v1772);
Part parts1774[] = {part1771,part1773,}; String *v1774 = build_string(parts1774,2,981,28,4316,4325);
arc(v1774,1);
arc(v1756,0);
v1756 = v1774;
arc(v1774,0);
}
Part part1775 = view(v1756);
String * v1776 = v1768.value;
String * v1777 = fn31(v1757,v1776);
Part part1778 = view(v1777);
Part parts1779[] = {part1775,part1778,}; String *v1779 = build_string(parts1779,2,982,24,4349,4373);
arc(v1779,1);
arc(v1756,0);
v1756 = v1779;
arc(v1779,0);
arc(v1777,0);
}
v1752 = v1754;
int64_t v1780 = 1LL;
int64_t v1781 = calc('+',v1757,v1780,984);
v1757 = v1781;
if (v1768.present) arc(v1768.value,0);
}
int64_t v1782 = 1LL;
int64_t v1783 = calc('+',v1754,v1782,985);
v1754 = v1783;
}
arc(v1756,1);
ioCleanup(ioMark);
arc(v1756,0);
arc(v1750,0);
arc(v1747,0);
return v1756;
}
static int64_t fn37(Record3 v1784,int64_t v1785) {
arcRecord3(v1784,1);
int64_t ioMark = ioSerial;
restart: ;
List v1786 = v1784.f4;
if (v1785 < 0 || v1785 >= v1786.length) {fprintf(stderr,"line 989: list range out of bounds%c",10); exit(1);}
Record9 v1787; memcpy(&v1787,v1786.store->items+v1785*sizeof v1787,sizeof v1787);
String * v1788 = v1787.f0;
static String literal1789 = {0,"\165\156\141\162\171",5}; String *v1789 = &literal1789;
int64_t v1790 = same(v1788,v1789);
int64_t v1791 = v1790; if (v1791) {
List v1792 = v1784.f4;
int64_t v1793 = 1LL;
int64_t v1794 = calc('-',v1785,v1793,989);
if (v1794 < 0 || v1794 >= v1792.length) {fprintf(stderr,"line 989: list range out of bounds%c",10); exit(1);}
Record9 v1795; memcpy(&v1795,v1792.store->items+v1794*sizeof v1795,sizeof v1795);
String * v1796 = v1795.f0;
static String literal1797 = {0,"\143\157\156\163\164",5}; String *v1797 = &literal1797;
int64_t v1798 = same(v1796,v1797);
v1791 = v1798; }
int64_t v1799 = v1791; if (v1799) {
List v1800 = v1784.f4;
int64_t v1801 = 1LL;
int64_t v1802 = calc('-',v1785,v1801,989);
if (v1802 < 0 || v1802 >= v1800.length) {fprintf(stderr,"line 989: list range out of bounds%c",10); exit(1);}
Record9 v1803; memcpy(&v1803,v1800.store->items+v1802*sizeof v1803,sizeof v1803);
String * v1804 = v1803.f1;
static String literal1805 = {0,"\071\062\062\063\063\067\062\060\063\066\070\065\064\067\067\065\070\060\070",19}; String *v1805 = &literal1805;
int64_t v1806 = fn94(v1804,v1805);
v1799 = v1806; }
ioCleanup(ioMark);
arcRecord3(v1784,0);
return v1799;
}
static void fn38(Record9 v1807,int64_t v1808,int64_t v1809) {
arcRecord9(v1807,1);
int64_t ioMark = ioSerial;
restart: ;
String * v1810 = v1807.f1;
String * v1811 = v1810;
arc(v1811,1);
String * v1812 = v1807.f3;
String * v1813 = fn31(v1808,v1812);
String * v1814 = v1813;
arc(v1814,1);
arc(v1813,0);
String * v1815 = v1807.f0;
static String literal1816 = {0,"\165\156\141\162\171",5}; String *v1816 = &literal1816;
int64_t v1817 = same(v1815,v1816);
int64_t v1818 = v1817;
String * v1819 = v1807.f3;
String * v1820 = v1819;
arc(v1820,1);
String * v1821 = v1807.f2;
static String literal1822 = {0,"\040\163\164\162\151\156\147\040\163\164\162\151\156\147",14}; String *v1822 = &literal1822;
int64_t v1823 = same(v1821,v1822);
int64_t v1824 = v1823; if (!v1824) {
String * v1825 = v1807.f2;
static String literal1826 = {0,"\040\142\171\164\145\163\040\142\171\164\145\163",12}; String *v1826 = &literal1826;
int64_t v1827 = same(v1825,v1826);
v1824 = v1827; }
if (v1824) {
static String literal1828 = {0,"",0}; String *v1828 = &literal1828;
String * v1829 = v1828;
arc(v1829,1);
static String literal1830 = {0,"\041\075",2}; String *v1830 = &literal1830;
int64_t v1831 = same(v1811,v1830);
if (v1831) {
static String literal1832 = {0,"\041",1}; String *v1832 = &literal1832;
arc(v1832,1);
arc(v1829,0);
v1829 = v1832;
}
Part part1833 = view(v1814);
static String literal1834 = {0,"\040\075\040",3}; String *v1834 = &literal1834;
Part part1835 = view(v1834);
Part part1836 = view(v1829);
static String literal1837 = {0,"\163\141\155\145\050\163",6}; String *v1837 = &literal1837;
Part part1838 = view(v1837);
char tmp1839[21]; Part part1839 = decimal(tmp1839,v1808);
static String literal1840 = {0,"\056\160\054\163",4}; String *v1840 = &literal1840;
Part part1841 = view(v1840);
int64_t v1842 = 1LL;
int64_t v1843 = calc('+',v1808,v1842,1000);
char tmp1844[21]; Part part1844 = decimal(tmp1844,v1843);
static String literal1845 = {0,"\056\160\051\073",4}; String *v1845 = &literal1845;
Part part1846 = view(v1845);
Part parts1847[] = {part1833,part1835,part1836,part1838,part1839,part1841,part1844,part1846,}; String *v1847 = build_string(parts1847,8,1000,26,5067,5116);
fwrite(v1847->bytes,1,v1847->length,stdout); putchar(10);
arc(v1847,0);
ioCleanup(ioMark);
arc(v1829,0);
arc(v1820,0);
arc(v1814,0);
arc(v1811,0);
arcRecord9(v1807,0);
return;
}
String * v1848 = v1807.f2;
static String literal1849 = {0,"\040\146\154\157\141\164\040\146\154\157\141\164",12}; String *v1849 = &literal1849;
int64_t v1850 = same(v1848,v1849);
if (v1850) {
static String literal1851 = {0,"\040\146\154\157\141\164",6}; String *v1851 = &literal1851;
arc(v1851,1);
arc(v1820,0);
v1820 = v1851;
}
String * v1852 = fn31(v1808,v1820);
String * v1853 = v1852;
arc(v1853,1);
arc(v1852,0);
int64_t v1854 = 1LL;
int64_t v1855 = calc('+',v1808,v1854,1005);
String * v1856 = fn31(v1855,v1820);
String * v1857 = v1856;
arc(v1857,1);
arc(v1856,0);
static String literal1858 = {0,"\040\151\156\164",4}; String *v1858 = &literal1858;
int64_t v1859 = same(v1820,v1858);
if (v1859) {
if (v1818) {
int64_t v1860 = !v1809;
if (v1860) {
Part part1861 = view(v1814);
static String literal1862 = {0,"\040\075\040\143\141\154\143\050\047\055\047\054\060\054",14}; String *v1862 = &literal1862;
Part part1863 = view(v1862);
Part part1864 = view(v1853);
static String literal1865 = {0,"\054",1}; String *v1865 = &literal1865;
Part part1866 = view(v1865);
String * v1867 = v1807.f6;
Part part1868 = view(v1867);
static String literal1869 = {0,"\051\073",2}; String *v1869 = &literal1869;
Part part1870 = view(v1869);
Part parts1871[] = {part1861,part1863,part1864,part1866,part1868,part1870,}; String *v1871 = build_string(parts1871,6,1009,34,5445,5483);
fwrite(v1871->bytes,1,v1871->length,stdout); putchar(10);
arc(v1871,0);
}
}
else {
Part part1872 = view(v1814);
static String literal1873 = {0,"\040\075\040\143\141\154\143\050\047",9}; String *v1873 = &literal1873;
Part part1874 = view(v1873);
Part part1875 = view(v1811);
static String literal1876 = {0,"\047\054",2}; String *v1876 = &literal1876;
Part part1877 = view(v1876);
Part part1878 = view(v1853);
static String literal1879 = {0,"\054",1}; String *v1879 = &literal1879;
Part part1880 = view(v1879);
Part part1881 = view(v1857);
static String literal1882 = {0,"\054",1}; String *v1882 = &literal1882;
Part part1883 = view(v1882);
String * v1884 = v1807.f6;
Part part1885 = view(v1884);
static String literal1886 = {0,"\051\073",2}; String *v1886 = &literal1886;
Part part1887 = view(v1886);
Part parts1888[] = {part1872,part1874,part1875,part1877,part1878,part1880,part1881,part1883,part1885,part1887,}; String *v1888 = build_string(parts1888,10,1011,30,5533,5576);
fwrite(v1888->bytes,1,v1888->length,stdout); putchar(10);
arc(v1888,0);
}
ioCleanup(ioMark);
arc(v1857,0);
arc(v1853,0);
arc(v1820,0);
arc(v1814,0);
arc(v1811,0);
arcRecord9(v1807,0);
return;
}
if (v1818) {
Part part1889 = view(v1814);
static String literal1890 = {0,"\040\075\040",3}; String *v1890 = &literal1890;
Part part1891 = view(v1890);
Part part1892 = view(v1811);
Part part1893 = view(v1853);
static String literal1894 = {0,"\073",1}; String *v1894 = &literal1894;
Part part1895 = view(v1894);
Part parts1896[] = {part1889,part1891,part1892,part1893,part1895,}; String *v1896 = build_string(parts1896,5,1014,26,5657,5676);
fwrite(v1896->bytes,1,v1896->length,stdout); putchar(10);
arc(v1896,0);
}
else {
Part part1897 = view(v1814);
static String literal1898 = {0,"\040\075\040",3}; String *v1898 = &literal1898;
Part part1899 = view(v1898);
Part part1900 = view(v1853);
static String literal1901 = {0,"\040",1}; String *v1901 = &literal1901;
Part part1902 = view(v1901);
Part part1903 = view(v1811);
static String literal1904 = {0,"\040",1}; String *v1904 = &literal1904;
Part part1905 = view(v1904);
Part part1906 = view(v1857);
static String literal1907 = {0,"\073",1}; String *v1907 = &literal1907;
Part part1908 = view(v1907);
Part parts1909[] = {part1897,part1899,part1900,part1902,part1903,part1905,part1906,part1908,}; String *v1909 = build_string(parts1909,8,1016,26,5718,5742);
fwrite(v1909->bytes,1,v1909->length,stdout); putchar(10);
arc(v1909,0);
}
ioCleanup(ioMark);
arc(v1857,0);
arc(v1853,0);
arc(v1820,0);
arc(v1814,0);
arc(v1811,0);
arcRecord9(v1807,0);
return;
}
static void fn39(String * v1910,String * v1911) {
arc(v1910,1);
arc(v1911,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v1912 = fn89(v1910);
if (v1912) {
static String literal1913 = {0,"\146\167\162\151\164\145\050",7}; String *v1913 = &literal1913;
Part part1914 = view(v1913);
Part part1915 = view(v1911);
static String literal1916 = {0,"\055\076\142\171\164\145\163\054\061\054",10}; String *v1916 = &literal1916;
Part part1917 = view(v1916);
Part part1918 = view(v1911);
static String literal1919 = {0,"\055\076\154\145\156\147\164\150\054\163\164\144\157\165\164\051\073\040\160\165\164\143\150\141\162\050\061\060\051\073",30}; String *v1919 = &literal1919;
Part part1920 = view(v1919);
Part parts1921[] = {part1914,part1915,part1917,part1918,part1920,}; String *v1921 = build_string(parts1921,5,1022,26,5886,5945);
fwrite(v1921->bytes,1,v1921->length,stdout); putchar(10);
arc(v1921,0);
ioCleanup(ioMark);
arc(v1911,0);
arc(v1910,0);
return;
}
static String literal1922 = {0,"\040\142\157\157\154",5}; String *v1922 = &literal1922;
int64_t v1923 = same(v1910,v1922);
if (v1923) {
static String literal1924 = {0,"\160\165\164\163\050",5}; String *v1924 = &literal1924;
Part part1925 = view(v1924);
Part part1926 = view(v1911);
static String literal1927 = {0,"\040\077\040\042\101\106\106\111\122\115\101\124\111\126\105\042\040\072\040\042\116\105\107\101\124\111\126\105\042\051\073",31}; String *v1927 = &literal1927;
Part part1928 = view(v1927);
Part parts1929[] = {part1925,part1926,part1928,}; String *v1929 = build_string(parts1929,3,1025,26,6033,6080);
fwrite(v1929->bytes,1,v1929->length,stdout); putchar(10);
arc(v1929,0);
ioCleanup(ioMark);
arc(v1911,0);
arc(v1910,0);
return;
}
static String literal1930 = {0,"\040\146\154\157\141\164",6}; String *v1930 = &literal1930;
int64_t v1931 = same(v1910,v1930);
if (v1931) {
static String literal1932 = {0,"\160\165\164\163\050\146\154\157\141\164\137\160\141\162\164\050\050\143\150\141\162\133\063\062\135\051\173\060\175\054",30}; String *v1932 = &literal1932;
Part part1933 = view(v1932);
Part part1934 = view(v1911);
static String literal1935 = {0,"\051\056\142\171\164\145\163\051\073",9}; String *v1935 = &literal1935;
Part part1936 = view(v1935);
Part parts1937[] = {part1933,part1934,part1936,}; String *v1937 = build_string(parts1937,3,1028,26,6169,6217);
fwrite(v1937->bytes,1,v1937->length,stdout); putchar(10);
arc(v1937,0);
ioCleanup(ioMark);
arc(v1911,0);
arc(v1910,0);
return;
}
static String literal1938 = {0,"\160\162\151\156\164\146\050\042\045\154\154\144\134\156\042\054\050\154\157\156\147\040\154\157\156\147\051",27}; String *v1938 = &literal1938;
Part part1939 = view(v1938);
Part part1940 = view(v1911);
static String literal1941 = {0,"\051\073",2}; String *v1941 = &literal1941;
Part part1942 = view(v1941);
Part parts1943[] = {part1939,part1940,part1942,}; String *v1943 = build_string(parts1943,3,1030,22,6260,6299);
fwrite(v1943->bytes,1,v1943->length,stdout); putchar(10);
arc(v1943,0);
ioCleanup(ioMark);
arc(v1911,0);
arc(v1910,0);
return;
}
static void fn40(Record3 v1944,Map v1945,int64_t v1946) {
arcRecord3(v1944,1);
arcMap(v1945,1);
int64_t ioMark = ioSerial;
restart: ;
Map v1947 = {0};
static String literal1948 = {0,"\060",1}; String *v1948 = &literal1948;
int64_t v1949 = 0LL;
Map v1950 = map_put(v1947,v1948,&v1949,sizeof v1949,0);
Map v1951 = v1950;
arcMap(v1951,1);
arcMap(v1950,0);
Map v1952 = {0};
Map v1953 = v1952;
arcMap(v1953,1);
arcMap(v1952,0);
Map v1954 = {0};
Map v1955 = v1954;
arcMap(v1955,1);
arcMap(v1954,0);
int64_t v1956 = 0LL;
int64_t v1957 = v1956;
int64_t v1958 = 0LL;
int64_t v1959 = v1958;
static String literal1960 = {0,"",0}; String *v1960 = &literal1960;
String * v1961 = v1960;
arc(v1961,1);
static String literal1962 = {0,"",0}; String *v1962 = &literal1962;
String * v1963 = v1962;
arc(v1963,1);
List v1964 = v1944.f4;
List v1965 = v1964;
arcList(v1965,1);
for (int64_t v1966=0; v1966<v1965.length; ++v1966) {
Record9 v1967; memcpy(&v1967,v1965.store->items+v1966*sizeof v1967,sizeof v1967);
arcRecord9(v1967,1);
String * v1968 = v1967.f0;
String * v1969 = v1968;
arc(v1969,1);
String * v1970 = v1967.f1;
String * v1971 = v1970;
arc(v1971,1);
String * v1972 = fn17(v1953,v1971);
String * v1973 = v1972;
arc(v1973,1);
arc(v1972,0);
static String literal1974 = {0,"\160\141\162\141\155",5}; String *v1974 = &literal1974;
int64_t v1975 = same(v1969,v1974);
if (v1975) {
arc(v1973,0);
arc(v1971,0);
arc(v1969,0);
arcRecord9(v1967,0);
continue;
}
static String literal1976 = {0,"\142\154\157\143\153",5}; String *v1976 = &literal1976;
int64_t v1977 = same(v1969,v1976);
if (v1977) {
int64_t v1978 = 0LL;
int64_t v1979 = v1966 == v1978;
if (v1979) {
int64_t v1980 = 1LL;
int64_t v1981 = v1980;
for (;;) {
List v1982 = v1944.f4;
int64_t v1983 = v1982.length;
int64_t v1984 = v1981 < v1983;
int64_t v1985 = v1984; if (v1985) {
List v1986 = v1944.f4;
if (v1981 < 0 || v1981 >= v1986.length) {fprintf(stderr,"line 1052: list range out of bounds%c",10); exit(1);}
Record9 v1987; memcpy(&v1987,v1986.store->items+v1981*sizeof v1987,sizeof v1987);
String * v1988 = v1987.f0;
static String literal1989 = {0,"\160\141\162\141\155",5}; String *v1989 = &literal1989;
int64_t v1990 = same(v1988,v1989);
v1985 = v1990; }
if (!v1985) break;
List v1991 = v1944.f4;
if (v1981 < 0 || v1981 >= v1991.length) {fprintf(stderr,"line 1053: list range out of bounds%c",10); exit(1);}
Record9 v1992; memcpy(&v1992,v1991.store->items+v1981*sizeof v1992,sizeof v1992);
String * v1993 = v1992.f1;
static String literal1994 = {0,"\166",1}; String *v1994 = &literal1994;
Part part1995 = view(v1994);
char tmp1996[21]; Part part1996 = decimal(tmp1996,v1981);
Part parts1997[] = {part1995,part1996,}; String *v1997 = build_string(parts1997,2,1053,60,7239,7245);
Map v1998 = map_put(v1953,v1993,&v1997,sizeof v1997,2);
arcMap(v1998,1);
arcMap(v1953,0);
v1953 = v1998;
arcMap(v1998,0);
arc(v1997,0);
List v1999 = v1944.f4;
if (v1981 < 0 || v1981 >= v1999.length) {fprintf(stderr,"line 1054: list range out of bounds%c",10); exit(1);}
Record9 v2000; memcpy(&v2000,v1999.store->items+v1981*sizeof v2000,sizeof v2000);
String * v2001 = v2000.f3;
int64_t v2002 = fn89(v2001);
if (v2002) {
static String literal2003 = {0,"\141\162\143\050\166",5}; String *v2003 = &literal2003;
Part part2004 = view(v2003);
char tmp2005[21]; Part part2005 = decimal(tmp2005,v1981);
static String literal2006 = {0,"\054\061\051\073",4}; String *v2006 = &literal2006;
Part part2007 = view(v2006);
Part parts2008[] = {part2004,part2005,part2007,}; String *v2008 = build_string(parts2008,3,1055,42,7356,7370);
fwrite(v2008->bytes,1,v2008->length,stdout); putchar(10);
arc(v2008,0);
}
int64_t v2009 = 1LL;
int64_t v2010 = calc('+',v1981,v2009,1056);
v1981 = v2010;
}
}
int64_t v2011 = v1967.f4;
char tmp2012[21]; Part part2012 = decimal(tmp2012,v2011);
Part parts2013[] = {part2012,}; String *v2013 = build_string(parts2013,1,1057,38,7435,7446);
OptInt v2014 = {0}; v2014.present = map_get(v1951,v2013,&v2014.value);
OptInt v2015 = v2014;
arc(v2013,0);
int64_t v2016 = v2015.present;
if (v2016) {
int64_t v2017 = v2015.value;
v1957 = v2017;
}
static String literal2018 = {0,"\142\154\157\143\153",5}; String *v2018 = &literal2018;
Part part2019 = view(v2018);
int64_t v2020 = v1967.f4;
char tmp2021[21]; Part part2021 = decimal(tmp2021,v2020);
static String literal2022 = {0,"\072\040\073",3}; String *v2022 = &literal2022;
Part part2023 = view(v2022);
Part parts2024[] = {part2019,part2021,part2023,}; String *v2024 = build_string(parts2024,3,1060,30,7563,7582);
fwrite(v2024->bytes,1,v2024->length,stdout); putchar(10);
arc(v2024,0);
arc(v1973,0);
arc(v1971,0);
arc(v1969,0);
arcRecord9(v1967,0);
continue;
}
static String literal2025 = {0,"\162\145\154\145\141\163\145",7}; String *v2025 = &literal2025;
int64_t v2026 = same(v1969,v2025);
int64_t v2027 = v2026; if (!v2027) {
static String literal2028 = {0,"\162\145\154\145\141\163\145\055\157\154\144",11}; String *v2028 = &literal2028;
int64_t v2029 = same(v1969,v2028);
v2027 = v2029; }
if (v2027) {
Part part2030 = view(v1963);
static String literal2031 = {0,"\141\162\143\050",4}; String *v2031 = &literal2031;
Part part2032 = view(v2031);
Part part2033 = view(v1973);
static String literal2034 = {0,"\054\060\051\073",4}; String *v2034 = &literal2034;
Part part2035 = view(v2034);
Part parts2036[] = {part2030,part2032,part2033,part2035,}; String *v2036 = build_string(parts2036,4,1063,24,7695,7721);
arc(v2036,1);
arc(v1963,0);
v1963 = v2036;
arc(v2036,0);
arc(v1973,0);
arc(v1971,0);
arc(v1969,0);
arcRecord9(v1967,0);
continue;
}
static String literal2037 = {0,"\145\156\144",3}; String *v2037 = &literal2037;
int64_t v2038 = same(v1969,v2037);
if (v2038) {
arc(v1973,0);
arc(v1971,0);
arc(v1969,0);
arcRecord9(v1967,0);
continue;
}
static String literal2039 = {0,"\162\145\164\165\162\156",6}; String *v2039 = &literal2039;
int64_t v2040 = same(v1969,v2039);
int64_t v2041 = v2040; if (!v2041) {
static String literal2042 = {0,"\164\141\151\154",4}; String *v2042 = &literal2042;
int64_t v2043 = same(v1969,v2042);
v2041 = v2043; }
int64_t v2044 = v2041;
static String literal2045 = {0,"\163\164\157\162\145",5}; String *v2045 = &literal2045;
int64_t v2046 = same(v1969,v2045);
int64_t v2047 = v2046; if (!v2047) {
static String literal2048 = {0,"\142\151\156\144",4}; String *v2048 = &literal2048;
int64_t v2049 = same(v1969,v2048);
v2047 = v2049; }
int64_t v2050 = v2047;
int64_t v2051 = v1957;
String * v2052 = v1967.f2;
int64_t v2053 = fn35(v2052);
int64_t v2054 = calc('-',v1957,v2053,1070);
v1957 = v2054;
static String literal2055 = {0,"\142\151\156\144",4}; String *v2055 = &literal2055;
int64_t v2056 = same(v1969,v2055);
int64_t v2057 = v2056; if (!v2057) {
static String literal2058 = {0,"\142\162\141\156\143\150",6}; String *v2058 = &literal2058;
int64_t v2059 = same(v1969,v2058);
v2057 = v2059; }
if (v2057) {
int64_t v2060 = 1LL;
int64_t v2061 = calc('-',v1957,v2060,1072);
v1957 = v2061;
}
if (v2044) {
int64_t v2062 = 0LL;
v1957 = v2062;
}
int64_t v2063 = v1957;
String * v2064 = v1967.f3;
String * v2065 = fn31(v2063,v2064);
String * v2066 = v2065;
arc(v2066,1);
arc(v2065,0);
String * v2067 = v1967.f3;
static String literal2068 = {0,"",0}; String *v2068 = &literal2068;
int64_t v2069 = !same(v2067,v2068);
int64_t v2070 = v2069; if (v2070) {
static String literal2071 = {0,"\142\151\156\144",4}; String *v2071 = &literal2071;
int64_t v2072 = !same(v1969,v2071);
v2070 = v2072; }
if (v2070) {
int64_t v2073 = 1LL;
int64_t v2074 = calc('+',v1957,v2073,1078);
v1957 = v2074;
int64_t v2075 = v1957 > v1959;
if (v2075) {
static String literal2076 = {0,"\103\145\154\154\040\163",6}; String *v2076 = &literal2076;
Part part2077 = view(v2076);
char tmp2078[21]; Part part2078 = decimal(tmp2078,v2063);
static String literal2079 = {0,"\073",1}; String *v2079 = &literal2079;
Part part2080 = view(v2079);
Part parts2081[] = {part2077,part2078,part2080,}; String *v2081 = build_string(parts2081,3,1080,34,8392,8407);
fwrite(v2081->bytes,1,v2081->length,stdout); putchar(10);
arc(v2081,0);
int64_t v2082 = 1LL;
int64_t v2083 = calc('+',v1959,v2082,1081);
v1959 = v2083;
}
}
static String literal2084 = {0,"\164\141\151\154",4}; String *v2084 = &literal2084;
int64_t v2085 = same(v1969,v2084);
if (v2085) {
List v2086 = v1944.f4;
List v2087 = v2086;
arcList(v2087,1);
for (int64_t v2088=0; v2088<v2087.length; ++v2088) {
Record9 v2089; memcpy(&v2089,v2087.store->items+v2088*sizeof v2089,sizeof v2089);
arcRecord9(v2089,1);
int64_t v2090 = v2088 > v2051;
if (v2090) {
arcRecord9(v2089,0);
goto exit2091;
}
int64_t v2092 = 0LL;
int64_t v2093 = v2088 > v2092;
int64_t v2094 = v2093; if (v2094) {
String * v2095 = v2089.f3;
int64_t v2096 = fn89(v2095);
v2094 = v2096; }
if (v2094) {
static String literal2097 = {0,"\141\162\143\050\163",5}; String *v2097 = &literal2097;
Part part2098 = view(v2097);
int64_t v2099 = calc('-',v2051,v2088,1087);
char tmp2100[21]; Part part2100 = decimal(tmp2100,v2099);
static String literal2101 = {0,"\056\160\054\061\051\073",6}; String *v2101 = &literal2101;
Part part2102 = view(v2101);
Part parts2103[] = {part2098,part2100,part2102,}; String *v2103 = build_string(parts2103,3,1087,38,8711,8735);
fwrite(v2103->bytes,1,v2103->length,stdout); putchar(10);
arc(v2103,0);
}
arcRecord9(v2089,0);
}
exit2091: ;
arcList(v2087,0);
}
int64_t v2104 = v2050; if (v2104) {
String * v2105 = v1967.f3;
int64_t v2106 = fn89(v2105);
int64_t v2107 = v2106; if (!v2107) {
String * v2108 = v1967.f2;
int64_t v2109 = fn89(v2108);
v2107 = v2109; }
v2104 = v2107; }
int64_t v2110 = v2104; if (!v2110) {
static String literal2111 = {0,"\162\145\164\165\162\156",6}; String *v2111 = &literal2111;
int64_t v2112 = same(v1969,v2111);
int64_t v2113 = v2112; if (v2113) {
static String literal2114 = {0,"\040",1}; String *v2114 = &literal2114;
Part part2115 = view(v2114);
String * v2116 = v1944.f2;
Part part2117 = view(v2116);
Part parts2118[] = {part2115,part2117,}; String *v2118 = build_string(parts2118,2,1088,114,8849,8862);
int64_t v2119 = fn89(v2118);
arc(v2118,0);
v2113 = v2119; }
v2110 = v2113; }
if (v2110) {
static String literal2120 = {0,"\141\162\143\050\163",5}; String *v2120 = &literal2120;
Part part2121 = view(v2120);
char tmp2122[21]; Part part2122 = decimal(tmp2122,v2063);
static String literal2123 = {0,"\056\160\054\061\051\073",6}; String *v2123 = &literal2123;
Part part2124 = view(v2123);
Part parts2125[] = {part2121,part2122,part2124,}; String *v2125 = build_string(parts2125,3,1089,30,8894,8913);
fwrite(v2125->bytes,1,v2125->length,stdout); putchar(10);
arc(v2125,0);
}
static String literal2126 = {0,"",0}; String *v2126 = &literal2126;
int64_t v2127 = !same(v1963,v2126);
if (v2127) {
fwrite(v1963->bytes,1,v1963->length,stdout); putchar(10);
static String literal2128 = {0,"",0}; String *v2128 = &literal2128;
arc(v2128,1);
arc(v1963,0);
v1963 = v2128;
}
static String literal2129 = {0,"\152\165\155\160",4}; String *v2129 = &literal2129;
int64_t v2130 = same(v1969,v2129);
int64_t v2131 = v2130; if (!v2131) {
static String literal2132 = {0,"\142\162\141\156\143\150",6}; String *v2132 = &literal2132;
int64_t v2133 = same(v1969,v2132);
v2131 = v2133; }
if (v2131) {
int64_t v2134 = v1967.f4;
char tmp2135[21]; Part part2135 = decimal(tmp2135,v2134);
Part parts2136[] = {part2135,}; String *v2136 = build_string(parts2136,1,1094,38,9125,9136);
Map v2137 = map_put(v1951,v2136,&v1957,sizeof v1957,0);
arcMap(v2137,1);
arcMap(v1951,0);
v1951 = v2137;
arcMap(v2137,0);
arc(v2136,0);
int64_t v2138 = v1967.f5;
char tmp2139[21]; Part part2139 = decimal(tmp2139,v2138);
Part parts2140[] = {part2139,}; String *v2140 = build_string(parts2140,1,1095,38,9183,9193);
Map v2141 = map_put(v1951,v2140,&v1957,sizeof v1957,0);
arcMap(v2141,1);
arcMap(v1951,0);
v1951 = v2141;
arcMap(v2141,0);
arc(v2140,0);
static String literal2142 = {0,"\152\165\155\160",4}; String *v2142 = &literal2142;
int64_t v2143 = same(v1969,v2142);
if (v2143) {
static String literal2144 = {0,"\147\157\164\157\040\142\154\157\143\153",10}; String *v2144 = &literal2144;
Part part2145 = view(v2144);
int64_t v2146 = v1967.f4;
char tmp2147[21]; Part part2147 = decimal(tmp2147,v2146);
static String literal2148 = {0,"\073",1}; String *v2148 = &literal2148;
Part part2149 = view(v2148);
Part parts2150[] = {part2145,part2147,part2149,}; String *v2150 = build_string(parts2150,3,1097,34,9285,9307);
fwrite(v2150->bytes,1,v2150->length,stdout); putchar(10);
arc(v2150,0);
}
else {
static String literal2151 = {0,"\151\146\040\050\163",5}; String *v2151 = &literal2151;
Part part2152 = view(v2151);
char tmp2153[21]; Part part2153 = decimal(tmp2153,v2063);
static String literal2154 = {0,"\056\151\051\040\147\157\164\157\040\142\154\157\143\153",14}; String *v2154 = &literal2154;
Part part2155 = view(v2154);
int64_t v2156 = v1967.f4;
char tmp2157[21]; Part part2157 = decimal(tmp2157,v2156);
static String literal2158 = {0,"\073\040\145\154\163\145\040\147\157\164\157\040\142\154\157\143\153",17}; String *v2158 = &literal2158;
Part part2159 = view(v2158);
int64_t v2160 = v1967.f5;
char tmp2161[21]; Part part2161 = decimal(tmp2161,v2160);
static String literal2162 = {0,"\073",1}; String *v2162 = &literal2162;
Part part2163 = view(v2162);
Part parts2164[] = {part2152,part2153,part2155,part2157,part2159,part2161,part2163,}; String *v2164 = build_string(parts2164,7,1099,34,9365,9427);
fwrite(v2164->bytes,1,v2164->length,stdout); putchar(10);
arc(v2164,0);
}
}
static String literal2165 = {0,"\142\151\156\144",4}; String *v2165 = &literal2165;
int64_t v2166 = same(v1969,v2165);
if (v2166) {
static String literal2167 = {0,"\166",1}; String *v2167 = &literal2167;
Part part2168 = view(v2167);
char tmp2169[21]; Part part2169 = decimal(tmp2169,v1966);
Part parts2170[] = {part2168,part2169,}; String *v2170 = build_string(parts2170,2,1101,43,9515,9521);
Map v2171 = map_put(v1953,v1971,&v2170,sizeof v2170,2);
arcMap(v2171,1);
arcMap(v1953,0);
v1953 = v2171;
arcMap(v2171,0);
arc(v2170,0);
String * v2172 = v1967.f3;
String * v2173 = fn30(v2172);
Part part2174 = view(v2173);
static String literal2175 = {0,"\040\166",2}; String *v2175 = &literal2175;
Part part2176 = view(v2175);
char tmp2177[21]; Part part2177 = decimal(tmp2177,v1966);
static String literal2178 = {0,"\040\075\040",3}; String *v2178 = &literal2178;
Part part2179 = view(v2178);
Part part2180 = view(v2066);
static String literal2181 = {0,"\073",1}; String *v2181 = &literal2181;
Part part2182 = view(v2181);
Part parts2183[] = {part2174,part2176,part2177,part2179,part2180,part2182,}; String *v2183 = build_string(parts2183,6,1102,30,9552,9586);
fwrite(v2183->bytes,1,v2183->length,stdout); putchar(10);
arc(v2183,0);
arc(v2173,0);
}
static String literal2184 = {0,"\163\164\157\162\145",5}; String *v2184 = &literal2184;
int64_t v2185 = same(v1969,v2184);
if (v2185) {
Part part2186 = view(v1973);
static String literal2187 = {0,"\040\075\040",3}; String *v2187 = &literal2187;
Part part2188 = view(v2187);
String * v2189 = v1967.f2;
String * v2190 = fn31(v2063,v2189);
Part part2191 = view(v2190);
static String literal2192 = {0,"\073",1}; String *v2192 = &literal2192;
Part part2193 = view(v2192);
Part parts2194[] = {part2186,part2188,part2191,part2193,}; String *v2194 = build_string(parts2194,4,1104,30,9662,9699);
fwrite(v2194->bytes,1,v2194->length,stdout); putchar(10);
arc(v2194,0);
arc(v2190,0);
}
static String literal2195 = {0,"\143\157\156\163\164",5}; String *v2195 = &literal2195;
int64_t v2196 = same(v1969,v2195);
if (v2196) {
fn34(v1967,v1966,v2066);
}
static String literal2197 = {0,"\162\145\164\141\151\156",6}; String *v2197 = &literal2197;
int64_t v2198 = same(v1969,v2197);
int64_t v2199 = v2198; if (!v2199) {
static String literal2200 = {0,"\154\157\141\144",4}; String *v2200 = &literal2200;
int64_t v2201 = same(v1969,v2200);
v2199 = v2201; }
if (v2199) {
List v2202 = v1944.f4;
int64_t v2203 = 1LL;
int64_t v2204 = calc('+',v1966,v2203,1108);
if (v2204 < 0 || v2204 >= v2202.length) {fprintf(stderr,"line 1108: list range out of bounds%c",10); exit(1);}
Record9 v2205; memcpy(&v2205,v2202.store->items+v2204*sizeof v2205,sizeof v2205);
String * v2206 = v2205.f0;
static String literal2207 = {0,"\160\162\151\156\164",5}; String *v2207 = &literal2207;
int64_t v2208 = same(v2206,v2207);
if (v2208) {
arc(v1973,1);
arc(v1961,0);
v1961 = v1973;
}
else {
Part part2209 = view(v2066);
static String literal2210 = {0,"\040\075\040",3}; String *v2210 = &literal2210;
Part part2211 = view(v2210);
Part part2212 = view(v1973);
static String literal2213 = {0,"\073",1}; String *v2213 = &literal2213;
Part part2214 = view(v2213);
Part parts2215[] = {part2209,part2211,part2212,part2214,}; String *v2215 = build_string(parts2215,4,1111,34,9996,10014);
fwrite(v2215->bytes,1,v2215->length,stdout); putchar(10);
arc(v2215,0);
}
}
static String literal2216 = {0,"\160\162\151\156\164",5}; String *v2216 = &literal2216;
int64_t v2217 = same(v1969,v2216);
if (v2217) {
static String literal2218 = {0,"",0}; String *v2218 = &literal2218;
int64_t v2219 = same(v1961,v2218);
if (v2219) {
String * v2220 = v1967.f2;
String * v2221 = fn31(v2063,v2220);
arc(v2221,1);
arc(v1961,0);
v1961 = v2221;
arc(v2221,0);
}
String * v2222 = v1967.f2;
fn39(v2222,v1961);
static String literal2223 = {0,"",0}; String *v2223 = &literal2223;
arc(v2223,1);
arc(v1961,0);
v1961 = v2223;
}
static String literal2224 = {0,"\142\151\156\141\162\171",6}; String *v2224 = &literal2224;
int64_t v2225 = same(v1969,v2224);
int64_t v2226 = v2225; if (!v2226) {
static String literal2227 = {0,"\165\156\141\162\171",5}; String *v2227 = &literal2227;
int64_t v2228 = same(v1969,v2227);
v2226 = v2228; }
if (v2226) {
int64_t v2229 = fn37(v1944,v1966);
fn38(v1967,v2063,v2229);
}
static String literal2230 = {0,"\143\141\154\154",4}; String *v2230 = &literal2230;
int64_t v2231 = same(v1969,v2230);
if (v2231) {
static String literal2232 = {0,"",0}; String *v2232 = &literal2232;
String * v2233 = v2232;
arc(v2233,1);
String * v2234 = v1967.f3;
static String literal2235 = {0,"",0}; String *v2235 = &literal2235;
int64_t v2236 = !same(v2234,v2235);
if (v2236) {
Part part2237 = view(v2066);
static String literal2238 = {0,"\040\075\040",3}; String *v2238 = &literal2238;
Part part2239 = view(v2238);
Part parts2240[] = {part2237,part2239,}; String *v2240 = build_string(parts2240,2,1122,26,10501,10512);
arc(v2240,1);
arc(v2233,0);
v2233 = v2240;
arc(v2240,0);
}
String * v2241 = v1967.f2;
String * v2242 = fn36(v2241,v2063);
String * v2243 = v2242;
arc(v2243,1);
arc(v2242,0);
static String literal2244 = {0,"\163\164\162\151\156\147\056\143\157\156\143\141\164",13}; String *v2244 = &literal2244;
int64_t v2245 = same(v1971,v2244);
if (v2245) {
Part part2246 = view(v2243);
static String literal2247 = {0,"\054",1}; String *v2247 = &literal2247;
Part part2248 = view(v2247);
String * v2249 = v1967.f6;
Part part2250 = view(v2249);
Part parts2251[] = {part2246,part2248,part2250,}; String *v2251 = build_string(parts2251,3,1125,24,10653,10672);
arc(v2251,1);
arc(v2243,0);
v2243 = v2251;
arc(v2251,0);
}
Part part2252 = view(v2233);
String * v2253 = fn17(v1945,v1971);
Part part2254 = view(v2253);
static String literal2255 = {0,"\050",1}; String *v2255 = &literal2255;
Part part2256 = view(v2255);
Part part2257 = view(v2243);
static String literal2258 = {0,"\051\073",2}; String *v2258 = &literal2258;
Part part2259 = view(v2258);
Part parts2260[] = {part2252,part2254,part2256,part2257,part2259,}; String *v2260 = build_string(parts2260,5,1126,30,10702,10747);
fwrite(v2260->bytes,1,v2260->length,stdout); putchar(10);
arc(v2260,0);
arc(v2253,0);
arc(v2243,0);
arc(v2233,0);
}
int64_t v2261 = v2063;
for (;;) {
int64_t v2262 = v2261 < v2051;
if (!v2262) break;
char tmp2263[21]; Part part2263 = decimal(tmp2263,v2261);
Part parts2264[] = {part2263,}; String *v2264 = build_string(parts2264,1,1131,43,10996,11001);
String * v2265 = fn17(v1955,v2264);
String * v2266 = v2265;
arc(v2266,1);
arc(v2265,0);
arc(v2264,0);
static String literal2267 = {0,"",0}; String *v2267 = &literal2267;
int64_t v2268 = !same(v2266,v2267);
if (v2268) {
static String literal2269 = {0,"\141\162\143\050",4}; String *v2269 = &literal2269;
Part part2270 = view(v2269);
Part part2271 = view(v2266);
static String literal2272 = {0,"\054\060\051\073",4}; String *v2272 = &literal2272;
Part part2273 = view(v2272);
Part parts2274[] = {part2270,part2271,part2273,}; String *v2274 = build_string(parts2274,3,1133,34,11082,11097);
fwrite(v2274->bytes,1,v2274->length,stdout); putchar(10);
arc(v2274,0);
char tmp2275[21]; Part part2275 = decimal(tmp2275,v2261);
Part parts2276[] = {part2275,}; String *v2276 = build_string(parts2276,1,1134,40,11137,11142);
static String literal2277 = {0,"",0}; String *v2277 = &literal2277;
Map v2278 = map_put(v1955,v2276,&v2277,sizeof v2277,2);
arcMap(v2278,1);
arcMap(v1955,0);
v1955 = v2278;
arcMap(v2278,0);
arc(v2276,0);
}
int64_t v2279 = 1LL;
int64_t v2280 = calc('+',v2261,v2279,1135);
v2261 = v2280;
arc(v2266,0);
}
static String literal2281 = {0,"\143\141\154\154",4}; String *v2281 = &literal2281;
int64_t v2282 = same(v1969,v2281);
int64_t v2283 = v2282; if (v2283) {
String * v2284 = v1967.f3;
int64_t v2285 = fn89(v2284);
v2283 = v2285; }
if (v2283) {
static String literal2286 = {0,"\123\164\162\151\156\147\040\052\164\155\160",11}; String *v2286 = &literal2286;
Part part2287 = view(v2286);
char tmp2288[21]; Part part2288 = decimal(tmp2288,v1966);
static String literal2289 = {0,"\040\075\040",3}; String *v2289 = &literal2289;
Part part2290 = view(v2289);
Part part2291 = view(v2066);
static String literal2292 = {0,"\073",1}; String *v2292 = &literal2292;
Part part2293 = view(v2292);
Part parts2294[] = {part2287,part2288,part2290,part2291,part2293,}; String *v2294 = build_string(parts2294,5,1137,30,11262,11288);
fwrite(v2294->bytes,1,v2294->length,stdout); putchar(10);
arc(v2294,0);
char tmp2295[21]; Part part2295 = decimal(tmp2295,v2063);
Part parts2296[] = {part2295,}; String *v2296 = build_string(parts2296,1,1138,36,11324,11332);
static String literal2297 = {0,"\164\155\160",3}; String *v2297 = &literal2297;
Part part2298 = view(v2297);
char tmp2299[21]; Part part2299 = decimal(tmp2299,v1966);
Part parts2300[] = {part2298,part2299,}; String *v2300 = build_string(parts2300,2,1138,46,11334,11342);
Map v2301 = map_put(v1955,v2296,&v2300,sizeof v2300,2);
arcMap(v2301,1);
arcMap(v1955,0);
v1955 = v2301;
arcMap(v2301,0);
arc(v2300,0);
arc(v2296,0);
}
static String literal2302 = {0,"\164\141\151\154",4}; String *v2302 = &literal2302;
int64_t v2303 = same(v1969,v2302);
if (v2303) {
int64_t v2304 = 1LL;
v2261 = v2304;
for (;;) {
int64_t v2305 = v2261 <= v2051;
if (!v2305) break;
static String literal2306 = {0,"\166",1}; String *v2306 = &literal2306;
Part part2307 = view(v2306);
char tmp2308[21]; Part part2308 = decimal(tmp2308,v2261);
static String literal2309 = {0,"\040\075\040",3}; String *v2309 = &literal2309;
Part part2310 = view(v2309);
int64_t v2311 = calc('-',v2051,v2261,1142);
List v2312 = v1944.f4;
if (v2261 < 0 || v2261 >= v2312.length) {fprintf(stderr,"line 1142: list range out of bounds%c",10); exit(1);}
Record9 v2313; memcpy(&v2313,v2312.store->items+v2261*sizeof v2313,sizeof v2313);
String * v2314 = v2313.f3;
String * v2315 = fn31(v2311,v2314);
Part part2316 = view(v2315);
static String literal2317 = {0,"\073",1}; String *v2317 = &literal2317;
Part part2318 = view(v2317);
Part parts2319[] = {part2307,part2308,part2310,part2316,part2318,}; String *v2319 = build_string(parts2319,5,1142,34,11470,11517);
fwrite(v2319->bytes,1,v2319->length,stdout); putchar(10);
arc(v2319,0);
arc(v2315,0);
int64_t v2320 = 1LL;
int64_t v2321 = calc('+',v2261,v2320,1143);
v2261 = v2321;
}
static String literal2322 = {0,"\147\157\164\157\040\142\154\157\143\153\060\073",12}; String *v2322 = &literal2322;
fwrite(v2322->bytes,1,v2322->length,stdout); putchar(10);
}
static String literal2323 = {0,"\162\145\164\165\162\156",6}; String *v2323 = &literal2323;
int64_t v2324 = same(v1969,v2323);
if (v2324) {
if (v1946) {
static String literal2325 = {0,"\043\151\146\144\145\146\040\101\122\116\111\105\137\101\122\103\137\123\124\101\124\123\012\162\145\164\165\162\156\040\141\162\143\137\162\145\160\157\162\164\050\051\073\012\043\145\156\144\151\146\012\162\145\164\165\162\156\040\060\073",60}; String *v2325 = &literal2325;
fwrite(v2325->bytes,1,v2325->length,stdout); putchar(10);
}
else {
String * v2326 = v1944.f2;
static String literal2327 = {0,"\166\157\151\144",4}; String *v2327 = &literal2327;
int64_t v2328 = same(v2326,v2327);
if (v2328) {
static String literal2329 = {0,"\162\145\164\165\162\156\073",7}; String *v2329 = &literal2329;
fwrite(v2329->bytes,1,v2329->length,stdout); putchar(10);
}
else {
static String literal2330 = {0,"\040",1}; String *v2330 = &literal2330;
Part part2331 = view(v2330);
String * v2332 = v1944.f2;
Part part2333 = view(v2332);
Part parts2334[] = {part2331,part2333,}; String *v2334 = build_string(parts2334,2,1152,35,11964,11977);
String * v2335 = v2334;
arc(v2335,1);
arc(v2334,0);
static String literal2336 = {0,"\162\145\164\165\162\156\040",7}; String *v2336 = &literal2336;
Part part2337 = view(v2336);
int64_t v2338 = 0LL;
String * v2339 = fn31(v2338,v2335);
Part part2340 = view(v2339);
static String literal2341 = {0,"\073",1}; String *v2341 = &literal2341;
Part part2342 = view(v2341);
Part parts2343[] = {part2337,part2340,part2342,}; String *v2343 = build_string(parts2343,3,1153,38,12015,12041);
fwrite(v2343->bytes,1,v2343->length,stdout); putchar(10);
arc(v2343,0);
arc(v2339,0);
arc(v2335,0);
}
}
}
arc(v2066,0);
arc(v1973,0);
arc(v1971,0);
arc(v1969,0);
arcRecord9(v1967,0);
}
arcList(v1965,0);
static String literal2344 = {0,"\175",1}; String *v2344 = &literal2344;
fwrite(v2344->bytes,1,v2344->length,stdout); putchar(10);
ioCleanup(ioMark);
arc(v1963,0);
arc(v1961,0);
arcMap(v1955,0);
arcMap(v1953,0);
arcMap(v1951,0);
arcMap(v1945,0);
arcRecord3(v1944,0);
return;
}
static int64_t fn41(List v2345) {
arcList(v2345,1);
int64_t ioMark = ioSerial;
restart: ;
Map v2346 = {0};
static String literal2347 = {0,"\142\141\163\145",4}; String *v2347 = &literal2347;
int64_t v2348 = 1LL;
Map v2349 = map_put(v2346,v2347,&v2348,sizeof v2348,0);
Map v2350 = v2349;
arcMap(v2350,1);
arcMap(v2349,0);
List v2351 = v2345;
arcList(v2351,1);
for (int64_t v2352=0; v2352<v2351.length; ++v2352) {
Record3 v2353; memcpy(&v2353,v2351.store->items+v2352*sizeof v2353,sizeof v2353);
arcRecord3(v2353,1);
List v2354 = v2353.f4;
List v2355 = v2354;
arcList(v2355,1);
for (int64_t v2356=0; v2356<v2355.length; ++v2356) {
Record9 v2357; memcpy(&v2357,v2355.store->items+v2356*sizeof v2357,sizeof v2357);
arcRecord9(v2357,1);
String * v2358 = v2357.f0;
static String literal2359 = {0,"\142\151\156\141\162\171",6}; String *v2359 = &literal2359;
int64_t v2360 = same(v2358,v2359);
int64_t v2361 = v2360; if (!v2361) {
String * v2362 = v2357.f0;
static String literal2363 = {0,"\165\156\141\162\171",5}; String *v2363 = &literal2363;
int64_t v2364 = same(v2362,v2363);
v2361 = v2364; }
if (v2361) {
String * v2365 = v2357.f3;
static String literal2366 = {0,"\040\151\156\164",4}; String *v2366 = &literal2366;
int64_t v2367 = same(v2365,v2366);
int64_t v2368 = v2367; if (v2368) {
int64_t v2369 = fn37(v2353,v2356);
int64_t v2370 = !v2369;
v2368 = v2370; }
if (v2368) {
static String literal2371 = {0,"\143\141\154\143",4}; String *v2371 = &literal2371;
int64_t v2372 = 1LL;
Map v2373 = map_put(v2350,v2371,&v2372,sizeof v2372,0);
arcMap(v2373,1);
arcMap(v2350,0);
v2350 = v2373;
arcMap(v2373,0);
}
String * v2374 = v2357.f2;
static String literal2375 = {0,"\040\163\164\162\151\156\147\040\163\164\162\151\156\147",14}; String *v2375 = &literal2375;
int64_t v2376 = same(v2374,v2375);
int64_t v2377 = v2376; if (!v2377) {
String * v2378 = v2357.f2;
static String literal2379 = {0,"\040\142\171\164\145\163\040\142\171\164\145\163",12}; String *v2379 = &literal2379;
int64_t v2380 = same(v2378,v2379);
v2377 = v2380; }
if (v2377) {
static String literal2381 = {0,"\163\141\155\145",4}; String *v2381 = &literal2381;
int64_t v2382 = 1LL;
Map v2383 = map_put(v2350,v2381,&v2382,sizeof v2382,0);
arcMap(v2383,1);
arcMap(v2350,0);
v2350 = v2383;
arcMap(v2383,0);
}
}
String * v2384 = v2357.f0;
static String literal2385 = {0,"\160\162\151\156\164",5}; String *v2385 = &literal2385;
int64_t v2386 = same(v2384,v2385);
int64_t v2387 = v2386; if (v2387) {
String * v2388 = v2357.f2;
static String literal2389 = {0,"\040\146\154\157\141\164",6}; String *v2389 = &literal2389;
int64_t v2390 = same(v2388,v2389);
v2387 = v2390; }
if (v2387) {
static String literal2391 = {0,"\160\141\162\164",4}; String *v2391 = &literal2391;
int64_t v2392 = 1LL;
Map v2393 = map_put(v2350,v2391,&v2392,sizeof v2392,0);
arcMap(v2393,1);
arcMap(v2350,0);
v2350 = v2393;
arcMap(v2393,0);
static String literal2394 = {0,"\146\154\157\141\164",5}; String *v2394 = &literal2394;
int64_t v2395 = 1LL;
Map v2396 = map_put(v2350,v2394,&v2395,sizeof v2395,0);
arcMap(v2396,1);
arcMap(v2350,0);
v2350 = v2396;
arcMap(v2396,0);
}
String * v2397 = v2357.f0;
static String literal2398 = {0,"\143\141\154\154",4}; String *v2398 = &literal2398;
int64_t v2399 = same(v2397,v2398);
if (v2399) {
String * v2400 = v2357.f1;
static String literal2401 = {0,"\163\164\162\151\156\147\056\143\157\156\143\141\164",13}; String *v2401 = &literal2401;
int64_t v2402 = same(v2400,v2401);
if (v2402) {
static String literal2403 = {0,"\160\141\162\164",4}; String *v2403 = &literal2403;
int64_t v2404 = 1LL;
Map v2405 = map_put(v2350,v2403,&v2404,sizeof v2404,0);
arcMap(v2405,1);
arcMap(v2350,0);
v2350 = v2405;
arcMap(v2405,0);
static String literal2406 = {0,"\143\157\156\143\141\164",6}; String *v2406 = &literal2406;
int64_t v2407 = 1LL;
Map v2408 = map_put(v2350,v2406,&v2407,sizeof v2407,0);
arcMap(v2408,1);
arcMap(v2350,0);
v2350 = v2408;
arcMap(v2408,0);
}
String * v2409 = v2357.f1;
static String literal2410 = {0,"\142\171\164\145\163\056\145\156\143\157\144\145",12}; String *v2410 = &literal2410;
int64_t v2411 = same(v2409,v2410);
if (v2411) {
static String literal2412 = {0,"\145\156\143\157\144\145",6}; String *v2412 = &literal2412;
int64_t v2413 = 1LL;
Map v2414 = map_put(v2350,v2412,&v2413,sizeof v2413,0);
arcMap(v2414,1);
arcMap(v2350,0);
v2350 = v2414;
arcMap(v2414,0);
}
String * v2415 = v2357.f1;
static String literal2416 = {0,"\142\171\164\145\163\056\154\145\156\147\164\150",12}; String *v2416 = &literal2416;
int64_t v2417 = same(v2415,v2416);
if (v2417) {
static String literal2418 = {0,"\154\145\156\147\164\150",6}; String *v2418 = &literal2418;
int64_t v2419 = 1LL;
Map v2420 = map_put(v2350,v2418,&v2419,sizeof v2419,0);
arcMap(v2420,1);
arcMap(v2350,0);
v2350 = v2420;
arcMap(v2420,0);
}
}
String * v2421 = v2357.f3;
int64_t v2422 = fn89(v2421);
int64_t v2423 = v2422; if (v2423) {
String * v2424 = v2357.f0;
static String literal2425 = {0,"\143\141\154\154",4}; String *v2425 = &literal2425;
int64_t v2426 = same(v2424,v2425);
int64_t v2427 = v2426; if (!v2427) {
String * v2428 = v2357.f0;
static String literal2429 = {0,"\160\141\162\141\155",5}; String *v2429 = &literal2429;
int64_t v2430 = same(v2428,v2429);
v2427 = v2430; }
int64_t v2431 = v2427; if (!v2431) {
String * v2432 = v2357.f0;
static String literal2433 = {0,"\142\151\156\144",4}; String *v2433 = &literal2433;
int64_t v2434 = same(v2432,v2433);
v2431 = v2434; }
v2423 = v2431; }
if (v2423) {
static String literal2435 = {0,"\141\162\143",3}; String *v2435 = &literal2435;
int64_t v2436 = 1LL;
Map v2437 = map_put(v2350,v2435,&v2436,sizeof v2436,0);
arcMap(v2437,1);
arcMap(v2350,0);
v2350 = v2437;
arcMap(v2437,0);
}
String * v2438 = v2357.f0;
static String literal2439 = {0,"\162\145\164\165\162\156",6}; String *v2439 = &literal2439;
int64_t v2440 = same(v2438,v2439);
int64_t v2441 = v2440; if (v2441) {
static String literal2442 = {0,"\040",1}; String *v2442 = &literal2442;
Part part2443 = view(v2442);
String * v2444 = v2353.f2;
Part part2445 = view(v2444);
Part parts2446[] = {part2443,part2445,}; String *v2446 = build_string(parts2446,2,1179,67,13483,13496);
int64_t v2447 = fn89(v2446);
arc(v2446,0);
v2441 = v2447; }
if (v2441) {
static String literal2448 = {0,"\141\162\143",3}; String *v2448 = &literal2448;
int64_t v2449 = 1LL;
Map v2450 = map_put(v2350,v2448,&v2449,sizeof v2449,0);
arcMap(v2450,1);
arcMap(v2350,0);
v2350 = v2450;
arcMap(v2450,0);
}
arcRecord9(v2357,0);
}
arcList(v2355,0);
arcRecord3(v2353,0);
}
arcList(v2351,0);
static String literal2451 = {0,"\043\151\156\143\154\165\144\145\040\074\163\164\144\151\157\056\150\076\012\043\151\156\143\154\165\144\145\040\074\163\164\144\154\151\142\056\150\076\012\043\151\156\143\154\165\144\145\040\074\163\164\162\151\156\147\056\150\076",58}; String *v2451 = &literal2451;
fwrite(v2451->bytes,1,v2451->length,stdout); putchar(10);
int64_t v2452 = 2LL;
int64_t v2453 = v2452;
for (;;) {
int64_t v2454 = 1LL;
if (!v2454) break;
IoResult v2455 = ioArgument(v2453);
String * v2456 = v2455.r0;
OptIoError v2457 = v2455.r1;
int64_t v2458 = v2457.present;
if (v2458) {
arc(v2456,0);
goto exit2459;
}
int64_t v2460 = 1LL;
int64_t v2461 = calc('+',v2453,v2460,1187);
IoResult v2462 = ioArgument(v2461);
String * v2463 = v2462.r0;
OptIoError v2464 = v2462.r1;
int64_t v2465 = v2464.present;
if (v2465) {
int64_t v2466 = 2LL;
ioCleanup(ioMark);
arc(v2463,0);
arc(v2456,0);
arcMap(v2350,0);
arcList(v2345,0);
return v2466;
}
OptInt v2467 = {0}; v2467.present = map_get(v2350,v2456,&v2467.value);
int64_t v2468 = v2467.present;
if (v2468) {
fwrite(v2463->bytes,1,v2463->length,stdout); putchar(10);
}
int64_t v2469 = 2LL;
int64_t v2470 = calc('+',v2453,v2469,1192);
v2453 = v2470;
arc(v2463,0);
arc(v2456,0);
}
exit2459: ;
static String literal2471 = {0,"\164\171\160\145\144\145\146\040\165\156\151\157\156\040\173\040\151\156\164\066\064\137\164\040\151\073\040\144\157\165\142\154\145\040\146\073\040\123\164\162\151\156\147\040\052\160\073\040\175\040\103\145\154\154\073",55}; String *v2471 = &literal2471;
fwrite(v2471->bytes,1,v2471->length,stdout); putchar(10);
static String literal2472 = {0,"\143\141\154\143",4}; String *v2472 = &literal2472;
OptInt v2473 = {0}; v2473.present = map_get(v2350,v2472,&v2473.value);
int64_t v2474 = v2473.present;
if (v2474) {
static String literal2475 = {0,"\163\164\141\164\151\143\040\151\156\164\066\064\137\164\040\143\141\154\143\050\143\150\141\162\040\157\160\054\151\156\164\066\064\137\164\040\141\054\151\156\164\066\064\137\164\040\142\054\151\156\164\040\154\151\156\145\051\173",58}; String *v2475 = &literal2475;
fwrite(v2475->bytes,1,v2475->length,stdout); putchar(10);
static String literal2476 = {0,"\151\156\164\066\064\137\164\040\157\165\164\073\040\151\156\164\040\145\162\162\075\143\150\145\143\153\145\144\050\157\160\054\141\054\142\054\046\157\165\164\051\073",42}; String *v2476 = &literal2476;
fwrite(v2476->bytes,1,v2476->length,stdout); putchar(10);
static String literal2477 = {0,"\151\146\050\145\162\162\051\173\146\160\162\151\156\164\146\050\163\164\144\145\162\162\054\042\154\151\156\145\040\045\144\072\040\045\163\134\156\042\054\154\151\156\145\054\145\162\162\075\075\062\077\042\144\151\166\151\163\151\157\156\040\142\171\040\172\145\162\157\042\072\042\151\156\164\145\147\145\162\040\157\166\145\162\146\154\157\167\042\051\073\040\145\170\151\164\050\061\051\073\175",100}; String *v2477 = &literal2477;
fwrite(v2477->bytes,1,v2477->length,stdout); putchar(10);
static String literal2478 = {0,"\162\145\164\165\162\156\040\157\165\164\073\175",12}; String *v2478 = &literal2478;
fwrite(v2478->bytes,1,v2478->length,stdout); putchar(10);
}
Map v2479 = {0};
static String literal2480 = {0,"\163\164\162\151\156\147\056\143\157\156\143\141\164",13}; String *v2480 = &literal2480;
static String literal2481 = {0,"\143\157\156\143\141\164",6}; String *v2481 = &literal2481;
Map v2482 = map_put(v2479,v2480,&v2481,sizeof v2481,2);
static String literal2483 = {0,"\142\171\164\145\163\056\145\156\143\157\144\145",12}; String *v2483 = &literal2483;
static String literal2484 = {0,"\145\156\143\157\144\145",6}; String *v2484 = &literal2484;
Map v2485 = map_put(v2482,v2483,&v2484,sizeof v2484,2);
arcMap(v2482,0);
static String literal2486 = {0,"\142\171\164\145\163\056\154\145\156\147\164\150",12}; String *v2486 = &literal2486;
static String literal2487 = {0,"\142\171\164\145\137\154\145\156\147\164\150",11}; String *v2487 = &literal2487;
Map v2488 = map_put(v2485,v2486,&v2487,sizeof v2487,2);
arcMap(v2485,0);
Map v2489 = v2488;
arcMap(v2489,1);
arcMap(v2488,0);
List v2490 = v2345;
arcList(v2490,1);
for (int64_t v2491=0; v2491<v2490.length; ++v2491) {
Record3 v2492; memcpy(&v2492,v2490.store->items+v2491*sizeof v2492,sizeof v2492);
arcRecord3(v2492,1);
int64_t v2493 = v2492.f0;
int64_t v2494 = !v2493;
if (v2494) {
static String literal2495 = {0,"\146\156",2}; String *v2495 = &literal2495;
Part part2496 = view(v2495);
char tmp2497[21]; Part part2497 = decimal(tmp2497,v2491);
Part parts2498[] = {part2496,part2497,}; String *v2498 = build_string(parts2498,2,1202,32,14748,14755);
String * v2499 = v2498;
arc(v2499,1);
arc(v2498,0);
String * v2500 = v2492.f1;
Map v2501 = map_put(v2489,v2500,&v2499,sizeof v2499,2);
arcMap(v2501,1);
arcMap(v2489,0);
v2489 = v2501;
arcMap(v2501,0);
String * v2502 = fn32(v2492,v2499);
Part part2503 = view(v2502);
static String literal2504 = {0,"\073",1}; String *v2504 = &literal2504;
Part part2505 = view(v2504);
Part parts2506[] = {part2503,part2505,}; String *v2506 = build_string(parts2506,2,1204,30,14842,14868);
fwrite(v2506->bytes,1,v2506->length,stdout); putchar(10);
arc(v2506,0);
arc(v2502,0);
arc(v2499,0);
}
arcRecord3(v2492,0);
}
arcList(v2490,0);
List v2507 = v2345;
arcList(v2507,1);
for (int64_t v2508=0; v2508<v2507.length; ++v2508) {
Record3 v2509; memcpy(&v2509,v2507.store->items+v2508*sizeof v2509,sizeof v2509);
arcRecord3(v2509,1);
int64_t v2510 = v2509.f0;
int64_t v2511 = v2510;
if (v2511) {
static String literal2512 = {0,"\151\156\164\040\155\141\151\156\050\166\157\151\144\051\173",15}; String *v2512 = &literal2512;
fwrite(v2512->bytes,1,v2512->length,stdout); putchar(10);
}
else {
String * v2513 = v2509.f1;
String * v2514 = fn17(v2489,v2513);
String * v2515 = fn32(v2509,v2514);
Part part2516 = view(v2515);
static String literal2517 = {0,"\040\173",2}; String *v2517 = &literal2517;
Part part2518 = view(v2517);
Part parts2519[] = {part2516,part2518,}; String *v2519 = build_string(parts2519,2,1210,30,15058,15103);
fwrite(v2519->bytes,1,v2519->length,stdout); putchar(10);
arc(v2519,0);
arc(v2515,0);
arc(v2514,0);
}
fn40(v2509,v2489,v2511);
arcRecord3(v2509,0);
}
arcList(v2507,0);
int64_t v2520 = 0LL;
ioCleanup(ioMark);
arcMap(v2489,0);
arcMap(v2350,0);
arcList(v2345,0);
return v2520;
}
static List fn42(List v2521,List v2522,int64_t v2523) {
arcList(v2521,1);
arcList(v2522,1);
int64_t ioMark = ioSerial;
restart: ;
List v2524 = v2521;
arcList(v2524,1);
int64_t v2525 = v2522.length;
int64_t v2526 = v2525;
for (;;) {
int64_t v2527 = v2526 > v2523;
if (!v2527) break;
int64_t v2528 = 1LL;
int64_t v2529 = calc('-',v2526,v2528,1227);
v2526 = v2529;
if (v2526 < 0 || v2526 >= v2522.length) {fprintf(stderr,"line 1228: list range out of bounds%c",10); exit(1);}
Record2 v2530; memcpy(&v2530,v2522.store->items+v2526*sizeof v2530,sizeof v2530);
Record2 v2531 = v2530;
arcRecord2(v2531,1);
static String literal2532 = {0,"\145\156\144",3}; String *v2532 = &literal2532;
String * v2533 = v2532;
arc(v2533,1);
String * v2534 = v2531.f1;
int64_t v2535 = fn89(v2534);
if (v2535) {
static String literal2536 = {0,"\162\145\154\145\141\163\145",7}; String *v2536 = &literal2536;
arc(v2536,1);
arc(v2533,0);
v2533 = v2536;
}
String * v2538 = v2531.f0;
String * v2539 = v2531.f1;
static String literal2540 = {0,"",0}; String *v2540 = &literal2540;
Record9 v2541 = fn86(v2533,v2538,v2539,v2540);
List v2537 = list_append(v2524,&v2541,sizeof v2541,15);
arcList(v2537,1);
arcList(v2524,0);
v2524 = v2537;
arcList(v2537,0);
arcRecord9(v2541,0);
arc(v2533,0);
arcRecord2(v2531,0);
}
arcList(v2524,1);
ioCleanup(ioMark);
arcList(v2524,0);
arcList(v2522,0);
arcList(v2521,0);
return v2524;
}
static Record9 fn43(String * v2542,String * v2543) {
arc(v2542,1);
arc(v2543,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v2544 = fn89(v2543);
if (v2544) {
static String literal2545 = {0,"\162\145\164\141\151\156",6}; String *v2545 = &literal2545;
static String literal2546 = {0,"",0}; String *v2546 = &literal2546;
Record9 v2547 = fn86(v2545,v2542,v2546,v2543);
arcRecord9(v2547,1);
ioCleanup(ioMark);
arcRecord9(v2547,0);
arc(v2543,0);
arc(v2542,0);
return v2547;
}
static String literal2548 = {0,"\154\157\141\144",4}; String *v2548 = &literal2548;
static String literal2549 = {0,"",0}; String *v2549 = &literal2549;
Record9 v2550 = fn86(v2548,v2542,v2549,v2543);
arcRecord9(v2550,1);
ioCleanup(ioMark);
arcRecord9(v2550,0);
arc(v2543,0);
arc(v2542,0);
return v2550;
}
static int64_t fn44(Record6 v2551,int64_t v2552,int64_t v2553) {
arcRecord6(v2551,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v2554 = v2552;
int64_t v2555 = 0LL;
int64_t v2556 = v2555;
int64_t v2557 = 7LL;
int64_t v2558 = v2557;
int64_t v2559 = v2553;
for (;;) {
int64_t v2560 = v2554 < v2553;
if (!v2560) break;
String * v2561 = fn76(v2551,v2554);
String * v2562 = v2561;
arc(v2562,1);
arc(v2561,0);
static String literal2563 = {0,"\050",1}; String *v2563 = &literal2563;
int64_t v2564 = same(v2562,v2563);
if (v2564) {
int64_t v2565 = 1LL;
int64_t v2566 = calc('+',v2556,v2565,1249);
v2556 = v2566;
}
static String literal2567 = {0,"\051",1}; String *v2567 = &literal2567;
int64_t v2568 = same(v2562,v2567);
if (v2568) {
int64_t v2569 = 1LL;
int64_t v2570 = calc('-',v2556,v2569,1251);
v2556 = v2570;
}
int64_t v2571 = fn58(v2562);
int64_t v2572 = v2571;
int64_t v2573 = 1LL;
int64_t v2574 = calc('-',v2554,v2573,1253);
String * v2575 = fn76(v2551,v2574);
String * v2576 = v2575;
arc(v2576,1);
arc(v2575,0);
int64_t v2577 = 0LL;
int64_t v2578 = v2556 == v2577;
int64_t v2579 = v2578; if (v2579) {
int64_t v2580 = 0LL;
int64_t v2581 = v2572 > v2580;
v2579 = v2581; }
int64_t v2582 = v2579; if (v2582) {
int64_t v2583 = v2572 <= v2558;
v2582 = v2583; }
int64_t v2584 = v2582; if (v2584) {
int64_t v2585 = v2554 > v2552;
v2584 = v2585; }
int64_t v2586 = v2584; if (v2586) {
int64_t v2587 = fn58(v2576);
int64_t v2588 = 0LL;
int64_t v2589 = v2587 == v2588;
v2586 = v2589; }
int64_t v2590 = v2586; if (v2590) {
static String literal2591 = {0,"\041",1}; String *v2591 = &literal2591;
int64_t v2592 = !same(v2576,v2591);
v2590 = v2592; }
if (v2590) {
v2559 = v2554;
v2558 = v2572;
}
int64_t v2593 = 1LL;
int64_t v2594 = calc('+',v2554,v2593,1257);
v2554 = v2594;
arc(v2576,0);
arc(v2562,0);
}
ioCleanup(ioMark);
arcRecord6(v2551,0);
return v2559;
}
static Results45 fn45(Record1 v2595,Map v2596,int64_t v2597,int64_t v2598,List v2599,int64_t v2600,int64_t v2601) {
arcRecord1(v2595,1);
arcMap(v2596,1);
arcList(v2599,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v2602 = v2597 >= v2598;
int64_t v2603 = v2602; if (!v2603) {
int64_t v2604 = 128LL;
int64_t v2605 = v2601 > v2604;
v2603 = v2605; }
if (v2603) {
Results45 result2606;
arcList(v2599,1);
result2606.r0 = v2599;
static String literal2607 = {0,"\041",1}; String *v2607 = &literal2607;
arc(v2607,1);
ioCleanup(ioMark);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2606.r1 = v2607;
return result2606;
}
Record6 v2608 = v2595.f0;
Record6 v2609 = v2608;
arcRecord6(v2609,1);
String * v2610 = fn76(v2609,v2597);
String * v2611 = v2610;
arc(v2611,1);
arc(v2610,0);
int64_t v2612 = fn44(v2609,v2597,v2598);
int64_t v2613 = v2612;
int64_t v2614 = v2613 < v2598;
if (v2614) {
String * v2615 = fn76(v2609,v2613);
String * v2616 = v2615;
arc(v2616,1);
arc(v2615,0);
int64_t v2617 = 0LL;
int64_t v2618 = 1LL;
int64_t v2619 = calc('+',v2601,v2618,1268);
Results45 v2620 = fn45(v2595,v2596,v2597,v2613,v2599,v2617,v2619);
List v2621 = v2620.r0;
String * v2622 = v2620.r1;
static String literal2623 = {0,"\046\046",2}; String *v2623 = &literal2623;
int64_t v2624 = same(v2616,v2623);
int64_t v2625 = v2624; if (!v2625) {
static String literal2626 = {0,"\174\174",2}; String *v2626 = &literal2626;
int64_t v2627 = same(v2616,v2626);
v2625 = v2627; }
if (v2625) {
int64_t v2628 = 4LL;
int64_t v2629 = calc('*',v2613,v2628,1270);
int64_t v2630 = v2629;
int64_t v2631 = 1LL;
int64_t v2632 = calc('+',v2630,v2631,1271);
int64_t v2633 = v2632;
int64_t v2634 = 2LL;
int64_t v2635 = calc('+',v2630,v2634,1272);
int64_t v2636 = v2635;
static String literal2637 = {0,"\142\162\141\156\143\150",6}; String *v2637 = &literal2637;
Record9 v2638 = fn87(v2637,v2630,v2633);
Record9 v2639 = v2638;
arcRecord9(v2639,1);
arcRecord9(v2638,0);
static String literal2640 = {0,"\116\105\107\101\124\111\126\105",8}; String *v2640 = &literal2640;
String * v2641 = v2640;
arc(v2641,1);
static String literal2642 = {0,"\174\174",2}; String *v2642 = &literal2642;
int64_t v2643 = same(v2616,v2642);
if (v2643) {
static String literal2644 = {0,"\142\162\141\156\143\150",6}; String *v2644 = &literal2644;
Record9 v2645 = fn87(v2644,v2633,v2630);
arcRecord9(v2645,1);
arcRecord9(v2639,0);
v2639 = v2645;
arcRecord9(v2645,0);
static String literal2646 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; String *v2646 = &literal2646;
arc(v2646,1);
arc(v2641,0);
v2641 = v2646;
}
List v2647 = list_append(v2621,&v2639,sizeof v2639,15);
List v2648 = v2647;
arcList(v2648,1);
arcList(v2647,0);
Record9 v2650 = fn88(v2633);
List v2649 = list_append(v2648,&v2650,sizeof v2650,15);
arcList(v2649,1);
arcList(v2648,0);
v2648 = v2649;
arcList(v2649,0);
arcRecord9(v2650,0);
static String literal2652 = {0,"\143\157\156\163\164",5}; String *v2652 = &literal2652;
static String literal2653 = {0,"",0}; String *v2653 = &literal2653;
static String literal2654 = {0,"\040\142\157\157\154",5}; String *v2654 = &literal2654;
Record9 v2655 = fn86(v2652,v2641,v2653,v2654);
List v2651 = list_append(v2648,&v2655,sizeof v2655,15);
arcList(v2651,1);
arcList(v2648,0);
v2648 = v2651;
arcList(v2651,0);
arcRecord9(v2655,0);
static String literal2657 = {0,"\152\165\155\160",4}; String *v2657 = &literal2657;
Record9 v2658 = fn87(v2657,v2636,v2636);
List v2656 = list_append(v2648,&v2658,sizeof v2658,15);
arcList(v2656,1);
arcList(v2648,0);
v2648 = v2656;
arcList(v2656,0);
arcRecord9(v2658,0);
Record9 v2660 = fn88(v2630);
List v2659 = list_append(v2648,&v2660,sizeof v2660,15);
arcList(v2659,1);
arcList(v2648,0);
v2648 = v2659;
arcList(v2659,0);
arcRecord9(v2660,0);
int64_t v2661 = 1LL;
int64_t v2662 = calc('+',v2613,v2661,1283);
int64_t v2663 = 0LL;
int64_t v2664 = 1LL;
int64_t v2665 = calc('+',v2601,v2664,1283);
Results45 v2666 = fn45(v2595,v2596,v2662,v2598,v2648,v2663,v2665);
List v2667 = v2666.r0;
String * v2668 = v2666.r1;
static String literal2669 = {0,"\040\142\157\157\154",5}; String *v2669 = &literal2669;
int64_t v2670 = !same(v2622,v2669);
int64_t v2671 = v2670; if (!v2671) {
static String literal2672 = {0,"\040\142\157\157\154",5}; String *v2672 = &literal2672;
int64_t v2673 = !same(v2668,v2672);
v2671 = v2673; }
if (v2671) {
Results45 result2674;
arcList(v2599,1);
result2674.r0 = v2599;
static String literal2675 = {0,"\041",1}; String *v2675 = &literal2675;
arc(v2675,1);
ioCleanup(ioMark);
arc(v2668,0);
arcList(v2667,0);
arcList(v2648,0);
arc(v2641,0);
arcRecord9(v2639,0);
arc(v2622,0);
arcList(v2621,0);
arc(v2616,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2674.r1 = v2675;
return result2674;
}
Results45 result2676;
static String literal2678 = {0,"\152\165\155\160",4}; String *v2678 = &literal2678;
Record9 v2679 = fn87(v2678,v2636,v2636);
List v2677 = list_append(v2667,&v2679,sizeof v2679,15);
Record9 v2681 = fn88(v2636);
List v2680 = list_append(v2677,&v2681,sizeof v2681,15);
arcList(v2680,1);
result2676.r0 = v2680;
static String literal2682 = {0,"\040\142\157\157\154",5}; String *v2682 = &literal2682;
arc(v2682,1);
ioCleanup(ioMark);
arcList(v2680,0);
arcRecord9(v2681,0);
arcList(v2677,0);
arcRecord9(v2679,0);
arc(v2668,0);
arcList(v2667,0);
arcList(v2648,0);
arc(v2641,0);
arcRecord9(v2639,0);
arc(v2622,0);
arcList(v2621,0);
arc(v2616,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2676.r1 = v2682;
return result2676;
}
int64_t v2683 = 1LL;
int64_t v2684 = calc('+',v2613,v2683,1287);
int64_t v2685 = 0LL;
int64_t v2686 = 1LL;
int64_t v2687 = calc('+',v2601,v2686,1287);
Results45 v2688 = fn45(v2595,v2596,v2684,v2598,v2621,v2685,v2687);
List v2689 = v2688.r0;
String * v2690 = v2688.r1;
static String literal2691 = {0,"\041",1}; String *v2691 = &literal2691;
int64_t v2692 = same(v2622,v2691);
int64_t v2693 = v2692; if (!v2693) {
static String literal2694 = {0,"\041",1}; String *v2694 = &literal2694;
int64_t v2695 = same(v2690,v2694);
v2693 = v2695; }
if (v2693) {
Results45 result2696;
arcList(v2599,1);
result2696.r0 = v2599;
static String literal2697 = {0,"\041",1}; String *v2697 = &literal2697;
arc(v2697,1);
ioCleanup(ioMark);
arc(v2690,0);
arcList(v2689,0);
arc(v2622,0);
arcList(v2621,0);
arc(v2616,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2696.r1 = v2697;
return result2696;
}
String * v2698 = v2622;
arc(v2698,1);
int64_t v2699 = fn58(v2616);
int64_t v2700 = 4LL;
int64_t v2701 = v2699 == v2700;
if (v2701) {
static String literal2702 = {0,"\040\142\157\157\154",5}; String *v2702 = &literal2702;
arc(v2702,1);
arc(v2698,0);
v2698 = v2702;
}
Results45 result2703;
static String literal2705 = {0,"\142\151\156\141\162\171",6}; String *v2705 = &literal2705;
Part part2706 = view(v2622);
Part part2707 = view(v2690);
Part parts2708[] = {part2706,part2707,}; String *v2708 = build_string(parts2708,2,1293,80,3402,3410);
Record9 v2709 = fn29(v2609,v2613,v2613,v2705,v2616,v2708,v2698);
List v2704 = list_append(v2689,&v2709,sizeof v2709,15);
arcList(v2704,1);
result2703.r0 = v2704;
arc(v2698,1);
ioCleanup(ioMark);
arcList(v2704,0);
arcRecord9(v2709,0);
arc(v2708,0);
arc(v2698,0);
arc(v2690,0);
arcList(v2689,0);
arc(v2622,0);
arcList(v2621,0);
arc(v2616,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2703.r1 = v2698;
return result2703;
}
static String literal2710 = {0,"\050",1}; String *v2710 = &literal2710;
int64_t v2711 = same(v2611,v2710);
if (v2711) {
int64_t v2712 = 1LL;
int64_t v2713 = calc('+',v2597,v2712,1295);
int64_t v2714 = 1LL;
int64_t v2715 = calc('-',v2598,v2714,1295);
int64_t v2716 = 1LL;
int64_t v2717 = calc('+',v2601,v2716,1295);
Results45 v2718 = fn45(v2595,v2596,v2713,v2715,v2599,v2600,v2717);
List v2719 = v2718.r0;
String * v2720 = v2718.r1;
Results45 result2721;
arcList(v2719,1);
result2721.r0 = v2719;
arc(v2720,1);
ioCleanup(ioMark);
arc(v2720,0);
arcList(v2719,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2721.r1 = v2720;
return result2721;
}
static String literal2722 = {0,"\055",1}; String *v2722 = &literal2722;
int64_t v2723 = same(v2611,v2722);
int64_t v2724 = v2723; if (!v2724) {
static String literal2725 = {0,"\041",1}; String *v2725 = &literal2725;
int64_t v2726 = same(v2611,v2725);
v2724 = v2726; }
if (v2724) {
int64_t v2727 = 1LL;
int64_t v2728 = calc('+',v2597,v2727,1298);
int64_t v2729 = 0LL;
int64_t v2730 = 1LL;
int64_t v2731 = calc('+',v2601,v2730,1298);
Results45 v2732 = fn45(v2595,v2596,v2728,v2598,v2599,v2729,v2731);
List v2733 = v2732.r0;
String * v2734 = v2732.r1;
Results45 result2735;
static String literal2737 = {0,"\165\156\141\162\171",5}; String *v2737 = &literal2737;
Record9 v2738 = fn29(v2609,v2597,v2597,v2737,v2611,v2734,v2734);
List v2736 = list_append(v2733,&v2738,sizeof v2738,15);
arcList(v2736,1);
result2735.r0 = v2736;
arc(v2734,1);
ioCleanup(ioMark);
arcList(v2736,0);
arcRecord9(v2738,0);
arc(v2734,0);
arcList(v2733,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2735.r1 = v2734;
return result2735;
}
static String literal2739 = {0,"\050",1}; String *v2739 = &literal2739;
int64_t v2740 = fn18(v2609,v2597,v2598,v2739);
int64_t v2741 = v2740;
int64_t v2742 = v2741 < v2598;
int64_t v2743 = v2742; if (v2743) {
int64_t v2744 = 1LL;
int64_t v2745 = calc('-',v2598,v2744,1301);
String * v2746 = fn76(v2609,v2745);
static String literal2747 = {0,"\051",1}; String *v2747 = &literal2747;
int64_t v2748 = same(v2746,v2747);
arc(v2746,0);
v2743 = v2748; }
if (v2743) {
String * v2749 = fn81(v2609,v2597,v2741);
String * v2750 = v2749;
arc(v2750,1);
arc(v2749,0);
List v2751 = v2599;
arcList(v2751,1);
static String literal2752 = {0,"",0}; String *v2752 = &literal2752;
String * v2753 = v2752;
arc(v2753,1);
int64_t v2754 = 1LL;
int64_t v2755 = calc('+',v2741,v2754,1305);
int64_t v2756 = v2755;
for (;;) {
int64_t v2757 = 1LL;
int64_t v2758 = calc('-',v2598,v2757,1306);
int64_t v2759 = v2756 < v2758;
if (!v2759) break;
int64_t v2760 = 1LL;
int64_t v2761 = calc('-',v2598,v2760,1307);
static String literal2762 = {0,"\054",1}; String *v2762 = &literal2762;
int64_t v2763 = fn18(v2609,v2756,v2761,v2762);
int64_t v2764 = v2763;
int64_t v2765 = 0LL;
int64_t v2766 = 1LL;
int64_t v2767 = calc('+',v2601,v2766,1308);
Results45 v2768 = fn45(v2595,v2596,v2756,v2764,v2751,v2765,v2767);
List v2769 = v2768.r0;
String * v2770 = v2768.r1;
static String literal2771 = {0,"\041",1}; String *v2771 = &literal2771;
int64_t v2772 = same(v2770,v2771);
if (v2772) {
Results45 result2773;
arcList(v2599,1);
result2773.r0 = v2599;
static String literal2774 = {0,"\041",1}; String *v2774 = &literal2774;
arc(v2774,1);
ioCleanup(ioMark);
arc(v2770,0);
arcList(v2769,0);
arc(v2753,0);
arcList(v2751,0);
arc(v2750,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2773.r1 = v2774;
return result2773;
}
arcList(v2769,1);
arcList(v2751,0);
v2751 = v2769;
Part part2775 = view(v2753);
Part part2776 = view(v2770);
Part parts2777[] = {part2775,part2776,}; String *v2777 = build_string(parts2777,2,1312,20,4399,4415);
arc(v2777,1);
arc(v2753,0);
v2753 = v2777;
arc(v2777,0);
int64_t v2778 = 1LL;
int64_t v2779 = calc('+',v2764,v2778,1313);
v2756 = v2779;
arc(v2770,0);
arcList(v2769,0);
}
int64_t v2780 = v2600; if (v2780) {
String * v2781 = v2595.f1;
int64_t v2782 = same(v2750,v2781);
v2780 = v2782; }
if (v2780) {
Results45 result2783;
arcList(v2751,1);
result2783.r0 = v2751;
static String literal2784 = {0,"\164\141\151\154",4}; String *v2784 = &literal2784;
arc(v2784,1);
ioCleanup(ioMark);
arc(v2753,0);
arcList(v2751,0);
arc(v2750,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2783.r1 = v2784;
return result2783;
}
Map v2785 = v2595.f3;
String * v2786 = fn17(v2785,v2750);
String * v2787 = v2786;
arc(v2787,1);
arc(v2786,0);
static String literal2788 = {0,"",0}; String *v2788 = &literal2788;
int64_t v2789 = same(v2787,v2788);
int64_t v2790 = v2789; if (!v2790) {
Map v2791 = v2595.f3;
static String literal2792 = {0,"\141\162\147\163\040",5}; String *v2792 = &literal2792;
Part part2793 = view(v2792);
Part part2794 = view(v2750);
Part parts2795[] = {part2793,part2794,}; String *v2795 = build_string(parts2795,2,1317,73,4655,4669);
String * v2796 = fn17(v2791,v2795);
int64_t v2797 = !same(v2753,v2796);
arc(v2796,0);
arc(v2795,0);
v2790 = v2797; }
if (v2790) {
Results45 result2798;
arcList(v2599,1);
result2798.r0 = v2599;
static String literal2799 = {0,"\041",1}; String *v2799 = &literal2799;
arc(v2799,1);
ioCleanup(ioMark);
arc(v2787,0);
arc(v2753,0);
arcList(v2751,0);
arc(v2750,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2798.r1 = v2799;
return result2798;
}
static String literal2800 = {0,"\040\166\157\151\144",5}; String *v2800 = &literal2800;
int64_t v2801 = same(v2787,v2800);
if (v2801) {
Results45 result2802;
static String literal2804 = {0,"\143\141\154\154",4}; String *v2804 = &literal2804;
static String literal2805 = {0,"",0}; String *v2805 = &literal2805;
Record9 v2806 = fn86(v2804,v2750,v2753,v2805);
List v2803 = list_append(v2751,&v2806,sizeof v2806,15);
arcList(v2803,1);
result2802.r0 = v2803;
static String literal2807 = {0,"",0}; String *v2807 = &literal2807;
arc(v2807,1);
ioCleanup(ioMark);
arcList(v2803,0);
arcRecord9(v2806,0);
arc(v2787,0);
arc(v2753,0);
arcList(v2751,0);
arc(v2750,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2802.r1 = v2807;
return result2802;
}
Results45 result2808;
int64_t v2810 = 1LL;
int64_t v2811 = calc('-',v2598,v2810,1321);
static String literal2812 = {0,"\143\141\154\154",4}; String *v2812 = &literal2812;
Record9 v2813 = fn29(v2609,v2597,v2811,v2812,v2750,v2753,v2787);
List v2809 = list_append(v2751,&v2813,sizeof v2813,15);
arcList(v2809,1);
result2808.r0 = v2809;
arc(v2787,1);
ioCleanup(ioMark);
arcList(v2809,0);
arcRecord9(v2813,0);
arc(v2787,0);
arc(v2753,0);
arcList(v2751,0);
arc(v2750,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2808.r1 = v2787;
return result2808;
}
int64_t v2814 = 1LL;
int64_t v2815 = calc('+',v2597,v2814,1322);
int64_t v2816 = v2598 != v2815;
if (v2816) {
Results45 result2817;
arcList(v2599,1);
result2817.r0 = v2599;
static String literal2818 = {0,"\041",1}; String *v2818 = &literal2818;
arc(v2818,1);
ioCleanup(ioMark);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2817.r1 = v2818;
return result2817;
}
String * v2819 = fn77(v2609,v2597);
String * v2820 = v2819;
arc(v2820,1);
arc(v2819,0);
static String literal2821 = {0,"\116\101\115\105",4}; String *v2821 = &literal2821;
int64_t v2822 = same(v2611,v2821);
if (v2822) {
String * v2823 = fn17(v2596,v2820);
String * v2824 = v2823;
arc(v2824,1);
arc(v2823,0);
static String literal2825 = {0,"",0}; String *v2825 = &literal2825;
int64_t v2826 = same(v2824,v2825);
if (v2826) {
Results45 result2827;
arcList(v2599,1);
result2827.r0 = v2599;
static String literal2828 = {0,"\041",1}; String *v2828 = &literal2828;
arc(v2828,1);
ioCleanup(ioMark);
arc(v2824,0);
arc(v2820,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2827.r1 = v2828;
return result2827;
}
Results45 result2829;
Record9 v2831 = fn43(v2820,v2824);
List v2830 = list_append(v2599,&v2831,sizeof v2831,15);
arcList(v2830,1);
result2829.r0 = v2830;
arc(v2824,1);
ioCleanup(ioMark);
arcList(v2830,0);
arcRecord9(v2831,0);
arc(v2824,0);
arc(v2820,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2829.r1 = v2824;
return result2829;
}
Map v2832 = {0};
static String literal2833 = {0,"\111\116\124",3}; String *v2833 = &literal2833;
static String literal2834 = {0,"\040\151\156\164",4}; String *v2834 = &literal2834;
Map v2835 = map_put(v2832,v2833,&v2834,sizeof v2834,2);
static String literal2836 = {0,"\106\114\117\101\124",5}; String *v2836 = &literal2836;
static String literal2837 = {0,"\040\146\154\157\141\164",6}; String *v2837 = &literal2837;
Map v2838 = map_put(v2835,v2836,&v2837,sizeof v2837,2);
arcMap(v2835,0);
static String literal2839 = {0,"\123\124\122\111\116\107",6}; String *v2839 = &literal2839;
static String literal2840 = {0,"\040\163\164\162\151\156\147",7}; String *v2840 = &literal2840;
Map v2841 = map_put(v2838,v2839,&v2840,sizeof v2840,2);
arcMap(v2838,0);
static String literal2842 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; String *v2842 = &literal2842;
static String literal2843 = {0,"\040\142\157\157\154",5}; String *v2843 = &literal2843;
Map v2844 = map_put(v2841,v2842,&v2843,sizeof v2843,2);
arcMap(v2841,0);
static String literal2845 = {0,"\116\105\107\101\124\111\126\105",8}; String *v2845 = &literal2845;
static String literal2846 = {0,"\040\142\157\157\154",5}; String *v2846 = &literal2846;
Map v2847 = map_put(v2844,v2845,&v2846,sizeof v2846,2);
arcMap(v2844,0);
Map v2848 = v2847;
arcMap(v2848,1);
arcMap(v2847,0);
String * v2849 = fn17(v2848,v2611);
String * v2850 = v2849;
arc(v2850,1);
arc(v2849,0);
static String literal2851 = {0,"",0}; String *v2851 = &literal2851;
int64_t v2852 = same(v2850,v2851);
int64_t v2853 = v2852; if (!v2853) {
static String literal2854 = {0,"\123\124\122\111\116\107",6}; String *v2854 = &literal2854;
int64_t v2855 = same(v2611,v2854);
int64_t v2856 = v2855; if (v2856) {
static String literal2857 = {0,"\173",1}; String *v2857 = &literal2857;
int64_t v2858 = fn94(v2820,v2857);
v2856 = v2858; }
v2853 = v2856; }
if (v2853) {
Results45 result2859;
arcList(v2599,1);
result2859.r0 = v2599;
static String literal2860 = {0,"\041",1}; String *v2860 = &literal2860;
arc(v2860,1);
ioCleanup(ioMark);
arc(v2850,0);
arcMap(v2848,0);
arc(v2820,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2859.r1 = v2860;
return result2859;
}
Results45 result2861;
static String literal2863 = {0,"\143\157\156\163\164",5}; String *v2863 = &literal2863;
static String literal2864 = {0,"",0}; String *v2864 = &literal2864;
Record9 v2865 = fn86(v2863,v2820,v2864,v2850);
List v2862 = list_append(v2599,&v2865,sizeof v2865,15);
arcList(v2862,1);
result2861.r0 = v2862;
arc(v2850,1);
ioCleanup(ioMark);
arcList(v2862,0);
arcRecord9(v2865,0);
arc(v2850,0);
arcMap(v2848,0);
arc(v2820,0);
arc(v2611,0);
arcRecord6(v2609,0);
arcList(v2599,0);
arcMap(v2596,0);
arcRecord1(v2595,0);
result2861.r1 = v2850;
return result2861;
}
static Results46 fn46(Record1 v2866,int64_t v2867,Map v2868,List v2869,List v2870,int64_t v2871,int64_t v2872) {
arcRecord1(v2866,1);
arcMap(v2868,1);
arcList(v2869,1);
arcList(v2870,1);
int64_t ioMark = ioSerial;
restart: ;
Record6 v2873 = v2866.f0;
Record6 v2874 = v2873;
arcRecord6(v2874,1);
List v2875 = v2870;
arcList(v2875,1);
Map v2876 = v2868;
arcMap(v2876,1);
List v2877 = v2869;
arcList(v2877,1);
int64_t v2878 = v2867;
int64_t v2879 = 0LL;
int64_t v2880 = v2879;
for (;;) {
String * v2881 = fn76(v2874,v2878);
static String literal2882 = {0,"\104\105\104\105\116\124",6}; String *v2882 = &literal2882;
int64_t v2883 = !same(v2881,v2882);
arc(v2881,0);
if (!v2883) break;
String * v2884 = fn76(v2874,v2878);
String * v2885 = v2884;
arc(v2885,1);
arc(v2884,0);
int64_t v2886 = v2880; if (!v2886) {
static String literal2887 = {0,"",0}; String *v2887 = &literal2887;
int64_t v2888 = same(v2885,v2887);
v2886 = v2888; }
int64_t v2889 = v2886; if (!v2889) {
static String literal2890 = {0,"\105\117\106",3}; String *v2890 = &literal2890;
int64_t v2891 = same(v2885,v2890);
v2889 = v2891; }
if (v2889) {
Results46 result2892;
arcList(v2870,1);
result2892.r0 = v2870;
int64_t v2893 = -1LL;
result2892.r1 = v2893;
ioCleanup(ioMark);
arc(v2885,0);
arcList(v2877,0);
arcMap(v2876,0);
arcList(v2875,0);
arcRecord6(v2874,0);
arcList(v2870,0);
arcList(v2869,0);
arcMap(v2868,0);
arcRecord1(v2866,0);
result2892.r2 = v2880;
return result2892;
}
int64_t v2894 = fn80(v2874,v2878);
int64_t v2895 = v2894;
static String literal2896 = {0,"\124\101\113\105\040\111\124\040\102\101\103\113",12}; String *v2896 = &literal2896;
int64_t v2897 = same(v2885,v2896);
int64_t v2898 = v2897;
static String literal2899 = {0,"\122\105\120\105\101\124",6}; String *v2899 = &literal2899;
int64_t v2900 = same(v2885,v2899);
int64_t v2901 = v2900;
static String literal2902 = {0,"\127\110\101\124\040\111\106\040\124\110\111\123\040\111\123\040\101\040\104\122\105\101\115",23}; String *v2902 = &literal2902;
int64_t v2903 = same(v2885,v2902);
int64_t v2904 = v2903;
static String literal2905 = {0,"\123\124\101\131\040\110\105\122\105",9}; String *v2905 = &literal2905;
int64_t v2906 = same(v2885,v2905);
int64_t v2907 = v2906; if (!v2907) {
static String literal2908 = {0,"\114\111\121\125\111\104\040\115\105\124\101\114",12}; String *v2908 = &literal2908;
int64_t v2909 = same(v2885,v2908);
v2907 = v2909; }
int64_t v2910 = v2907;
static String literal2911 = {0,"\124\101\114\113\040\124\117\040\124\110\105\040\110\101\116\104",16}; String *v2911 = &literal2911;
int64_t v2912 = same(v2885,v2911);
int64_t v2913 = v2912;
static String literal2914 = {0,"\116\101\115\105",4}; String *v2914 = &literal2914;
int64_t v2915 = same(v2885,v2914);
int64_t v2916 = v2915; if (v2916) {
int64_t v2917 = 1LL;
int64_t v2918 = calc('+',v2878,v2917,1354);
String * v2919 = fn76(v2874,v2918);
static String literal2920 = {0,"\050",1}; String *v2920 = &literal2920;
int64_t v2921 = !same(v2919,v2920);
arc(v2919,0);
v2916 = v2921; }
int64_t v2922 = v2916;
int64_t v2923 = 1LL;
int64_t v2924 = calc('+',v2878,v2923,1355);
int64_t v2925 = v2924;
int64_t v2926 = 4LL;
int64_t v2927 = calc('*',v2878,v2926,1356);
int64_t v2928 = 4LL;
int64_t v2929 = calc('+',v2927,v2928,1356);
int64_t v2930 = v2929;
if (v2901) {
static String literal2932 = {0,"\152\165\155\160",4}; String *v2932 = &literal2932;
Record9 v2933 = fn87(v2932,v2930,v2930);
List v2931 = list_append(v2875,&v2933,sizeof v2933,15);
arcList(v2931,1);
arcList(v2875,0);
v2875 = v2931;
arcList(v2931,0);
arcRecord9(v2933,0);
Record9 v2935 = fn88(v2930);
List v2934 = list_append(v2875,&v2935,sizeof v2935,15);
arcList(v2934,1);
arcList(v2875,0);
v2875 = v2934;
arcList(v2934,0);
arcRecord9(v2935,0);
}
if (v2910) {
static String literal2936 = {0,"\075",1}; String *v2936 = &literal2936;
int64_t v2937 = fn18(v2874,v2878,v2895,v2936);
int64_t v2938 = 1LL;
int64_t v2939 = calc('+',v2937,v2938,1361);
v2925 = v2939;
static String literal2940 = {0,"\054",1}; String *v2940 = &literal2940;
int64_t v2941 = fn18(v2874,v2878,v2925,v2940);
int64_t v2942 = v2941 < v2925;
if (v2942) {
Results46 result2943;
arcList(v2870,1);
result2943.r0 = v2870;
int64_t v2944 = -1LL;
result2943.r1 = v2944;
ioCleanup(ioMark);
arc(v2885,0);
arcList(v2877,0);
arcMap(v2876,0);
arcList(v2875,0);
arcRecord6(v2874,0);
arcList(v2870,0);
arcList(v2869,0);
arcMap(v2868,0);
arcRecord1(v2866,0);
result2943.r2 = v2880;
return result2943;
}
}
static String literal2945 = {0,"\116\101\115\105",4}; String *v2945 = &literal2945;
int64_t v2946 = same(v2885,v2945);
if (v2946) {
v2925 = v2878;
}
if (v2922) {
int64_t v2947 = 2LL;
int64_t v2948 = calc('+',v2925,v2947,1367);
v2925 = v2948;
int64_t v2949 = 1LL;
int64_t v2950 = calc('+',v2878,v2949,1368);
String * v2951 = fn76(v2874,v2950);
static String literal2952 = {0,"\075",1}; String *v2952 = &literal2952;
int64_t v2953 = !same(v2951,v2952);
arc(v2951,0);
if (v2953) {
String * v2955 = fn77(v2874,v2878);
String * v2956 = fn77(v2874,v2878);
String * v2957 = fn17(v2876,v2956);
Record9 v2958 = fn43(v2955,v2957);
List v2954 = list_append(v2875,&v2958,sizeof v2958,15);
arcList(v2954,1);
arcList(v2875,0);
v2875 = v2954;
arcList(v2954,0);
arcRecord9(v2958,0);
arc(v2957,0);
arc(v2956,0);
arc(v2955,0);
}
}
static String literal2959 = {0,"\101\102\117\122\124\040\115\111\123\123\111\117\116",13}; String *v2959 = &literal2959;
int64_t v2960 = same(v2885,v2959);
int64_t v2961 = v2960; if (!v2961) {
static String literal2962 = {0,"\107\117\040\117\116",5}; String *v2962 = &literal2962;
int64_t v2963 = same(v2885,v2962);
v2961 = v2963; }
if (v2961) {
int64_t v2964 = v2871;
static String literal2965 = {0,"\101\102\117\122\124\040\115\111\123\123\111\117\116",13}; String *v2965 = &literal2965;
int64_t v2966 = same(v2885,v2965);
if (v2966) {
int64_t v2967 = 2LL;
int64_t v2968 = calc('+',v2964,v2967,1373);
v2964 = v2968;
}
List v2969 = fn42(v2875,v2877,v2872);
static String literal2971 = {0,"\152\165\155\160",4}; String *v2971 = &literal2971;
Record9 v2972 = fn87(v2971,v2964,v2964);
List v2970 = list_append(v2969,&v2972,sizeof v2972,15);
arcList(v2970,1);
arcList(v2875,0);
v2875 = v2970;
arcList(v2970,0);
arcRecord9(v2972,0);
arcList(v2969,0);
int64_t v2973 = 1LL;
v2880 = v2973;
int64_t v2974 = 1LL;
int64_t v2975 = calc('+',v2895,v2974,1376);
v2878 = v2975;
arc(v2885,0);
continue;
}
static String literal2976 = {0,"",0}; String *v2976 = &literal2976;
String * v2977 = v2976;
arc(v2977,1);
int64_t v2978 = v2925 < v2895;
if (v2978) {
int64_t v2979 = 0LL;
Results45 v2980 = fn45(v2866,v2876,v2925,v2895,v2875,v2898,v2979);
List v2981 = v2980.r0;
String * v2982 = v2980.r1;
static String literal2983 = {0,"\041",1}; String *v2983 = &literal2983;
int64_t v2984 = same(v2982,v2983);
if (v2984) {
Results46 result2985;
arcList(v2870,1);
result2985.r0 = v2870;
int64_t v2986 = -1LL;
result2985.r1 = v2986;
ioCleanup(ioMark);
arc(v2982,0);
arcList(v2981,0);
arc(v2977,0);
arc(v2885,0);
arcList(v2877,0);
arcMap(v2876,0);
arcList(v2875,0);
arcRecord6(v2874,0);
arcList(v2870,0);
arcList(v2869,0);
arcMap(v2868,0);
arcRecord1(v2866,0);
result2985.r2 = v2880;
return result2985;
}
arcList(v2981,1);
arcList(v2875,0);
v2875 = v2981;
arc(v2982,1);
arc(v2977,0);
v2977 = v2982;
arc(v2982,0);
arcList(v2981,0);
}
int64_t v2987 = v2901; if (!v2987) {
v2987 = v2904; }
if (v2987) {
int64_t v2988 = 1LL;
int64_t v2989 = calc('+',v2930,v2988,1386);
int64_t v2990 = v2989;
int64_t v2991 = 2LL;
int64_t v2992 = calc('+',v2930,v2991,1387);
int64_t v2993 = v2992;
int64_t v2994 = 3LL;
int64_t v2995 = calc('+',v2930,v2994,1388);
int64_t v2996 = v2995;
int64_t v2997 = v2925 == v2895;
if (v2997) {
static String literal2999 = {0,"\143\157\156\163\164",5}; String *v2999 = &literal2999;
static String literal3000 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; String *v3000 = &literal3000;
static String literal3001 = {0,"",0}; String *v3001 = &literal3001;
static String literal3002 = {0,"\040\142\157\157\154",5}; String *v3002 = &literal3002;
Record9 v3003 = fn86(v2999,v3000,v3001,v3002);
List v2998 = list_append(v2875,&v3003,sizeof v3003,15);
arcList(v2998,1);
arcList(v2875,0);
v2875 = v2998;
arcList(v2998,0);
arcRecord9(v3003,0);
}
static String literal3005 = {0,"\142\162\141\156\143\150",6}; String *v3005 = &literal3005;
Record9 v3006 = fn87(v3005,v2990,v2993);
List v3004 = list_append(v2875,&v3006,sizeof v3006,15);
arcList(v3004,1);
arcList(v2875,0);
v2875 = v3004;
arcList(v3004,0);
arcRecord9(v3006,0);
Record9 v3008 = fn88(v2990);
List v3007 = list_append(v2875,&v3008,sizeof v3008,15);
arcList(v3007,1);
arcList(v2875,0);
v2875 = v3007;
arcList(v3007,0);
arcRecord9(v3008,0);
int64_t v3009 = v2871;
int64_t v3010 = v2872;
if (v2901) {
v3009 = v2930;
int64_t v3011 = v2877.length;
v3010 = v3011;
}
int64_t v3012 = 2LL;
int64_t v3013 = calc('+',v2895,v3012,1398);
Results46 v3014 = fn46(v2866,v3013,v2876,v2877,v2875,v3009,v3010);
List v3015 = v3014.r0;
int64_t v3016 = v3014.r1;
int64_t v3017 = v3014.r2;
int64_t v3018 = 0LL;
int64_t v3019 = v3016 < v3018;
if (v3019) {
Results46 result3020;
arcList(v2870,1);
result3020.r0 = v2870;
int64_t v3021 = -1LL;
result3020.r1 = v3021;
ioCleanup(ioMark);
arcList(v3015,0);
arc(v2977,0);
arc(v2885,0);
arcList(v2877,0);
arcMap(v2876,0);
arcList(v2875,0);
arcRecord6(v2874,0);
arcList(v2870,0);
arcList(v2869,0);
arcMap(v2868,0);
arcRecord1(v2866,0);
result3020.r2 = v2880;
return result3020;
}
arcList(v3015,1);
arcList(v2875,0);
v2875 = v3015;
v2878 = v3016;
if (v2901) {
int64_t v3022 = !v3017;
if (v3022) {
static String literal3024 = {0,"\152\165\155\160",4}; String *v3024 = &literal3024;
Record9 v3025 = fn87(v3024,v2930,v2930);
List v3023 = list_append(v2875,&v3025,sizeof v3025,15);
arcList(v3023,1);
arcList(v2875,0);
v2875 = v3023;
arcList(v3023,0);
arcRecord9(v3025,0);
}
Record9 v3027 = fn88(v2993);
List v3026 = list_append(v2875,&v3027,sizeof v3027,15);
arcList(v3026,1);
arcList(v2875,0);
v2875 = v3026;
arcList(v3026,0);
arcRecord9(v3027,0);
arcList(v3015,0);
arc(v2977,0);
arc(v2885,0);
continue;
}
int64_t v3028 = !v3017;
if (v3028) {
static String literal3030 = {0,"\152\165\155\160",4}; String *v3030 = &literal3030;
Record9 v3031 = fn87(v3030,v2996,v2996);
List v3029 = list_append(v2875,&v3031,sizeof v3031,15);
arcList(v3029,1);
arcList(v2875,0);
v2875 = v3029;
arcList(v3029,0);
arcRecord9(v3031,0);
}
Record9 v3033 = fn88(v2993);
List v3032 = list_append(v2875,&v3033,sizeof v3033,15);
arcList(v3032,1);
arcList(v2875,0);
v2875 = v3032;
arcList(v3032,0);
arcRecord9(v3033,0);
int64_t v3034 = 0LL;
int64_t v3035 = v3034;
String * v3036 = fn76(v2874,v3016);
static String literal3037 = {0,"\111\040\107\125\105\123\123\040\116\117\124",11}; String *v3037 = &literal3037;
int64_t v3038 = same(v3036,v3037);
arc(v3036,0);
if (v3038) {
int64_t v3039 = 3LL;
int64_t v3040 = calc('+',v3016,v3039,1413);
Results46 v3041 = fn46(v2866,v3040,v2876,v2877,v2875,v2871,v2872);
List v3042 = v3041.r0;
int64_t v3043 = v3041.r1;
int64_t v3044 = v3041.r2;
int64_t v3045 = 0LL;
int64_t v3046 = v3043 < v3045;
if (v3046) {
Results46 result3047;
arcList(v2870,1);
result3047.r0 = v2870;
int64_t v3048 = -1LL;
result3047.r1 = v3048;
ioCleanup(ioMark);
arcList(v3042,0);
arcList(v3015,0);
arc(v2977,0);
arc(v2885,0);
arcList(v2877,0);
arcMap(v2876,0);
arcList(v2875,0);
arcRecord6(v2874,0);
arcList(v2870,0);
arcList(v2869,0);
arcMap(v2868,0);
arcRecord1(v2866,0);
result3047.r2 = v2880;
return result3047;
}
arcList(v3042,1);
arcList(v2875,0);
v2875 = v3042;
v2878 = v3043;
v3035 = v3044;
arcList(v3042,0);
}
int64_t v3049 = v3017; if (v3049) {
v3049 = v3035; }
v2880 = v3049;
int64_t v3050 = !v3035;
if (v3050) {
static String literal3052 = {0,"\152\165\155\160",4}; String *v3052 = &literal3052;
Record9 v3053 = fn87(v3052,v2996,v2996);
List v3051 = list_append(v2875,&v3053,sizeof v3053,15);
arcList(v3051,1);
arcList(v2875,0);
v2875 = v3051;
arcList(v3051,0);
arcRecord9(v3053,0);
}
int64_t v3054 = !v2880;
if (v3054) {
Record9 v3056 = fn88(v2996);
List v3055 = list_append(v2875,&v3056,sizeof v3056,15);
arcList(v3055,1);
arcList(v2875,0);
v2875 = v3055;
arcList(v3055,0);
arcRecord9(v3056,0);
}
arcList(v3015,0);
arc(v2977,0);
arc(v2885,0);
continue;
}
if (v2898) {
int64_t v3057 = 0LL;
List v3058 = fn42(v2875,v2877,v3057);
arcList(v3058,1);
arcList(v2875,0);
v2875 = v3058;
arcList(v3058,0);
static String literal3059 = {0,"\164\141\151\154",4}; String *v3059 = &literal3059;
int64_t v3060 = same(v2977,v3059);
if (v3060) {
static String literal3062 = {0,"\164\141\151\154",4}; String *v3062 = &literal3062;
String * v3063 = v2866.f1;
static String literal3064 = {0,"",0}; String *v3064 = &literal3064;
static String literal3065 = {0,"",0}; String *v3065 = &literal3065;
Record9 v3066 = fn86(v3062,v3063,v3064,v3065);
List v3061 = list_append(v2875,&v3066,sizeof v3066,15);
arcList(v3061,1);
arcList(v2875,0);
v2875 = v3061;
arcList(v3061,0);
arcRecord9(v3066,0);
}
else {
static String literal3068 = {0,"\162\145\164\165\162\156",6}; String *v3068 = &literal3068;
String * v3069 = v2866.f2;
static String literal3070 = {0,"",0}; String *v3070 = &literal3070;
static String literal3071 = {0,"",0}; String *v3071 = &literal3071;
Record9 v3072 = fn86(v3068,v3069,v3070,v3071);
List v3067 = list_append(v2875,&v3072,sizeof v3072,15);
arcList(v3067,1);
arcList(v2875,0);
v2875 = v3067;
arcList(v3067,0);
arcRecord9(v3072,0);
}
int64_t v3073 = 1LL;
v2880 = v3073;
}
else {
if (v2910) {
int64_t v3074 = 1LL;
int64_t v3075 = calc('+',v2878,v3074,1434);
String * v3076 = fn77(v2874,v3075);
String * v3077 = v3076;
arc(v3077,1);
arc(v3076,0);
static String literal3078 = {0,"\137",1}; String *v3078 = &literal3078;
int64_t v3079 = same(v3077,v3078);
if (v3079) {
static String literal3081 = {0,"\144\151\163\143\141\162\144",7}; String *v3081 = &literal3081;
static String literal3082 = {0,"",0}; String *v3082 = &literal3082;
static String literal3083 = {0,"",0}; String *v3083 = &literal3083;
Record9 v3084 = fn86(v3081,v3082,v2977,v3083);
List v3080 = list_append(v2875,&v3084,sizeof v3084,15);
arcList(v3080,1);
arcList(v2875,0);
v2875 = v3080;
arcList(v3080,0);
arcRecord9(v3084,0);
}
else {
Map v3085 = map_put(v2876,v3077,&v2977,sizeof v2977,2);
arcMap(v3085,1);
arcMap(v2876,0);
v2876 = v3085;
arcMap(v3085,0);
Record2 v3087 = {v3077,v2977};
List v3086 = list_append(v2877,&v3087,sizeof v3087,8);
arcList(v3086,1);
arcList(v2877,0);
v2877 = v3086;
arcList(v3086,0);
static String literal3089 = {0,"\142\151\156\144",4}; String *v3089 = &literal3089;
static String literal3090 = {0,"",0}; String *v3090 = &literal3090;
Record9 v3091 = fn86(v3089,v3077,v3090,v2977);
List v3088 = list_append(v2875,&v3091,sizeof v3091,15);
arcList(v3088,1);
arcList(v2875,0);
v2875 = v3088;
arcList(v3088,0);
arcRecord9(v3091,0);
}
arc(v3077,0);
}
else {
if (v2922) {
int64_t v3092 = 1LL;
int64_t v3093 = calc('+',v2878,v3092,1443);
String * v3094 = fn76(v2874,v3093);
String * v3095 = v3094;
arc(v3095,1);
arc(v3094,0);
static String literal3096 = {0,"\075",1}; String *v3096 = &literal3096;
int64_t v3097 = !same(v3095,v3096);
if (v3097) {
Map v3098 = {0};
static String literal3099 = {0,"\053\075",2}; String *v3099 = &literal3099;
static String literal3100 = {0,"\053",1}; String *v3100 = &literal3100;
Map v3101 = map_put(v3098,v3099,&v3100,sizeof v3100,2);
static String literal3102 = {0,"\055\075",2}; String *v3102 = &literal3102;
static String literal3103 = {0,"\055",1}; String *v3103 = &literal3103;
Map v3104 = map_put(v3101,v3102,&v3103,sizeof v3103,2);
arcMap(v3101,0);
static String literal3105 = {0,"\052\075",2}; String *v3105 = &literal3105;
static String literal3106 = {0,"\052",1}; String *v3106 = &literal3106;
Map v3107 = map_put(v3104,v3105,&v3106,sizeof v3106,2);
arcMap(v3104,0);
static String literal3108 = {0,"\057\075",2}; String *v3108 = &literal3108;
static String literal3109 = {0,"\057",1}; String *v3109 = &literal3109;
Map v3110 = map_put(v3107,v3108,&v3109,sizeof v3109,2);
arcMap(v3107,0);
Map v3111 = v3110;
arcMap(v3111,1);
arcMap(v3110,0);
int64_t v3113 = 1LL;
int64_t v3114 = calc('+',v2878,v3113,1446);
int64_t v3115 = 1LL;
int64_t v3116 = calc('+',v2878,v3115,1446);
static String literal3117 = {0,"\142\151\156\141\162\171",6}; String *v3117 = &literal3117;
String * v3118 = fn17(v3111,v3095);
Part part3119 = view(v2977);
Part part3120 = view(v2977);
Part parts3121[] = {part3119,part3120,}; String *v3121 = build_string(parts3121,2,1446,102,11004,11012);
Record9 v3122 = fn29(v2874,v3114,v3116,v3117,v3118,v3121,v2977);
List v3112 = list_append(v2875,&v3122,sizeof v3122,15);
arcList(v3112,1);
arcList(v2875,0);
v2875 = v3112;
arcList(v3112,0);
arcRecord9(v3122,0);
arc(v3121,0);
arc(v3118,0);
arcMap(v3111,0);
}
int64_t v3123 = fn89(v2977);
if (v3123) {
static String literal3125 = {0,"\162\145\154\145\141\163\145\055\157\154\144",11}; String *v3125 = &literal3125;
String * v3126 = fn77(v2874,v2878);
static String literal3127 = {0,"",0}; String *v3127 = &literal3127;
Record9 v3128 = fn86(v3125,v3126,v2977,v3127);
List v3124 = list_append(v2875,&v3128,sizeof v3128,15);
arcList(v3124,1);
arcList(v2875,0);
v2875 = v3124;
arcList(v3124,0);
arcRecord9(v3128,0);
arc(v3126,0);
}
static String literal3130 = {0,"\163\164\157\162\145",5}; String *v3130 = &literal3130;
String * v3131 = fn77(v2874,v2878);
static String literal3132 = {0,"",0}; String *v3132 = &literal3132;
Record9 v3133 = fn86(v3130,v3131,v2977,v3132);
List v3129 = list_append(v2875,&v3133,sizeof v3133,15);
arcList(v3129,1);
arcList(v2875,0);
v2875 = v3129;
arcList(v3129,0);
arcRecord9(v3133,0);
arc(v3131,0);
arc(v3095,0);
}
else {
if (v2913) {
static String literal3135 = {0,"\160\162\151\156\164",5}; String *v3135 = &literal3135;
static String literal3136 = {0,"",0}; String *v3136 = &literal3136;
static String literal3137 = {0,"",0}; String *v3137 = &literal3137;
Record9 v3138 = fn86(v3135,v3136,v2977,v3137);
List v3134 = list_append(v2875,&v3138,sizeof v3138,15);
arcList(v3134,1);
arcList(v2875,0);
v2875 = v3134;
arcList(v3134,0);
arcRecord9(v3138,0);
}
else {
static String literal3139 = {0,"\116\101\115\105",4}; String *v3139 = &literal3139;
int64_t v3140 = !same(v2885,v3139);
int64_t v3141 = v3140; if (!v3141) {
static String literal3142 = {0,"",0}; String *v3142 = &literal3142;
int64_t v3143 = !same(v2977,v3142);
v3141 = v3143; }
if (v3141) {
Results46 result3144;
arcList(v2870,1);
result3144.r0 = v2870;
int64_t v3145 = -1LL;
result3144.r1 = v3145;
ioCleanup(ioMark);
arc(v2977,0);
arc(v2885,0);
arcList(v2877,0);
arcMap(v2876,0);
arcList(v2875,0);
arcRecord6(v2874,0);
arcList(v2870,0);
arcList(v2869,0);
arcMap(v2868,0);
arcRecord1(v2866,0);
result3144.r2 = v2880;
return result3144;
}
}
}
}
}
int64_t v3146 = 1LL;
int64_t v3147 = calc('+',v2895,v3146,1456);
v2878 = v3147;
arc(v2977,0);
arc(v2885,0);
}
int64_t v3148 = !v2880;
if (v3148) {
int64_t v3149 = v2869.length;
List v3150 = fn42(v2875,v2877,v3149);
arcList(v3150,1);
arcList(v2875,0);
v2875 = v3150;
arcList(v3150,0);
}
Results46 result3151;
arcList(v2875,1);
result3151.r0 = v2875;
int64_t v3152 = 1LL;
int64_t v3153 = calc('+',v2878,v3152,1459);
result3151.r1 = v3153;
ioCleanup(ioMark);
arcList(v2877,0);
arcMap(v2876,0);
arcList(v2875,0);
arcRecord6(v2874,0);
arcList(v2870,0);
arcList(v2869,0);
arcMap(v2868,0);
arcRecord1(v2866,0);
result3151.r2 = v2880;
return result3151;
}
static int64_t fn47(List v3154,int64_t v3155,int64_t v3156) {
arcList(v3154,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v3157 = 1LL;
int64_t v3158 = v3157;
int64_t v3159 = v3155;
for (;;) {
int64_t v3160 = v3159 > v3156;
if (!v3160) break;
int64_t v3161 = 1LL;
int64_t v3162 = calc('-',v3159,v3161,1474);
v3159 = v3162;
if (v3159 < 0 || v3159 >= v3154.length) {fprintf(stderr,"line 1475: list range out of bounds%c",10); exit(1);}
Record9 v3163; memcpy(&v3163,v3154.store->items+v3159*sizeof v3163,sizeof v3163);
Record9 v3164 = v3163;
arcRecord9(v3164,1);
String * v3165 = v3164.f0;
static String literal3166 = {0,"\143\157\156\163\164",5}; String *v3166 = &literal3166;
int64_t v3167 = same(v3165,v3166);
int64_t v3168 = v3167; if (!v3168) {
String * v3169 = v3164.f0;
static String literal3170 = {0,"\154\157\141\144",4}; String *v3170 = &literal3170;
int64_t v3171 = same(v3169,v3170);
v3168 = v3171; }
int64_t v3172 = v3168; if (!v3172) {
String * v3173 = v3164.f0;
static String literal3174 = {0,"\162\145\164\141\151\156",6}; String *v3174 = &literal3174;
int64_t v3175 = same(v3173,v3174);
v3172 = v3175; }
if (v3172) {
int64_t v3176 = 1LL;
int64_t v3177 = calc('-',v3158,v3176,1477);
v3158 = v3177;
int64_t v3178 = 0LL;
int64_t v3179 = v3158 == v3178;
if (v3179) {
ioCleanup(ioMark);
arcRecord9(v3164,0);
arcList(v3154,0);
return v3159;
}
arcRecord9(v3164,0);
continue;
}
String * v3180 = v3164.f0;
static String literal3181 = {0,"\142\151\156\141\162\171",6}; String *v3181 = &literal3181;
int64_t v3182 = same(v3180,v3181);
int64_t v3183 = v3182; if (v3183) {
String * v3184 = v3164.f3;
static String literal3185 = {0,"\040\142\157\157\154",5}; String *v3185 = &literal3185;
int64_t v3186 = same(v3184,v3185);
v3183 = v3186; }
if (v3183) {
int64_t v3187 = 1LL;
int64_t v3188 = calc('+',v3158,v3187,1482);
v3158 = v3188;
arcRecord9(v3164,0);
continue;
}
String * v3189 = v3164.f0;
static String literal3190 = {0,"\165\156\141\162\171",5}; String *v3190 = &literal3190;
int64_t v3191 = !same(v3189,v3190);
int64_t v3192 = v3191; if (!v3192) {
String * v3193 = v3164.f1;
static String literal3194 = {0,"\041",1}; String *v3194 = &literal3194;
int64_t v3195 = !same(v3193,v3194);
v3192 = v3195; }
if (v3192) {
arcRecord9(v3164,0);
goto exit3196;
}
arcRecord9(v3164,0);
}
exit3196: ;
int64_t v3197 = 1LL;
int64_t v3198 = calc('+',v3155,v3197,1486);
ioCleanup(ioMark);
arcList(v3154,0);
return v3198;
}
static List fn48(List v3199) {
arcList(v3199,1);
int64_t ioMark = ioSerial;
restart: ;
List v3200 = {0};
List v3201 = v3200;
arcList(v3201,1);
arcList(v3200,0);
int64_t v3202 = 0LL;
int64_t v3203 = v3202;
List v3204 = v3199;
arcList(v3204,1);
for (int64_t v3205=0; v3205<v3204.length; ++v3205) {
Record9 v3206; memcpy(&v3206,v3204.store->items+v3205*sizeof v3206,sizeof v3206);
arcRecord9(v3206,1);
int64_t v3207 = 1LL;
int64_t v3208 = calc('+',v3205,v3207,1494);
int64_t v3209 = v3208;
String * v3210 = v3206.f0;
static String literal3211 = {0,"\144\151\163\143\141\162\144",7}; String *v3211 = &literal3211;
int64_t v3212 = same(v3210,v3211);
if (v3212) {
int64_t v3213 = fn47(v3199,v3205,v3203);
v3209 = v3213;
}
String * v3214 = v3206.f0;
static String literal3215 = {0,"\163\164\157\162\145",5}; String *v3215 = &literal3215;
int64_t v3216 = same(v3214,v3215);
int64_t v3217 = v3216; if (v3217) {
int64_t v3218 = 2LL;
int64_t v3219 = calc('+',v3203,v3218,1497);
int64_t v3220 = v3205 >= v3219;
v3217 = v3220; }
int64_t v3221 = v3217; if (v3221) {
int64_t v3222 = 1LL;
int64_t v3223 = calc('-',v3205,v3222,1497);
if (v3223 < 0 || v3223 >= v3199.length) {fprintf(stderr,"line 1497: list range out of bounds%c",10); exit(1);}
Record9 v3224; memcpy(&v3224,v3199.store->items+v3223*sizeof v3224,sizeof v3224);
String * v3225 = v3224.f0;
static String literal3226 = {0,"\162\145\154\145\141\163\145\055\157\154\144",11}; String *v3226 = &literal3226;
int64_t v3227 = same(v3225,v3226);
v3221 = v3227; }
int64_t v3228 = v3221; if (v3228) {
int64_t v3229 = 2LL;
int64_t v3230 = calc('-',v3205,v3229,1497);
if (v3230 < 0 || v3230 >= v3199.length) {fprintf(stderr,"line 1497: list range out of bounds%c",10); exit(1);}
Record9 v3231; memcpy(&v3231,v3199.store->items+v3230*sizeof v3231,sizeof v3231);
String * v3232 = v3231.f0;
static String literal3233 = {0,"\162\145\164\141\151\156",6}; String *v3233 = &literal3233;
int64_t v3234 = same(v3232,v3233);
v3228 = v3234; }
int64_t v3235 = v3228; if (v3235) {
int64_t v3236 = 2LL;
int64_t v3237 = calc('-',v3205,v3236,1497);
if (v3237 < 0 || v3237 >= v3199.length) {fprintf(stderr,"line 1497: list range out of bounds%c",10); exit(1);}
Record9 v3238; memcpy(&v3238,v3199.store->items+v3237*sizeof v3238,sizeof v3238);
String * v3239 = v3238.f1;
String * v3240 = v3206.f1;
int64_t v3241 = same(v3239,v3240);
v3235 = v3241; }
if (v3235) {
int64_t v3242 = 2LL;
int64_t v3243 = calc('-',v3205,v3242,1498);
v3209 = v3243;
}
int64_t v3244 = v3209 <= v3205;
if (v3244) {
for (;;) {
int64_t v3245 = v3203 < v3209;
if (!v3245) break;
if (v3203 < 0 || v3203 >= v3199.length) {fprintf(stderr,"line 1501: list range out of bounds%c",10); exit(1);}
Record9 v3247; memcpy(&v3247,v3199.store->items+v3203*sizeof v3247,sizeof v3247);
List v3246 = list_append(v3201,&v3247,sizeof v3247,15);
arcList(v3246,1);
arcList(v3201,0);
v3201 = v3246;
arcList(v3246,0);
int64_t v3248 = 1LL;
int64_t v3249 = calc('+',v3203,v3248,1502);
v3203 = v3249;
}
int64_t v3250 = 1LL;
int64_t v3251 = calc('+',v3205,v3250,1503);
v3203 = v3251;
}
arcRecord9(v3206,0);
}
arcList(v3204,0);
for (;;) {
int64_t v3252 = v3199.length;
int64_t v3253 = v3203 < v3252;
if (!v3253) break;
if (v3203 < 0 || v3203 >= v3199.length) {fprintf(stderr,"line 1505: list range out of bounds%c",10); exit(1);}
Record9 v3255; memcpy(&v3255,v3199.store->items+v3203*sizeof v3255,sizeof v3255);
List v3254 = list_append(v3201,&v3255,sizeof v3255,15);
arcList(v3254,1);
arcList(v3201,0);
v3201 = v3254;
arcList(v3254,0);
int64_t v3256 = 1LL;
int64_t v3257 = calc('+',v3203,v3256,1506);
v3203 = v3257;
}
arcList(v3201,1);
ioCleanup(ioMark);
arcList(v3201,0);
arcList(v3199,0);
return v3201;
}
static int64_t fn49(Record6 v3258,int64_t v3259,int64_t v3260) {
arcRecord6(v3258,1);
int64_t ioMark = ioSerial;
restart: ;
Map v3261 = {0};
static String literal3262 = {0,"\163\164\162\151\156\147\056\143\157\156\143\141\164",13}; String *v3262 = &literal3262;
static String literal3263 = {0,"\040\163\164\162\151\156\147",7}; String *v3263 = &literal3263;
Map v3264 = map_put(v3261,v3262,&v3263,sizeof v3263,2);
static String literal3265 = {0,"\141\162\147\163\040\163\164\162\151\156\147\056\143\157\156\143\141\164",18}; String *v3265 = &literal3265;
static String literal3266 = {0,"\040\163\164\162\151\156\147\040\163\164\162\151\156\147",14}; String *v3266 = &literal3266;
Map v3267 = map_put(v3264,v3265,&v3266,sizeof v3266,2);
arcMap(v3264,0);
static String literal3268 = {0,"\142\171\164\145\163\056\145\156\143\157\144\145",12}; String *v3268 = &literal3268;
static String literal3269 = {0,"\040\142\171\164\145\163",6}; String *v3269 = &literal3269;
Map v3270 = map_put(v3267,v3268,&v3269,sizeof v3269,2);
arcMap(v3267,0);
static String literal3271 = {0,"\141\162\147\163\040\142\171\164\145\163\056\145\156\143\157\144\145",17}; String *v3271 = &literal3271;
static String literal3272 = {0,"\040\163\164\162\151\156\147",7}; String *v3272 = &literal3272;
Map v3273 = map_put(v3270,v3271,&v3272,sizeof v3272,2);
arcMap(v3270,0);
static String literal3274 = {0,"\142\171\164\145\163\056\154\145\156\147\164\150",12}; String *v3274 = &literal3274;
static String literal3275 = {0,"\040\151\156\164",4}; String *v3275 = &literal3275;
Map v3276 = map_put(v3273,v3274,&v3275,sizeof v3275,2);
arcMap(v3273,0);
static String literal3277 = {0,"\141\162\147\163\040\142\171\164\145\163\056\154\145\156\147\164\150",17}; String *v3277 = &literal3277;
static String literal3278 = {0,"\040\142\171\164\145\163",6}; String *v3278 = &literal3278;
Map v3279 = map_put(v3276,v3277,&v3278,sizeof v3278,2);
arcMap(v3276,0);
Map v3280 = v3279;
arcMap(v3280,1);
arcMap(v3279,0);
List v3281 = {0};
List v3282 = v3281;
arcList(v3282,1);
arcList(v3281,0);
int64_t v3283 = 0LL;
int64_t v3284 = v3283;
List v3285 = v3258.f3;
List v3286 = v3285;
arcList(v3286,1);
for (int64_t v3287=0; v3287<v3286.length; ++v3287) {
Record4 v3288; memcpy(&v3288,v3286.store->items+v3287*sizeof v3288,sizeof v3288);
arcRecord4(v3288,1);
String * v3289 = v3288.f0;
static String literal3290 = {0,"\111\116\104\105\116\124",6}; String *v3290 = &literal3290;
int64_t v3291 = same(v3289,v3290);
if (v3291) {
int64_t v3292 = 1LL;
int64_t v3293 = calc('+',v3284,v3292,1516);
v3284 = v3293;
}
String * v3294 = v3288.f0;
static String literal3295 = {0,"\104\105\104\105\116\124",6}; String *v3295 = &literal3295;
int64_t v3296 = same(v3294,v3295);
if (v3296) {
int64_t v3297 = 1LL;
int64_t v3298 = calc('-',v3284,v3297,1518);
v3284 = v3298;
}
int64_t v3299 = 0LL;
int64_t v3300 = v3284 > v3299;
int64_t v3301 = v3300; if (!v3301) {
String * v3302 = v3288.f0;
static String literal3303 = {0,"\105\117\106",3}; String *v3303 = &literal3303;
int64_t v3304 = same(v3302,v3303);
v3301 = v3304; }
int64_t v3305 = v3301; if (!v3305) {
String * v3306 = v3288.f0;
static String literal3307 = {0,"\104\117\040\111\124",5}; String *v3307 = &literal3307;
int64_t v3308 = same(v3306,v3307);
v3305 = v3308; }
int64_t v3309 = v3305; if (!v3309) {
String * v3310 = v3288.f0;
static String literal3311 = {0,"\124\125\122\116\040\111\124\040\117\116",10}; String *v3311 = &literal3311;
int64_t v3312 = same(v3310,v3311);
v3309 = v3312; }
if (v3309) {
arcRecord4(v3288,0);
continue;
}
String * v3313 = v3288.f0;
static String literal3314 = {0,"\111\124\047\123\040\123\110\117\127\124\111\115\105",13}; String *v3314 = &literal3314;
int64_t v3315 = same(v3313,v3314);
if (v3315) {
List v3316 = list_append(v3282,&v3287,sizeof v3287,0);
arcList(v3316,1);
arcList(v3282,0);
v3282 = v3316;
arcList(v3316,0);
arcRecord4(v3288,0);
continue;
}
String * v3317 = v3288.f0;
static String literal3318 = {0,"\114\105\101\122\116\040\111\124\040\127\105\114\114",13}; String *v3318 = &literal3318;
int64_t v3319 = same(v3317,v3318);
if (v3319) {
List v3320 = list_append(v3282,&v3287,sizeof v3287,0);
arcList(v3320,1);
arcList(v3282,0);
v3282 = v3320;
arcList(v3320,0);
int64_t v3321 = 1LL;
int64_t v3322 = calc('+',v3287,v3321,1526);
String * v3323 = fn77(v3258,v3322);
String * v3324 = v3323;
arc(v3324,1);
arc(v3323,0);
int64_t v3325 = fn80(v3258,v3287);
int64_t v3326 = v3325;
int64_t v3327 = 3LL;
int64_t v3328 = calc('+',v3287,v3327,1528);
static String literal3329 = {0,"\051",1}; String *v3329 = &literal3329;
int64_t v3330 = fn18(v3258,v3328,v3326,v3329);
int64_t v3331 = v3330;
int64_t v3332 = 1LL;
int64_t v3333 = calc('+',v3331,v3332,1529);
String * v3334 = fn81(v3258,v3333,v3326);
String * v3335 = v3334;
arc(v3335,1);
arc(v3334,0);
int64_t v3336 = fn57(v3335);
int64_t v3337 = !v3336;
int64_t v3338 = v3337; if (v3338) {
static String literal3339 = {0,"\166\157\151\144",4}; String *v3339 = &literal3339;
int64_t v3340 = !same(v3335,v3339);
v3338 = v3340; }
if (v3338) {
static String literal3341 = {0,"\165\156\163\165\160\160\157\162\164\145\144\040\111\122\040\162\145\163\165\154\164",21}; String *v3341 = &literal3341;
int64_t v3342 = fn79(v3258,v3287,v3341);
ioCleanup(ioMark);
arc(v3335,0);
arc(v3324,0);
arcRecord4(v3288,0);
arcList(v3286,0);
arcList(v3282,0);
arcMap(v3280,0);
arcRecord6(v3258,0);
return v3342;
}
static String literal3343 = {0,"",0}; String *v3343 = &literal3343;
String * v3344 = v3343;
arc(v3344,1);
int64_t v3345 = 3LL;
int64_t v3346 = calc('+',v3287,v3345,1533);
int64_t v3347 = v3346;
for (;;) {
int64_t v3348 = v3347 < v3331;
if (!v3348) break;
int64_t v3349 = 2LL;
int64_t v3350 = calc('+',v3347,v3349,1535);
String * v3351 = fn76(v3258,v3350);
int64_t v3352 = fn57(v3351);
int64_t v3353 = !v3352;
arc(v3351,0);
if (v3353) {
static String literal3354 = {0,"\165\156\163\165\160\160\157\162\164\145\144\040\111\122\040\160\141\162\141\155\145\164\145\162",24}; String *v3354 = &literal3354;
int64_t v3355 = fn79(v3258,v3347,v3354);
ioCleanup(ioMark);
arc(v3344,0);
arc(v3335,0);
arc(v3324,0);
arcRecord4(v3288,0);
arcList(v3286,0);
arcList(v3282,0);
arcMap(v3280,0);
arcRecord6(v3258,0);
return v3355;
}
Part part3356 = view(v3344);
static String literal3357 = {0,"\040",1}; String *v3357 = &literal3357;
Part part3358 = view(v3357);
int64_t v3359 = 2LL;
int64_t v3360 = calc('+',v3347,v3359,1537);
String * v3361 = fn76(v3258,v3360);
Part part3362 = view(v3361);
Part parts3363[] = {part3356,part3358,part3362,}; String *v3363 = build_string(parts3363,3,1537,26,15144,15176);
arc(v3363,1);
arc(v3344,0);
v3344 = v3363;
arc(v3363,0);
arc(v3361,0);
int64_t v3364 = 4LL;
int64_t v3365 = calc('+',v3347,v3364,1538);
v3347 = v3365;
}
static String literal3366 = {0,"\040",1}; String *v3366 = &literal3366;
Part part3367 = view(v3366);
Part part3368 = view(v3335);
Part parts3369[] = {part3367,part3368,}; String *v3369 = build_string(parts3369,2,1539,53,15252,15258);
Map v3370 = map_put(v3280,v3324,&v3369,sizeof v3369,2);
arcMap(v3370,1);
arcMap(v3280,0);
v3280 = v3370;
arcMap(v3370,0);
arc(v3369,0);
static String literal3371 = {0,"\141\162\147\163\040",5}; String *v3371 = &literal3371;
Part part3372 = view(v3371);
Part part3373 = view(v3324);
Part parts3374[] = {part3372,part3373,}; String *v3374 = build_string(parts3374,2,1540,46,15305,15319);
Map v3375 = map_put(v3280,v3374,&v3344,sizeof v3344,2);
arcMap(v3375,1);
arcMap(v3280,0);
v3280 = v3375;
arcMap(v3375,0);
arc(v3374,0);
arc(v3344,0);
arc(v3335,0);
arc(v3324,0);
}
String * v3376 = v3288.f0;
static String literal3377 = {0,"\111\040\110\101\126\105\040\104\105\124\101\111\114\105\104\040\106\111\114\105\123",21}; String *v3377 = &literal3377;
int64_t v3378 = same(v3376,v3377);
int64_t v3379 = v3378; if (!v3379) {
String * v3380 = v3288.f0;
static String literal3381 = {0,"\131\117\125\040\101\122\105\040\112\117\110\116\040\103\117\116\116\117\122",19}; String *v3381 = &literal3381;
int64_t v3382 = same(v3380,v3381);
v3379 = v3382; }
int64_t v3383 = v3379; if (!v3383) {
String * v3384 = v3288.f0;
static String literal3385 = {0,"\103\117\115\105\040\117\126\105\122\040\101\116\104\040\106\111\116\104\040\117\125\124",22}; String *v3385 = &literal3385;
int64_t v3386 = same(v3384,v3385);
v3383 = v3386; }
int64_t v3387 = v3383; if (!v3387) {
String * v3388 = v3288.f0;
static String literal3389 = {0,"\114\105\124\047\123\040\113\111\103\113\040\123\117\115\105\040\111\103\105",19}; String *v3389 = &literal3389;
int64_t v3390 = same(v3388,v3389);
v3387 = v3390; }
if (v3387) {
static String literal3391 = {0,"\165\156\163\165\160\160\157\162\164\145\144\040\111\122\040\144\145\143\154\141\162\141\164\151\157\156",26}; String *v3391 = &literal3391;
int64_t v3392 = fn79(v3258,v3287,v3391);
ioCleanup(ioMark);
arcRecord4(v3288,0);
arcList(v3286,0);
arcList(v3282,0);
arcMap(v3280,0);
arcRecord6(v3258,0);
return v3392;
}
arcRecord4(v3288,0);
}
arcList(v3286,0);
List v3393 = {0};
List v3394 = v3393;
arcList(v3394,1);
arcList(v3393,0);
List v3395 = v3282;
arcList(v3395,1);
for (int64_t v3396=0; v3396<v3395.length; ++v3396) {
int64_t v3397; memcpy(&v3397,v3395.store->items+v3396*sizeof v3397,sizeof v3397);
static String literal3398 = {0,"\145\156\164\162\171",5}; String *v3398 = &literal3398;
String * v3399 = v3398;
arc(v3399,1);
static String literal3400 = {0,"\166\157\151\144",4}; String *v3400 = &literal3400;
String * v3401 = v3400;
arc(v3401,1);
static String literal3402 = {0,"",0}; String *v3402 = &literal3402;
String * v3403 = v3402;
arc(v3403,1);
Map v3404 = {0};
Map v3405 = v3404;
arcMap(v3405,1);
arcMap(v3404,0);
List v3406 = {0};
List v3407 = v3406;
arcList(v3407,1);
arcList(v3406,0);
List v3408 = {0};
int64_t v3409 = 0LL;
Record9 v3410 = fn88(v3409);
List v3411 = list_append(v3408,&v3410,sizeof v3410,15);
arcList(v3408,0);
List v3412 = v3411;
arcList(v3412,1);
arcList(v3411,0);
arcRecord9(v3410,0);
int64_t v3413 = fn80(v3258,v3397);
int64_t v3414 = v3413;
String * v3415 = fn76(v3258,v3397);
static String literal3416 = {0,"\114\105\101\122\116\040\111\124\040\127\105\114\114",13}; String *v3416 = &literal3416;
int64_t v3417 = same(v3415,v3416);
arc(v3415,0);
if (v3417) {
int64_t v3418 = 1LL;
int64_t v3419 = calc('+',v3397,v3418,1553);
String * v3420 = fn77(v3258,v3419);
arc(v3420,1);
arc(v3399,0);
v3399 = v3420;
arc(v3420,0);
int64_t v3421 = 3LL;
int64_t v3422 = calc('+',v3397,v3421,1554);
static String literal3423 = {0,"\051",1}; String *v3423 = &literal3423;
int64_t v3424 = fn18(v3258,v3422,v3414,v3423);
int64_t v3425 = v3424;
int64_t v3426 = 1LL;
int64_t v3427 = calc('+',v3425,v3426,1555);
String * v3428 = fn81(v3258,v3427,v3414);
arc(v3428,1);
arc(v3401,0);
v3401 = v3428;
arc(v3428,0);
static String literal3429 = {0,"\141\162\147\163\040",5}; String *v3429 = &literal3429;
Part part3430 = view(v3429);
Part part3431 = view(v3399);
Part parts3432[] = {part3430,part3431,}; String *v3432 = build_string(parts3432,2,1556,41,16154,16165);
String * v3433 = fn17(v3280,v3432);
arc(v3433,1);
arc(v3403,0);
v3403 = v3433;
arc(v3433,0);
arc(v3432,0);
int64_t v3434 = 3LL;
int64_t v3435 = calc('-',v3425,v3434,1557);
int64_t v3436 = v3435;
for (;;) {
int64_t v3437 = 3LL;
int64_t v3438 = calc('+',v3397,v3437,1558);
int64_t v3439 = v3436 >= v3438;
if (!v3439) break;
String * v3440 = fn77(v3258,v3436);
String * v3441 = v3440;
arc(v3441,1);
arc(v3440,0);
static String literal3442 = {0,"\040",1}; String *v3442 = &literal3442;
Part part3443 = view(v3442);
int64_t v3444 = 2LL;
int64_t v3445 = calc('+',v3436,v3444,1560);
String * v3446 = fn76(v3258,v3445);
Part part3447 = view(v3446);
Part parts3448[] = {part3443,part3447,}; String *v3448 = build_string(parts3448,2,1560,31,16313,16337);
String * v3449 = v3448;
arc(v3449,1);
arc(v3448,0);
arc(v3446,0);
Map v3450 = map_put(v3405,v3441,&v3449,sizeof v3449,2);
arcMap(v3450,1);
arcMap(v3405,0);
v3405 = v3450;
arcMap(v3450,0);
Record2 v3452 = {v3441,v3449};
List v3451 = list_append(v3407,&v3452,sizeof v3452,8);
arcList(v3451,1);
arcList(v3407,0);
v3407 = v3451;
arcList(v3451,0);
static String literal3454 = {0,"\160\141\162\141\155",5}; String *v3454 = &literal3454;
static String literal3455 = {0,"",0}; String *v3455 = &literal3455;
Record9 v3456 = fn86(v3454,v3441,v3455,v3449);
List v3453 = list_append(v3412,&v3456,sizeof v3456,15);
arcList(v3453,1);
arcList(v3412,0);
v3412 = v3453;
arcList(v3453,0);
arcRecord9(v3456,0);
int64_t v3457 = 4LL;
int64_t v3458 = calc('-',v3436,v3457,1564);
v3436 = v3458;
arc(v3449,0);
arc(v3441,0);
}
}
Record1 v3459 = {v3258,v3399,v3401,v3280};
Record1 v3460 = v3459;
arcRecord1(v3460,1);
int64_t v3461 = 2LL;
int64_t v3462 = calc('+',v3414,v3461,1566);
int64_t v3463 = -1LL;
int64_t v3464 = 0LL;
Results46 v3465 = fn46(v3460,v3462,v3405,v3407,v3412,v3463,v3464);
List v3466 = v3465.r0;
int64_t v3467 = v3465.r1;
int64_t v3468 = v3465.r2;
int64_t v3469 = 0LL;
int64_t v3470 = v3467 < v3469;
if (v3470) {
static String literal3471 = {0,"\165\156\163\165\160\160\157\162\164\145\144\040\111\122\040\142\157\144\171",19}; String *v3471 = &literal3471;
int64_t v3472 = fn79(v3258,v3397,v3471);
ioCleanup(ioMark);
arcList(v3466,0);
arcRecord1(v3460,0);
arcList(v3412,0);
arcList(v3407,0);
arcMap(v3405,0);
arc(v3403,0);
arc(v3401,0);
arc(v3399,0);
arcList(v3395,0);
arcList(v3394,0);
arcList(v3282,0);
arcMap(v3280,0);
arcRecord6(v3258,0);
return v3472;
}
arcList(v3466,1);
arcList(v3412,0);
v3412 = v3466;
int64_t v3473 = !v3468;
if (v3473) {
int64_t v3474 = 0LL;
List v3475 = fn42(v3412,v3407,v3474);
static String literal3477 = {0,"\162\145\164\165\162\156",6}; String *v3477 = &literal3477;
static String literal3478 = {0,"\166\157\151\144",4}; String *v3478 = &literal3478;
static String literal3479 = {0,"",0}; String *v3479 = &literal3479;
static String literal3480 = {0,"",0}; String *v3480 = &literal3480;
Record9 v3481 = fn86(v3477,v3478,v3479,v3480);
List v3476 = list_append(v3475,&v3481,sizeof v3481,15);
arcList(v3476,1);
arcList(v3412,0);
v3412 = v3476;
arcList(v3476,0);
arcRecord9(v3481,0);
arcList(v3475,0);
}
static String literal3482 = {0,"\040",1}; String *v3482 = &literal3482;
Part part3483 = view(v3482);
Part part3484 = view(v3401);
Part parts3485[] = {part3483,part3484,}; String *v3485 = build_string(parts3485,2,1572,37,17026,17037);
String * v3486 = v3485;
arc(v3486,1);
arc(v3485,0);
static String literal3487 = {0,"\166\157\151\144",4}; String *v3487 = &literal3487;
int64_t v3488 = same(v3401,v3487);
if (v3488) {
static String literal3489 = {0,"",0}; String *v3489 = &literal3489;
arc(v3489,1);
arc(v3486,0);
v3486 = v3489;
}
int64_t v3490 = fn93(v3412,v3486,v3403);
int64_t v3491 = !v3490;
if (v3491) {
static String literal3492 = {0,"\151\156\166\141\154\151\144\040\111\122",10}; String *v3492 = &literal3492;
int64_t v3493 = fn79(v3258,v3397,v3492);
ioCleanup(ioMark);
arc(v3486,0);
arcList(v3466,0);
arcRecord1(v3460,0);
arcList(v3412,0);
arcList(v3407,0);
arcMap(v3405,0);
arc(v3403,0);
arc(v3401,0);
arc(v3399,0);
arcList(v3395,0);
arcList(v3394,0);
arcList(v3282,0);
arcMap(v3280,0);
arcRecord6(v3258,0);
return v3493;
}
if (v3259) {
List v3494 = fn48(v3412);
arcList(v3494,1);
arcList(v3412,0);
v3412 = v3494;
arcList(v3494,0);
int64_t v3495 = fn93(v3412,v3486,v3403);
int64_t v3496 = !v3495;
if (v3496) {
static String literal3497 = {0,"\151\156\166\141\154\151\144\040\157\160\164\151\155\151\172\145\144\040\111\122",20}; String *v3497 = &literal3497;
int64_t v3498 = fn79(v3258,v3397,v3497);
ioCleanup(ioMark);
arc(v3486,0);
arcList(v3466,0);
arcRecord1(v3460,0);
arcList(v3412,0);
arcList(v3407,0);
arcMap(v3405,0);
arc(v3403,0);
arc(v3401,0);
arc(v3399,0);
arcList(v3395,0);
arcList(v3394,0);
arcList(v3282,0);
arcMap(v3280,0);
arcRecord6(v3258,0);
return v3498;
}
}
String * v3500 = fn76(v3258,v3397);
static String literal3501 = {0,"\111\124\047\123\040\123\110\117\127\124\111\115\105",13}; String *v3501 = &literal3501;
int64_t v3502 = same(v3500,v3501);
Record3 v3503 = {v3502,v3399,v3401,v3403,v3412};
List v3499 = list_append(v3394,&v3503,sizeof v3503,9);
arcList(v3499,1);
arcList(v3394,0);
v3394 = v3499;
arcList(v3499,0);
arc(v3500,0);
arc(v3486,0);
arcList(v3466,0);
arcRecord1(v3460,0);
arcList(v3412,0);
arcList(v3407,0);
arcMap(v3405,0);
arc(v3403,0);
arc(v3401,0);
arc(v3399,0);
}
arcList(v3395,0);
if (v3260) {
int64_t v3504 = fn41(v3394);
ioCleanup(ioMark);
arcList(v3394,0);
arcList(v3282,0);
arcMap(v3280,0);
arcRecord6(v3258,0);
return v3504;
}
List v3505 = v3394;
arcList(v3505,1);
for (int64_t v3506=0; v3506<v3505.length; ++v3506) {
Record3 v3507; memcpy(&v3507,v3505.store->items+v3506*sizeof v3507,sizeof v3507);
arcRecord3(v3507,1);
static String literal3508 = {0,"\146\165\156\143\164\151\157\156\040",9}; String *v3508 = &literal3508;
Part part3509 = view(v3508);
String * v3510 = v3507.f1;
Part part3511 = view(v3510);
static String literal3512 = {0,"\040\050",2}; String *v3512 = &literal3512;
Part part3513 = view(v3512);
String * v3514 = v3507.f3;
Part part3515 = view(v3514);
static String literal3516 = {0,"\051\040\055\076\040",5}; String *v3516 = &literal3516;
Part part3517 = view(v3516);
String * v3518 = v3507.f2;
Part part3519 = view(v3518);
Part parts3520[] = {part3509,part3511,part3513,part3515,part3517,part3519,}; String *v3520 = build_string(parts3520,6,1585,26,17724,17768);
fwrite(v3520->bytes,1,v3520->length,stdout); putchar(10);
arc(v3520,0);
List v3521 = v3507.f4;
List v3522 = v3521;
arcList(v3522,1);
for (int64_t v3523=0; v3523<v3522.length; ++v3523) {
Record9 v3524; memcpy(&v3524,v3522.store->items+v3523*sizeof v3524,sizeof v3524);
arcRecord9(v3524,1);
String * v3525 = v3524.f0;
static String literal3526 = {0,"\142\154\157\143\153",5}; String *v3526 = &literal3526;
int64_t v3527 = same(v3525,v3526);
if (v3527) {
static String literal3528 = {0,"\142\154\157\143\153\040",6}; String *v3528 = &literal3528;
Part part3529 = view(v3528);
int64_t v3530 = v3524.f4;
char tmp3531[21]; Part part3531 = decimal(tmp3531,v3530);
Part parts3532[] = {part3529,part3531,}; String *v3532 = build_string(parts3532,2,1588,34,17885,17902);
fwrite(v3532->bytes,1,v3532->length,stdout); putchar(10);
arc(v3532,0);
arcRecord9(v3524,0);
continue;
}
String * v3533 = v3524.f0;
static String literal3534 = {0,"\152\165\155\160",4}; String *v3534 = &literal3534;
int64_t v3535 = same(v3533,v3534);
int64_t v3536 = v3535; if (!v3536) {
String * v3537 = v3524.f0;
static String literal3538 = {0,"\142\162\141\156\143\150",6}; String *v3538 = &literal3538;
int64_t v3539 = same(v3537,v3538);
v3536 = v3539; }
if (v3536) {
static String literal3540 = {0,"\040\040",2}; String *v3540 = &literal3540;
Part part3541 = view(v3540);
String * v3542 = v3524.f0;
Part part3543 = view(v3542);
static String literal3544 = {0,"\040",1}; String *v3544 = &literal3544;
Part part3545 = view(v3544);
int64_t v3546 = v3524.f4;
char tmp3547[21]; Part part3547 = decimal(tmp3547,v3546);
static String literal3548 = {0,"\040",1}; String *v3548 = &literal3548;
Part part3549 = view(v3548);
int64_t v3550 = v3524.f5;
char tmp3551[21]; Part part3551 = decimal(tmp3551,v3550);
Part parts3552[] = {part3541,part3543,part3545,part3547,part3549,part3551,}; String *v3552 = build_string(parts3552,6,1591,34,18033,18064);
fwrite(v3552->bytes,1,v3552->length,stdout); putchar(10);
arc(v3552,0);
arcRecord9(v3524,0);
continue;
}
static String literal3553 = {0,"\040\040",2}; String *v3553 = &literal3553;
Part part3554 = view(v3553);
String * v3555 = v3524.f0;
Part part3556 = view(v3555);
static String literal3557 = {0,"\040",1}; String *v3557 = &literal3557;
Part part3558 = view(v3557);
String * v3559 = v3524.f1;
Part part3560 = view(v3559);
String * v3561 = v3524.f2;
Part part3562 = view(v3561);
String * v3563 = v3524.f3;
Part part3564 = view(v3563);
Part parts3565[] = {part3554,part3556,part3558,part3560,part3562,part3564,}; String *v3565 = build_string(parts3565,6,1593,30,18116,18158);
fwrite(v3565->bytes,1,v3565->length,stdout); putchar(10);
arc(v3565,0);
arcRecord9(v3524,0);
}
arcList(v3522,0);
arcRecord3(v3507,0);
}
arcList(v3505,0);
int64_t v3566 = 0LL;
ioCleanup(ioMark);
arcList(v3394,0);
arcList(v3282,0);
arcMap(v3280,0);
arcRecord6(v3258,0);
return v3566;
}
static String * fn50(Record5 v3567,int64_t v3568) {
arcRecord5(v3567,1);
int64_t ioMark = ioSerial;
restart: ;
String * v3569 = v3567.f3;
static String literal3570 = {0,"",0}; String *v3570 = &literal3570;
int64_t v3571 = !same(v3569,v3570);
int64_t v3572 = v3571; if (!v3572) {
int64_t v3573 = v3567.f1;
int64_t v3574 = calc('+',v3573,v3568,1610);
List v3575 = v3567.f0;
int64_t v3576 = v3575.length;
int64_t v3577 = v3574 >= v3576;
v3572 = v3577; }
if (v3572) {
static String literal3578 = {0,"",0}; String *v3578 = &literal3578;
arc(v3578,1);
ioCleanup(ioMark);
arcRecord5(v3567,0);
return v3578;
}
List v3579 = v3567.f0;
int64_t v3580 = v3567.f1;
int64_t v3581 = calc('+',v3580,v3568,1612);
if (v3581 < 0 || v3581 >= v3579.length) {fprintf(stderr,"line 1612: list range out of bounds%c",10); exit(1);}
Record4 v3582; memcpy(&v3582,v3579.store->items+v3581*sizeof v3582,sizeof v3582);
String * v3583 = v3582.f0;
arc(v3583,1);
ioCleanup(ioMark);
arcRecord5(v3567,0);
return v3583;
}
static String * fn51(Record5 v3584) {
arcRecord5(v3584,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v3585 = 0LL;
String * v3586 = fn50(v3584,v3585);
arc(v3586,1);
ioCleanup(ioMark);
arc(v3586,0);
arcRecord5(v3584,0);
return v3586;
}
static Record5 fn52(Record5 v3587) {
arcRecord5(v3587,1);
int64_t ioMark = ioSerial;
restart: ;
String * v3588 = v3587.f3;
static String literal3589 = {0,"",0}; String *v3589 = &literal3589;
int64_t v3590 = !same(v3588,v3589);
int64_t v3591 = v3590; if (!v3591) {
String * v3592 = fn51(v3587);
static String literal3593 = {0,"\105\117\106",3}; String *v3593 = &literal3593;
int64_t v3594 = same(v3592,v3593);
arc(v3592,0);
v3591 = v3594; }
if (v3591) {
arcRecord5(v3587,1);
ioCleanup(ioMark);
arcRecord5(v3587,0);
return v3587;
}
int64_t v3595 = v3587.f5;
List v3596 = v3587.f0;
int64_t v3597 = v3587.f1;
int64_t v3598 = 1LL;
int64_t v3599 = calc('+',v3597,v3598,1620);
int64_t v3600 = v3587.f2;
static String literal3601 = {0,"",0}; String *v3601 = &literal3601;
int64_t v3602 = v3587.f4;
Record5 v3603 = {v3596,v3599,v3600,v3601,v3602,v3595};
arcRecord5(v3603,1);
ioCleanup(ioMark);
arcRecord5(v3587,0);
return v3603;
}
static Record5 fn53(Record5 v3604,String * v3605) {
arcRecord5(v3604,1);
arc(v3605,1);
int64_t ioMark = ioSerial;
restart: ;
String * v3606 = v3604.f3;
static String literal3607 = {0,"",0}; String *v3607 = &literal3607;
int64_t v3608 = !same(v3606,v3607);
if (v3608) {
arcRecord5(v3604,1);
ioCleanup(ioMark);
arc(v3605,0);
arcRecord5(v3604,0);
return v3604;
}
int64_t v3609 = v3604.f5;
List v3610 = v3604.f0;
int64_t v3611 = v3604.f1;
int64_t v3612 = v3604.f2;
int64_t v3613 = v3604.f4;
Record5 v3614 = {v3610,v3611,v3612,v3605,v3613,v3609};
arcRecord5(v3614,1);
ioCleanup(ioMark);
arc(v3605,0);
arcRecord5(v3604,0);
return v3614;
}
static Record5 fn54(Record5 v3615,String * v3616) {
arcRecord5(v3615,1);
arc(v3616,1);
int64_t ioMark = ioSerial;
restart: ;
String * v3617 = fn51(v3615);
int64_t v3618 = !same(v3617,v3616);
arc(v3617,0);
if (v3618) {
Record5 v3619 = fn53(v3615,v3616);
arcRecord5(v3619,1);
ioCleanup(ioMark);
arcRecord5(v3619,0);
arc(v3616,0);
arcRecord5(v3615,0);
return v3619;
}
Record5 v3620 = fn52(v3615);
arcRecord5(v3620,1);
ioCleanup(ioMark);
arcRecord5(v3620,0);
arc(v3616,0);
arcRecord5(v3615,0);
return v3620;
}
static Record5 fn55(Record5 v3621,Record5 v3622,String * v3623) {
arcRecord5(v3621,1);
arcRecord5(v3622,1);
arc(v3623,1);
int64_t ioMark = ioSerial;
restart: ;
String * v3624 = v3622.f3;
static String literal3625 = {0,"",0}; String *v3625 = &literal3625;
int64_t v3626 = !same(v3624,v3625);
if (v3626) {
arcRecord5(v3622,1);
ioCleanup(ioMark);
arc(v3623,0);
arcRecord5(v3622,0);
arcRecord5(v3621,0);
return v3622;
}
List v3627 = v3621.f0;
int64_t v3628 = v3621.f1;
if (v3628 < 0 || v3628 >= v3627.length) {fprintf(stderr,"line 1636: list range out of bounds%c",10); exit(1);}
Record4 v3629; memcpy(&v3629,v3627.store->items+v3628*sizeof v3629,sizeof v3629);
int64_t v3630 = v3629.f1;
int64_t v3631 = v3630;
List v3632 = v3622.f0;
int64_t v3633 = v3622.f1;
int64_t v3634 = 1LL;
int64_t v3635 = calc('-',v3633,v3634,1637);
if (v3635 < 0 || v3635 >= v3632.length) {fprintf(stderr,"line 1637: list range out of bounds%c",10); exit(1);}
Record4 v3636; memcpy(&v3636,v3632.store->items+v3635*sizeof v3636,sizeof v3636);
int64_t v3637 = v3636.f2;
int64_t v3638 = v3637;
int64_t v3639 = v3622.f5;
if (v3639) {
int64_t v3640 = v3622.f2;
char tmp3641[21]; Part part3641 = decimal(tmp3641,v3640);
static String literal3642 = {0,"\040",1}; String *v3642 = &literal3642;
Part part3643 = view(v3642);
Part part3644 = view(v3623);
static String literal3645 = {0,"\040",1}; String *v3645 = &literal3645;
Part part3646 = view(v3645);
char tmp3647[21]; Part part3647 = decimal(tmp3647,v3631);
static String literal3648 = {0,"\040",1}; String *v3648 = &literal3648;
Part part3649 = view(v3648);
char tmp3650[21]; Part part3650 = decimal(tmp3650,v3638);
static String literal3651 = {0,"\040",1}; String *v3651 = &literal3651;
Part part3652 = view(v3651);
int64_t v3653 = v3621.f2;
char tmp3654[21]; Part part3654 = decimal(tmp3654,v3653);
Part parts3655[] = {part3641,part3643,part3644,part3646,part3647,part3649,part3650,part3652,part3654,}; String *v3655 = build_string(parts3655,9,1639,26,1552,1594);
fwrite(v3655->bytes,1,v3655->length,stdout); putchar(10);
arc(v3655,0);
}
int64_t v3656 = v3622.f5;
List v3657 = v3622.f0;
int64_t v3658 = v3622.f1;
int64_t v3659 = v3622.f2;
int64_t v3660 = 1LL;
int64_t v3661 = calc('+',v3659,v3660,1640);
static String literal3662 = {0,"",0}; String *v3662 = &literal3662;
int64_t v3663 = v3622.f4;
Record5 v3664 = {v3657,v3658,v3661,v3662,v3663,v3656};
arcRecord5(v3664,1);
ioCleanup(ioMark);
arc(v3623,0);
arcRecord5(v3622,0);
arcRecord5(v3621,0);
return v3664;
}
static Record5 fn56(Record5 v3665) {
arcRecord5(v3665,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal3666 = {0,"\116\101\115\105",4}; String *v3666 = &literal3666;
Record5 v3667 = fn54(v3665,v3666);
static String literal3668 = {0,"\116\101\115\105",4}; String *v3668 = &literal3668;
Record5 v3669 = fn55(v3665,v3667,v3668);
arcRecord5(v3669,1);
ioCleanup(ioMark);
arcRecord5(v3669,0);
arcRecord5(v3667,0);
arcRecord5(v3665,0);
return v3669;
}
static int64_t fn57(String * v3670) {
arc(v3670,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal3671 = {0,"\151\156\164",3}; String *v3671 = &literal3671;
int64_t v3672 = same(v3670,v3671);
int64_t v3673 = v3672; if (!v3673) {
static String literal3674 = {0,"\163\164\162\151\156\147",6}; String *v3674 = &literal3674;
int64_t v3675 = same(v3670,v3674);
v3673 = v3675; }
int64_t v3676 = v3673; if (!v3676) {
static String literal3677 = {0,"\142\171\164\145\163",5}; String *v3677 = &literal3677;
int64_t v3678 = same(v3670,v3677);
v3676 = v3678; }
int64_t v3679 = v3676; if (!v3679) {
static String literal3680 = {0,"\146\154\157\141\164",5}; String *v3680 = &literal3680;
int64_t v3681 = same(v3670,v3680);
v3679 = v3681; }
int64_t v3682 = v3679; if (!v3682) {
static String literal3683 = {0,"\142\157\157\154",4}; String *v3683 = &literal3683;
int64_t v3684 = same(v3670,v3683);
v3682 = v3684; }
ioCleanup(ioMark);
arc(v3670,0);
return v3682;
}
static int64_t fn58(String * v3685) {
arc(v3685,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal3686 = {0,"\056\056",2}; String *v3686 = &literal3686;
int64_t v3687 = same(v3685,v3686);
if (v3687) {
int64_t v3688 = 1LL;
ioCleanup(ioMark);
arc(v3685,0);
return v3688;
}
static String literal3689 = {0,"\174\174",2}; String *v3689 = &literal3689;
int64_t v3690 = same(v3685,v3689);
if (v3690) {
int64_t v3691 = 2LL;
ioCleanup(ioMark);
arc(v3685,0);
return v3691;
}
static String literal3692 = {0,"\046\046",2}; String *v3692 = &literal3692;
int64_t v3693 = same(v3685,v3692);
if (v3693) {
int64_t v3694 = 3LL;
ioCleanup(ioMark);
arc(v3685,0);
return v3694;
}
static String literal3695 = {0,"\075\075",2}; String *v3695 = &literal3695;
int64_t v3696 = same(v3685,v3695);
int64_t v3697 = v3696; if (!v3697) {
static String literal3698 = {0,"\041\075",2}; String *v3698 = &literal3698;
int64_t v3699 = same(v3685,v3698);
v3697 = v3699; }
int64_t v3700 = v3697; if (!v3700) {
static String literal3701 = {0,"\074",1}; String *v3701 = &literal3701;
int64_t v3702 = same(v3685,v3701);
v3700 = v3702; }
int64_t v3703 = v3700; if (!v3703) {
static String literal3704 = {0,"\076",1}; String *v3704 = &literal3704;
int64_t v3705 = same(v3685,v3704);
v3703 = v3705; }
int64_t v3706 = v3703; if (!v3706) {
static String literal3707 = {0,"\074\075",2}; String *v3707 = &literal3707;
int64_t v3708 = same(v3685,v3707);
v3706 = v3708; }
int64_t v3709 = v3706; if (!v3709) {
static String literal3710 = {0,"\076\075",2}; String *v3710 = &literal3710;
int64_t v3711 = same(v3685,v3710);
v3709 = v3711; }
if (v3709) {
int64_t v3712 = 4LL;
ioCleanup(ioMark);
arc(v3685,0);
return v3712;
}
static String literal3713 = {0,"\053",1}; String *v3713 = &literal3713;
int64_t v3714 = same(v3685,v3713);
int64_t v3715 = v3714; if (!v3715) {
static String literal3716 = {0,"\055",1}; String *v3716 = &literal3716;
int64_t v3717 = same(v3685,v3716);
v3715 = v3717; }
if (v3715) {
int64_t v3718 = 5LL;
ioCleanup(ioMark);
arc(v3685,0);
return v3718;
}
static String literal3719 = {0,"\052",1}; String *v3719 = &literal3719;
int64_t v3720 = same(v3685,v3719);
int64_t v3721 = v3720; if (!v3721) {
static String literal3722 = {0,"\057",1}; String *v3722 = &literal3722;
int64_t v3723 = same(v3685,v3722);
v3721 = v3723; }
int64_t v3724 = v3721; if (!v3724) {
static String literal3725 = {0,"\045",1}; String *v3725 = &literal3725;
int64_t v3726 = same(v3685,v3725);
v3724 = v3726; }
if (v3724) {
int64_t v3727 = 6LL;
ioCleanup(ioMark);
arc(v3685,0);
return v3727;
}
int64_t v3728 = 0LL;
ioCleanup(ioMark);
arc(v3685,0);
return v3728;
}
static Record5 fn59(Record5 v3729,String * v3730,int64_t v3731) {
arcRecord5(v3729,1);
arc(v3730,1);
int64_t ioMark = ioSerial;
restart: ;
Record5 v3732 = fn52(v3729);
Record5 v3733 = v3732;
arcRecord5(v3733,1);
arcRecord5(v3732,0);
String * v3734 = fn51(v3733);
int64_t v3735 = same(v3734,v3730);
arc(v3734,0);
if (v3735) {
Record5 v3736 = fn52(v3733);
arcRecord5(v3736,1);
ioCleanup(ioMark);
arcRecord5(v3736,0);
arcRecord5(v3733,0);
arc(v3730,0);
arcRecord5(v3729,0);
return v3736;
}
static String literal3737 = {0,"\051",1}; String *v3737 = &literal3737;
int64_t v3738 = same(v3730,v3737);
int64_t v3739 = v3738; if (v3739) {
String * v3740 = fn51(v3733);
static String literal3741 = {0,"\116\101\115\105",4}; String *v3741 = &literal3741;
int64_t v3742 = same(v3740,v3741);
arc(v3740,0);
v3739 = v3742; }
int64_t v3743 = v3739; if (v3743) {
int64_t v3744 = 1LL;
String * v3745 = fn50(v3733,v3744);
static String literal3746 = {0,"\075",1}; String *v3746 = &literal3746;
int64_t v3747 = same(v3745,v3746);
arc(v3745,0);
v3743 = v3747; }
int64_t v3748 = v3743;
int64_t v3749 = 0LL;
int64_t v3750 = v3749;
for (;;) {
Record5 v3751 = v3733;
arcRecord5(v3751,1);
if (v3748) {
Record5 v3752 = fn56(v3733);
static String literal3753 = {0,"\075",1}; String *v3753 = &literal3753;
Record5 v3754 = fn54(v3752,v3753);
arcRecord5(v3754,1);
arcRecord5(v3733,0);
v3733 = v3754;
arcRecord5(v3754,0);
arcRecord5(v3752,0);
}
int64_t v3755 = 1LL;
int64_t v3756 = 1LL;
int64_t v3757 = calc('+',v3731,v3756,1673);
Record5 v3758 = fn61(v3733,v3755,v3757);
arcRecord5(v3758,1);
arcRecord5(v3733,0);
v3733 = v3758;
arcRecord5(v3758,0);
static String literal3759 = {0,"\175",1}; String *v3759 = &literal3759;
int64_t v3760 = same(v3730,v3759);
int64_t v3761 = v3760; if (v3761) {
int64_t v3762 = v3751.f1;
int64_t v3763 = v3729.f1;
int64_t v3764 = 1LL;
int64_t v3765 = calc('+',v3763,v3764,1674);
int64_t v3766 = v3762 == v3765;
v3761 = v3766; }
if (v3761) {
String * v3767 = fn51(v3733);
static String literal3768 = {0,"\072",1}; String *v3768 = &literal3768;
int64_t v3769 = same(v3767,v3768);
v3750 = v3769;
arc(v3767,0);
}
if (v3750) {
static String literal3770 = {0,"\072",1}; String *v3770 = &literal3770;
Record5 v3771 = fn54(v3733,v3770);
int64_t v3772 = 1LL;
int64_t v3773 = 1LL;
int64_t v3774 = calc('+',v3731,v3773,1677);
Record5 v3775 = fn61(v3771,v3772,v3774);
arcRecord5(v3775,1);
arcRecord5(v3733,0);
v3733 = v3775;
arcRecord5(v3775,0);
arcRecord5(v3771,0);
static String literal3776 = {0,"\160\141\151\162",4}; String *v3776 = &literal3776;
Record5 v3777 = fn55(v3751,v3733,v3776);
arcRecord5(v3777,1);
arcRecord5(v3733,0);
v3733 = v3777;
arcRecord5(v3777,0);
}
if (v3748) {
static String literal3778 = {0,"\146\151\145\154\144",5}; String *v3778 = &literal3778;
Record5 v3779 = fn55(v3751,v3733,v3778);
arcRecord5(v3779,1);
arcRecord5(v3733,0);
v3733 = v3779;
arcRecord5(v3779,0);
}
String * v3780 = fn51(v3733);
static String literal3781 = {0,"\054",1}; String *v3781 = &literal3781;
int64_t v3782 = !same(v3780,v3781);
arc(v3780,0);
if (v3782) {
arcRecord5(v3751,0);
goto exit3783;
}
Record5 v3784 = fn52(v3733);
arcRecord5(v3784,1);
arcRecord5(v3733,0);
v3733 = v3784;
arcRecord5(v3784,0);
arcRecord5(v3751,0);
}
exit3783: ;
Record5 v3785 = fn54(v3733,v3730);
arcRecord5(v3785,1);
ioCleanup(ioMark);
arcRecord5(v3785,0);
arcRecord5(v3733,0);
arc(v3730,0);
arcRecord5(v3729,0);
return v3785;
}
static Record5 fn60(Record5 v3786,int64_t v3787) {
arcRecord5(v3786,1);
int64_t ioMark = ioSerial;
restart: ;
String * v3788 = fn51(v3786);
String * v3789 = v3788;
arc(v3789,1);
arc(v3788,0);
Record5 v3790 = fn52(v3786);
Record5 v3791 = v3790;
arcRecord5(v3791,1);
arcRecord5(v3790,0);
static String literal3792 = {0,"\050",1}; String *v3792 = &literal3792;
int64_t v3793 = same(v3789,v3792);
if (v3793) {
int64_t v3794 = 1LL;
int64_t v3795 = 1LL;
int64_t v3796 = calc('+',v3787,v3795,1690);
Record5 v3797 = fn61(v3791,v3794,v3796);
arcRecord5(v3797,1);
arcRecord5(v3791,0);
v3791 = v3797;
arcRecord5(v3797,0);
static String literal3798 = {0,"\051",1}; String *v3798 = &literal3798;
Record5 v3799 = fn54(v3791,v3798);
static String literal3800 = {0,"\147\162\157\165\160",5}; String *v3800 = &literal3800;
Record5 v3801 = fn55(v3786,v3799,v3800);
arcRecord5(v3801,1);
ioCleanup(ioMark);
arcRecord5(v3801,0);
arcRecord5(v3799,0);
arcRecord5(v3791,0);
arc(v3789,0);
arcRecord5(v3786,0);
return v3801;
}
static String literal3802 = {0,"\133",1}; String *v3802 = &literal3802;
int64_t v3803 = same(v3789,v3802);
if (v3803) {
static String literal3804 = {0,"\135",1}; String *v3804 = &literal3804;
Record5 v3805 = fn59(v3786,v3804,v3787);
static String literal3806 = {0,"\154\151\163\164",4}; String *v3806 = &literal3806;
Record5 v3807 = fn55(v3786,v3805,v3806);
arcRecord5(v3807,1);
ioCleanup(ioMark);
arcRecord5(v3807,0);
arcRecord5(v3805,0);
arcRecord5(v3791,0);
arc(v3789,0);
arcRecord5(v3786,0);
return v3807;
}
static String literal3808 = {0,"\173",1}; String *v3808 = &literal3808;
int64_t v3809 = same(v3789,v3808);
if (v3809) {
static String literal3810 = {0,"\175",1}; String *v3810 = &literal3810;
Record5 v3811 = fn59(v3786,v3810,v3787);
static String literal3812 = {0,"\155\141\160",3}; String *v3812 = &literal3812;
Record5 v3813 = fn55(v3786,v3811,v3812);
arcRecord5(v3813,1);
ioCleanup(ioMark);
arcRecord5(v3813,0);
arcRecord5(v3811,0);
arcRecord5(v3791,0);
arc(v3789,0);
arcRecord5(v3786,0);
return v3813;
}
static String literal3814 = {0,"\116\101\115\105",4}; String *v3814 = &literal3814;
int64_t v3815 = same(v3789,v3814);
int64_t v3816 = v3815; if (!v3816) {
static String literal3817 = {0,"\111\116\124",3}; String *v3817 = &literal3817;
int64_t v3818 = same(v3789,v3817);
v3816 = v3818; }
int64_t v3819 = v3816; if (!v3819) {
static String literal3820 = {0,"\106\114\117\101\124",5}; String *v3820 = &literal3820;
int64_t v3821 = same(v3789,v3820);
v3819 = v3821; }
int64_t v3822 = v3819; if (!v3822) {
static String literal3823 = {0,"\123\124\122\111\116\107",6}; String *v3823 = &literal3823;
int64_t v3824 = same(v3789,v3823);
v3822 = v3824; }
int64_t v3825 = v3822; if (!v3825) {
static String literal3826 = {0,"\163\145\154\146",4}; String *v3826 = &literal3826;
int64_t v3827 = same(v3789,v3826);
v3825 = v3827; }
int64_t v3828 = v3825; if (!v3828) {
static String literal3829 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; String *v3829 = &literal3829;
int64_t v3830 = same(v3789,v3829);
v3828 = v3830; }
int64_t v3831 = v3828; if (!v3831) {
static String literal3832 = {0,"\116\105\107\101\124\111\126\105",8}; String *v3832 = &literal3832;
int64_t v3833 = same(v3789,v3832);
v3831 = v3833; }
if (v3831) {
Record5 v3834 = fn55(v3786,v3791,v3789);
arcRecord5(v3834,1);
ioCleanup(ioMark);
arcRecord5(v3834,0);
arcRecord5(v3791,0);
arc(v3789,0);
arcRecord5(v3786,0);
return v3834;
}
static String literal3835 = {0,"\116\117\040\103\110\101\116\103\105",9}; String *v3835 = &literal3835;
int64_t v3836 = same(v3789,v3835);
if (v3836) {
static String literal3837 = {0,"\156\157\156\145",4}; String *v3837 = &literal3837;
Record5 v3838 = fn55(v3786,v3791,v3837);
arcRecord5(v3838,1);
ioCleanup(ioMark);
arcRecord5(v3838,0);
arcRecord5(v3791,0);
arc(v3789,0);
arcRecord5(v3786,0);
return v3838;
}
int64_t v3839 = fn57(v3789);
int64_t v3840 = v3839; if (v3840) {
String * v3841 = fn51(v3791);
static String literal3842 = {0,"\056",1}; String *v3842 = &literal3842;
int64_t v3843 = same(v3841,v3842);
arc(v3841,0);
v3840 = v3843; }
if (v3840) {
Record5 v3844 = fn55(v3786,v3791,v3789);
arcRecord5(v3844,1);
ioCleanup(ioMark);
arcRecord5(v3844,0);
arcRecord5(v3791,0);
arc(v3789,0);
arcRecord5(v3786,0);
return v3844;
}
static String literal3845 = {0,"\107\111\126\105\040\115\105\040\124\110\105\040\107\117\104\104\101\115\116\040\120\101\107\105",24}; String *v3845 = &literal3845;
int64_t v3846 = same(v3789,v3845);
if (v3846) {
static String literal3847 = {0,"\050",1}; String *v3847 = &literal3847;
Record5 v3848 = fn54(v3791,v3847);
static String literal3849 = {0,"\051",1}; String *v3849 = &literal3849;
Record5 v3850 = fn54(v3848,v3849);
static String literal3851 = {0,"\151\156\160\165\164",5}; String *v3851 = &literal3851;
Record5 v3852 = fn55(v3786,v3850,v3851);
arcRecord5(v3852,1);
ioCleanup(ioMark);
arcRecord5(v3852,0);
arcRecord5(v3850,0);
arcRecord5(v3848,0);
arcRecord5(v3791,0);
arc(v3789,0);
arcRecord5(v3786,0);
return v3852;
}
static String literal3853 = {0,"\145\170\160\162\145\163\163\151\157\156",10}; String *v3853 = &literal3853;
Record5 v3854 = fn53(v3786,v3853);
arcRecord5(v3854,1);
ioCleanup(ioMark);
arcRecord5(v3854,0);
arcRecord5(v3791,0);
arc(v3789,0);
arcRecord5(v3786,0);
return v3854;
}
static Record5 fn61(Record5 v3855,int64_t v3856,int64_t v3857) {
arcRecord5(v3855,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v3858 = 256LL;
int64_t v3859 = v3857 > v3858;
if (v3859) {
static String literal3860 = {0,"\163\150\141\154\154\157\167\145\162\040\145\170\160\162\145\163\163\151\157\156",20}; String *v3860 = &literal3860;
Record5 v3861 = fn53(v3855,v3860);
arcRecord5(v3861,1);
ioCleanup(ioMark);
arcRecord5(v3861,0);
arcRecord5(v3855,0);
return v3861;
}
String * v3862 = fn51(v3855);
String * v3863 = v3862;
arc(v3863,1);
arc(v3862,0);
Record5 v3864 = v3855;
arcRecord5(v3864,1);
static String literal3865 = {0,"\055",1}; String *v3865 = &literal3865;
int64_t v3866 = same(v3863,v3865);
int64_t v3867 = v3866; if (!v3867) {
static String literal3868 = {0,"\041",1}; String *v3868 = &literal3868;
int64_t v3869 = same(v3863,v3868);
v3867 = v3869; }
if (v3867) {
Record5 v3870 = fn52(v3864);
int64_t v3871 = 7LL;
int64_t v3872 = 1LL;
int64_t v3873 = calc('+',v3857,v3872,1712);
Record5 v3874 = fn61(v3870,v3871,v3873);
arcRecord5(v3874,1);
arcRecord5(v3864,0);
v3864 = v3874;
arcRecord5(v3874,0);
arcRecord5(v3870,0);
static String literal3875 = {0,"\165\156\141\162\171",5}; String *v3875 = &literal3875;
Part part3876 = view(v3875);
Part part3877 = view(v3863);
Part parts3878[] = {part3876,part3877,}; String *v3878 = build_string(parts3878,2,1713,28,4721,4731);
Record5 v3879 = fn55(v3855,v3864,v3878);
arcRecord5(v3879,1);
arcRecord5(v3864,0);
v3864 = v3879;
arcRecord5(v3879,0);
arc(v3878,0);
}
else {
Record5 v3880 = fn60(v3855,v3857);
arcRecord5(v3880,1);
arcRecord5(v3864,0);
v3864 = v3880;
arcRecord5(v3880,0);
for (;;) {
String * v3881 = fn51(v3864);
static String literal3882 = {0,"\056",1}; String *v3882 = &literal3882;
int64_t v3883 = same(v3881,v3882);
arc(v3881,0);
if (v3883) {
Record5 v3884 = fn52(v3864);
Record5 v3885 = fn56(v3884);
arcRecord5(v3885,1);
arcRecord5(v3864,0);
v3864 = v3885;
arcRecord5(v3885,0);
arcRecord5(v3884,0);
static String literal3886 = {0,"\155\145\155\142\145\162",6}; String *v3886 = &literal3886;
Record5 v3887 = fn55(v3855,v3864,v3886);
arcRecord5(v3887,1);
arcRecord5(v3864,0);
v3864 = v3887;
arcRecord5(v3887,0);
continue;
}
String * v3888 = fn51(v3864);
static String literal3889 = {0,"\050",1}; String *v3889 = &literal3889;
int64_t v3890 = same(v3888,v3889);
arc(v3888,0);
if (v3890) {
static String literal3891 = {0,"\051",1}; String *v3891 = &literal3891;
Record5 v3892 = fn59(v3864,v3891,v3857);
arcRecord5(v3892,1);
arcRecord5(v3864,0);
v3864 = v3892;
arcRecord5(v3892,0);
static String literal3893 = {0,"\143\141\154\154",4}; String *v3893 = &literal3893;
Record5 v3894 = fn55(v3855,v3864,v3893);
arcRecord5(v3894,1);
arcRecord5(v3864,0);
v3864 = v3894;
arcRecord5(v3894,0);
continue;
}
String * v3895 = fn51(v3864);
static String literal3896 = {0,"\133",1}; String *v3896 = &literal3896;
int64_t v3897 = same(v3895,v3896);
arc(v3895,0);
if (v3897) {
Record5 v3898 = fn52(v3864);
int64_t v3899 = 1LL;
int64_t v3900 = 1LL;
int64_t v3901 = calc('+',v3857,v3900,1726);
Record5 v3902 = fn61(v3898,v3899,v3901);
arcRecord5(v3902,1);
arcRecord5(v3864,0);
v3864 = v3902;
arcRecord5(v3902,0);
arcRecord5(v3898,0);
static String literal3903 = {0,"\135",1}; String *v3903 = &literal3903;
Record5 v3904 = fn54(v3864,v3903);
static String literal3905 = {0,"\151\156\144\145\170",5}; String *v3905 = &literal3905;
Record5 v3906 = fn55(v3855,v3904,v3905);
arcRecord5(v3906,1);
arcRecord5(v3864,0);
v3864 = v3906;
arcRecord5(v3906,0);
arcRecord5(v3904,0);
continue;
}
goto exit3907;
}
exit3907: ;
}
int64_t v3908 = 0LL;
int64_t v3909 = v3908;
for (;;) {
String * v3910 = fn51(v3864);
int64_t v3911 = fn58(v3910);
int64_t v3912 = v3911 >= v3856;
arc(v3910,0);
if (!v3912) break;
String * v3913 = fn51(v3864);
String * v3914 = v3913;
arc(v3914,1);
arc(v3913,0);
int64_t v3915 = fn58(v3914);
int64_t v3916 = v3915;
int64_t v3917 = v3916 == v3909;
int64_t v3918 = v3917; if (v3918) {
int64_t v3919 = 1LL;
int64_t v3920 = v3916 == v3919;
int64_t v3921 = v3920; if (!v3921) {
int64_t v3922 = 4LL;
int64_t v3923 = v3916 == v3922;
v3921 = v3923; }
v3918 = v3921; }
if (v3918) {
static String literal3924 = {0,"\156\157\156\055\143\150\141\151\156\145\144\040\157\160\145\162\141\164\157\162",20}; String *v3924 = &literal3924;
Record5 v3925 = fn53(v3864,v3924);
arcRecord5(v3925,1);
ioCleanup(ioMark);
arcRecord5(v3925,0);
arc(v3914,0);
arcRecord5(v3864,0);
arc(v3863,0);
arcRecord5(v3855,0);
return v3925;
}
Record5 v3926 = fn52(v3864);
int64_t v3927 = 1LL;
int64_t v3928 = calc('+',v3916,v3927,1736);
int64_t v3929 = 1LL;
int64_t v3930 = calc('+',v3857,v3929,1736);
Record5 v3931 = fn61(v3926,v3928,v3930);
arcRecord5(v3931,1);
arcRecord5(v3864,0);
v3864 = v3931;
arcRecord5(v3931,0);
arcRecord5(v3926,0);
Record5 v3932 = fn55(v3855,v3864,v3914);
arcRecord5(v3932,1);
arcRecord5(v3864,0);
v3864 = v3932;
arcRecord5(v3932,0);
v3909 = v3916;
arc(v3914,0);
}
arcRecord5(v3864,1);
ioCleanup(ioMark);
arcRecord5(v3864,0);
arc(v3863,0);
arcRecord5(v3855,0);
return v3864;
}
static Record5 fn62(Record5 v3933) {
arcRecord5(v3933,1);
int64_t ioMark = ioSerial;
restart: ;
Record5 v3934 = fn56(v3933);
Record5 v3935 = v3934;
arcRecord5(v3935,1);
arcRecord5(v3934,0);
for (;;) {
String * v3936 = fn51(v3935);
static String literal3937 = {0,"\056",1}; String *v3937 = &literal3937;
int64_t v3938 = same(v3936,v3937);
arc(v3936,0);
if (!v3938) break;
Record5 v3939 = fn52(v3935);
Record5 v3940 = fn56(v3939);
arcRecord5(v3940,1);
arcRecord5(v3935,0);
v3935 = v3940;
arcRecord5(v3940,0);
arcRecord5(v3939,0);
}
arcRecord5(v3935,1);
ioCleanup(ioMark);
arcRecord5(v3935,0);
arcRecord5(v3933,0);
return v3935;
}
static Record5 fn63(Record5 v3941) {
arcRecord5(v3941,1);
int64_t ioMark = ioSerial;
restart: ;
Record5 v3942 = v3941;
arcRecord5(v3942,1);
String * v3943 = fn51(v3942);
String * v3944 = v3943;
arc(v3944,1);
arc(v3943,0);
static String literal3945 = {0,"\133",1}; String *v3945 = &literal3945;
int64_t v3946 = same(v3944,v3945);
int64_t v3947 = v3946; if (!v3947) {
static String literal3948 = {0,"\173",1}; String *v3948 = &literal3948;
int64_t v3949 = same(v3944,v3948);
v3947 = v3949; }
if (v3947) {
Record5 v3950 = fn52(v3942);
Record5 v3951 = fn63(v3950);
arcRecord5(v3951,1);
arcRecord5(v3942,0);
v3942 = v3951;
arcRecord5(v3951,0);
arcRecord5(v3950,0);
static String literal3952 = {0,"\133",1}; String *v3952 = &literal3952;
int64_t v3953 = same(v3944,v3952);
if (v3953) {
static String literal3954 = {0,"\135",1}; String *v3954 = &literal3954;
Record5 v3955 = fn54(v3942,v3954);
arcRecord5(v3955,1);
arcRecord5(v3942,0);
v3942 = v3955;
arcRecord5(v3955,0);
}
else {
static String literal3956 = {0,"\072",1}; String *v3956 = &literal3956;
Record5 v3957 = fn54(v3942,v3956);
Record5 v3958 = fn63(v3957);
arcRecord5(v3958,1);
arcRecord5(v3942,0);
v3942 = v3958;
arcRecord5(v3958,0);
arcRecord5(v3957,0);
static String literal3959 = {0,"\175",1}; String *v3959 = &literal3959;
Record5 v3960 = fn54(v3942,v3959);
arcRecord5(v3960,1);
arcRecord5(v3942,0);
v3942 = v3960;
arcRecord5(v3960,0);
}
}
else {
int64_t v3961 = fn57(v3944);
if (v3961) {
Record5 v3962 = fn52(v3942);
arcRecord5(v3962,1);
arcRecord5(v3942,0);
v3942 = v3962;
arcRecord5(v3962,0);
}
else {
Record5 v3963 = fn62(v3942);
arcRecord5(v3963,1);
arcRecord5(v3942,0);
v3942 = v3963;
arcRecord5(v3963,0);
}
}
String * v3964 = fn51(v3942);
static String literal3965 = {0,"\077",1}; String *v3965 = &literal3965;
int64_t v3966 = same(v3964,v3965);
arc(v3964,0);
if (v3966) {
Record5 v3967 = fn52(v3942);
arcRecord5(v3967,1);
arcRecord5(v3942,0);
v3942 = v3967;
arcRecord5(v3967,0);
}
static String literal3968 = {0,"\164\171\160\145",4}; String *v3968 = &literal3968;
Record5 v3969 = fn55(v3941,v3942,v3968);
arcRecord5(v3969,1);
ioCleanup(ioMark);
arcRecord5(v3969,0);
arc(v3944,0);
arcRecord5(v3942,0);
arcRecord5(v3941,0);
return v3969;
}
static Record5 fn64(Record5 v3970,int64_t v3971) {
arcRecord5(v3970,1);
int64_t ioMark = ioSerial;
restart: ;
Record5 v3972 = v3970;
arcRecord5(v3972,1);
String * v3973 = fn51(v3972);
static String literal3974 = {0,"\137",1}; String *v3974 = &literal3974;
int64_t v3975 = same(v3973,v3974);
arc(v3973,0);
if (v3975) {
Record5 v3976 = fn52(v3972);
arcRecord5(v3976,1);
arcRecord5(v3972,0);
v3972 = v3976;
arcRecord5(v3976,0);
}
else {
Record5 v3977 = fn56(v3972);
arcRecord5(v3977,1);
arcRecord5(v3972,0);
v3972 = v3977;
arcRecord5(v3977,0);
}
int64_t v3978 = v3971; if (!v3978) {
String * v3979 = fn51(v3970);
static String literal3980 = {0,"\137",1}; String *v3980 = &literal3980;
int64_t v3981 = !same(v3979,v3980);
int64_t v3982 = v3981; if (v3982) {
String * v3983 = fn51(v3972);
static String literal3984 = {0,"\072",1}; String *v3984 = &literal3984;
int64_t v3985 = same(v3983,v3984);
arc(v3983,0);
v3982 = v3985; }
arc(v3979,0);
v3978 = v3982; }
if (v3978) {
static String literal3986 = {0,"\072",1}; String *v3986 = &literal3986;
Record5 v3987 = fn54(v3972,v3986);
Record5 v3988 = fn63(v3987);
arcRecord5(v3988,1);
arcRecord5(v3972,0);
v3972 = v3988;
arcRecord5(v3988,0);
arcRecord5(v3987,0);
}
static String literal3989 = {0,"\164\141\162\147\145\164",6}; String *v3989 = &literal3989;
Record5 v3990 = fn55(v3970,v3972,v3989);
arcRecord5(v3990,1);
ioCleanup(ioMark);
arcRecord5(v3990,0);
arcRecord5(v3972,0);
arcRecord5(v3970,0);
return v3990;
}
static Record5 fn65(Record5 v3991,int64_t v3992) {
arcRecord5(v3991,1);
int64_t ioMark = ioSerial;
restart: ;
Record5 v3993 = fn64(v3991,v3992);
Record5 v3994 = v3993;
arcRecord5(v3994,1);
arcRecord5(v3993,0);
for (;;) {
String * v3995 = fn51(v3994);
static String literal3996 = {0,"\054",1}; String *v3996 = &literal3996;
int64_t v3997 = same(v3995,v3996);
arc(v3995,0);
if (!v3997) break;
Record5 v3998 = fn52(v3994);
Record5 v3999 = fn64(v3998,v3992);
arcRecord5(v3999,1);
arcRecord5(v3994,0);
v3994 = v3999;
arcRecord5(v3999,0);
arcRecord5(v3998,0);
}
arcRecord5(v3994,1);
ioCleanup(ioMark);
arcRecord5(v3994,0);
arcRecord5(v3991,0);
return v3994;
}
static Record5 fn66(Record5 v4000,int64_t v4001) {
arcRecord5(v4000,1);
int64_t ioMark = ioSerial;
restart: ;
Record5 v4002 = fn52(v4000);
Record5 v4003 = fn63(v4002);
Record5 v4004 = v4003;
arcRecord5(v4004,1);
arcRecord5(v4003,0);
arcRecord5(v4002,0);
if (v4001) {
static String literal4005 = {0,"\054",1}; String *v4005 = &literal4005;
Record5 v4006 = fn54(v4004,v4005);
Record5 v4007 = fn63(v4006);
arcRecord5(v4007,1);
arcRecord5(v4004,0);
v4004 = v4007;
arcRecord5(v4007,0);
arcRecord5(v4006,0);
}
for (;;) {
String * v4008 = fn51(v4004);
static String literal4009 = {0,"\054",1}; String *v4009 = &literal4009;
int64_t v4010 = same(v4008,v4009);
arc(v4008,0);
if (!v4010) break;
Record5 v4011 = fn52(v4004);
Record5 v4012 = fn63(v4011);
arcRecord5(v4012,1);
arcRecord5(v4004,0);
v4004 = v4012;
arcRecord5(v4012,0);
arcRecord5(v4011,0);
}
static String literal4013 = {0,"\051",1}; String *v4013 = &literal4013;
Record5 v4014 = fn54(v4004,v4013);
arcRecord5(v4014,1);
ioCleanup(ioMark);
arcRecord5(v4014,0);
arcRecord5(v4004,0);
arcRecord5(v4000,0);
return v4014;
}
static Record5 fn67(Record5 v4015) {
arcRecord5(v4015,1);
int64_t ioMark = ioSerial;
restart: ;
Record5 v4016 = v4015;
arcRecord5(v4016,1);
String * v4017 = fn51(v4016);
static String literal4018 = {0,"\104\117\040\111\124",5}; String *v4018 = &literal4018;
int64_t v4019 = same(v4017,v4018);
arc(v4017,0);
if (v4019) {
Record5 v4020 = fn52(v4016);
arcRecord5(v4020,1);
arcRecord5(v4016,0);
v4016 = v4020;
arcRecord5(v4020,0);
}
static String literal4021 = {0,"\114\105\101\122\116\040\111\124\040\127\105\114\114",13}; String *v4021 = &literal4021;
Record5 v4022 = fn54(v4016,v4021);
Record5 v4023 = fn56(v4022);
arcRecord5(v4023,1);
arcRecord5(v4016,0);
v4016 = v4023;
arcRecord5(v4023,0);
arcRecord5(v4022,0);
static String literal4024 = {0,"\050",1}; String *v4024 = &literal4024;
Record5 v4025 = fn54(v4016,v4024);
arcRecord5(v4025,1);
arcRecord5(v4016,0);
v4016 = v4025;
arcRecord5(v4025,0);
String * v4026 = fn51(v4016);
static String literal4027 = {0,"\051",1}; String *v4027 = &literal4027;
int64_t v4028 = !same(v4026,v4027);
arc(v4026,0);
if (v4028) {
int64_t v4029 = 1LL;
Record5 v4030 = fn65(v4016,v4029);
arcRecord5(v4030,1);
arcRecord5(v4016,0);
v4016 = v4030;
arcRecord5(v4030,0);
}
static String literal4031 = {0,"\051",1}; String *v4031 = &literal4031;
Record5 v4032 = fn54(v4016,v4031);
arcRecord5(v4032,1);
arcRecord5(v4016,0);
v4016 = v4032;
arcRecord5(v4032,0);
String * v4033 = fn51(v4016);
static String literal4034 = {0,"\166\157\151\144",4}; String *v4034 = &literal4034;
int64_t v4035 = same(v4033,v4034);
arc(v4033,0);
if (v4035) {
Record5 v4036 = fn52(v4016);
arcRecord5(v4036,1);
ioCleanup(ioMark);
arcRecord5(v4036,0);
arcRecord5(v4016,0);
arcRecord5(v4015,0);
return v4036;
}
String * v4037 = fn51(v4016);
static String literal4038 = {0,"\050",1}; String *v4038 = &literal4038;
int64_t v4039 = same(v4037,v4038);
arc(v4037,0);
if (v4039) {
int64_t v4040 = 1LL;
Record5 v4041 = fn66(v4016,v4040);
arcRecord5(v4041,1);
ioCleanup(ioMark);
arcRecord5(v4041,0);
arcRecord5(v4016,0);
arcRecord5(v4015,0);
return v4041;
}
Record5 v4042 = fn63(v4016);
arcRecord5(v4042,1);
ioCleanup(ioMark);
arcRecord5(v4042,0);
arcRecord5(v4016,0);
arcRecord5(v4015,0);
return v4042;
}
static Record5 fn68(Record5 v4043) {
arcRecord5(v4043,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v4044 = 1LL;
int64_t v4045 = 0LL;
Record5 v4046 = fn61(v4043,v4044,v4045);
arcRecord5(v4046,1);
ioCleanup(ioMark);
arcRecord5(v4046,0);
arcRecord5(v4043,0);
return v4046;
}
static Record5 fn69(Record5 v4047) {
arcRecord5(v4047,1);
int64_t ioMark = ioSerial;
restart: ;
String * v4048 = fn51(v4047);
String * v4049 = v4048;
arc(v4049,1);
arc(v4048,0);
Record5 v4050 = fn52(v4047);
Record5 v4051 = v4050;
arcRecord5(v4051,1);
arcRecord5(v4050,0);
static String literal4052 = {0,"\124\101\114\113\040\124\117\040\124\110\105\040\110\101\116\104",16}; String *v4052 = &literal4052;
int64_t v4053 = same(v4049,v4052);
if (v4053) {
Record5 v4054 = fn68(v4051);
static String literal4055 = {0,"\160\162\151\156\164",5}; String *v4055 = &literal4055;
Record5 v4056 = fn55(v4047,v4054,v4055);
arcRecord5(v4056,1);
ioCleanup(ioMark);
arcRecord5(v4056,0);
arcRecord5(v4054,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4056;
}
static String literal4057 = {0,"\110\101\123\124\101\040\114\101\040\126\111\123\124\101\054\040\102\101\102\131",20}; String *v4057 = &literal4057;
int64_t v4058 = same(v4049,v4057);
if (v4058) {
Record5 v4059 = fn68(v4051);
static String literal4060 = {0,"\145\170\151\164",4}; String *v4060 = &literal4060;
Record5 v4061 = fn55(v4047,v4059,v4060);
arcRecord5(v4061,1);
ioCleanup(ioMark);
arcRecord5(v4061,0);
arcRecord5(v4059,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4061;
}
static String literal4062 = {0,"\116\117\040\106\105\101\122",7}; String *v4062 = &literal4062;
int64_t v4063 = same(v4049,v4062);
if (v4063) {
Record5 v4064 = fn68(v4051);
static String literal4065 = {0,"\141\163\163\145\162\164",6}; String *v4065 = &literal4065;
Record5 v4066 = fn55(v4047,v4064,v4065);
arcRecord5(v4066,1);
ioCleanup(ioMark);
arcRecord5(v4066,0);
arcRecord5(v4064,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4066;
}
static String literal4067 = {0,"\107\117\040\117\116",5}; String *v4067 = &literal4067;
int64_t v4068 = same(v4049,v4067);
if (v4068) {
static String literal4069 = {0,"\143\157\156\164\151\156\165\145",8}; String *v4069 = &literal4069;
Record5 v4070 = fn55(v4047,v4051,v4069);
arcRecord5(v4070,1);
ioCleanup(ioMark);
arcRecord5(v4070,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4070;
}
static String literal4071 = {0,"\101\102\117\122\124\040\115\111\123\123\111\117\116",13}; String *v4071 = &literal4071;
int64_t v4072 = same(v4049,v4071);
if (v4072) {
static String literal4073 = {0,"\142\162\145\141\153",5}; String *v4073 = &literal4073;
Record5 v4074 = fn55(v4047,v4051,v4073);
arcRecord5(v4074,1);
ioCleanup(ioMark);
arcRecord5(v4074,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4074;
}
static String literal4075 = {0,"\131\117\125\047\122\105\040\106\111\122\105\104",12}; String *v4075 = &literal4075;
int64_t v4076 = same(v4049,v4075);
if (v4076) {
Record5 v4077 = fn56(v4051);
static String literal4078 = {0,"\144\162\157\160",4}; String *v4078 = &literal4078;
Record5 v4079 = fn55(v4047,v4077,v4078);
arcRecord5(v4079,1);
ioCleanup(ioMark);
arcRecord5(v4079,0);
arcRecord5(v4077,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4079;
}
static String literal4080 = {0,"\124\101\113\105\040\111\124\040\102\101\103\113",12}; String *v4080 = &literal4080;
int64_t v4081 = same(v4049,v4080);
if (v4081) {
String * v4082 = fn51(v4051);
static String literal4083 = {0,"\116\114",2}; String *v4083 = &literal4083;
int64_t v4084 = !same(v4082,v4083);
arc(v4082,0);
if (v4084) {
Record5 v4085 = fn68(v4051);
arcRecord5(v4085,1);
arcRecord5(v4051,0);
v4051 = v4085;
arcRecord5(v4085,0);
for (;;) {
String * v4086 = fn51(v4051);
static String literal4087 = {0,"\054",1}; String *v4087 = &literal4087;
int64_t v4088 = same(v4086,v4087);
arc(v4086,0);
if (!v4088) break;
Record5 v4089 = fn52(v4051);
Record5 v4090 = fn68(v4089);
arcRecord5(v4090,1);
arcRecord5(v4051,0);
v4051 = v4090;
arcRecord5(v4090,0);
arcRecord5(v4089,0);
}
}
static String literal4091 = {0,"\162\145\164\165\162\156",6}; String *v4091 = &literal4091;
Record5 v4092 = fn55(v4047,v4051,v4091);
arcRecord5(v4092,1);
ioCleanup(ioMark);
arcRecord5(v4092,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4092;
}
static String literal4093 = {0,"\123\124\101\131\040\110\105\122\105",9}; String *v4093 = &literal4093;
int64_t v4094 = same(v4049,v4093);
int64_t v4095 = v4094; if (!v4095) {
static String literal4096 = {0,"\114\111\121\125\111\104\040\115\105\124\101\114",12}; String *v4096 = &literal4096;
int64_t v4097 = same(v4049,v4096);
v4095 = v4097; }
if (v4095) {
int64_t v4098 = 0LL;
Record5 v4099 = fn65(v4051,v4098);
arcRecord5(v4099,1);
arcRecord5(v4051,0);
v4051 = v4099;
arcRecord5(v4099,0);
static String literal4100 = {0,"\075",1}; String *v4100 = &literal4100;
Record5 v4101 = fn54(v4051,v4100);
Record5 v4102 = fn68(v4101);
arcRecord5(v4102,1);
arcRecord5(v4051,0);
v4051 = v4102;
arcRecord5(v4102,0);
arcRecord5(v4101,0);
static String literal4103 = {0,"\123\124\101\131\040\110\105\122\105",9}; String *v4103 = &literal4103;
int64_t v4104 = same(v4049,v4103);
if (v4104) {
static String literal4105 = {0,"\142\151\156\144",4}; String *v4105 = &literal4105;
Record5 v4106 = fn55(v4047,v4051,v4105);
arcRecord5(v4106,1);
ioCleanup(ioMark);
arcRecord5(v4106,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4106;
}
static String literal4107 = {0,"\155\165\164\141\142\154\145",7}; String *v4107 = &literal4107;
Record5 v4108 = fn55(v4047,v4051,v4107);
arcRecord5(v4108,1);
ioCleanup(ioMark);
arcRecord5(v4108,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4108;
}
String * v4109 = fn51(v4051);
String * v4110 = v4109;
arc(v4110,1);
arc(v4109,0);
static String literal4111 = {0,"\116\101\115\105",4}; String *v4111 = &literal4111;
int64_t v4112 = same(v4049,v4111);
int64_t v4113 = v4112; if (v4113) {
static String literal4114 = {0,"\075",1}; String *v4114 = &literal4114;
int64_t v4115 = same(v4110,v4114);
int64_t v4116 = v4115; if (!v4116) {
static String literal4117 = {0,"\053\075",2}; String *v4117 = &literal4117;
int64_t v4118 = same(v4110,v4117);
v4116 = v4118; }
int64_t v4119 = v4116; if (!v4119) {
static String literal4120 = {0,"\055\075",2}; String *v4120 = &literal4120;
int64_t v4121 = same(v4110,v4120);
v4119 = v4121; }
int64_t v4122 = v4119; if (!v4122) {
static String literal4123 = {0,"\052\075",2}; String *v4123 = &literal4123;
int64_t v4124 = same(v4110,v4123);
v4122 = v4124; }
int64_t v4125 = v4122; if (!v4125) {
static String literal4126 = {0,"\057\075",2}; String *v4126 = &literal4126;
int64_t v4127 = same(v4110,v4126);
v4125 = v4127; }
v4113 = v4125; }
if (v4113) {
Record5 v4128 = fn56(v4047);
arcRecord5(v4128,1);
arcRecord5(v4051,0);
v4051 = v4128;
arcRecord5(v4128,0);
Record5 v4129 = fn52(v4051);
Record5 v4130 = fn68(v4129);
Record5 v4131 = fn55(v4047,v4130,v4110);
arcRecord5(v4131,1);
ioCleanup(ioMark);
arcRecord5(v4131,0);
arcRecord5(v4130,0);
arcRecord5(v4129,0);
arc(v4110,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4131;
}
static String literal4132 = {0,"\116\101\115\105",4}; String *v4132 = &literal4132;
int64_t v4133 = same(v4049,v4132);
int64_t v4134 = v4133; if (!v4134) {
static String literal4135 = {0,"\163\145\154\146",4}; String *v4135 = &literal4135;
int64_t v4136 = same(v4049,v4135);
v4134 = v4136; }
if (v4134) {
int64_t v4137 = 7LL;
int64_t v4138 = 0LL;
Record5 v4139 = fn61(v4047,v4137,v4138);
arcRecord5(v4139,1);
arcRecord5(v4051,0);
v4051 = v4139;
arcRecord5(v4139,0);
List v4140 = v4051.f0;
int64_t v4141 = v4051.f1;
int64_t v4142 = 1LL;
int64_t v4143 = calc('-',v4141,v4142,1841);
if (v4143 < 0 || v4143 >= v4140.length) {fprintf(stderr,"line 1841: list range out of bounds%c",10); exit(1);}
Record4 v4144; memcpy(&v4144,v4140.store->items+v4143*sizeof v4144,sizeof v4144);
String * v4145 = v4144.f0;
static String literal4146 = {0,"\051",1}; String *v4146 = &literal4146;
int64_t v4147 = same(v4145,v4146);
if (v4147) {
static String literal4148 = {0,"\151\156\166\157\153\145",6}; String *v4148 = &literal4148;
Record5 v4149 = fn55(v4047,v4051,v4148);
arcRecord5(v4149,1);
ioCleanup(ioMark);
arcRecord5(v4149,0);
arc(v4110,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4149;
}
}
static String literal4150 = {0,"\163\164\141\164\145\155\145\156\164",9}; String *v4150 = &literal4150;
Record5 v4151 = fn53(v4047,v4150);
arcRecord5(v4151,1);
ioCleanup(ioMark);
arcRecord5(v4151,0);
arc(v4110,0);
arcRecord5(v4051,0);
arc(v4049,0);
arcRecord5(v4047,0);
return v4151;
}
static Record5 fn70(Record5 v4152,int64_t v4153) {
arcRecord5(v4152,1);
int64_t ioMark = ioSerial;
restart: ;
String * v4154 = fn51(v4152);
String * v4155 = v4154;
arc(v4155,1);
arc(v4154,0);
Record5 v4156 = fn52(v4152);
Record5 v4157 = v4156;
arcRecord5(v4157,1);
arcRecord5(v4156,0);
static String literal4158 = {0,"\127\110\101\124\040\111\106\040\124\110\111\123\040\111\123\040\101\040\104\122\105\101\115",23}; String *v4158 = &literal4158;
int64_t v4159 = same(v4155,v4158);
if (v4159) {
Record5 v4160 = fn68(v4157);
static String literal4161 = {0,"\142\157\144\171",4}; String *v4161 = &literal4161;
Record5 v4162 = fn73(v4160,v4161,v4153);
arcRecord5(v4162,1);
arcRecord5(v4157,0);
v4157 = v4162;
arcRecord5(v4162,0);
arcRecord5(v4160,0);
String * v4163 = fn51(v4157);
static String literal4164 = {0,"\111\040\107\125\105\123\123\040\116\117\124",11}; String *v4164 = &literal4164;
int64_t v4165 = same(v4163,v4164);
arc(v4163,0);
if (v4165) {
Record5 v4166 = v4157;
arcRecord5(v4166,1);
Record5 v4167 = fn52(v4157);
static String literal4168 = {0,"\142\157\144\171",4}; String *v4168 = &literal4168;
Record5 v4169 = fn73(v4167,v4168,v4153);
arcRecord5(v4169,1);
arcRecord5(v4157,0);
v4157 = v4169;
arcRecord5(v4169,0);
arcRecord5(v4167,0);
static String literal4170 = {0,"\157\164\150\145\162\167\151\163\145",9}; String *v4170 = &literal4170;
Record5 v4171 = fn55(v4166,v4157,v4170);
arcRecord5(v4171,1);
arcRecord5(v4157,0);
v4157 = v4171;
arcRecord5(v4171,0);
arcRecord5(v4166,0);
}
static String literal4172 = {0,"\142\162\141\156\143\150",6}; String *v4172 = &literal4172;
Record5 v4173 = fn55(v4152,v4157,v4172);
arcRecord5(v4173,1);
ioCleanup(ioMark);
arcRecord5(v4173,0);
arcRecord5(v4157,0);
arc(v4155,0);
arcRecord5(v4152,0);
return v4173;
}
static String literal4174 = {0,"\110\117\127\040\104\117\040\111\040\114\117\117\113",13}; String *v4174 = &literal4174;
int64_t v4175 = same(v4155,v4174);
if (v4175) {
Record5 v4176 = fn68(v4157);
static String literal4177 = {0,"\141\162\155\163",4}; String *v4177 = &literal4177;
Record5 v4178 = fn73(v4176,v4177,v4153);
static String literal4179 = {0,"\155\141\164\143\150",5}; String *v4179 = &literal4179;
Record5 v4180 = fn55(v4152,v4178,v4179);
arcRecord5(v4180,1);
ioCleanup(ioMark);
arcRecord5(v4180,0);
arcRecord5(v4178,0);
arcRecord5(v4176,0);
arcRecord5(v4157,0);
arc(v4155,0);
arcRecord5(v4152,0);
return v4180;
}
static String literal4181 = {0,"\110\105\040\110\101\104\040\124\117\040\123\120\114\111\124",15}; String *v4181 = &literal4181;
int64_t v4182 = same(v4155,v4181);
if (v4182) {
static String literal4183 = {0,"\142\151\156\144\151\156\147\163",8}; String *v4183 = &literal4183;
Record5 v4184 = fn73(v4157,v4183,v4153);
static String literal4185 = {0,"\160\141\162\141\154\154\145\154",8}; String *v4185 = &literal4185;
Record5 v4186 = fn55(v4152,v4184,v4185);
arcRecord5(v4186,1);
ioCleanup(ioMark);
arcRecord5(v4186,0);
arcRecord5(v4184,0);
arcRecord5(v4157,0);
arc(v4155,0);
arcRecord5(v4152,0);
return v4186;
}
static String literal4187 = {0,"\122\105\120\105\101\124",6}; String *v4187 = &literal4187;
int64_t v4188 = same(v4155,v4187);
if (v4188) {
String * v4189 = fn51(v4157);
static String literal4190 = {0,"\116\101\115\105",4}; String *v4190 = &literal4190;
int64_t v4191 = same(v4189,v4190);
int64_t v4192 = v4191; if (v4192) {
int64_t v4193 = 1LL;
String * v4194 = fn50(v4157,v4193);
static String literal4195 = {0,"\151\156",2}; String *v4195 = &literal4195;
int64_t v4196 = same(v4194,v4195);
int64_t v4197 = v4196; if (!v4197) {
int64_t v4198 = 1LL;
String * v4199 = fn50(v4157,v4198);
static String literal4200 = {0,"\054",1}; String *v4200 = &literal4200;
int64_t v4201 = same(v4199,v4200);
arc(v4199,0);
v4197 = v4201; }
arc(v4194,0);
v4192 = v4197; }
arc(v4189,0);
if (v4192) {
Record5 v4202 = fn56(v4157);
arcRecord5(v4202,1);
arcRecord5(v4157,0);
v4157 = v4202;
arcRecord5(v4202,0);
String * v4203 = fn51(v4157);
static String literal4204 = {0,"\054",1}; String *v4204 = &literal4204;
int64_t v4205 = same(v4203,v4204);
arc(v4203,0);
if (v4205) {
Record5 v4206 = fn52(v4157);
Record5 v4207 = fn56(v4206);
arcRecord5(v4207,1);
arcRecord5(v4157,0);
v4157 = v4207;
arcRecord5(v4207,0);
arcRecord5(v4206,0);
}
static String literal4208 = {0,"\151\156",2}; String *v4208 = &literal4208;
Record5 v4209 = fn54(v4157,v4208);
Record5 v4210 = fn68(v4209);
arcRecord5(v4210,1);
arcRecord5(v4157,0);
v4157 = v4210;
arcRecord5(v4210,0);
arcRecord5(v4209,0);
}
else {
String * v4211 = fn51(v4157);
static String literal4212 = {0,"\116\114",2}; String *v4212 = &literal4212;
int64_t v4213 = !same(v4211,v4212);
arc(v4211,0);
if (v4213) {
Record5 v4214 = fn68(v4157);
arcRecord5(v4214,1);
arcRecord5(v4157,0);
v4157 = v4214;
arcRecord5(v4214,0);
}
}
static String literal4215 = {0,"\142\157\144\171",4}; String *v4215 = &literal4215;
Record5 v4216 = fn73(v4157,v4215,v4153);
static String literal4217 = {0,"\154\157\157\160",4}; String *v4217 = &literal4217;
Record5 v4218 = fn55(v4152,v4216,v4217);
arcRecord5(v4218,1);
ioCleanup(ioMark);
arcRecord5(v4218,0);
arcRecord5(v4216,0);
arcRecord5(v4157,0);
arc(v4155,0);
arcRecord5(v4152,0);
return v4218;
}
Record5 v4219 = fn69(v4152);
static String literal4220 = {0,"\116\114",2}; String *v4220 = &literal4220;
Record5 v4221 = fn54(v4219,v4220);
arcRecord5(v4221,1);
ioCleanup(ioMark);
arcRecord5(v4221,0);
arcRecord5(v4219,0);
arcRecord5(v4157,0);
arc(v4155,0);
arcRecord5(v4152,0);
return v4221;
}
static Record5 fn71(Record5 v4222,String * v4223,int64_t v4224) {
arcRecord5(v4222,1);
arc(v4223,1);
int64_t ioMark = ioSerial;
restart: ;
Record5 v4225 = v4222;
arcRecord5(v4225,1);
static String literal4226 = {0,"\142\157\144\171",4}; String *v4226 = &literal4226;
int64_t v4227 = same(v4223,v4226);
if (v4227) {
Record5 v4228 = fn70(v4225,v4224);
arcRecord5(v4228,1);
ioCleanup(ioMark);
arcRecord5(v4228,0);
arcRecord5(v4225,0);
arc(v4223,0);
arcRecord5(v4222,0);
return v4228;
}
static String literal4229 = {0,"\142\151\156\144\151\156\147\163",8}; String *v4229 = &literal4229;
int64_t v4230 = same(v4223,v4229);
if (v4230) {
String * v4231 = fn51(v4225);
static String literal4232 = {0,"\123\124\101\131\040\110\105\122\105",9}; String *v4232 = &literal4232;
int64_t v4233 = !same(v4231,v4232);
int64_t v4234 = v4233; if (v4234) {
String * v4235 = fn51(v4225);
static String literal4236 = {0,"\114\111\121\125\111\104\040\115\105\124\101\114",12}; String *v4236 = &literal4236;
int64_t v4237 = !same(v4235,v4236);
arc(v4235,0);
v4234 = v4237; }
arc(v4231,0);
if (v4234) {
static String literal4238 = {0,"\142\151\156\144\151\156\147",7}; String *v4238 = &literal4238;
Record5 v4239 = fn53(v4225,v4238);
arcRecord5(v4239,1);
ioCleanup(ioMark);
arcRecord5(v4239,0);
arcRecord5(v4225,0);
arc(v4223,0);
arcRecord5(v4222,0);
return v4239;
}
Record5 v4240 = fn69(v4225);
static String literal4241 = {0,"\116\114",2}; String *v4241 = &literal4241;
Record5 v4242 = fn54(v4240,v4241);
arcRecord5(v4242,1);
ioCleanup(ioMark);
arcRecord5(v4242,0);
arcRecord5(v4240,0);
arcRecord5(v4225,0);
arc(v4223,0);
arcRecord5(v4222,0);
return v4242;
}
static String literal4243 = {0,"\155\145\164\150\157\144\163",7}; String *v4243 = &literal4243;
int64_t v4244 = same(v4223,v4243);
if (v4244) {
Record5 v4245 = fn67(v4225);
static String literal4246 = {0,"\155\145\164\150\157\144",6}; String *v4246 = &literal4246;
Record5 v4247 = fn55(v4222,v4245,v4246);
static String literal4248 = {0,"\116\114",2}; String *v4248 = &literal4248;
Record5 v4249 = fn54(v4247,v4248);
arcRecord5(v4249,1);
ioCleanup(ioMark);
arcRecord5(v4249,0);
arcRecord5(v4247,0);
arcRecord5(v4245,0);
arcRecord5(v4225,0);
arc(v4223,0);
arcRecord5(v4222,0);
return v4249;
}
static String literal4250 = {0,"\146\165\156\143\164\151\157\156\163",9}; String *v4250 = &literal4250;
int64_t v4251 = same(v4223,v4250);
if (v4251) {
Record5 v4252 = fn67(v4225);
static String literal4253 = {0,"\142\157\144\171",4}; String *v4253 = &literal4253;
Record5 v4254 = fn73(v4252,v4253,v4224);
arcRecord5(v4254,1);
arcRecord5(v4225,0);
v4225 = v4254;
arcRecord5(v4254,0);
arcRecord5(v4252,0);
static String literal4255 = {0,"\146\165\156\143\164\151\157\156",8}; String *v4255 = &literal4255;
Record5 v4256 = fn55(v4222,v4225,v4255);
arcRecord5(v4256,1);
ioCleanup(ioMark);
arcRecord5(v4256,0);
arcRecord5(v4225,0);
arc(v4223,0);
arcRecord5(v4222,0);
return v4256;
}
Record5 v4257 = fn56(v4225);
arcRecord5(v4257,1);
arcRecord5(v4225,0);
v4225 = v4257;
arcRecord5(v4257,0);
static String literal4258 = {0,"\146\151\145\154\144\163",6}; String *v4258 = &literal4258;
int64_t v4259 = same(v4223,v4258);
if (v4259) {
static String literal4260 = {0,"\072",1}; String *v4260 = &literal4260;
Record5 v4261 = fn54(v4225,v4260);
Record5 v4262 = fn63(v4261);
arcRecord5(v4262,1);
arcRecord5(v4225,0);
v4225 = v4262;
arcRecord5(v4262,0);
arcRecord5(v4261,0);
static String literal4263 = {0,"\146\151\145\154\144",5}; String *v4263 = &literal4263;
Record5 v4264 = fn55(v4222,v4225,v4263);
static String literal4265 = {0,"\116\114",2}; String *v4265 = &literal4265;
Record5 v4266 = fn54(v4264,v4265);
arcRecord5(v4266,1);
ioCleanup(ioMark);
arcRecord5(v4266,0);
arcRecord5(v4264,0);
arcRecord5(v4225,0);
arc(v4223,0);
arcRecord5(v4222,0);
return v4266;
}
static String literal4267 = {0,"\166\141\162\151\141\156\164\163",8}; String *v4267 = &literal4267;
int64_t v4268 = same(v4223,v4267);
if (v4268) {
String * v4269 = fn51(v4225);
static String literal4270 = {0,"\050",1}; String *v4270 = &literal4270;
int64_t v4271 = same(v4269,v4270);
arc(v4269,0);
if (v4271) {
int64_t v4272 = 0LL;
Record5 v4273 = fn66(v4225,v4272);
arcRecord5(v4273,1);
arcRecord5(v4225,0);
v4225 = v4273;
arcRecord5(v4273,0);
}
static String literal4274 = {0,"\166\141\162\151\141\156\164",7}; String *v4274 = &literal4274;
Record5 v4275 = fn55(v4222,v4225,v4274);
static String literal4276 = {0,"\116\114",2}; String *v4276 = &literal4276;
Record5 v4277 = fn54(v4275,v4276);
arcRecord5(v4277,1);
ioCleanup(ioMark);
arcRecord5(v4277,0);
arcRecord5(v4275,0);
arcRecord5(v4225,0);
arc(v4223,0);
arcRecord5(v4222,0);
return v4277;
}
String * v4278 = fn51(v4225);
static String literal4279 = {0,"\050",1}; String *v4279 = &literal4279;
int64_t v4280 = same(v4278,v4279);
arc(v4278,0);
if (v4280) {
Record5 v4281 = fn52(v4225);
int64_t v4282 = 0LL;
Record5 v4283 = fn65(v4281,v4282);
arcRecord5(v4283,1);
arcRecord5(v4225,0);
v4225 = v4283;
arcRecord5(v4283,0);
arcRecord5(v4281,0);
static String literal4284 = {0,"\051",1}; String *v4284 = &literal4284;
Record5 v4285 = fn54(v4225,v4284);
arcRecord5(v4285,1);
arcRecord5(v4225,0);
v4225 = v4285;
arcRecord5(v4285,0);
}
static String literal4286 = {0,"\142\157\144\171",4}; String *v4286 = &literal4286;
Record5 v4287 = fn73(v4225,v4286,v4224);
static String literal4288 = {0,"\141\162\155",3}; String *v4288 = &literal4288;
Record5 v4289 = fn55(v4222,v4287,v4288);
arcRecord5(v4289,1);
ioCleanup(ioMark);
arcRecord5(v4289,0);
arcRecord5(v4287,0);
arcRecord5(v4225,0);
arc(v4223,0);
arcRecord5(v4222,0);
return v4289;
}
static Record5 fn72(Record5 v4290) {
arcRecord5(v4290,1);
int64_t ioMark = ioSerial;
restart: ;
String * v4291 = v4290.f3;
static String literal4292 = {0,"",0}; String *v4292 = &literal4292;
int64_t v4293 = same(v4291,v4292);
int64_t v4294 = v4293; if (!v4294) {
int64_t v4295 = v4290.f4;
int64_t v4296 = 16LL;
int64_t v4297 = v4295 >= v4296;
v4294 = v4297; }
if (v4294) {
arcRecord5(v4290,1);
ioCleanup(ioMark);
arcRecord5(v4290,0);
return v4290;
}
List v4298 = v4290.f0;
int64_t v4299 = v4290.f1;
if (v4299 < 0 || v4299 >= v4298.length) {fprintf(stderr,"line 1901: list range out of bounds%c",10); exit(1);}
Record4 v4300; memcpy(&v4300,v4298.store->items+v4299*sizeof v4300,sizeof v4300);
int64_t v4301 = v4300.f1;
int64_t v4302 = v4301;
static String literal4303 = {0,"\145\170\160\145\143\164\145\144\040",9}; String *v4303 = &literal4303;
Part part4304 = view(v4303);
String * v4305 = v4290.f3;
Part part4306 = view(v4305);
static String literal4307 = {0,"\040\141\164\040\142\171\164\145\040",9}; String *v4307 = &literal4307;
Part part4308 = view(v4307);
char tmp4309[21]; Part part4309 = decimal(tmp4309,v4302);
static String literal4310 = {0,"\012",1}; String *v4310 = &literal4310;
Part part4311 = view(v4310);
Part parts4312[] = {part4304,part4306,part4308,part4309,part4311,}; String *v4312 = build_string(parts4312,5,1902,41,12194,12235);
String *v4313 = encode(v4312);
#ifdef SIGPIPE
void (*handler4314)(int) = signal(SIGPIPE,SIG_IGN);
#endif
OptIoError v4314 = ioStderr(v4313);
#ifdef SIGPIPE
if(!v4314.present && handler4314!=SIG_ERR) signal(SIGPIPE,handler4314);
#endif
(void)v4314;
arc(v4313,0);
arc(v4312,0);
int64_t v4315 = v4290.f4;
int64_t v4316 = 1LL;
int64_t v4317 = calc('+',v4315,v4316,1903);
int64_t v4318 = v4317;
int64_t v4319 = 16LL;
int64_t v4320 = v4318 == v4319;
if (v4320) {
int64_t v4321 = v4290.f5;
List v4322 = v4290.f0;
int64_t v4323 = v4290.f1;
int64_t v4324 = v4290.f2;
String * v4325 = v4290.f3;
Record5 v4326 = {v4322,v4323,v4324,v4325,v4318,v4321};
arcRecord5(v4326,1);
ioCleanup(ioMark);
arcRecord5(v4290,0);
return v4326;
}
int64_t v4327 = v4290.f5;
List v4328 = v4290.f0;
int64_t v4329 = v4290.f1;
int64_t v4330 = v4290.f2;
static String literal4331 = {0,"",0}; String *v4331 = &literal4331;
Record5 v4332 = {v4328,v4329,v4330,v4331,v4318,v4327};
Record5 v4333 = v4332;
arcRecord5(v4333,1);
String * v4334 = v4290.f3;
static String literal4335 = {0,"\111\116\104\105\116\124",6}; String *v4335 = &literal4335;
int64_t v4336 = same(v4334,v4335);
if (v4336) {
arcRecord5(v4333,1);
ioCleanup(ioMark);
arcRecord5(v4333,0);
arcRecord5(v4290,0);
return v4333;
}
for (;;) {
String * v4337 = fn51(v4333);
static String literal4338 = {0,"\105\117\106",3}; String *v4338 = &literal4338;
int64_t v4339 = !same(v4337,v4338);
int64_t v4340 = v4339; if (v4340) {
String * v4341 = fn51(v4333);
static String literal4342 = {0,"\104\105\104\105\116\124",6}; String *v4342 = &literal4342;
int64_t v4343 = !same(v4341,v4342);
arc(v4341,0);
v4340 = v4343; }
int64_t v4344 = v4340; if (v4344) {
String * v4345 = fn51(v4333);
static String literal4346 = {0,"\116\114",2}; String *v4346 = &literal4346;
int64_t v4347 = !same(v4345,v4346);
arc(v4345,0);
v4344 = v4347; }
int64_t v4348 = v4344; if (v4348) {
String * v4349 = fn51(v4333);
static String literal4350 = {0,"\111\116\104\105\116\124",6}; String *v4350 = &literal4350;
int64_t v4351 = !same(v4349,v4350);
arc(v4349,0);
v4348 = v4351; }
arc(v4337,0);
if (!v4348) break;
Record5 v4352 = fn52(v4333);
arcRecord5(v4352,1);
arcRecord5(v4333,0);
v4333 = v4352;
arcRecord5(v4352,0);
}
String * v4353 = fn51(v4333);
static String literal4354 = {0,"\116\114",2}; String *v4354 = &literal4354;
int64_t v4355 = same(v4353,v4354);
arc(v4353,0);
if (v4355) {
Record5 v4356 = fn52(v4333);
arcRecord5(v4356,1);
arcRecord5(v4333,0);
v4333 = v4356;
arcRecord5(v4356,0);
}
String * v4357 = fn51(v4333);
static String literal4358 = {0,"\111\116\104\105\116\124",6}; String *v4358 = &literal4358;
int64_t v4359 = same(v4357,v4358);
arc(v4357,0);
if (v4359) {
int64_t v4360 = 1LL;
int64_t v4361 = v4360;
Record5 v4362 = fn52(v4333);
arcRecord5(v4362,1);
arcRecord5(v4333,0);
v4333 = v4362;
arcRecord5(v4362,0);
for (;;) {
int64_t v4363 = 0LL;
int64_t v4364 = v4361 > v4363;
int64_t v4365 = v4364; if (v4365) {
String * v4366 = fn51(v4333);
static String literal4367 = {0,"\105\117\106",3}; String *v4367 = &literal4367;
int64_t v4368 = !same(v4366,v4367);
arc(v4366,0);
v4365 = v4368; }
if (!v4365) break;
String * v4369 = fn51(v4333);
static String literal4370 = {0,"\111\116\104\105\116\124",6}; String *v4370 = &literal4370;
int64_t v4371 = same(v4369,v4370);
arc(v4369,0);
if (v4371) {
int64_t v4372 = 1LL;
int64_t v4373 = calc('+',v4361,v4372,1920);
v4361 = v4373;
}
String * v4374 = fn51(v4333);
static String literal4375 = {0,"\104\105\104\105\116\124",6}; String *v4375 = &literal4375;
int64_t v4376 = same(v4374,v4375);
arc(v4374,0);
if (v4376) {
int64_t v4377 = 1LL;
int64_t v4378 = calc('-',v4361,v4377,1922);
v4361 = v4378;
}
Record5 v4379 = fn52(v4333);
arcRecord5(v4379,1);
arcRecord5(v4333,0);
v4333 = v4379;
arcRecord5(v4379,0);
}
}
arcRecord5(v4333,1);
ioCleanup(ioMark);
arcRecord5(v4333,0);
arcRecord5(v4290,0);
return v4333;
}
static Record5 fn73(Record5 v4380,String * v4381,int64_t v4382) {
arcRecord5(v4380,1);
arc(v4381,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v4383 = 128LL;
int64_t v4384 = v4382 >= v4383;
if (v4384) {
static String literal4385 = {0,"\163\150\141\154\154\157\167\145\162\040\142\154\157\143\153",15}; String *v4385 = &literal4385;
Record5 v4386 = fn53(v4380,v4385);
arcRecord5(v4386,1);
ioCleanup(ioMark);
arcRecord5(v4386,0);
arc(v4381,0);
arcRecord5(v4380,0);
return v4386;
}
static String literal4387 = {0,"\116\114",2}; String *v4387 = &literal4387;
Record5 v4388 = fn54(v4380,v4387);
static String literal4389 = {0,"\111\116\104\105\116\124",6}; String *v4389 = &literal4389;
Record5 v4390 = fn54(v4388,v4389);
Record5 v4391 = v4390;
arcRecord5(v4391,1);
arcRecord5(v4390,0);
arcRecord5(v4388,0);
for (;;) {
String * v4392 = v4391.f3;
static String literal4393 = {0,"",0}; String *v4393 = &literal4393;
int64_t v4394 = same(v4392,v4393);
int64_t v4395 = v4394; if (v4395) {
String * v4396 = fn51(v4391);
static String literal4397 = {0,"\104\105\104\105\116\124",6}; String *v4397 = &literal4397;
int64_t v4398 = !same(v4396,v4397);
arc(v4396,0);
v4395 = v4398; }
int64_t v4399 = v4395; if (v4399) {
String * v4400 = fn51(v4391);
static String literal4401 = {0,"\105\117\106",3}; String *v4401 = &literal4401;
int64_t v4402 = !same(v4400,v4401);
arc(v4400,0);
v4399 = v4402; }
if (!v4399) break;
int64_t v4403 = 1LL;
int64_t v4404 = calc('+',v4382,v4403,1931);
Record5 v4405 = fn71(v4391,v4381,v4404);
Record5 v4406 = fn72(v4405);
arcRecord5(v4406,1);
arcRecord5(v4391,0);
v4391 = v4406;
arcRecord5(v4406,0);
arcRecord5(v4405,0);
}
static String literal4407 = {0,"\104\105\104\105\116\124",6}; String *v4407 = &literal4407;
Record5 v4408 = fn54(v4391,v4407);
arcRecord5(v4408,1);
ioCleanup(ioMark);
arcRecord5(v4408,0);
arcRecord5(v4391,0);
arc(v4381,0);
arcRecord5(v4380,0);
return v4408;
}
static Record5 fn74(Record5 v4409) {
arcRecord5(v4409,1);
int64_t ioMark = ioSerial;
restart: ;
Record5 v4410 = fn52(v4409);
Record5 v4411 = v4410;
arcRecord5(v4411,1);
arcRecord5(v4410,0);
String * v4412 = fn51(v4409);
String * v4413 = v4412;
arc(v4413,1);
arc(v4412,0);
static String literal4414 = {0,"\111\124\047\123\040\123\110\117\127\124\111\115\105",13}; String *v4414 = &literal4414;
int64_t v4415 = same(v4413,v4414);
if (v4415) {
static String literal4416 = {0,"\142\157\144\171",4}; String *v4416 = &literal4416;
int64_t v4417 = 0LL;
Record5 v4418 = fn73(v4411,v4416,v4417);
static String literal4419 = {0,"\145\156\164\162\171",5}; String *v4419 = &literal4419;
Record5 v4420 = fn55(v4409,v4418,v4419);
arcRecord5(v4420,1);
ioCleanup(ioMark);
arcRecord5(v4420,0);
arcRecord5(v4418,0);
arc(v4413,0);
arcRecord5(v4411,0);
arcRecord5(v4409,0);
return v4420;
}
static String literal4421 = {0,"\103\117\115\105\040\117\126\105\122\040\101\116\104\040\106\111\116\104\040\117\125\124",22}; String *v4421 = &literal4421;
int64_t v4422 = same(v4413,v4421);
int64_t v4423 = v4422; if (!v4423) {
static String literal4424 = {0,"\114\105\124\047\123\040\113\111\103\113\040\123\117\115\105\040\111\103\105",19}; String *v4424 = &literal4424;
int64_t v4425 = same(v4413,v4424);
v4423 = v4425; }
if (v4423) {
static String literal4426 = {0,"\123\124\122\111\116\107",6}; String *v4426 = &literal4426;
Record5 v4427 = fn54(v4411,v4426);
static String literal4428 = {0,"\142\157\144\171",4}; String *v4428 = &literal4428;
int64_t v4429 = 0LL;
Record5 v4430 = fn73(v4427,v4428,v4429);
arcRecord5(v4430,1);
arcRecord5(v4411,0);
v4411 = v4430;
arcRecord5(v4430,0);
arcRecord5(v4427,0);
static String literal4431 = {0,"\103\117\115\105\040\117\126\105\122\040\101\116\104\040\106\111\116\104\040\117\125\124",22}; String *v4431 = &literal4431;
int64_t v4432 = same(v4413,v4431);
if (v4432) {
static String literal4433 = {0,"\164\145\163\164",4}; String *v4433 = &literal4433;
Record5 v4434 = fn55(v4409,v4411,v4433);
arcRecord5(v4434,1);
ioCleanup(ioMark);
arcRecord5(v4434,0);
arc(v4413,0);
arcRecord5(v4411,0);
arcRecord5(v4409,0);
return v4434;
}
static String literal4435 = {0,"\142\145\156\143\150\155\141\162\153",9}; String *v4435 = &literal4435;
Record5 v4436 = fn55(v4409,v4411,v4435);
arcRecord5(v4436,1);
ioCleanup(ioMark);
arcRecord5(v4436,0);
arc(v4413,0);
arcRecord5(v4411,0);
arcRecord5(v4409,0);
return v4436;
}
static String literal4437 = {0,"\131\117\125\040\101\122\105\040\112\117\110\116\040\103\117\116\116\117\122",19}; String *v4437 = &literal4437;
int64_t v4438 = same(v4413,v4437);
if (v4438) {
Record5 v4439 = fn62(v4411);
arcRecord5(v4439,1);
arcRecord5(v4411,0);
v4411 = v4439;
arcRecord5(v4439,0);
static String literal4440 = {0,"\146\157\162",3}; String *v4440 = &literal4440;
Record5 v4441 = fn54(v4411,v4440);
Record5 v4442 = fn62(v4441);
arcRecord5(v4442,1);
arcRecord5(v4411,0);
v4411 = v4442;
arcRecord5(v4442,0);
arcRecord5(v4441,0);
static String literal4443 = {0,"\146\165\156\143\164\151\157\156\163",9}; String *v4443 = &literal4443;
int64_t v4444 = 0LL;
Record5 v4445 = fn73(v4411,v4443,v4444);
static String literal4446 = {0,"\151\155\160\154\145\155\145\156\164\141\164\151\157\156",14}; String *v4446 = &literal4446;
Record5 v4447 = fn55(v4409,v4445,v4446);
arcRecord5(v4447,1);
ioCleanup(ioMark);
arcRecord5(v4447,0);
arcRecord5(v4445,0);
arc(v4413,0);
arcRecord5(v4411,0);
arcRecord5(v4409,0);
return v4447;
}
static String literal4448 = {0,"\124\125\122\116\040\111\124\040\117\116",10}; String *v4448 = &literal4448;
int64_t v4449 = !same(v4413,v4448);
if (v4449) {
arcRecord5(v4409,1);
arcRecord5(v4411,0);
v4411 = v4409;
}
String * v4450 = fn51(v4411);
String * v4451 = v4450;
arc(v4451,1);
arc(v4450,0);
static String literal4452 = {0,"\114\105\101\122\116\040\111\124\040\127\105\114\114",13}; String *v4452 = &literal4452;
int64_t v4453 = same(v4451,v4452);
int64_t v4454 = v4453; if (!v4454) {
static String literal4455 = {0,"\104\117\040\111\124",5}; String *v4455 = &literal4455;
int64_t v4456 = same(v4451,v4455);
v4454 = v4456; }
if (v4454) {
Record5 v4457 = fn67(v4411);
static String literal4458 = {0,"\142\157\144\171",4}; String *v4458 = &literal4458;
int64_t v4459 = 0LL;
Record5 v4460 = fn73(v4457,v4458,v4459);
arcRecord5(v4460,1);
arcRecord5(v4411,0);
v4411 = v4460;
arcRecord5(v4460,0);
arcRecord5(v4457,0);
static String literal4461 = {0,"\146\165\156\143\164\151\157\156",8}; String *v4461 = &literal4461;
Record5 v4462 = fn55(v4409,v4411,v4461);
arcRecord5(v4462,1);
ioCleanup(ioMark);
arcRecord5(v4462,0);
arc(v4451,0);
arc(v4413,0);
arcRecord5(v4411,0);
arcRecord5(v4409,0);
return v4462;
}
static String literal4463 = {0,"\112\125\104\107\115\105\116\124\040\104\101\131\040\111\123\040\111\116\105\126\111\124\101\102\114\105",26}; String *v4463 = &literal4463;
int64_t v4464 = same(v4451,v4463);
if (v4464) {
Record5 v4465 = fn52(v4411);
Record5 v4466 = fn56(v4465);
arcRecord5(v4466,1);
arcRecord5(v4411,0);
v4411 = v4466;
arcRecord5(v4466,0);
arcRecord5(v4465,0);
static String literal4467 = {0,"\075",1}; String *v4467 = &literal4467;
Record5 v4468 = fn54(v4411,v4467);
Record5 v4469 = fn68(v4468);
arcRecord5(v4469,1);
arcRecord5(v4411,0);
v4411 = v4469;
arcRecord5(v4469,0);
arcRecord5(v4468,0);
static String literal4470 = {0,"\143\157\156\163\164\141\156\164",8}; String *v4470 = &literal4470;
Record5 v4471 = fn55(v4409,v4411,v4470);
static String literal4472 = {0,"\116\114",2}; String *v4472 = &literal4472;
Record5 v4473 = fn54(v4471,v4472);
arcRecord5(v4473,1);
ioCleanup(ioMark);
arcRecord5(v4473,0);
arcRecord5(v4471,0);
arc(v4451,0);
arc(v4413,0);
arcRecord5(v4411,0);
arcRecord5(v4409,0);
return v4473;
}
static String literal4474 = {0,"\127\110\101\124\047\123\040\111\116\040\124\110\111\123",14}; String *v4474 = &literal4474;
int64_t v4475 = same(v4451,v4474);
if (v4475) {
Record5 v4476 = fn52(v4411);
Record5 v4477 = fn56(v4476);
static String literal4478 = {0,"\146\151\145\154\144\163",6}; String *v4478 = &literal4478;
int64_t v4479 = 0LL;
Record5 v4480 = fn73(v4477,v4478,v4479);
static String literal4481 = {0,"\162\145\143\157\162\144",6}; String *v4481 = &literal4481;
Record5 v4482 = fn55(v4409,v4480,v4481);
arcRecord5(v4482,1);
ioCleanup(ioMark);
arcRecord5(v4482,0);
arcRecord5(v4480,0);
arcRecord5(v4477,0);
arcRecord5(v4476,0);
arc(v4451,0);
arc(v4413,0);
arcRecord5(v4411,0);
arcRecord5(v4409,0);
return v4482;
}
static String literal4483 = {0,"\127\110\101\124\040\124\110\105\040\110\105\114\114\040\101\122\105\040\131\117\125",21}; String *v4483 = &literal4483;
int64_t v4484 = same(v4451,v4483);
if (v4484) {
Record5 v4485 = fn52(v4411);
Record5 v4486 = fn56(v4485);
static String literal4487 = {0,"\166\141\162\151\141\156\164\163",8}; String *v4487 = &literal4487;
int64_t v4488 = 0LL;
Record5 v4489 = fn73(v4486,v4487,v4488);
static String literal4490 = {0,"\145\156\165\155",4}; String *v4490 = &literal4490;
Record5 v4491 = fn55(v4409,v4489,v4490);
arcRecord5(v4491,1);
ioCleanup(ioMark);
arcRecord5(v4491,0);
arcRecord5(v4489,0);
arcRecord5(v4486,0);
arcRecord5(v4485,0);
arc(v4451,0);
arc(v4413,0);
arcRecord5(v4411,0);
arcRecord5(v4409,0);
return v4491;
}
static String literal4492 = {0,"\124\122\125\123\124\040\115\105",8}; String *v4492 = &literal4492;
int64_t v4493 = same(v4451,v4492);
if (v4493) {
Record5 v4494 = fn52(v4411);
Record5 v4495 = fn56(v4494);
static String literal4496 = {0,"\155\145\164\150\157\144\163",7}; String *v4496 = &literal4496;
int64_t v4497 = 0LL;
Record5 v4498 = fn73(v4495,v4496,v4497);
static String literal4499 = {0,"\151\156\164\145\162\146\141\143\145",9}; String *v4499 = &literal4499;
Record5 v4500 = fn55(v4409,v4498,v4499);
arcRecord5(v4500,1);
ioCleanup(ioMark);
arcRecord5(v4500,0);
arcRecord5(v4498,0);
arcRecord5(v4495,0);
arcRecord5(v4494,0);
arc(v4451,0);
arc(v4413,0);
arcRecord5(v4411,0);
arcRecord5(v4409,0);
return v4500;
}
static String literal4501 = {0,"\144\145\143\154\141\162\141\164\151\157\156",11}; String *v4501 = &literal4501;
Record5 v4502 = fn53(v4411,v4501);
arcRecord5(v4502,1);
ioCleanup(ioMark);
arcRecord5(v4502,0);
arc(v4451,0);
arc(v4413,0);
arcRecord5(v4411,0);
arcRecord5(v4409,0);
return v4502;
}
static int64_t fn75(List v4503,int64_t v4504) {
arcList(v4503,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v4505 = 0LL;
int64_t v4506 = 0LL;
static String literal4507 = {0,"",0}; String *v4507 = &literal4507;
int64_t v4508 = 0LL;
Record5 v4509 = {v4503,v4505,v4506,v4507,v4508,v4504};
Record5 v4510 = v4509;
arcRecord5(v4510,1);
for (;;) {
String * v4511 = fn51(v4510);
static String literal4512 = {0,"\111\040\110\101\126\105\040\104\105\124\101\111\114\105\104\040\106\111\114\105\123",21}; String *v4512 = &literal4512;
int64_t v4513 = same(v4511,v4512);
arc(v4511,0);
if (!v4513) break;
Record5 v4514 = v4510;
arcRecord5(v4514,1);
Record5 v4515 = fn52(v4510);
Record5 v4516 = fn62(v4515);
arcRecord5(v4516,1);
arcRecord5(v4510,0);
v4510 = v4516;
arcRecord5(v4516,0);
arcRecord5(v4515,0);
static String literal4517 = {0,"\151\155\160\157\162\164",6}; String *v4517 = &literal4517;
Record5 v4518 = fn55(v4514,v4510,v4517);
static String literal4519 = {0,"\116\114",2}; String *v4519 = &literal4519;
Record5 v4520 = fn54(v4518,v4519);
Record5 v4521 = fn72(v4520);
arcRecord5(v4521,1);
arcRecord5(v4510,0);
v4510 = v4521;
arcRecord5(v4521,0);
arcRecord5(v4520,0);
arcRecord5(v4518,0);
arcRecord5(v4514,0);
}
for (;;) {
String * v4522 = v4510.f3;
static String literal4523 = {0,"",0}; String *v4523 = &literal4523;
int64_t v4524 = same(v4522,v4523);
int64_t v4525 = v4524; if (v4525) {
String * v4526 = fn51(v4510);
static String literal4527 = {0,"\105\117\106",3}; String *v4527 = &literal4527;
int64_t v4528 = !same(v4526,v4527);
arc(v4526,0);
v4525 = v4528; }
if (!v4525) break;
Record5 v4529 = fn74(v4510);
Record5 v4530 = fn72(v4529);
arcRecord5(v4530,1);
arcRecord5(v4510,0);
v4510 = v4530;
arcRecord5(v4530,0);
arcRecord5(v4529,0);
String * v4531 = fn51(v4510);
static String literal4532 = {0,"\104\105\104\105\116\124",6}; String *v4532 = &literal4532;
int64_t v4533 = same(v4531,v4532);
arc(v4531,0);
if (v4533) {
Record5 v4534 = fn52(v4510);
static String literal4535 = {0,"\164\157\160\055\154\145\166\145\154\040\144\145\143\154\141\162\141\164\151\157\156",21}; String *v4535 = &literal4535;
Record5 v4536 = fn53(v4534,v4535);
Record5 v4537 = fn72(v4536);
arcRecord5(v4537,1);
arcRecord5(v4510,0);
v4510 = v4537;
arcRecord5(v4537,0);
arcRecord5(v4536,0);
arcRecord5(v4534,0);
}
}
int64_t v4538 = v4510.f4;
int64_t v4539 = 0LL;
int64_t v4540 = v4538 > v4539;
if (v4540) {
int64_t v4541 = 1LL;
ioCleanup(ioMark);
arcRecord5(v4510,0);
arcList(v4503,0);
return v4541;
}
int64_t v4542 = v4510.f1;
if (v4542 < 0 || v4542 >= v4503.length) {fprintf(stderr,"line 1979: list range out of bounds%c",10); exit(1);}
Record4 v4543; memcpy(&v4543,v4503.store->items+v4542*sizeof v4543,sizeof v4543);
int64_t v4544 = v4543.f2;
int64_t v4545 = v4544;
int64_t v4546 = v4510.f5;
if (v4546) {
int64_t v4547 = v4510.f2;
char tmp4548[21]; Part part4548 = decimal(tmp4548,v4547);
static String literal4549 = {0,"\040\155\157\144\165\154\145\040\060\040",10}; String *v4549 = &literal4549;
Part part4550 = view(v4549);
char tmp4551[21]; Part part4551 = decimal(tmp4551,v4545);
static String literal4552 = {0,"\040\060",2}; String *v4552 = &literal4552;
Part part4553 = view(v4552);
Part parts4554[] = {part4548,part4550,part4551,part4553,}; String *v4554 = build_string(parts4554,4,1981,26,16098,16127);
fwrite(v4554->bytes,1,v4554->length,stdout); putchar(10);
arc(v4554,0);
}
int64_t v4555 = 0LL;
ioCleanup(ioMark);
arcRecord5(v4510,0);
arcList(v4503,0);
return v4555;
}
static String * fn76(Record6 v4556,int64_t v4557) {
arcRecord6(v4556,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v4558 = 0LL;
int64_t v4559 = v4557 < v4558;
int64_t v4560 = v4559; if (!v4560) {
List v4561 = v4556.f3;
int64_t v4562 = v4561.length;
int64_t v4563 = v4557 >= v4562;
v4560 = v4563; }
if (v4560) {
static String literal4564 = {0,"",0}; String *v4564 = &literal4564;
arc(v4564,1);
ioCleanup(ioMark);
arcRecord6(v4556,0);
return v4564;
}
List v4565 = v4556.f3;
if (v4557 < 0 || v4557 >= v4565.length) {fprintf(stderr,"line 2005: list range out of bounds%c",10); exit(1);}
Record4 v4566; memcpy(&v4566,v4565.store->items+v4557*sizeof v4566,sizeof v4566);
String * v4567 = v4566.f0;
arc(v4567,1);
ioCleanup(ioMark);
arcRecord6(v4556,0);
return v4567;
}
static String * fn77(Record6 v4568,int64_t v4569) {
arcRecord6(v4568,1);
int64_t ioMark = ioSerial;
restart: ;
List v4570 = v4568.f3;
if (v4569 < 0 || v4569 >= v4570.length) {fprintf(stderr,"line 2008: list range out of bounds%c",10); exit(1);}
Record4 v4571; memcpy(&v4571,v4570.store->items+v4569*sizeof v4571,sizeof v4571);
Record4 v4572 = v4571;
arcRecord4(v4572,1);
String * v4573 = v4568.f2;
int64_t v4574 = v4572.f1;
int64_t v4575 = v4572.f2;
String *v4576 = slice(v4573,v4574,v4575,2009,2009,36,614,649);
OptString v4577 = decode(v4576);
OptString v4578 = v4577;
if (v4578.present) arc(v4578.value,1);
if (v4577.present) arc(v4577.value,0);
arc(v4576,0);
int64_t v4579 = v4578.present;
if (v4579) {
String * v4580 = v4578.value;
arc(v4580,1);
ioCleanup(ioMark);
if (v4578.present) arc(v4578.value,0);
arcRecord4(v4572,0);
arcRecord6(v4568,0);
return v4580;
}
static String literal4581 = {0,"",0}; String *v4581 = &literal4581;
arc(v4581,1);
ioCleanup(ioMark);
if (v4578.present) arc(v4578.value,0);
arcRecord4(v4572,0);
arcRecord6(v4568,0);
return v4581;
}
static String * fn78(Record6 v4582,int64_t v4583) {
arcRecord6(v4582,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v4584 = v4582.f4;
char tmp4585[21]; Part part4585 = decimal(tmp4585,v4584);
static String literal4586 = {0,"\072",1}; String *v4586 = &literal4586;
Part part4587 = view(v4586);
List v4588 = v4582.f3;
if (v4583 < 0 || v4583 >= v4588.length) {fprintf(stderr,"line 2015: list range out of bounds%c",10); exit(1);}
Record4 v4589; memcpy(&v4589,v4588.store->items+v4583*sizeof v4589,sizeof v4589);
int64_t v4590 = v4589.f1;
char tmp4591[21]; Part part4591 = decimal(tmp4591,v4590);
Part parts4592[] = {part4585,part4587,part4591,}; String *v4592 = build_string(parts4592,3,2015,18,808,839);
arc(v4592,1);
ioCleanup(ioMark);
arc(v4592,0);
arcRecord6(v4582,0);
return v4592;
}
static int64_t fn79(Record6 v4593,int64_t v4594,String * v4595) {
arcRecord6(v4593,1);
arc(v4595,1);
int64_t ioMark = ioSerial;
restart: ;
String * v4596 = v4593.f1;
Part part4597 = view(v4596);
static String literal4598 = {0,"\040\141\164\040\142\171\164\145\040",9}; String *v4598 = &literal4598;
Part part4599 = view(v4598);
List v4600 = v4593.f3;
if (v4594 < 0 || v4594 >= v4600.length) {fprintf(stderr,"line 2018: list range out of bounds%c",10); exit(1);}
Record4 v4601; memcpy(&v4601,v4600.store->items+v4594*sizeof v4601,sizeof v4601);
int64_t v4602 = v4601.f1;
char tmp4603[21]; Part part4603 = decimal(tmp4603,v4602);
static String literal4604 = {0,"\072\040",2}; String *v4604 = &literal4604;
Part part4605 = view(v4604);
Part part4606 = view(v4595);
static String literal4607 = {0,"\040",1}; String *v4607 = &literal4607;
Part part4608 = view(v4607);
String * v4609 = fn77(v4593,v4594);
Part part4610 = view(v4609);
static String literal4611 = {0,"\012",1}; String *v4611 = &literal4611;
Part part4612 = view(v4611);
Part parts4613[] = {part4597,part4599,part4603,part4605,part4606,part4608,part4610,part4612,}; String *v4613 = build_string(parts4613,8,2018,41,945,1010);
String *v4614 = encode(v4613);
#ifdef SIGPIPE
void (*handler4615)(int) = signal(SIGPIPE,SIG_IGN);
#endif
OptIoError v4615 = ioStderr(v4614);
#ifdef SIGPIPE
if(!v4615.present && handler4615!=SIG_ERR) signal(SIGPIPE,handler4615);
#endif
(void)v4615;
arc(v4614,0);
arc(v4613,0);
arc(v4609,0);
int64_t v4616 = 1LL;
ioCleanup(ioMark);
arc(v4595,0);
arcRecord6(v4593,0);
return v4616;
}
static int64_t fn80(Record6 v4617,int64_t v4618) {
arcRecord6(v4617,1);
int64_t ioMark = ioSerial;
restart: ;
int64_t v4619 = v4618;
for (;;) {
String * v4620 = fn76(v4617,v4619);
static String literal4621 = {0,"\116\114",2}; String *v4621 = &literal4621;
int64_t v4622 = !same(v4620,v4621);
int64_t v4623 = v4622; if (v4623) {
String * v4624 = fn76(v4617,v4619);
static String literal4625 = {0,"\105\117\106",3}; String *v4625 = &literal4625;
int64_t v4626 = !same(v4624,v4625);
arc(v4624,0);
v4623 = v4626; }
arc(v4620,0);
if (!v4623) break;
int64_t v4627 = 1LL;
int64_t v4628 = calc('+',v4619,v4627,2024);
v4619 = v4628;
}
ioCleanup(ioMark);
arcRecord6(v4617,0);
return v4619;
}
static String * fn81(Record6 v4629,int64_t v4630,int64_t v4631) {
arcRecord6(v4629,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal4632 = {0,"",0}; String *v4632 = &literal4632;
String * v4633 = v4632;
arc(v4633,1);
int64_t v4634 = v4630;
for (;;) {
int64_t v4635 = v4634 < v4631;
if (!v4635) break;
Part part4636 = view(v4633);
String * v4637 = fn77(v4629,v4634);
Part part4638 = view(v4637);
Part parts4639[] = {part4636,part4638,}; String *v4639 = build_string(parts4639,2,2031,18,1357,1381);
arc(v4639,1);
arc(v4633,0);
v4633 = v4639;
arc(v4639,0);
arc(v4637,0);
int64_t v4640 = 1LL;
int64_t v4641 = calc('+',v4634,v4640,2032);
v4634 = v4641;
}
arc(v4633,1);
ioCleanup(ioMark);
arc(v4633,0);
arcRecord6(v4629,0);
return v4633;
}
static String * fn82(String * v4642) {
arc(v4642,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal4643 = {0,"\114\105\101\122\116\040\111\124\040\127\105\114\114",13}; String *v4643 = &literal4643;
int64_t v4644 = same(v4642,v4643);
if (v4644) {
static String literal4645 = {0,"\146\165\156\143\164\151\157\156",8}; String *v4645 = &literal4645;
arc(v4645,1);
ioCleanup(ioMark);
arc(v4642,0);
return v4645;
}
static String literal4646 = {0,"\127\110\101\124\047\123\040\111\116\040\124\110\111\123",14}; String *v4646 = &literal4646;
int64_t v4647 = same(v4642,v4646);
if (v4647) {
static String literal4648 = {0,"\162\145\143\157\162\144",6}; String *v4648 = &literal4648;
arc(v4648,1);
ioCleanup(ioMark);
arc(v4642,0);
return v4648;
}
static String literal4649 = {0,"\127\110\101\124\040\124\110\105\040\110\105\114\114\040\101\122\105\040\131\117\125",21}; String *v4649 = &literal4649;
int64_t v4650 = same(v4642,v4649);
if (v4650) {
static String literal4651 = {0,"\145\156\165\155",4}; String *v4651 = &literal4651;
arc(v4651,1);
ioCleanup(ioMark);
arc(v4642,0);
return v4651;
}
static String literal4652 = {0,"\124\122\125\123\124\040\115\105",8}; String *v4652 = &literal4652;
int64_t v4653 = same(v4642,v4652);
if (v4653) {
static String literal4654 = {0,"\151\156\164\145\162\146\141\143\145",9}; String *v4654 = &literal4654;
arc(v4654,1);
ioCleanup(ioMark);
arc(v4642,0);
return v4654;
}
static String literal4655 = {0,"\111\040\110\101\126\105\040\104\105\124\101\111\114\105\104\040\106\111\114\105\123",21}; String *v4655 = &literal4655;
int64_t v4656 = same(v4642,v4655);
if (v4656) {
static String literal4657 = {0,"\151\155\160\157\162\164",6}; String *v4657 = &literal4657;
arc(v4657,1);
ioCleanup(ioMark);
arc(v4642,0);
return v4657;
}
static String literal4658 = {0,"\112\125\104\107\115\105\116\124\040\104\101\131\040\111\123\040\111\116\105\126\111\124\101\102\114\105",26}; String *v4658 = &literal4658;
int64_t v4659 = same(v4642,v4658);
if (v4659) {
static String literal4660 = {0,"\143\157\156\163\164\141\156\164",8}; String *v4660 = &literal4660;
arc(v4660,1);
ioCleanup(ioMark);
arc(v4642,0);
return v4660;
}
static String literal4661 = {0,"",0}; String *v4661 = &literal4661;
arc(v4661,1);
ioCleanup(ioMark);
arc(v4642,0);
return v4661;
}
static int64_t fn83(String * v4662,String * v4663) {
arc(v4662,1);
arc(v4663,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal4664 = {0,"\154\151\163\164",4}; String *v4664 = &literal4664;
int64_t v4665 = same(v4662,v4664);
int64_t v4666 = v4665; if (!v4666) {
static String literal4667 = {0,"\155\141\160",3}; String *v4667 = &literal4667;
int64_t v4668 = same(v4662,v4667);
v4666 = v4668; }
if (v4666) {
static String literal4669 = {0,"\056",1}; String *v4669 = &literal4669;
int64_t v4670 = same(v4663,v4669);
ioCleanup(ioMark);
arc(v4663,0);
arc(v4662,0);
return v4670;
}
static String literal4671 = {0,"\111\157\105\162\162\157\162",7}; String *v4671 = &literal4671;
int64_t v4672 = same(v4662,v4671);
if (v4672) {
int64_t v4673 = 1LL;
ioCleanup(ioMark);
arc(v4663,0);
arc(v4662,0);
return v4673;
}
static String literal4674 = {0,"\050",1}; String *v4674 = &literal4674;
int64_t v4675 = !same(v4663,v4674);
if (v4675) {
int64_t v4676 = 0LL;
ioCleanup(ioMark);
arc(v4663,0);
arc(v4662,0);
return v4676;
}
static String literal4677 = {0,"\151\157\101\162\147\165\155\145\156\164",10}; String *v4677 = &literal4677;
int64_t v4678 = same(v4662,v4677);
int64_t v4679 = v4678; if (!v4679) {
static String literal4680 = {0,"\151\157\122\145\141\144",6}; String *v4680 = &literal4680;
int64_t v4681 = same(v4662,v4680);
v4679 = v4681; }
int64_t v4682 = v4679; if (!v4682) {
static String literal4683 = {0,"\151\157\127\162\151\164\145",7}; String *v4683 = &literal4683;
int64_t v4684 = same(v4662,v4683);
v4682 = v4684; }
int64_t v4685 = v4682; if (!v4685) {
static String literal4686 = {0,"\151\157\123\164\144\157\165\164",8}; String *v4686 = &literal4686;
int64_t v4687 = same(v4662,v4686);
v4685 = v4687; }
int64_t v4688 = v4685; if (!v4688) {
static String literal4689 = {0,"\151\157\123\164\144\145\162\162",8}; String *v4689 = &literal4689;
int64_t v4690 = same(v4662,v4689);
v4688 = v4690; }
int64_t v4691 = v4688; if (!v4691) {
static String literal4692 = {0,"\151\157\123\164\141\164\165\163",8}; String *v4692 = &literal4692;
int64_t v4693 = same(v4662,v4692);
v4691 = v4693; }
int64_t v4694 = v4691; if (!v4694) {
static String literal4695 = {0,"\151\157\122\145\141\144\145\162",8}; String *v4695 = &literal4695;
int64_t v4696 = same(v4662,v4695);
v4694 = v4696; }
int64_t v4697 = v4694; if (!v4697) {
static String literal4698 = {0,"\151\157\127\162\151\164\145\162",8}; String *v4698 = &literal4698;
int64_t v4699 = same(v4662,v4698);
v4697 = v4699; }
int64_t v4700 = v4697; if (!v4700) {
static String literal4701 = {0,"\151\157\122\145\141\144\103\150\165\156\153",11}; String *v4701 = &literal4701;
int64_t v4702 = same(v4662,v4701);
v4700 = v4702; }
int64_t v4703 = v4700; if (!v4703) {
static String literal4704 = {0,"\151\157\127\162\151\164\145\103\150\165\156\153",12}; String *v4704 = &literal4704;
int64_t v4705 = same(v4662,v4704);
v4703 = v4705; }
int64_t v4706 = v4703; if (!v4706) {
static String literal4707 = {0,"\151\157\103\154\157\163\145",7}; String *v4707 = &literal4707;
int64_t v4708 = same(v4662,v4707);
v4706 = v4708; }
ioCleanup(ioMark);
arc(v4663,0);
arc(v4662,0);
return v4706;
}
static Results84 fn84(Record6 v4709,Map v4710) {
arcRecord6(v4709,1);
arcMap(v4710,1);
int64_t ioMark = ioSerial;
restart: ;
List v4711 = {0};
List v4712 = v4711;
arcList(v4712,1);
arcList(v4711,0);
Map v4713 = {0};
Map v4714 = v4713;
arcMap(v4714,1);
arcMap(v4713,0);
Map v4715 = {0};
Map v4716 = v4715;
arcMap(v4716,1);
arcMap(v4715,0);
Map v4717 = {0};
Map v4718 = v4717;
arcMap(v4718,1);
arcMap(v4717,0);
int64_t v4719 = 0LL;
int64_t v4720 = v4719;
static String literal4721 = {0,"",0}; String *v4721 = &literal4721;
String * v4722 = v4721;
arc(v4722,1);
List v4723 = {0};
List v4724 = v4723;
arcList(v4724,1);
arcList(v4723,0);
int64_t v4725 = 0LL;
int64_t v4726 = v4725;
for (;;) {
String * v4727 = fn76(v4709,v4726);
static String literal4728 = {0,"\105\117\106",3}; String *v4728 = &literal4728;
int64_t v4729 = !same(v4727,v4728);
arc(v4727,0);
if (!v4729) break;
String * v4730 = fn76(v4709,v4726);
static String literal4731 = {0,"\111\116\104\105\116\124",6}; String *v4731 = &literal4731;
int64_t v4732 = same(v4730,v4731);
arc(v4730,0);
if (v4732) {
int64_t v4733 = 1LL;
int64_t v4734 = calc('+',v4720,v4733,2071);
v4720 = v4734;
int64_t v4735 = 1LL;
int64_t v4736 = calc('+',v4726,v4735,2072);
v4726 = v4736;
continue;
}
String * v4737 = fn76(v4709,v4726);
static String literal4738 = {0,"\104\105\104\105\116\124",6}; String *v4738 = &literal4738;
int64_t v4739 = same(v4737,v4738);
arc(v4737,0);
if (v4739) {
int64_t v4740 = 1LL;
int64_t v4741 = calc('-',v4720,v4740,2075);
v4720 = v4741;
int64_t v4742 = 1LL;
int64_t v4743 = calc('+',v4726,v4742,2076);
v4726 = v4743;
for (;;) {
int64_t v4744 = v4724.length;
int64_t v4745 = 0LL;
int64_t v4746 = v4744 > v4745;
int64_t v4747 = v4746; if (v4747) {
int64_t v4748 = v4724.length;
int64_t v4749 = 1LL;
int64_t v4750 = calc('-',v4748,v4749,2077);
if (v4750 < 0 || v4750 >= v4724.length) {fprintf(stderr,"line 2077: list range out of bounds%c",10); exit(1);}
int64_t v4751; memcpy(&v4751,v4724.store->items+v4750*sizeof v4751,sizeof v4751);
int64_t v4752 = v4751 > v4720;
v4747 = v4752; }
if (!v4747) break;
int64_t v4753 = 0LL;
int64_t v4754 = v4724.length;
int64_t v4755 = 1LL;
int64_t v4756 = calc('-',v4754,v4755,2078);
if (v4753 < 0 || v4756 < v4753 || v4756 > v4724.length) {fprintf(stderr,"line 2078: list range out of bounds%c",10); exit(1);}
List v4757 = list_copy(v4724,v4753,v4756,v4756-v4753,sizeof(int64_t),0);
arcList(v4757,1);
arcList(v4724,0);
v4724 = v4757;
arcList(v4757,0);
}
for (;;) {
int64_t v4758 = v4712.length;
int64_t v4759 = 0LL;
int64_t v4760 = v4758 > v4759;
if (!v4760) break;
int64_t v4761 = v4712.length;
int64_t v4762 = 1LL;
int64_t v4763 = calc('-',v4761,v4762,2080);
if (v4763 < 0 || v4763 >= v4712.length) {fprintf(stderr,"line 2080: list range out of bounds%c",10); exit(1);}
Record8 v4764; memcpy(&v4764,v4712.store->items+v4763*sizeof v4764,sizeof v4764);
Record8 v4765 = v4764;
arcRecord8(v4765,1);
int64_t v4766 = v4765.f1;
int64_t v4767 = v4766 <= v4720;
if (v4767) {
arcRecord8(v4765,0);
goto exit4768;
}
int64_t v4769 = v4765.f2;
String * v4770 = fn78(v4709,v4769);
OptInt v4771 = {0}; v4771.present = map_get(v4716,v4770,&v4771.value);
int64_t v4772 = !v4771.present;
arc(v4770,0);
if (v4772) {
Results84 result4773;
arcMap(v4718,1);
result4773.r0 = v4718;
int64_t v4774 = v4765.f2;
static String literal4775 = {0,"\165\156\165\163\145\144\040\142\151\156\144\151\156\147",14}; String *v4775 = &literal4775;
int64_t v4776 = fn79(v4709,v4774,v4775);
ioCleanup(ioMark);
arcRecord8(v4765,0);
arcList(v4724,0);
arc(v4722,0);
arcMap(v4718,0);
arcMap(v4716,0);
arcMap(v4714,0);
arcList(v4712,0);
arcMap(v4710,0);
arcRecord6(v4709,0);
result4773.r1 = v4776;
return result4773;
}
String * v4777 = v4765.f0;
Map v4778 = map_delete(v4714,v4777);
arcMap(v4778,1);
arcMap(v4714,0);
v4714 = v4778;
arcMap(v4778,0);
int64_t v4779 = 0LL;
int64_t v4780 = v4712.length;
int64_t v4781 = 1LL;
int64_t v4782 = calc('-',v4780,v4781,2086);
if (v4779 < 0 || v4782 < v4779 || v4782 > v4712.length) {fprintf(stderr,"line 2086: list range out of bounds%c",10); exit(1);}
List v4783 = list_copy(v4712,v4779,v4782,v4782-v4779,sizeof(Record8),14);
arcList(v4783,1);
arcList(v4712,0);
v4712 = v4783;
arcList(v4783,0);
arcRecord8(v4765,0);
}
exit4768: ;
continue;
}
int64_t v4784 = fn80(v4709,v4726);
int64_t v4785 = v4784;
String * v4786 = fn76(v4709,v4726);
static String literal4787 = {0,"\124\125\122\116\040\111\124\040\117\116",10}; String *v4787 = &literal4787;
int64_t v4788 = same(v4786,v4787);
arc(v4786,0);
if (v4788) {
int64_t v4789 = 1LL;
int64_t v4790 = calc('+',v4726,v4789,2090);
v4726 = v4790;
}
String * v4791 = fn76(v4709,v4726);
static String literal4792 = {0,"\104\117\040\111\124",5}; String *v4792 = &literal4792;
int64_t v4793 = same(v4791,v4792);
arc(v4791,0);
if (v4793) {
int64_t v4794 = 1LL;
int64_t v4795 = calc('+',v4726,v4794,2092);
v4726 = v4795;
}
String * v4796 = fn76(v4709,v4726);
String * v4797 = v4796;
arc(v4797,1);
arc(v4796,0);
int64_t v4798 = 0LL;
int64_t v4799 = v4720 == v4798;
if (v4799) {
String * v4800 = fn82(v4797);
arc(v4800,1);
arc(v4722,0);
v4722 = v4800;
arc(v4800,0);
}
static String literal4801 = {0,"\111\040\110\101\126\105\040\104\105\124\101\111\114\105\104\040\106\111\114\105\123",21}; String *v4801 = &literal4801;
int64_t v4802 = same(v4797,v4801);
int64_t v4803 = v4802; if (!v4803) {
int64_t v4804 = 1LL;
int64_t v4805 = v4720 == v4804;
int64_t v4806 = v4805; if (v4806) {
static String literal4807 = {0,"\145\156\165\155",4}; String *v4807 = &literal4807;
int64_t v4808 = same(v4722,v4807);
v4806 = v4808; }
v4803 = v4806; }
if (v4803) {
int64_t v4809 = 1LL;
int64_t v4810 = calc('+',v4785,v4809,2097);
v4726 = v4810;
arc(v4797,0);
continue;
}
int64_t v4811 = v4724.length;
int64_t v4812 = 0LL;
int64_t v4813 = v4811 > v4812;
int64_t v4814 = v4813; if (v4814) {
int64_t v4815 = v4724.length;
int64_t v4816 = 1LL;
int64_t v4817 = calc('-',v4815,v4816,2099);
if (v4817 < 0 || v4817 >= v4724.length) {fprintf(stderr,"line 2099: list range out of bounds%c",10); exit(1);}
int64_t v4818; memcpy(&v4818,v4724.store->items+v4817*sizeof v4818,sizeof v4818);
int64_t v4819 = v4818 == v4720;
v4814 = v4819; }
int64_t v4820 = v4814;
static String literal4821 = {0,"\110\117\127\040\104\117\040\111\040\114\117\117\113",13}; String *v4821 = &literal4821;
int64_t v4822 = same(v4797,v4821);
if (v4822) {
int64_t v4824 = 1LL;
int64_t v4825 = calc('+',v4720,v4824,2101);
List v4823 = list_append(v4724,&v4825,sizeof v4825,0);
arcList(v4823,1);
arcList(v4724,0);
v4724 = v4823;
arcList(v4823,0);
}
static String literal4826 = {0,"\114\105\101\122\116\040\111\124\040\127\105\114\114",13}; String *v4826 = &literal4826;
int64_t v4827 = same(v4797,v4826);
int64_t v4828 = v4827;
static String literal4829 = {0,"\122\105\120\105\101\124",6}; String *v4829 = &literal4829;
int64_t v4830 = same(v4797,v4829);
int64_t v4831 = v4830; if (v4831) {
int64_t v4832 = 2LL;
int64_t v4833 = calc('+',v4726,v4832,2103);
String * v4834 = fn76(v4709,v4833);
static String literal4835 = {0,"\151\156",2}; String *v4835 = &literal4835;
int64_t v4836 = same(v4834,v4835);
int64_t v4837 = v4836; if (!v4837) {
int64_t v4838 = 2LL;
int64_t v4839 = calc('+',v4726,v4838,2103);
String * v4840 = fn76(v4709,v4839);
static String literal4841 = {0,"\054",1}; String *v4841 = &literal4841;
int64_t v4842 = same(v4840,v4841);
arc(v4840,0);
v4837 = v4842; }
arc(v4834,0);
v4831 = v4837; }
int64_t v4843 = v4831;
static String literal4844 = {0,"\123\124\101\131\040\110\105\122\105",9}; String *v4844 = &literal4844;
int64_t v4845 = same(v4797,v4844);
int64_t v4846 = v4845; if (!v4846) {
static String literal4847 = {0,"\114\111\121\125\111\104\040\115\105\124\101\114",12}; String *v4847 = &literal4847;
int64_t v4848 = same(v4797,v4847);
v4846 = v4848; }
int64_t v4849 = v4846;
List v4850 = {0};
List v4851 = v4850;
arcList(v4851,1);
arcList(v4850,0);
int64_t v4852 = v4726;
String * v4853 = fn82(v4797);
static String literal4854 = {0,"",0}; String *v4854 = &literal4854;
int64_t v4855 = !same(v4853,v4854);
arc(v4853,0);
if (v4855) {
int64_t v4856 = 2LL;
int64_t v4857 = calc('+',v4852,v4856,2108);
v4852 = v4857;
}
int64_t v4858 = v4820; if (!v4858) {
int64_t v4859 = 1LL;
int64_t v4860 = v4720 == v4859;
int64_t v4861 = v4860; if (v4861) {
static String literal4862 = {0,"\162\145\143\157\162\144",6}; String *v4862 = &literal4862;
int64_t v4863 = same(v4722,v4862);
v4861 = v4863; }
v4858 = v4861; }
if (v4858) {
int64_t v4864 = 1LL;
int64_t v4865 = calc('+',v4852,v4864,2110);
v4852 = v4865;
}
int64_t v4866 = v4828; if (!v4866) {
v4866 = v4843; }
int64_t v4867 = v4866; if (!v4867) {
v4867 = v4849; }
int64_t v4868 = v4867; if (!v4868) {
v4868 = v4820; }
int64_t v4869 = v4868;
for (;;) {
int64_t v4870 = v4852 < v4785;
if (!v4870) break;
String * v4871 = fn76(v4709,v4852);
String * v4872 = v4871;
arc(v4872,1);
arc(v4871,0);
int64_t v4873 = 1LL;
int64_t v4874 = calc('-',v4852,v4873,2114);
String * v4875 = fn76(v4709,v4874);
String * v4876 = v4875;
arc(v4876,1);
arc(v4875,0);
int64_t v4877 = 1LL;
int64_t v4878 = calc('+',v4852,v4877,2115);
String * v4879 = fn76(v4709,v4878);
String * v4880 = v4879;
arc(v4880,1);
arc(v4879,0);
static String literal4881 = {0,"\075",1}; String *v4881 = &literal4881;
int64_t v4882 = same(v4872,v4881);
int64_t v4883 = v4882; if (!v4883) {
static String literal4884 = {0,"\051",1}; String *v4884 = &literal4884;
int64_t v4885 = same(v4872,v4884);
v4883 = v4885; }
int64_t v4886 = v4883; if (!v4886) {
static String literal4887 = {0,"\151\156",2}; String *v4887 = &literal4887;
int64_t v4888 = same(v4872,v4887);
v4886 = v4888; }
if (v4886) {
int64_t v4889 = 0LL;
v4869 = v4889;
}
static String literal4890 = {0,"\116\101\115\105",4}; String *v4890 = &literal4890;
int64_t v4891 = same(v4872,v4890);
if (v4891) {
String * v4892 = fn77(v4709,v4852);
String * v4893 = v4892;
arc(v4893,1);
arc(v4892,0);
String * v4894 = fn78(v4709,v4852);
String * v4895 = v4894;
arc(v4895,1);
arc(v4894,0);
int64_t v4896 = v4869; if (v4896) {
static String literal4897 = {0,"\050",1}; String *v4897 = &literal4897;
int64_t v4898 = same(v4876,v4897);
int64_t v4899 = v4898; if (!v4899) {
static String literal4900 = {0,"\054",1}; String *v4900 = &literal4900;
int64_t v4901 = same(v4876,v4900);
v4899 = v4901; }
int64_t v4902 = v4899; if (!v4902) {
int64_t v4903 = 1LL;
int64_t v4904 = calc('+',v4726,v4903,2121);
int64_t v4905 = v4852 == v4904;
v4902 = v4905; }
v4896 = v4902; }
if (v4896) {
static String literal4906 = {0,"\154\157\143\141\154",5}; String *v4906 = &literal4906;
String * v4907 = v4906;
arc(v4907,1);
static String literal4908 = {0,"\151\156\146\145\162\162\145\144",8}; String *v4908 = &literal4908;
String * v4909 = v4908;
arc(v4909,1);
if (v4828) {
static String literal4910 = {0,"\160\141\162\141\155",5}; String *v4910 = &literal4910;
arc(v4910,1);
arc(v4907,0);
v4907 = v4910;
}
static String literal4911 = {0,"\072",1}; String *v4911 = &literal4911;
int64_t v4912 = same(v4880,v4911);
if (v4912) {
int64_t v4913 = 2LL;
int64_t v4914 = calc('+',v4852,v4913,2127);
int64_t v4915 = v4914;
for (;;) {
int64_t v4916 = v4915 < v4785;
int64_t v4917 = v4916; if (v4917) {
String * v4918 = fn76(v4709,v4915);
static String literal4919 = {0,"\054",1}; String *v4919 = &literal4919;
int64_t v4920 = !same(v4918,v4919);
arc(v4918,0);
v4917 = v4920; }
int64_t v4921 = v4917; if (v4921) {
String * v4922 = fn76(v4709,v4915);
static String literal4923 = {0,"\051",1}; String *v4923 = &literal4923;
int64_t v4924 = !same(v4922,v4923);
arc(v4922,0);
v4921 = v4924; }
int64_t v4925 = v4921; if (v4925) {
String * v4926 = fn76(v4709,v4915);
static String literal4927 = {0,"\075",1}; String *v4927 = &literal4927;
int64_t v4928 = !same(v4926,v4927);
arc(v4926,0);
v4925 = v4928; }
if (!v4925) break;
int64_t v4929 = 1LL;
int64_t v4930 = calc('+',v4915,v4929,2129);
v4915 = v4930;
}
int64_t v4931 = 2LL;
int64_t v4932 = calc('+',v4852,v4931,2130);
String * v4933 = fn81(v4709,v4932,v4915);
arc(v4933,1);
arc(v4909,0);
v4909 = v4933;
arc(v4933,0);
}
Part part4934 = view(v4907);
static String literal4935 = {0,"\040",1}; String *v4935 = &literal4935;
Part part4936 = view(v4935);
Part part4937 = view(v4895);
static String literal4938 = {0,"\040",1}; String *v4938 = &literal4938;
Part part4939 = view(v4938);
Part part4940 = view(v4893);
static String literal4941 = {0,"\040",1}; String *v4941 = &literal4941;
Part part4942 = view(v4941);
Part part4943 = view(v4909);
Part parts4944[] = {part4934,part4936,part4937,part4939,part4940,part4942,part4943,}; String *v4944 = build_string(parts4944,7,2131,38,6093,6128);
fwrite(v4944->bytes,1,v4944->length,stdout); putchar(10);
arc(v4944,0);
static String literal4945 = {0,"\151\156\164\145\162\146\141\143\145",9}; String *v4945 = &literal4945;
int64_t v4946 = !same(v4722,v4945);
if (v4946) {
int64_t v4947 = v4720;
int64_t v4948 = !v4849;
if (v4948) {
int64_t v4949 = 1LL;
int64_t v4950 = calc('+',v4947,v4949,2135);
v4947 = v4950;
}
Record8 v4952 = {v4893,v4947,v4852};
List v4951 = list_append(v4851,&v4952,sizeof v4952,14);
arcList(v4951,1);
arcList(v4851,0);
v4851 = v4951;
arcList(v4951,0);
}
arc(v4909,0);
arc(v4907,0);
}
else {
static String literal4953 = {0,"\056",1}; String *v4953 = &literal4953;
int64_t v4954 = !same(v4876,v4953);
int64_t v4955 = v4954; if (v4955) {
static String literal4956 = {0,"\075",1}; String *v4956 = &literal4956;
int64_t v4957 = same(v4880,v4956);
int64_t v4958 = v4957; if (v4958) {
int64_t v4959 = v4852 != v4726;
v4958 = v4959; }
int64_t v4960 = !v4958;
v4955 = v4960; }
if (v4955) {
OptInt v4961 = {0}; v4961.present = map_get(v4714,v4893,&v4961.value);
OptInt v4962 = v4961;
int64_t v4963 = v4962.present;
if (v4963) {
static String literal4964 = {0,"\162\145\146\040",4}; String *v4964 = &literal4964;
Part part4965 = view(v4964);
Part part4966 = view(v4895);
static String literal4967 = {0,"\040",1}; String *v4967 = &literal4967;
Part part4968 = view(v4967);
Part part4969 = view(v4893);
static String literal4970 = {0,"\040",1}; String *v4970 = &literal4970;
Part part4971 = view(v4970);
int64_t v4972 = v4962.value;
String * v4973 = fn78(v4709,v4972);
Part part4974 = view(v4973);
Part parts4975[] = {part4965,part4966,part4968,part4969,part4971,part4974,}; String *v4975 = build_string(parts4975,6,2141,46,6716,6752);
fwrite(v4975->bytes,1,v4975->length,stdout); putchar(10);
arc(v4975,0);
arc(v4973,0);
static String literal4976 = {0,"\075",1}; String *v4976 = &literal4976;
int64_t v4977 = !same(v4880,v4976);
if (v4977) {
int64_t v4978 = v4962.value;
String * v4979 = fn78(v4709,v4978);
int64_t v4980 = 1LL;
Map v4981 = map_put(v4716,v4979,&v4980,sizeof v4980,0);
arcMap(v4981,1);
arcMap(v4716,0);
v4716 = v4981;
arcMap(v4981,0);
arc(v4979,0);
}
}
else {
String * v4982 = v4709.f0;
Part part4983 = view(v4982);
static String literal4984 = {0,"\056",1}; String *v4984 = &literal4984;
Part part4985 = view(v4984);
Part part4986 = view(v4893);
Part parts4987[] = {part4983,part4985,part4986,}; String *v4987 = build_string(parts4987,3,2145,45,6975,6990);
String * v4988 = v4987;
arc(v4988,1);
arc(v4987,0);
OptRecord7 v4989 = {0}; v4989.present = map_get(v4710,v4988,&v4989.value);
OptRecord7 v4990 = v4989;
if (v4990.present) arcRecord7(v4990.value,1);
int64_t v4991 = !v4990.present;
if (v4991) {
int64_t v4992 = fn83(v4893,v4880);
int64_t v4993 = !v4992;
if (v4993) {
Results84 result4994;
arcMap(v4718,1);
result4994.r0 = v4718;
static String literal4995 = {0,"\165\156\153\156\157\167\156\040\156\141\155\145",12}; String *v4995 = &literal4995;
int64_t v4996 = fn79(v4709,v4852,v4995);
ioCleanup(ioMark);
if (v4990.present) arcRecord7(v4990.value,0);
arc(v4988,0);
arc(v4895,0);
arc(v4893,0);
arc(v4880,0);
arc(v4876,0);
arc(v4872,0);
arcList(v4851,0);
arc(v4797,0);
arcList(v4724,0);
arc(v4722,0);
arcMap(v4718,0);
arcMap(v4716,0);
arcMap(v4714,0);
arcList(v4712,0);
arcMap(v4710,0);
arcRecord6(v4709,0);
result4994.r1 = v4996;
return result4994;
}
}
else {
Record7 v4997 = v4990.value;
int64_t v4998 = v4997.f3;
int64_t v4999 = v4998; if (v4999) {
static String literal5000 = {0,"\050",1}; String *v5000 = &literal5000;
int64_t v5001 = !same(v4880,v5000);
v4999 = v5001; }
if (v4999) {
Results84 result5002;
arcMap(v4718,1);
result5002.r0 = v4718;
static String literal5003 = {0,"\145\170\160\145\143\164\145\144\040\143\141\154\154",13}; String *v5003 = &literal5003;
int64_t v5004 = fn79(v4709,v4852,v5003);
ioCleanup(ioMark);
if (v4990.present) arcRecord7(v4990.value,0);
arc(v4988,0);
arc(v4895,0);
arc(v4893,0);
arc(v4880,0);
arc(v4876,0);
arc(v4872,0);
arcList(v4851,0);
arc(v4797,0);
arcList(v4724,0);
arc(v4722,0);
arcMap(v4718,0);
arcMap(v4716,0);
arcMap(v4714,0);
arcList(v4712,0);
arcMap(v4710,0);
arcRecord6(v4709,0);
result5002.r1 = v5004;
return result5002;
}
static String literal5005 = {0,"\162\145\146\040",4}; String *v5005 = &literal5005;
Part part5006 = view(v5005);
Part part5007 = view(v4895);
static String literal5008 = {0,"\040",1}; String *v5008 = &literal5008;
Part part5009 = view(v5008);
Part part5010 = view(v4893);
static String literal5011 = {0,"\040",1}; String *v5011 = &literal5011;
Part part5012 = view(v5011);
Record7 v5013 = v4990.value;
String * v5014 = v5013.f0;
Part part5015 = view(v5014);
Part parts5016[] = {part5006,part5007,part5009,part5010,part5012,part5015,}; String *v5016 = build_string(parts5016,6,2153,50,7548,7581);
fwrite(v5016->bytes,1,v5016->length,stdout); putchar(10);
arc(v5016,0);
Record7 v5017 = v4990.value;
String * v5018 = v5017.f2;
static String literal5019 = {0,"",0}; String *v5019 = &literal5019;
int64_t v5020 = !same(v5018,v5019);
if (v5020) {
static String literal5021 = {0,"\056",1}; String *v5021 = &literal5021;
int64_t v5022 = !same(v4880,v5021);
int64_t v5023 = v5022; if (!v5023) {
int64_t v5024 = 2LL;
int64_t v5025 = calc('+',v4852,v5024,2155);
String * v5026 = fn76(v4709,v5025);
static String literal5027 = {0,"\116\101\115\105",4}; String *v5027 = &literal5027;
int64_t v5028 = !same(v5026,v5027);
arc(v5026,0);
v5023 = v5028; }
if (v5023) {
Results84 result5029;
arcMap(v4718,1);
result5029.r0 = v4718;
static String literal5030 = {0,"\145\170\160\145\143\164\145\144\040\161\165\141\154\151\146\151\145\144\040\156\141\155\145",23}; String *v5030 = &literal5030;
int64_t v5031 = fn79(v4709,v4852,v5030);
ioCleanup(ioMark);
if (v4990.present) arcRecord7(v4990.value,0);
arc(v4988,0);
arc(v4895,0);
arc(v4893,0);
arc(v4880,0);
arc(v4876,0);
arc(v4872,0);
arcList(v4851,0);
arc(v4797,0);
arcList(v4724,0);
arc(v4722,0);
arcMap(v4718,0);
arcMap(v4716,0);
arcMap(v4714,0);
arcList(v4712,0);
arcMap(v4710,0);
arcRecord6(v4709,0);
result5029.r1 = v5031;
return result5029;
}
int64_t v5032 = 1LL;
Map v5033 = map_put(v4718,v4988,&v5032,sizeof v5032,0);
arcMap(v5033,1);
arcMap(v4718,0);
v4718 = v5033;
arcMap(v5033,0);
int64_t v5034 = 2LL;
int64_t v5035 = calc('+',v4852,v5034,2158);
v4852 = v5035;
String * v5036 = fn77(v4709,v4852);
String * v5037 = v5036;
arc(v5037,1);
arc(v5036,0);
Record7 v5038 = v4990.value;
String * v5039 = v5038.f2;
Part part5040 = view(v5039);
static String literal5041 = {0,"\056",1}; String *v5041 = &literal5041;
Part part5042 = view(v5041);
Part part5043 = view(v5037);
Part parts5044[] = {part5040,part5042,part5043,}; String *v5044 = build_string(parts5044,3,2160,62,8112,8142);
OptRecord7 v5045 = {0}; v5045.present = map_get(v4710,v5044,&v5045.value);
OptRecord7 v5046 = v5045;
if (v5046.present) arcRecord7(v5046.value,1);
arc(v5044,0);
int64_t v5047 = !v5046.present;
if (v5047) {
Results84 result5048;
arcMap(v4718,1);
result5048.r0 = v4718;
static String literal5049 = {0,"\155\151\163\163\151\156\147\040\145\170\160\157\162\164",14}; String *v5049 = &literal5049;
int64_t v5050 = fn79(v4709,v4852,v5049);
ioCleanup(ioMark);
if (v5046.present) arcRecord7(v5046.value,0);
arc(v5037,0);
if (v4990.present) arcRecord7(v4990.value,0);
arc(v4988,0);
arc(v4895,0);
arc(v4893,0);
arc(v4880,0);
arc(v4876,0);
arc(v4872,0);
arcList(v4851,0);
arc(v4797,0);
arcList(v4724,0);
arc(v4722,0);
arcMap(v4718,0);
arcMap(v4716,0);
arcMap(v4714,0);
arcList(v4712,0);
arcMap(v4710,0);
arcRecord6(v4709,0);
result5048.r1 = v5050;
return result5048;
}
Record7 v5051 = v5046.value;
int64_t v5052 = v5051.f1;
int64_t v5053 = !v5052;
if (v5053) {
Results84 result5054;
arcMap(v4718,1);
result5054.r0 = v4718;
static String literal5055 = {0,"\160\162\151\166\141\164\145\040\156\141\155\145",12}; String *v5055 = &literal5055;
int64_t v5056 = fn79(v4709,v4852,v5055);
ioCleanup(ioMark);
if (v5046.present) arcRecord7(v5046.value,0);
arc(v5037,0);
if (v4990.present) arcRecord7(v4990.value,0);
arc(v4988,0);
arc(v4895,0);
arc(v4893,0);
arc(v4880,0);
arc(v4876,0);
arc(v4872,0);
arcList(v4851,0);
arc(v4797,0);
arcList(v4724,0);
arc(v4722,0);
arcMap(v4718,0);
arcMap(v4716,0);
arcMap(v4714,0);
arcList(v4712,0);
arcMap(v4710,0);
arcRecord6(v4709,0);
result5054.r1 = v5056;
return result5054;
}
Record7 v5057 = v5046.value;
int64_t v5058 = v5057.f3;
int64_t v5059 = v5058; if (v5059) {
int64_t v5060 = 1LL;
int64_t v5061 = calc('+',v4852,v5060,2165);
String * v5062 = fn76(v4709,v5061);
static String literal5063 = {0,"\050",1}; String *v5063 = &literal5063;
int64_t v5064 = !same(v5062,v5063);
arc(v5062,0);
v5059 = v5064; }
if (v5059) {
Results84 result5065;
arcMap(v4718,1);
result5065.r0 = v4718;
static String literal5066 = {0,"\145\170\160\145\143\164\145\144\040\143\141\154\154",13}; String *v5066 = &literal5066;
int64_t v5067 = fn79(v4709,v4852,v5066);
ioCleanup(ioMark);
if (v5046.present) arcRecord7(v5046.value,0);
arc(v5037,0);
if (v4990.present) arcRecord7(v4990.value,0);
arc(v4988,0);
arc(v4895,0);
arc(v4893,0);
arc(v4880,0);
arc(v4876,0);
arc(v4872,0);
arcList(v4851,0);
arc(v4797,0);
arcList(v4724,0);
arc(v4722,0);
arcMap(v4718,0);
arcMap(v4716,0);
arcMap(v4714,0);
arcList(v4712,0);
arcMap(v4710,0);
arcRecord6(v4709,0);
result5065.r1 = v5067;
return result5065;
}
static String literal5068 = {0,"\162\145\146\040",4}; String *v5068 = &literal5068;
Part part5069 = view(v5068);
String * v5070 = fn78(v4709,v4852);
Part part5071 = view(v5070);
static String literal5072 = {0,"\040",1}; String *v5072 = &literal5072;
Part part5073 = view(v5072);
Part part5074 = view(v5037);
static String literal5075 = {0,"\040",1}; String *v5075 = &literal5075;
Part part5076 = view(v5075);
Record7 v5077 = v5046.value;
String * v5078 = v5077.f0;
Part part5079 = view(v5078);
Part parts5080[] = {part5069,part5071,part5073,part5074,part5076,part5079,}; String *v5080 = build_string(parts5080,6,2167,54,8730,8781);
fwrite(v5080->bytes,1,v5080->length,stdout); putchar(10);
arc(v5080,0);
arc(v5070,0);
if (v5046.present) arcRecord7(v5046.value,0);
arc(v5037,0);
}
}
if (v4990.present) arcRecord7(v4990.value,0);
arc(v4988,0);
}
}
}
arc(v4895,0);
arc(v4893,0);
}
int64_t v5081 = 1LL;
int64_t v5082 = calc('+',v4852,v5081,2168);
v4852 = v5082;
arc(v4880,0);
arc(v4876,0);
arc(v4872,0);
}
List v5083 = v4851;
arcList(v5083,1);
for (int64_t v5084=0; v5084<v5083.length; ++v5084) {
Record8 v5085; memcpy(&v5085,v5083.store->items+v5084*sizeof v5085,sizeof v5085);
arcRecord8(v5085,1);
String * v5086 = v5085.f0;
OptInt v5087 = {0}; v5087.present = map_get(v4714,v5086,&v5087.value);
int64_t v5088 = v5087.present;
int64_t v5089 = v5088; if (!v5089) {
String * v5090 = v4709.f0;
Part part5091 = view(v5090);
static String literal5092 = {0,"\056",1}; String *v5092 = &literal5092;
Part part5093 = view(v5092);
String * v5094 = v5085.f0;
Part part5095 = view(v5094);
Part parts5096[] = {part5091,part5093,part5095,}; String *v5096 = build_string(parts5096,3,2170,76,8904,8924);
OptRecord7 v5097 = {0}; v5097.present = map_get(v4710,v5096,&v5097.value);
int64_t v5098 = v5097.present;
arc(v5096,0);
v5089 = v5098; }
if (v5089) {
Results84 result5099;
arcMap(v4718,1);
result5099.r0 = v4718;
int64_t v5100 = v5085.f2;
static String literal5101 = {0,"\144\165\160\154\151\143\141\164\145\040\142\151\156\144\151\156\147",17}; String *v5101 = &literal5101;
int64_t v5102 = fn79(v4709,v5100,v5101);
ioCleanup(ioMark);
arcRecord8(v5085,0);
arcList(v5083,0);
arcList(v4851,0);
arc(v4797,0);
arcList(v4724,0);
arc(v4722,0);
arcMap(v4718,0);
arcMap(v4716,0);
arcMap(v4714,0);
arcList(v4712,0);
arcMap(v4710,0);
arcRecord6(v4709,0);
result5099.r1 = v5102;
return result5099;
}
List v5103 = list_append(v4712,&v5085,sizeof v5085,14);
arcList(v5103,1);
arcList(v4712,0);
v4712 = v5103;
arcList(v5103,0);
String * v5104 = v5085.f0;
int64_t v5105 = v5085.f2;
Map v5106 = map_put(v4714,v5104,&v5105,sizeof v5105,0);
arcMap(v5106,1);
arcMap(v4714,0);
v4714 = v5106;
arcMap(v5106,0);
arcRecord8(v5085,0);
}
arcList(v5083,0);
int64_t v5107 = 1LL;
int64_t v5108 = calc('+',v4785,v5107,2174);
v4726 = v5108;
arcList(v4851,0);
arc(v4797,0);
}
Results84 result5109;
arcMap(v4718,1);
result5109.r0 = v4718;
int64_t v5110 = 0LL;
ioCleanup(ioMark);
arcList(v4724,0);
arc(v4722,0);
arcMap(v4718,0);
arcMap(v4716,0);
arcMap(v4714,0);
arcList(v4712,0);
arcMap(v4710,0);
arcRecord6(v4709,0);
result5109.r1 = v5110;
return result5109;
}
static int64_t fn85(List v5111) {
arcList(v5111,1);
int64_t ioMark = ioSerial;
restart: ;
Map v5112 = {0};
Map v5113 = v5112;
arcMap(v5113,1);
arcMap(v5112,0);
Map v5114 = {0};
Map v5115 = v5114;
arcMap(v5115,1);
arcMap(v5114,0);
List v5116 = v5111;
arcList(v5116,1);
for (int64_t v5117=0; v5117<v5116.length; ++v5117) {
Record6 v5118; memcpy(&v5118,v5116.store->items+v5117*sizeof v5118,sizeof v5118);
arcRecord6(v5118,1);
static String literal5119 = {0,"\146\151\154\145\040",5}; String *v5119 = &literal5119;
Part part5120 = view(v5119);
int64_t v5121 = v5118.f4;
char tmp5122[21]; Part part5122 = decimal(tmp5122,v5121);
static String literal5123 = {0,"\040",1}; String *v5123 = &literal5123;
Part part5124 = view(v5123);
String * v5125 = v5118.f0;
Part part5126 = view(v5125);
static String literal5127 = {0,"\040",1}; String *v5127 = &literal5127;
Part part5128 = view(v5127);
String * v5129 = v5118.f1;
Part part5130 = view(v5129);
Part parts5131[] = {part5120,part5122,part5124,part5126,part5128,part5130,}; String *v5131 = build_string(parts5131,6,2182,26,9410,9445);
fwrite(v5131->bytes,1,v5131->length,stdout); putchar(10);
arc(v5131,0);
int64_t v5132 = 0LL;
int64_t v5133 = v5132;
List v5134 = v5118.f3;
List v5135 = v5134;
arcList(v5135,1);
for (int64_t v5136=0; v5136<v5135.length; ++v5136) {
Record4 v5137; memcpy(&v5137,v5135.store->items+v5136*sizeof v5137,sizeof v5137);
arcRecord4(v5137,1);
String * v5138 = v5137.f0;
String * v5139 = v5138;
arc(v5139,1);
static String literal5140 = {0,"\111\116\104\105\116\124",6}; String *v5140 = &literal5140;
int64_t v5141 = same(v5139,v5140);
if (v5141) {
int64_t v5142 = 1LL;
int64_t v5143 = calc('+',v5133,v5142,2187);
v5133 = v5143;
}
static String literal5144 = {0,"\104\105\104\105\116\124",6}; String *v5144 = &literal5144;
int64_t v5145 = same(v5139,v5144);
if (v5145) {
int64_t v5146 = 1LL;
int64_t v5147 = calc('-',v5133,v5146,2189);
v5133 = v5147;
}
String * v5148 = fn82(v5139);
String * v5149 = v5148;
arc(v5149,1);
arc(v5148,0);
int64_t v5150 = 0LL;
int64_t v5151 = v5133 != v5150;
int64_t v5152 = v5151; if (!v5152) {
static String literal5153 = {0,"",0}; String *v5153 = &literal5153;
int64_t v5154 = same(v5149,v5153);
v5152 = v5154; }
if (v5152) {
arc(v5149,0);
arc(v5139,0);
arcRecord4(v5137,0);
continue;
}
int64_t v5155 = 1LL;
int64_t v5156 = calc('-',v5136,v5155,2193);
String * v5157 = fn76(v5118,v5156);
static String literal5158 = {0,"\104\117\040\111\124",5}; String *v5158 = &literal5158;
int64_t v5159 = same(v5157,v5158);
int64_t v5160 = v5159;
arc(v5157,0);
int64_t v5161 = 1LL;
int64_t v5162 = calc('-',v5136,v5161,2194);
String * v5163 = fn76(v5118,v5162);
static String literal5164 = {0,"\124\125\122\116\040\111\124\040\117\116",10}; String *v5164 = &literal5164;
int64_t v5165 = same(v5163,v5164);
int64_t v5166 = v5165; if (!v5166) {
int64_t v5167 = v5160; if (v5167) {
int64_t v5168 = 2LL;
int64_t v5169 = calc('-',v5136,v5168,2194);
String * v5170 = fn76(v5118,v5169);
static String literal5171 = {0,"\124\125\122\116\040\111\124\040\117\116",10}; String *v5171 = &literal5171;
int64_t v5172 = same(v5170,v5171);
arc(v5170,0);
v5167 = v5172; }
v5166 = v5167; }
int64_t v5173 = v5166;
arc(v5163,0);
int64_t v5174 = 1LL;
int64_t v5175 = calc('+',v5136,v5174,2195);
int64_t v5176 = v5175;
static String literal5177 = {0,"",0}; String *v5177 = &literal5177;
String * v5178 = v5177;
arc(v5178,1);
String * v5179 = v5149;
arc(v5179,1);
static String literal5180 = {0,"\151\155\160\157\162\164",6}; String *v5180 = &literal5180;
int64_t v5181 = same(v5149,v5180);
if (v5181) {
String * v5182 = fn77(v5118,v5176);
arc(v5182,1);
arc(v5178,0);
v5178 = v5182;
arc(v5182,0);
for (;;) {
int64_t v5183 = 1LL;
int64_t v5184 = calc('+',v5176,v5183,2200);
String * v5185 = fn76(v5118,v5184);
static String literal5186 = {0,"\056",1}; String *v5186 = &literal5186;
int64_t v5187 = same(v5185,v5186);
arc(v5185,0);
if (!v5187) break;
int64_t v5188 = 2LL;
int64_t v5189 = calc('+',v5176,v5188,2201);
v5176 = v5189;
Part part5190 = view(v5178);
static String literal5191 = {0,"\057",1}; String *v5191 = &literal5191;
Part part5192 = view(v5191);
String * v5193 = fn77(v5118,v5176);
Part part5194 = view(v5193);
Part parts5195[] = {part5190,part5192,part5194,}; String *v5195 = build_string(parts5195,3,2202,30,10348,10373);
arc(v5195,1);
arc(v5178,0);
v5178 = v5195;
arc(v5195,0);
arc(v5193,0);
}
arc(v5178,1);
arc(v5179,0);
v5179 = v5178;
}
static String literal5196 = {0,"\146\165\156\143\164\151\157\156",8}; String *v5196 = &literal5196;
int64_t v5197 = same(v5149,v5196);
if (v5197) {
int64_t v5198 = 1LL;
int64_t v5199 = calc('+',v5176,v5198,2205);
int64_t v5200 = fn80(v5118,v5176);
String * v5201 = fn81(v5118,v5199,v5200);
arc(v5201,1);
arc(v5179,0);
v5179 = v5201;
arc(v5201,0);
if (v5160) {
static String literal5202 = {0,"\145\146\146\145\143\164",6}; String *v5202 = &literal5202;
Part part5203 = view(v5202);
Part part5204 = view(v5179);
Part parts5205[] = {part5203,part5204,}; String *v5205 = build_string(parts5205,2,2207,32,10607,10625);
arc(v5205,1);
arc(v5179,0);
v5179 = v5205;
arc(v5205,0);
}
}
String * v5206 = fn77(v5118,v5176);
String * v5207 = v5206;
arc(v5207,1);
arc(v5206,0);
String * v5208 = v5118.f0;
Part part5209 = view(v5208);
static String literal5210 = {0,"\056",1}; String *v5210 = &literal5210;
Part part5211 = view(v5210);
Part part5212 = view(v5207);
Part parts5213[] = {part5209,part5211,part5212,}; String *v5213 = build_string(parts5213,3,2209,29,10693,10708);
String * v5214 = v5213;
arc(v5214,1);
arc(v5213,0);
String * v5215 = fn78(v5118,v5176);
String * v5216 = v5215;
arc(v5216,1);
arc(v5215,0);
OptRecord7 v5217 = {0}; v5217.present = map_get(v5113,v5214,&v5217.value);
int64_t v5218 = v5217.present;
if (v5218) {
static String literal5219 = {0,"\144\165\160\154\151\143\141\164\145\040\144\145\146\151\156\151\164\151\157\156",20}; String *v5219 = &literal5219;
int64_t v5220 = fn79(v5118,v5176,v5219);
ioCleanup(ioMark);
arc(v5216,0);
arc(v5214,0);
arc(v5207,0);
arc(v5179,0);
arc(v5178,0);
arc(v5149,0);
arc(v5139,0);
arcRecord4(v5137,0);
arcList(v5135,0);
arcRecord6(v5118,0);
arcList(v5116,0);
arcMap(v5115,0);
arcMap(v5113,0);
arcList(v5111,0);
return v5220;
}
static String literal5221 = {0,"\146\165\156\143\164\151\157\156",8}; String *v5221 = &literal5221;
int64_t v5222 = same(v5149,v5221);
Record7 v5223 = {v5216,v5173,v5178,v5222};
Map v5224 = map_put(v5113,v5214,&v5223,sizeof v5223,13);
arcMap(v5224,1);
arcMap(v5113,0);
v5113 = v5224;
arcMap(v5224,0);
static String literal5225 = {0,"\151\155\160\157\162\164",6}; String *v5225 = &literal5225;
int64_t v5226 = same(v5149,v5225);
if (v5226) {
Map v5227 = map_put(v5115,v5214,&v5216,sizeof v5216,2);
arcMap(v5227,1);
arcMap(v5115,0);
v5115 = v5227;
arcMap(v5227,0);
}
Part part5228 = view(v5149);
static String literal5229 = {0,"\040",1}; String *v5229 = &literal5229;
Part part5230 = view(v5229);
Part part5231 = view(v5216);
static String literal5232 = {0,"\040",1}; String *v5232 = &literal5232;
Part part5233 = view(v5232);
Part part5234 = view(v5207);
static String literal5235 = {0,"\040",1}; String *v5235 = &literal5235;
Part part5236 = view(v5235);
Part part5237 = view(v5179);
Part parts5238[] = {part5228,part5230,part5231,part5233,part5234,part5236,part5237,}; String *v5238 = build_string(parts5238,7,2216,30,11160,11195);
fwrite(v5238->bytes,1,v5238->length,stdout); putchar(10);
arc(v5238,0);
arc(v5216,0);
arc(v5214,0);
arc(v5207,0);
arc(v5179,0);
arc(v5178,0);
arc(v5149,0);
arc(v5139,0);
arcRecord4(v5137,0);
}
arcList(v5135,0);
arcRecord6(v5118,0);
}
arcList(v5116,0);
List v5239 = v5111;
arcList(v5239,1);
for (int64_t v5240=0; v5240<v5239.length; ++v5240) {
Record6 v5241; memcpy(&v5241,v5239.store->items+v5240*sizeof v5241,sizeof v5241);
arcRecord6(v5241,1);
Results84 v5242 = fn84(v5241,v5113);
Map v5243 = v5242.r0;
int64_t v5244 = v5242.r1;
int64_t v5245 = 0LL;
int64_t v5246 = v5244 != v5245;
if (v5246) {
ioCleanup(ioMark);
arcMap(v5243,0);
arcRecord6(v5241,0);
arcList(v5239,0);
arcMap(v5115,0);
arcMap(v5113,0);
arcList(v5111,0);
return v5244;
}
Map v5247 = v5243;
arcMap(v5247,1);
for (int64_t v5248=0; v5248<v5247.length; ++v5248) {
String *v5249 = v5247.store->keys[v5248];
arc(v5249,1);
int64_t v5250; memcpy(&v5250,v5247.store->items+v5248*sizeof v5250,sizeof v5250);
(void)v5250;
Map v5251 = map_delete(v5115,v5249);
arcMap(v5251,1);
arcMap(v5115,0);
v5115 = v5251;
arcMap(v5251,0);
arc(v5249,0);
}
arcMap(v5247,0);
arcMap(v5243,0);
arcRecord6(v5241,0);
}
arcList(v5239,0);
Map v5252 = v5115;
arcMap(v5252,1);
for (int64_t v5253=0; v5253<v5252.length; ++v5253) {
String *v5254 = v5252.store->keys[v5253];
arc(v5254,1);
String * v5255; memcpy(&v5255,v5252.store->items+v5253*sizeof v5255,sizeof v5255);
arc(v5255,1);
static String literal5256 = {0,"\165\156\165\163\145\144\040\151\155\160\157\162\164\040",14}; String *v5256 = &literal5256;
Part part5257 = view(v5256);
Part part5258 = view(v5254);
static String literal5259 = {0,"\040\141\164\040",4}; String *v5259 = &literal5259;
Part part5260 = view(v5259);
Part part5261 = view(v5255);
static String literal5262 = {0,"\012",1}; String *v5262 = &literal5262;
Part part5263 = view(v5262);
Part parts5264[] = {part5257,part5258,part5260,part5261,part5263,}; String *v5264 = build_string(parts5264,5,2225,45,11536,11568);
String *v5265 = encode(v5264);
#ifdef SIGPIPE
void (*handler5266)(int) = signal(SIGPIPE,SIG_IGN);
#endif
OptIoError v5266 = ioStderr(v5265);
#ifdef SIGPIPE
if(!v5266.present && handler5266!=SIG_ERR) signal(SIGPIPE,handler5266);
#endif
(void)v5266;
arc(v5265,0);
arc(v5264,0);
int64_t v5267 = 1LL;
ioCleanup(ioMark);
arc(v5255,0);
arc(v5254,0);
arcMap(v5252,0);
arcMap(v5115,0);
arcMap(v5113,0);
arcList(v5111,0);
return v5267;
}
arcMap(v5252,0);
int64_t v5268 = 0LL;
ioCleanup(ioMark);
arcMap(v5115,0);
arcMap(v5113,0);
arcList(v5111,0);
return v5268;
}
static Record9 fn86(String * v5269,String * v5270,String * v5271,String * v5272) {
arc(v5269,1);
arc(v5270,1);
arc(v5271,1);
arc(v5272,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal5273 = {0,"",0}; String *v5273 = &literal5273;
int64_t v5274 = -1LL;
int64_t v5275 = -1LL;
Record9 v5276 = {v5269,v5270,v5271,v5272,v5274,v5275,v5273};
arcRecord9(v5276,1);
ioCleanup(ioMark);
arc(v5272,0);
arc(v5271,0);
arc(v5270,0);
arc(v5269,0);
return v5276;
}
static Record9 fn87(String * v5277,int64_t v5278,int64_t v5279) {
arc(v5277,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal5280 = {0,"",0}; String *v5280 = &literal5280;
static String literal5281 = {0,"",0}; String *v5281 = &literal5281;
static String literal5282 = {0,"",0}; String *v5282 = &literal5282;
static String literal5283 = {0,"",0}; String *v5283 = &literal5283;
Record9 v5284 = {v5277,v5280,v5281,v5282,v5278,v5279,v5283};
arcRecord9(v5284,1);
ioCleanup(ioMark);
arc(v5277,0);
return v5284;
}
static Record9 fn88(int64_t v5285) {
int64_t ioMark = ioSerial;
restart: ;
static String literal5286 = {0,"\142\154\157\143\153",5}; String *v5286 = &literal5286;
Record9 v5287 = fn87(v5286,v5285,v5285);
arcRecord9(v5287,1);
ioCleanup(ioMark);
arcRecord9(v5287,0);
return v5287;
}
static int64_t fn89(String * v5288) {
arc(v5288,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal5289 = {0,"\040\163\164\162\151\156\147",7}; String *v5289 = &literal5289;
int64_t v5290 = same(v5288,v5289);
int64_t v5291 = v5290; if (!v5291) {
static String literal5292 = {0,"\040\142\171\164\145\163",6}; String *v5292 = &literal5292;
int64_t v5293 = same(v5288,v5292);
v5291 = v5293; }
ioCleanup(ioMark);
arc(v5288,0);
return v5291;
}
static String * fn90(String * v5294,String * v5295) {
arc(v5294,1);
arc(v5295,1);
int64_t ioMark = ioSerial;
restart: ;
String *v5296 = encode(v5294);
String * v5297 = v5296;
arc(v5297,1);
arc(v5296,0);
int64_t v5298 = byte_length(v5297);
int64_t v5299 = v5298;
String *v5300 = encode(v5295);
int64_t v5301 = byte_length(v5300);
int64_t v5302 = calc('-',v5299,v5301,2253);
int64_t v5303 = v5302;
arc(v5300,0);
int64_t v5304 = 0LL;
int64_t v5305 = v5303 >= v5304;
int64_t v5306 = v5305; if (v5306) {
String *v5307 = slice(v5297,v5303,v5299,2254,2254,43,989,1019);
String *v5308 = encode(v5295);
int64_t v5309 = same(v5307,v5308);
arc(v5308,0);
arc(v5307,0);
v5306 = v5309; }
if (v5306) {
int64_t v5310 = 0LL;
String *v5311 = slice(v5297,v5310,v5303,2255,2255,42,1085,1112);
OptString v5312 = decode(v5311);
OptString v5313 = v5312;
if (v5313.present) arc(v5313.value,1);
if (v5312.present) arc(v5312.value,0);
arc(v5311,0);
int64_t v5314 = v5313.present;
if (v5314) {
String * v5315 = v5313.value;
arc(v5315,1);
ioCleanup(ioMark);
if (v5313.present) arc(v5313.value,0);
arc(v5297,0);
arc(v5295,0);
arc(v5294,0);
return v5315;
}
if (v5313.present) arc(v5313.value,0);
}
static String literal5316 = {0,"\041",1}; String *v5316 = &literal5316;
arc(v5316,1);
ioCleanup(ioMark);
arc(v5297,0);
arc(v5295,0);
arc(v5294,0);
return v5316;
}
static int64_t fn91(String * v5317) {
arc(v5317,1);
int64_t ioMark = ioSerial;
restart: ;
static String literal5318 = {0,"\040\151\156\164",4}; String *v5318 = &literal5318;
int64_t v5319 = same(v5317,v5318);
int64_t v5320 = v5319; if (!v5320) {
static String literal5321 = {0,"\040\146\154\157\141\164",6}; String *v5321 = &literal5321;
int64_t v5322 = same(v5317,v5321);
v5320 = v5322; }
int64_t v5323 = v5320; if (!v5323) {
static String literal5324 = {0,"\040\142\157\157\154",5}; String *v5324 = &literal5324;
int64_t v5325 = same(v5317,v5324);
v5323 = v5325; }
int64_t v5326 = v5323; if (!v5326) {
int64_t v5327 = fn89(v5317);
v5326 = v5327; }
ioCleanup(ioMark);
arc(v5317,0);
return v5326;
}
static int64_t fn92(Record9 v5328,String * v5329) {
arcRecord9(v5328,1);
arc(v5329,1);
int64_t ioMark = ioSerial;
restart: ;
String * v5330 = v5328.f0;
String * v5331 = v5330;
arc(v5331,1);
String * v5332 = v5328.f2;
String * v5333 = v5332;
arc(v5333,1);
String * v5334 = v5328.f3;
String * v5335 = v5334;
arc(v5335,1);
String * v5336 = v5328.f1;
String * v5337 = v5336;
arc(v5337,1);
static String literal5338 = {0,"\142\154\157\143\153",5}; String *v5338 = &literal5338;
int64_t v5339 = same(v5331,v5338);
int64_t v5340 = v5339; if (!v5340) {
static String literal5341 = {0,"\142\162\141\156\143\150",6}; String *v5341 = &literal5341;
int64_t v5342 = same(v5331,v5341);
v5340 = v5342; }
int64_t v5343 = v5340; if (!v5343) {
static String literal5344 = {0,"\152\165\155\160",4}; String *v5344 = &literal5344;
int64_t v5345 = same(v5331,v5344);
v5343 = v5345; }
if (v5343) {
static String literal5346 = {0,"",0}; String *v5346 = &literal5346;
int64_t v5347 = same(v5333,v5346);
int64_t v5348 = v5347; if (v5348) {
static String literal5349 = {0,"",0}; String *v5349 = &literal5349;
int64_t v5350 = same(v5335,v5349);
v5348 = v5350; }
int64_t v5351 = v5348; if (v5351) {
int64_t v5352 = v5328.f4;
int64_t v5353 = 0LL;
int64_t v5354 = v5352 >= v5353;
v5351 = v5354; }
int64_t v5355 = v5351; if (v5355) {
int64_t v5356 = v5328.f5;
int64_t v5357 = 0LL;
int64_t v5358 = v5356 >= v5357;
v5355 = v5358; }
int64_t v5359 = v5355; if (v5359) {
static String literal5360 = {0,"\142\162\141\156\143\150",6}; String *v5360 = &literal5360;
int64_t v5361 = same(v5331,v5360);
int64_t v5362 = v5361; if (!v5362) {
int64_t v5363 = v5328.f4;
int64_t v5364 = v5328.f5;
int64_t v5365 = v5363 == v5364;
v5362 = v5365; }
v5359 = v5362; }
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5359;
}
int64_t v5366 = v5328.f4;
int64_t v5367 = -1LL;
int64_t v5368 = v5366 != v5367;
int64_t v5369 = v5368; if (!v5369) {
int64_t v5370 = v5328.f5;
int64_t v5371 = -1LL;
int64_t v5372 = v5370 != v5371;
v5369 = v5372; }
if (v5369) {
int64_t v5373 = 0LL;
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5373;
}
static String literal5374 = {0,"\162\145\164\165\162\156",6}; String *v5374 = &literal5374;
int64_t v5375 = same(v5331,v5374);
if (v5375) {
static String literal5376 = {0,"",0}; String *v5376 = &literal5376;
int64_t v5377 = same(v5333,v5376);
int64_t v5378 = v5377; if (v5378) {
static String literal5379 = {0,"",0}; String *v5379 = &literal5379;
int64_t v5380 = same(v5335,v5379);
v5378 = v5380; }
int64_t v5381 = v5378; if (v5381) {
static String literal5382 = {0,"",0}; String *v5382 = &literal5382;
int64_t v5383 = same(v5329,v5382);
int64_t v5384 = v5383; if (v5384) {
static String literal5385 = {0,"\166\157\151\144",4}; String *v5385 = &literal5385;
int64_t v5386 = same(v5337,v5385);
v5384 = v5386; }
int64_t v5387 = v5384; if (!v5387) {
int64_t v5388 = fn91(v5329);
int64_t v5389 = v5388; if (v5389) {
static String literal5390 = {0,"\040",1}; String *v5390 = &literal5390;
Part part5391 = view(v5390);
Part part5392 = view(v5337);
Part parts5393[] = {part5391,part5392,}; String *v5393 = build_string(parts5393,2,2273,111,1937,1947);
int64_t v5394 = same(v5329,v5393);
arc(v5393,0);
v5389 = v5394; }
v5387 = v5389; }
v5381 = v5387; }
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5381;
}
static String literal5395 = {0,"\164\141\151\154",4}; String *v5395 = &literal5395;
int64_t v5396 = same(v5331,v5395);
if (v5396) {
static String literal5397 = {0,"",0}; String *v5397 = &literal5397;
int64_t v5398 = same(v5333,v5397);
int64_t v5399 = v5398; if (v5399) {
static String literal5400 = {0,"",0}; String *v5400 = &literal5400;
int64_t v5401 = same(v5335,v5400);
v5399 = v5401; }
int64_t v5402 = v5399; if (v5402) {
static String literal5403 = {0,"",0}; String *v5403 = &literal5403;
int64_t v5404 = !same(v5337,v5403);
v5402 = v5404; }
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5402;
}
static String literal5405 = {0,"\165\156\141\162\171",5}; String *v5405 = &literal5405;
int64_t v5406 = same(v5331,v5405);
if (v5406) {
int64_t v5407 = same(v5333,v5335);
int64_t v5408 = v5407; if (v5408) {
static String literal5409 = {0,"\041",1}; String *v5409 = &literal5409;
int64_t v5410 = same(v5337,v5409);
int64_t v5411 = v5410; if (v5411) {
static String literal5412 = {0,"\040\142\157\157\154",5}; String *v5412 = &literal5412;
int64_t v5413 = same(v5333,v5412);
v5411 = v5413; }
int64_t v5414 = v5411; if (!v5414) {
static String literal5415 = {0,"\055",1}; String *v5415 = &literal5415;
int64_t v5416 = same(v5337,v5415);
int64_t v5417 = v5416; if (v5417) {
static String literal5418 = {0,"\040\151\156\164",4}; String *v5418 = &literal5418;
int64_t v5419 = same(v5333,v5418);
int64_t v5420 = v5419; if (!v5420) {
static String literal5421 = {0,"\040\146\154\157\141\164",6}; String *v5421 = &literal5421;
int64_t v5422 = same(v5333,v5421);
v5420 = v5422; }
v5417 = v5420; }
v5414 = v5417; }
v5408 = v5414; }
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5408;
}
static String literal5423 = {0,"\142\151\156\141\162\171",6}; String *v5423 = &literal5423;
int64_t v5424 = same(v5331,v5423);
if (v5424) {
static String literal5425 = {0,"\053",1}; String *v5425 = &literal5425;
int64_t v5426 = same(v5337,v5425);
int64_t v5427 = v5426; if (!v5427) {
static String literal5428 = {0,"\055",1}; String *v5428 = &literal5428;
int64_t v5429 = same(v5337,v5428);
v5427 = v5429; }
int64_t v5430 = v5427; if (!v5430) {
static String literal5431 = {0,"\052",1}; String *v5431 = &literal5431;
int64_t v5432 = same(v5337,v5431);
v5430 = v5432; }
int64_t v5433 = v5430; if (!v5433) {
static String literal5434 = {0,"\057",1}; String *v5434 = &literal5434;
int64_t v5435 = same(v5337,v5434);
v5433 = v5435; }
int64_t v5436 = v5433; if (!v5436) {
static String literal5437 = {0,"\045",1}; String *v5437 = &literal5437;
int64_t v5438 = same(v5337,v5437);
v5436 = v5438; }
if (v5436) {
Part part5439 = view(v5335);
Part part5440 = view(v5335);
Part parts5441[] = {part5439,part5440,}; String *v5441 = build_string(parts5441,2,2280,31,2386,2394);
int64_t v5442 = same(v5333,v5441);
int64_t v5443 = v5442; if (v5443) {
static String literal5444 = {0,"\040\151\156\164",4}; String *v5444 = &literal5444;
int64_t v5445 = same(v5335,v5444);
int64_t v5446 = v5445; if (!v5446) {
static String literal5447 = {0,"\040\146\154\157\141\164",6}; String *v5447 = &literal5447;
int64_t v5448 = same(v5335,v5447);
v5446 = v5448; }
v5443 = v5446; }
ioCleanup(ioMark);
arc(v5441,0);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5443;
}
static String literal5449 = {0,"\075\075",2}; String *v5449 = &literal5449;
int64_t v5450 = !same(v5337,v5449);
int64_t v5451 = v5450; if (v5451) {
static String literal5452 = {0,"\041\075",2}; String *v5452 = &literal5452;
int64_t v5453 = !same(v5337,v5452);
v5451 = v5453; }
int64_t v5454 = v5451; if (v5454) {
static String literal5455 = {0,"\074",1}; String *v5455 = &literal5455;
int64_t v5456 = !same(v5337,v5455);
v5454 = v5456; }
int64_t v5457 = v5454; if (v5457) {
static String literal5458 = {0,"\076",1}; String *v5458 = &literal5458;
int64_t v5459 = !same(v5337,v5458);
v5457 = v5459; }
int64_t v5460 = v5457; if (v5460) {
static String literal5461 = {0,"\074\075",2}; String *v5461 = &literal5461;
int64_t v5462 = !same(v5337,v5461);
v5460 = v5462; }
int64_t v5463 = v5460; if (v5463) {
static String literal5464 = {0,"\076\075",2}; String *v5464 = &literal5464;
int64_t v5465 = !same(v5337,v5464);
v5463 = v5465; }
if (v5463) {
int64_t v5466 = 0LL;
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5466;
}
static String literal5467 = {0,"\040\142\157\157\154",5}; String *v5467 = &literal5467;
int64_t v5468 = same(v5335,v5467);
int64_t v5469 = v5468; if (v5469) {
static String literal5470 = {0,"\040\151\156\164\040\151\156\164",8}; String *v5470 = &literal5470;
int64_t v5471 = same(v5333,v5470);
int64_t v5472 = v5471; if (!v5472) {
static String literal5473 = {0,"\040\146\154\157\141\164\040\146\154\157\141\164",12}; String *v5473 = &literal5473;
int64_t v5474 = same(v5333,v5473);
v5472 = v5474; }
int64_t v5475 = v5472; if (!v5475) {
static String literal5476 = {0,"\040\142\157\157\154\040\142\157\157\154",10}; String *v5476 = &literal5476;
int64_t v5477 = same(v5333,v5476);
v5475 = v5477; }
int64_t v5478 = v5475; if (!v5478) {
static String literal5479 = {0,"\040\163\164\162\151\156\147\040\163\164\162\151\156\147",14}; String *v5479 = &literal5479;
int64_t v5480 = same(v5333,v5479);
v5478 = v5480; }
int64_t v5481 = v5478; if (!v5481) {
static String literal5482 = {0,"\040\142\171\164\145\163\040\142\171\164\145\163",12}; String *v5482 = &literal5482;
int64_t v5483 = same(v5333,v5482);
v5481 = v5483; }
v5469 = v5481; }
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5469;
}
static String literal5484 = {0,"\143\141\154\154",4}; String *v5484 = &literal5484;
int64_t v5485 = same(v5331,v5484);
if (v5485) {
static String literal5486 = {0,"",0}; String *v5486 = &literal5486;
int64_t v5487 = !same(v5337,v5486);
int64_t v5488 = v5487; if (v5488) {
static String literal5489 = {0,"",0}; String *v5489 = &literal5489;
int64_t v5490 = same(v5335,v5489);
int64_t v5491 = v5490; if (!v5491) {
int64_t v5492 = fn91(v5335);
v5491 = v5492; }
v5488 = v5491; }
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5488;
}
static String literal5493 = {0,"\160\141\162\141\155",5}; String *v5493 = &literal5493;
int64_t v5494 = same(v5331,v5493);
int64_t v5495 = v5494; if (!v5495) {
static String literal5496 = {0,"\142\151\156\144",4}; String *v5496 = &literal5496;
int64_t v5497 = same(v5331,v5496);
v5495 = v5497; }
int64_t v5498 = v5495; if (!v5498) {
static String literal5499 = {0,"\154\157\141\144",4}; String *v5499 = &literal5499;
int64_t v5500 = same(v5331,v5499);
v5498 = v5500; }
int64_t v5501 = v5498; if (!v5501) {
static String literal5502 = {0,"\162\145\164\141\151\156",6}; String *v5502 = &literal5502;
int64_t v5503 = same(v5331,v5502);
v5501 = v5503; }
int64_t v5504 = v5501; if (!v5504) {
static String literal5505 = {0,"\143\157\156\163\164",5}; String *v5505 = &literal5505;
int64_t v5506 = same(v5331,v5505);
v5504 = v5506; }
if (v5504) {
static String literal5507 = {0,"",0}; String *v5507 = &literal5507;
int64_t v5508 = same(v5333,v5507);
int64_t v5509 = v5508; if (v5509) {
int64_t v5510 = fn91(v5335);
v5509 = v5510; }
int64_t v5511 = v5509; if (v5511) {
static String literal5512 = {0,"",0}; String *v5512 = &literal5512;
int64_t v5513 = !same(v5337,v5512);
v5511 = v5513; }
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5511;
}
static String literal5514 = {0,"\162\145\154\145\141\163\145\055\157\154\144",11}; String *v5514 = &literal5514;
int64_t v5515 = same(v5331,v5514);
if (v5515) {
int64_t v5516 = fn89(v5333);
int64_t v5517 = v5516; if (v5517) {
static String literal5518 = {0,"",0}; String *v5518 = &literal5518;
int64_t v5519 = same(v5335,v5518);
v5517 = v5519; }
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5517;
}
int64_t v5520 = fn91(v5333);
int64_t v5521 = v5520; if (v5521) {
static String literal5522 = {0,"",0}; String *v5522 = &literal5522;
int64_t v5523 = same(v5335,v5522);
v5521 = v5523; }
ioCleanup(ioMark);
arc(v5337,0);
arc(v5335,0);
arc(v5333,0);
arc(v5331,0);
arc(v5329,0);
arcRecord9(v5328,0);
return v5521;
}
static int64_t fn93(List v5524,String * v5525,String * v5526) {
arcList(v5524,1);
arc(v5525,1);
arc(v5526,1);
int64_t ioMark = ioSerial;
restart: ;
Map v5527 = {0};
static String literal5528 = {0,"\060",1}; String *v5528 = &literal5528;
static String literal5529 = {0,"",0}; String *v5529 = &literal5529;
Map v5530 = map_put(v5527,v5528,&v5529,sizeof v5529,2);
Map v5531 = v5530;
arcMap(v5531,1);
arcMap(v5530,0);
Map v5532 = {0};
static String literal5533 = {0,"\060",1}; String *v5533 = &literal5533;
static String literal5534 = {0,"",0}; String *v5534 = &literal5534;
Map v5535 = map_put(v5532,v5533,&v5534,sizeof v5534,2);
Map v5536 = v5535;
arcMap(v5536,1);
arcMap(v5535,0);
Map v5537 = {0};
Map v5538 = v5537;
arcMap(v5538,1);
arcMap(v5537,0);
static String literal5539 = {0,"",0}; String *v5539 = &literal5539;
String * v5540 = v5539;
arc(v5540,1);
static String literal5541 = {0,"",0}; String *v5541 = &literal5541;
String * v5542 = v5541;
arc(v5542,1);
int64_t v5543 = 1LL;
int64_t v5544 = v5543;
String * v5545 = v5526;
arc(v5545,1);
static String literal5546 = {0,"",0}; String *v5546 = &literal5546;
String * v5547 = v5546;
arc(v5547,1);
List v5548 = v5524;
arcList(v5548,1);
for (int64_t v5549=0; v5549<v5548.length; ++v5549) {
Record9 v5550; memcpy(&v5550,v5548.store->items+v5549*sizeof v5550,sizeof v5550);
arcRecord9(v5550,1);
String * v5551 = v5550.f0;
String * v5552 = v5551;
arc(v5552,1);
int64_t v5553 = fn92(v5550,v5525);
int64_t v5554 = !v5553;
int64_t v5555 = v5554; if (!v5555) {
static String literal5556 = {0,"",0}; String *v5556 = &literal5556;
int64_t v5557 = !same(v5545,v5556);
int64_t v5558 = v5557; if (v5558) {
static String literal5559 = {0,"\160\141\162\141\155",5}; String *v5559 = &literal5559;
int64_t v5560 = !same(v5552,v5559);
v5558 = v5560; }
int64_t v5561 = v5558; if (v5561) {
static String literal5562 = {0,"\142\154\157\143\153",5}; String *v5562 = &literal5562;
int64_t v5563 = !same(v5552,v5562);
v5561 = v5563; }
v5555 = v5561; }
if (v5555) {
int64_t v5564 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5564;
}
static String literal5565 = {0,"",0}; String *v5565 = &literal5565;
int64_t v5566 = !same(v5547,v5565);
int64_t v5567 = v5566; if (v5567) {
static String literal5568 = {0,"\163\164\157\162\145",5}; String *v5568 = &literal5568;
int64_t v5569 = !same(v5552,v5568);
int64_t v5570 = v5569; if (!v5570) {
String * v5571 = v5550.f1;
Part part5572 = view(v5571);
String * v5573 = v5550.f2;
Part part5574 = view(v5573);
Part parts5575[] = {part5572,part5574,}; String *v5575 = build_string(parts5575,2,2307,83,3948,3969);
int64_t v5576 = !same(v5547,v5575);
arc(v5575,0);
v5570 = v5576; }
v5567 = v5570; }
if (v5567) {
int64_t v5577 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5577;
}
static String literal5578 = {0,"\162\145\154\145\141\163\145\055\157\154\144",11}; String *v5578 = &literal5578;
int64_t v5579 = same(v5552,v5578);
if (v5579) {
String * v5580 = v5550.f1;
Part part5581 = view(v5580);
String * v5582 = v5550.f2;
Part part5583 = view(v5582);
Part parts5584[] = {part5581,part5583,}; String *v5584 = build_string(parts5584,2,2310,25,4081,4102);
arc(v5584,1);
arc(v5547,0);
v5547 = v5584;
arc(v5584,0);
arc(v5552,0);
arcRecord9(v5550,0);
continue;
}
static String literal5585 = {0,"\163\164\157\162\145",5}; String *v5585 = &literal5585;
int64_t v5586 = same(v5552,v5585);
if (v5586) {
String * v5587 = v5550.f2;
int64_t v5588 = fn89(v5587);
static String literal5589 = {0,"",0}; String *v5589 = &literal5589;
int64_t v5590 = !same(v5547,v5589);
int64_t v5591 = v5588 != v5590;
if (v5591) {
int64_t v5592 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5592;
}
static String literal5593 = {0,"",0}; String *v5593 = &literal5593;
arc(v5593,1);
arc(v5547,0);
v5547 = v5593;
}
static String literal5594 = {0,"\142\154\157\143\153",5}; String *v5594 = &literal5594;
int64_t v5595 = same(v5552,v5594);
if (v5595) {
int64_t v5596 = v5550.f4;
char tmp5597[21]; Part part5597 = decimal(tmp5597,v5596);
Part parts5598[] = {part5597,}; String *v5598 = build_string(parts5598,1,2317,39,4390,4401);
OptString v5599 = {0}; v5599.present = map_get(v5531,v5598,&v5599.value);
OptString v5600 = v5599;
if (v5600.present) arc(v5600.value,1);
arc(v5598,0);
int64_t v5601 = v5550.f4;
char tmp5602[21]; Part part5602 = decimal(tmp5602,v5601);
Part parts5603[] = {part5602,}; String *v5603 = build_string(parts5603,1,2318,39,4441,4452);
OptString v5604 = {0}; v5604.present = map_get(v5536,v5603,&v5604.value);
OptString v5605 = v5604;
if (v5605.present) arc(v5605.value,1);
arc(v5603,0);
int64_t v5606 = !v5544;
int64_t v5607 = v5606; if (!v5607) {
int64_t v5608 = !v5600.present;
v5607 = v5608; }
int64_t v5609 = v5607; if (!v5609) {
int64_t v5610 = !v5605.present;
v5609 = v5610; }
int64_t v5611 = v5609; if (!v5611) {
int64_t v5612 = v5550.f4;
char tmp5613[21]; Part part5613 = decimal(tmp5613,v5612);
Part parts5614[] = {part5613,}; String *v5614 = build_string(parts5614,1,2319,99,4552,4563);
OptBool v5615 = {0}; v5615.present = map_get(v5538,v5614,&v5615.value);
int64_t v5616 = v5615.present;
arc(v5614,0);
v5611 = v5616; }
if (v5611) {
int64_t v5617 = 0LL;
ioCleanup(ioMark);
if (v5605.present) arc(v5605.value,0);
if (v5600.present) arc(v5600.value,0);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5617;
}
int64_t v5618 = v5550.f4;
char tmp5619[21]; Part part5619 = decimal(tmp5619,v5618);
Part parts5620[] = {part5619,}; String *v5620 = build_string(parts5620,1,2321,38,4653,4664);
String * v5621 = fn95(v5531,v5620);
arc(v5621,1);
arc(v5540,0);
v5540 = v5621;
arc(v5621,0);
arc(v5620,0);
int64_t v5622 = v5550.f4;
char tmp5623[21]; Part part5623 = decimal(tmp5623,v5622);
Part parts5624[] = {part5623,}; String *v5624 = build_string(parts5624,1,2322,38,4703,4714);
String * v5625 = fn95(v5536,v5624);
arc(v5625,1);
arc(v5542,0);
v5542 = v5625;
arc(v5625,0);
arc(v5624,0);
int64_t v5626 = v5550.f4;
char tmp5627[21]; Part part5627 = decimal(tmp5627,v5626);
Part parts5628[] = {part5627,}; String *v5628 = build_string(parts5628,1,2323,34,4749,4760);
int64_t v5629 = 1LL;
Map v5630 = map_put(v5538,v5628,&v5629,sizeof v5629,1);
arcMap(v5630,1);
arcMap(v5538,0);
v5538 = v5630;
arcMap(v5630,0);
arc(v5628,0);
int64_t v5631 = 0LL;
v5544 = v5631;
if (v5605.present) arc(v5605.value,0);
if (v5600.present) arc(v5600.value,0);
arc(v5552,0);
arcRecord9(v5550,0);
continue;
}
if (v5544) {
int64_t v5632 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5632;
}
static String literal5633 = {0,"\152\165\155\160",4}; String *v5633 = &literal5633;
int64_t v5634 = same(v5552,v5633);
int64_t v5635 = v5634; if (!v5635) {
static String literal5636 = {0,"\142\162\141\156\143\150",6}; String *v5636 = &literal5636;
int64_t v5637 = same(v5552,v5636);
v5635 = v5637; }
if (v5635) {
static String literal5638 = {0,"\142\162\141\156\143\150",6}; String *v5638 = &literal5638;
int64_t v5639 = same(v5552,v5638);
if (v5639) {
static String literal5640 = {0,"\040\142\157\157\154",5}; String *v5640 = &literal5640;
String * v5641 = fn90(v5542,v5640);
arc(v5641,1);
arc(v5542,0);
v5542 = v5641;
arc(v5641,0);
}
static String literal5642 = {0,"\041",1}; String *v5642 = &literal5642;
int64_t v5643 = same(v5542,v5642);
int64_t v5644 = v5643; if (!v5644) {
static String literal5645 = {0,"\152\165\155\160",4}; String *v5645 = &literal5645;
int64_t v5646 = same(v5552,v5645);
int64_t v5647 = v5646; if (v5647) {
int64_t v5648 = v5550.f4;
int64_t v5649 = v5550.f5;
int64_t v5650 = v5648 != v5649;
v5647 = v5650; }
v5644 = v5647; }
if (v5644) {
int64_t v5651 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5651;
}
List v5652 = {0};
int64_t v5653 = v5550.f4;
List v5654 = list_append(v5652,&v5653,sizeof v5653,0);
arcList(v5652,0);
int64_t v5655 = v5550.f5;
List v5656 = list_append(v5654,&v5655,sizeof v5655,0);
arcList(v5654,0);
List v5657 = v5656;
arcList(v5657,1);
arcList(v5656,0);
for (int64_t v5658=0; v5658<v5657.length; ++v5658) {
int64_t v5659; memcpy(&v5659,v5657.store->items+v5658*sizeof v5659,sizeof v5659);
char tmp5660[21]; Part part5660 = decimal(tmp5660,v5659);
Part parts5661[] = {part5660,}; String *v5661 = build_string(parts5661,1,2334,43,5276,5284);
OptString v5662 = {0}; v5662.present = map_get(v5531,v5661,&v5662.value);
OptString v5663 = v5662;
if (v5663.present) arc(v5663.value,1);
arc(v5661,0);
char tmp5664[21]; Part part5664 = decimal(tmp5664,v5659);
Part parts5665[] = {part5664,}; String *v5665 = build_string(parts5665,1,2335,43,5328,5336);
OptString v5666 = {0}; v5666.present = map_get(v5536,v5665,&v5666.value);
OptString v5667 = v5666;
if (v5667.present) arc(v5667.value,1);
arc(v5665,0);
int64_t v5668 = v5663.present;
int64_t v5669 = v5668; if (v5669) {
char tmp5670[21]; Part part5670 = decimal(tmp5670,v5659);
Part parts5671[] = {part5670,}; String *v5671 = build_string(parts5671,1,2336,81,5418,5426);
String * v5672 = fn95(v5531,v5671);
int64_t v5673 = !same(v5672,v5540);
arc(v5672,0);
arc(v5671,0);
v5669 = v5673; }
if (v5669) {
int64_t v5674 = 0LL;
ioCleanup(ioMark);
if (v5667.present) arc(v5667.value,0);
if (v5663.present) arc(v5663.value,0);
arcList(v5657,0);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5674;
}
int64_t v5675 = v5667.present;
int64_t v5676 = v5675; if (v5676) {
char tmp5677[21]; Part part5677 = decimal(tmp5677,v5659);
Part parts5678[] = {part5677,}; String *v5678 = build_string(parts5678,1,2338,81,5559,5567);
String * v5679 = fn95(v5536,v5678);
int64_t v5680 = !same(v5679,v5542);
arc(v5679,0);
arc(v5678,0);
v5676 = v5680; }
if (v5676) {
int64_t v5681 = 0LL;
ioCleanup(ioMark);
if (v5667.present) arc(v5667.value,0);
if (v5663.present) arc(v5663.value,0);
arcList(v5657,0);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5681;
}
char tmp5682[21]; Part part5682 = decimal(tmp5682,v5659);
Part parts5683[] = {part5682,}; String *v5683 = build_string(parts5683,1,2340,42,5661,5669);
Map v5684 = map_put(v5531,v5683,&v5540,sizeof v5540,2);
arcMap(v5684,1);
arcMap(v5531,0);
v5531 = v5684;
arcMap(v5684,0);
arc(v5683,0);
char tmp5685[21]; Part part5685 = decimal(tmp5685,v5659);
Part parts5686[] = {part5685,}; String *v5686 = build_string(parts5686,1,2341,42,5719,5727);
Map v5687 = map_put(v5536,v5686,&v5542,sizeof v5542,2);
arcMap(v5687,1);
arcMap(v5536,0);
v5536 = v5687;
arcMap(v5687,0);
arc(v5686,0);
if (v5667.present) arc(v5667.value,0);
if (v5663.present) arc(v5663.value,0);
}
arcList(v5657,0);
int64_t v5688 = 1LL;
v5544 = v5688;
arc(v5552,0);
arcRecord9(v5550,0);
continue;
}
static String literal5689 = {0,"\162\145\154\145\141\163\145",7}; String *v5689 = &literal5689;
int64_t v5690 = same(v5552,v5689);
int64_t v5691 = v5690; if (!v5691) {
static String literal5692 = {0,"\145\156\144",3}; String *v5692 = &literal5692;
int64_t v5693 = same(v5552,v5692);
v5691 = v5693; }
if (v5691) {
String * v5694 = v5550.f2;
int64_t v5695 = fn89(v5694);
static String literal5696 = {0,"\162\145\154\145\141\163\145",7}; String *v5696 = &literal5696;
int64_t v5697 = same(v5552,v5696);
int64_t v5698 = v5695 != v5697;
if (v5698) {
int64_t v5699 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5699;
}
static String literal5700 = {0,"\040",1}; String *v5700 = &literal5700;
Part part5701 = view(v5700);
String * v5702 = v5550.f1;
Part part5703 = view(v5702);
String * v5704 = v5550.f2;
Part part5705 = view(v5704);
Part parts5706[] = {part5701,part5703,part5705,}; String *v5706 = build_string(parts5706,3,2347,41,6002,6024);
String * v5707 = fn90(v5540,v5706);
arc(v5707,1);
arc(v5540,0);
v5540 = v5707;
arc(v5707,0);
arc(v5706,0);
static String literal5708 = {0,"\041",1}; String *v5708 = &literal5708;
int64_t v5709 = same(v5540,v5708);
if (v5709) {
int64_t v5710 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5710;
}
arc(v5552,0);
arcRecord9(v5550,0);
continue;
}
static String literal5711 = {0,"\160\141\162\141\155",5}; String *v5711 = &literal5711;
int64_t v5712 = same(v5552,v5711);
int64_t v5713 = v5712; if (!v5713) {
static String literal5714 = {0,"\142\151\156\144",4}; String *v5714 = &literal5714;
int64_t v5715 = same(v5552,v5714);
v5713 = v5715; }
if (v5713) {
static String literal5716 = {0,"\160\141\162\141\155",5}; String *v5716 = &literal5716;
int64_t v5717 = same(v5552,v5716);
if (v5717) {
String * v5718 = v5550.f3;
String * v5719 = fn90(v5545,v5718);
arc(v5719,1);
arc(v5545,0);
v5545 = v5719;
arc(v5719,0);
}
else {
String * v5720 = v5550.f3;
String * v5721 = fn90(v5542,v5720);
arc(v5721,1);
arc(v5542,0);
v5542 = v5721;
arc(v5721,0);
}
static String literal5722 = {0,"\041",1}; String *v5722 = &literal5722;
int64_t v5723 = same(v5545,v5722);
int64_t v5724 = v5723; if (!v5724) {
static String literal5725 = {0,"\041",1}; String *v5725 = &literal5725;
int64_t v5726 = same(v5542,v5725);
v5724 = v5726; }
if (v5724) {
int64_t v5727 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5727;
}
Part part5728 = view(v5540);
static String literal5729 = {0,"\040",1}; String *v5729 = &literal5729;
Part part5730 = view(v5729);
String * v5731 = v5550.f1;
Part part5732 = view(v5731);
String * v5733 = v5550.f3;
Part part5734 = view(v5733);
Part parts5735[] = {part5728,part5730,part5732,part5734,}; String *v5735 = build_string(parts5735,4,2358,21,6504,6534);
arc(v5735,1);
arc(v5540,0);
v5540 = v5735;
arc(v5735,0);
arc(v5552,0);
arcRecord9(v5550,0);
continue;
}
static String literal5736 = {0,"\162\145\164\165\162\156",6}; String *v5736 = &literal5736;
int64_t v5737 = same(v5552,v5736);
int64_t v5738 = v5737; if (!v5738) {
static String literal5739 = {0,"\164\141\151\154",4}; String *v5739 = &literal5739;
int64_t v5740 = same(v5552,v5739);
v5738 = v5740; }
if (v5738) {
static String literal5741 = {0,"",0}; String *v5741 = &literal5741;
int64_t v5742 = !same(v5540,v5741);
int64_t v5743 = v5742; if (!v5743) {
static String literal5744 = {0,"\162\145\164\165\162\156",6}; String *v5744 = &literal5744;
int64_t v5745 = same(v5552,v5744);
int64_t v5746 = v5745; if (v5746) {
int64_t v5747 = !same(v5542,v5525);
v5746 = v5747; }
v5743 = v5746; }
int64_t v5748 = v5743; if (!v5748) {
static String literal5749 = {0,"\164\141\151\154",4}; String *v5749 = &literal5749;
int64_t v5750 = same(v5552,v5749);
int64_t v5751 = v5750; if (v5751) {
int64_t v5752 = !same(v5542,v5526);
v5751 = v5752; }
v5748 = v5751; }
if (v5748) {
int64_t v5753 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5753;
}
int64_t v5754 = 1LL;
v5544 = v5754;
arc(v5552,0);
arcRecord9(v5550,0);
continue;
}
static String literal5755 = {0,"\154\157\141\144",4}; String *v5755 = &literal5755;
int64_t v5756 = same(v5552,v5755);
int64_t v5757 = v5756; if (!v5757) {
static String literal5758 = {0,"\162\145\164\141\151\156",6}; String *v5758 = &literal5758;
int64_t v5759 = same(v5552,v5758);
v5757 = v5759; }
int64_t v5760 = v5757; if (!v5760) {
static String literal5761 = {0,"\163\164\157\162\145",5}; String *v5761 = &literal5761;
int64_t v5762 = same(v5552,v5761);
v5760 = v5762; }
if (v5760) {
String * v5763 = v5550.f3;
String * v5764 = v5763;
arc(v5764,1);
static String literal5765 = {0,"\163\164\157\162\145",5}; String *v5765 = &literal5765;
int64_t v5766 = same(v5552,v5765);
if (v5766) {
String * v5767 = v5550.f2;
arc(v5767,1);
arc(v5764,0);
v5764 = v5767;
}
else {
int64_t v5768 = fn89(v5764);
static String literal5769 = {0,"\162\145\164\141\151\156",6}; String *v5769 = &literal5769;
int64_t v5770 = same(v5552,v5769);
int64_t v5771 = v5768 != v5770;
if (v5771) {
int64_t v5772 = 0LL;
ioCleanup(ioMark);
arc(v5764,0);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5772;
}
}
Part part5773 = view(v5540);
static String literal5774 = {0,"\040",1}; String *v5774 = &literal5774;
Part part5775 = view(v5774);
Part parts5776[] = {part5773,part5775,}; String *v5776 = build_string(parts5776,2,2372,46,7207,7217);
static String literal5777 = {0,"\040",1}; String *v5777 = &literal5777;
Part part5778 = view(v5777);
String * v5779 = v5550.f1;
Part part5780 = view(v5779);
Part part5781 = view(v5764);
static String literal5782 = {0,"\040",1}; String *v5782 = &literal5782;
Part part5783 = view(v5782);
Part parts5784[] = {part5778,part5780,part5781,part5783,}; String *v5784 = build_string(parts5784,4,2372,58,7219,7236);
int64_t v5785 = fn94(v5776,v5784);
int64_t v5786 = !v5785;
arc(v5784,0);
arc(v5776,0);
if (v5786) {
int64_t v5787 = 0LL;
ioCleanup(ioMark);
arc(v5764,0);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5787;
}
arc(v5764,0);
}
else {
static String literal5788 = {0,"\143\157\156\163\164",5}; String *v5788 = &literal5788;
int64_t v5789 = !same(v5552,v5788);
int64_t v5790 = v5789; if (v5790) {
static String literal5791 = {0,"\143\141\154\154",4}; String *v5791 = &literal5791;
int64_t v5792 = !same(v5552,v5791);
v5790 = v5792; }
int64_t v5793 = v5790; if (v5793) {
static String literal5794 = {0,"\142\151\156\141\162\171",6}; String *v5794 = &literal5794;
int64_t v5795 = !same(v5552,v5794);
v5793 = v5795; }
int64_t v5796 = v5793; if (v5796) {
static String literal5797 = {0,"\165\156\141\162\171",5}; String *v5797 = &literal5797;
int64_t v5798 = !same(v5552,v5797);
v5796 = v5798; }
int64_t v5799 = v5796; if (v5799) {
static String literal5800 = {0,"\160\162\151\156\164",5}; String *v5800 = &literal5800;
int64_t v5801 = !same(v5552,v5800);
v5799 = v5801; }
int64_t v5802 = v5799; if (v5802) {
static String literal5803 = {0,"\144\151\163\143\141\162\144",7}; String *v5803 = &literal5803;
int64_t v5804 = !same(v5552,v5803);
v5802 = v5804; }
if (v5802) {
int64_t v5805 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5805;
}
}
String * v5806 = v5550.f2;
String * v5807 = fn90(v5542,v5806);
arc(v5807,1);
arc(v5542,0);
v5542 = v5807;
arc(v5807,0);
static String literal5808 = {0,"\041",1}; String *v5808 = &literal5808;
int64_t v5809 = same(v5542,v5808);
if (v5809) {
int64_t v5810 = 0LL;
ioCleanup(ioMark);
arc(v5552,0);
arcRecord9(v5550,0);
arcList(v5548,0);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5810;
}
Part part5811 = view(v5542);
String * v5812 = v5550.f3;
Part part5813 = view(v5812);
Part parts5814[] = {part5811,part5813,}; String *v5814 = build_string(parts5814,2,2380,17,7611,7630);
arc(v5814,1);
arc(v5542,0);
v5542 = v5814;
arc(v5814,0);
arc(v5552,0);
arcRecord9(v5550,0);
}
arcList(v5548,0);
int64_t v5815 = v5544; if (v5815) {
static String literal5816 = {0,"",0}; String *v5816 = &literal5816;
int64_t v5817 = same(v5545,v5816);
v5815 = v5817; }
int64_t v5818 = v5815; if (v5818) {
int64_t v5819 = v5538.length;
int64_t v5820 = v5531.length;
int64_t v5821 = v5819 == v5820;
v5818 = v5821; }
ioCleanup(ioMark);
arc(v5547,0);
arc(v5545,0);
arc(v5542,0);
arc(v5540,0);
arcMap(v5538,0);
arcMap(v5536,0);
arcMap(v5531,0);
arc(v5526,0);
arc(v5525,0);
arcList(v5524,0);
return v5818;
}
static int64_t fn94(String * v5822,String * v5823) {
arc(v5822,1);
arc(v5823,1);
int64_t ioMark = ioSerial;
restart: ;
String *v5824 = encode(v5822);
String * v5825 = v5824;
arc(v5825,1);
arc(v5824,0);
String *v5826 = encode(v5823);
String * v5827 = v5826;
arc(v5827,1);
arc(v5826,0);
int64_t v5828 = byte_length(v5827);
int64_t v5829 = v5828;
int64_t v5830 = 0LL;
int64_t v5831 = v5830;
for (;;) {
int64_t v5832 = calc('+',v5831,v5829,2388);
int64_t v5833 = byte_length(v5825);
int64_t v5834 = v5832 <= v5833;
if (!v5834) break;
int64_t v5835 = calc('+',v5831,v5829,2389);
String *v5836 = slice(v5825,v5831,v5835,2389,2389,33,7985,8012);
int64_t v5837 = same(v5836,v5827);
arc(v5836,0);
if (v5837) {
int64_t v5838 = 1LL;
ioCleanup(ioMark);
arc(v5827,0);
arc(v5825,0);
arc(v5823,0);
arc(v5822,0);
return v5838;
}
int64_t v5839 = 1LL;
int64_t v5840 = calc('+',v5831,v5839,2391);
v5831 = v5840;
}
int64_t v5841 = 0LL;
ioCleanup(ioMark);
arc(v5827,0);
arc(v5825,0);
arc(v5823,0);
arc(v5822,0);
return v5841;
}
static String * fn95(Map v5842,String * v5843) {
arcMap(v5842,1);
arc(v5843,1);
int64_t ioMark = ioSerial;
restart: ;
OptString v5844 = {0}; v5844.present = map_get(v5842,v5843,&v5844.value);
OptString v5845 = v5844;
if (v5845.present) arc(v5845.value,1);
int64_t v5846 = v5845.present;
if (v5846) {
String * v5847 = v5845.value;
arc(v5847,1);
ioCleanup(ioMark);
if (v5845.present) arc(v5845.value,0);
arc(v5843,0);
arcMap(v5842,0);
return v5847;
}
static String literal5848 = {0,"",0}; String *v5848 = &literal5848;
arc(v5848,1);
ioCleanup(ioMark);
if (v5845.present) arc(v5845.value,0);
arc(v5843,0);
arcMap(v5842,0);
return v5848;
}
