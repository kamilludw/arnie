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
uint8_t tag;
} Enum0;
static inline int equalEnum0(Enum0 a, Enum0 b) {
if (a.tag != b.tag) return 0;
switch (a.tag) {
default: return 1;
}
}
typedef struct { int present; Enum0 value; } OptEnum0;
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
static int64_t fn0(int64_t);
static int64_t fn1(int64_t);
static int64_t fn2(int64_t);
static int64_t fn3(int64_t,int64_t);
static int64_t fn4(int64_t);
static int64_t fn5(int64_t,String *);
static int64_t fn6(int64_t);
static void fn7(int64_t);
static int64_t fn8(int64_t,int64_t);
static int64_t fn9(int64_t,int64_t,int64_t);
static int64_t fn10(void);
static void fn11(String *);
static void fn12(int64_t);
static int64_t fn13(void);
static int64_t fn14(int64_t);
static int64_t fn15(void);
static int64_t fn0(int64_t v1) {
restart: ;
int64_t v2 = 97LL;
int64_t v3 = v1 >= v2;
int64_t v4 = v3; if (v4) {
int64_t v5 = 122LL;
int64_t v6 = v1 <= v5;
v4 = v6; }
return v4;
}
static int64_t fn1(int64_t v7) {
restart: ;
int64_t v8 = 48LL;
int64_t v9 = v7 >= v8;
int64_t v10 = v9; if (v10) {
int64_t v11 = 57LL;
int64_t v12 = v7 <= v11;
v10 = v12; }
return v10;
}
static int64_t fn2(int64_t v13) {
restart: ;
int64_t v14 = fn0(v13);
int64_t v15 = v14; if (!v15) {
int64_t v16 = fn1(v13);
v15 = v16; }
int64_t v17 = v15; if (!v17) {
int64_t v18 = 95LL;
int64_t v19 = v13 == v18;
v17 = v19; }
int64_t v20 = v17; if (!v20) {
int64_t v21 = 65LL;
int64_t v22 = v13 >= v21;
int64_t v23 = v22; if (v23) {
int64_t v24 = 90LL;
int64_t v25 = v13 <= v24;
v23 = v25; }
v20 = v23; }
return v20;
}
static int64_t fn3(int64_t v26,int64_t v27) {
restart: ;
int64_t v28 = driverMark(v27);
(void)v28;
int64_t v29 = driverFault(v26);
return v29;
}
static int64_t fn4(int64_t v30) {
restart: ;
int64_t v31 = v30;
for (;;) {
int64_t v32 = driverPeek(v31);
int64_t v33 = 32LL;
int64_t v34 = v32 == v33;
int64_t v35 = v34; if (!v35) {
int64_t v36 = driverPeek(v31);
int64_t v37 = 9LL;
int64_t v38 = v36 == v37;
v35 = v38; }
if (!v35) break;
int64_t v39 = 1LL;
int64_t v40 = calc('+',v31,v39,27);
v31 = v40;
}
return v31;
}
static int64_t fn5(int64_t v41,String * v42) {
arc(v42,1);
restart: ;
String *v43 = encode(v42);
String * v44 = v43;
arc(v44,1);
arc(v43,0);
int64_t v45 = 0LL;
int64_t v46 = v45;
for (;;) {
int64_t v47 = byte_length(v44);
int64_t v48 = v46 < v47;
if (!v48) break;
int64_t v49 = calc('+',v41,v46,34);
int64_t v50 = driverPeek(v49);
int64_t v51 = at_byte(v44,v46,34);
int64_t v52 = v50 != v51;
if (v52) {
int64_t v53 = 0LL;
arc(v44,0);
arc(v42,0);
return v53;
}
int64_t v54 = 1LL;
int64_t v55 = calc('+',v46,v54,36);
v46 = v55;
}
int64_t v56 = 1LL;
arc(v44,0);
arc(v42,0);
return v56;
}
static int64_t fn6(int64_t v57) {
restart: ;
int64_t v58 = fn4(v57);
int64_t v59 = v58;
int64_t v60 = driverPeek(v59);
int64_t v61 = fn0(v60);
int64_t v62 = !v61;
if (v62) {
int64_t v63 = 0LL;
return v63;
}
for (;;) {
int64_t v64 = driverPeek(v59);
int64_t v65 = fn2(v64);
if (!v65) break;
int64_t v66 = 1LL;
int64_t v67 = calc('+',v59,v66,44);
v59 = v67;
}
int64_t v68 = fn4(v59);
v59 = v68;
int64_t v69 = driverPeek(v59);
int64_t v70 = 61LL;
int64_t v71 = v69 == v70;
int64_t v72 = v71; if (v72) {
int64_t v73 = 1LL;
int64_t v74 = calc('+',v59,v73,46);
int64_t v75 = driverPeek(v74);
int64_t v76 = 61LL;
int64_t v77 = v75 != v76;
v72 = v77; }
return v72;
}
static void fn7(int64_t v78) {
restart: ;
int64_t v79 = driverPut(v78);
(void)v79;
return;
}
static int64_t fn8(int64_t v80,int64_t v81) {
restart: ;
int64_t v82 = v80;
for (;;) {
int64_t v83 = driverPeek(v82);
int64_t v84 = 0LL;
int64_t v85 = v83 != v84;
if (!v85) break;
int64_t v86 = driverPeek(v82);
int64_t v87 = v86;
fn7(v87);
int64_t v88 = 1LL;
int64_t v89 = calc('+',v82,v88,58);
v82 = v89;
int64_t v90 = 34LL;
int64_t v91 = v87 == v90;
if (v91) {
return v82;
}
int64_t v92 = 92LL;
int64_t v93 = v87 == v92;
int64_t v94 = v93; if (v94) {
int64_t v95 = driverPeek(v82);
int64_t v96 = 0LL;
int64_t v97 = v95 != v96;
v94 = v97; }
if (v94) {
int64_t v98 = driverPeek(v82);
fn7(v98);
int64_t v99 = 1LL;
int64_t v100 = calc('+',v82,v99,63);
v82 = v100;
}
int64_t v101 = 123LL;
int64_t v102 = v87 == v101;
if (v102) {
int64_t v103 = 128LL;
int64_t v104 = v81 >= v103;
if (v104) {
int64_t v105 = 8LL;
int64_t v106 = 1LL;
int64_t v107 = calc('-',v82,v106,66);
int64_t v108 = fn3(v105,v107);
return v108;
}
int64_t v109 = 0LL;
int64_t v110 = 1LL;
int64_t v111 = calc('+',v81,v110,67);
int64_t v112 = fn9(v82,v109,v111);
v82 = v112;
int64_t v113 = 125LL;
fn7(v113);
int64_t v114 = 1LL;
int64_t v115 = calc('+',v82,v114,69);
v82 = v115;
}
}
int64_t v116 = 6LL;
int64_t v117 = fn3(v116,v82);
return v117;
}
static int64_t fn9(int64_t v118,int64_t v119,int64_t v120) {
restart: ;
static String literal121 = {0,"\124\125\122\116\040",5}; String *v121 = &literal121;
int64_t v122 = fn5(v118,v121);
int64_t v123 = v122; if (!v123) {
static String literal124 = {0,"\114\105\101\122\116",5}; String *v124 = &literal124;
int64_t v125 = fn5(v118,v124);
v123 = v125; }
int64_t v126 = v123; if (!v126) {
static String literal127 = {0,"\104\117\040",3}; String *v127 = &literal127;
int64_t v128 = fn5(v118,v127);
v126 = v128; }
int64_t v129 = v126;
Enum0 v130 = {.tag=0};
Enum0 v131 = v130;
int64_t v132 = 0LL;
int64_t v133 = v132;
int64_t v134 = fn4(v118);
int64_t v135 = v134;
for (;;) {
int64_t v136 = driverPeek(v135);
int64_t v137 = 0LL;
int64_t v138 = v136 != v137;
if (!v138) break;
int64_t v139 = driverPeek(v135);
int64_t v140 = v139;
int64_t v141 = 0LL;
int64_t v142 = v120 > v141;
int64_t v143 = v142; if (v143) {
int64_t v144 = 0LL;
int64_t v145 = v133 == v144;
v143 = v145; }
int64_t v146 = v143; if (v146) {
int64_t v147 = 125LL;
int64_t v148 = v140 == v147;
v146 = v148; }
if (v146) {
return v135;
}
int64_t v149 = 35LL;
int64_t v150 = v140 == v149;
if (v150) {
int64_t v151 = 0LL;
int64_t v152 = v120 > v151;
if (v152) {
int64_t v153 = 7LL;
int64_t v154 = fn3(v153,v135);
return v154;
}
Enum0 v155 = {.tag=0};
int64_t v156 = !equalEnum0(v131,v155);
if (v156) {
int64_t v157 = 32LL;
fn7(v157);
int64_t v158 = 32LL;
fn7(v158);
}
for (;;) {
int64_t v159 = driverPeek(v135);
int64_t v160 = 0LL;
int64_t v161 = v159 != v160;
if (!v161) break;
int64_t v162 = driverPeek(v135);
fn7(v162);
int64_t v163 = 1LL;
int64_t v164 = calc('+',v135,v163,89);
v135 = v164;
}
return v135;
}
Enum0 v165 = {.tag=0};
int64_t v166 = equalEnum0(v131,v165);
int64_t v167 = v166; if (!v167) {
Enum0 v168 = {.tag=4};
int64_t v169 = equalEnum0(v131,v168);
v167 = v169; }
int64_t v170 = v167; if (!v170) {
Enum0 v171 = {.tag=6};
int64_t v172 = equalEnum0(v131,v171);
v170 = v172; }
int64_t v173 = v170;
Enum0 v174 = {.tag=7};
Enum0 v175 = v174;
int64_t v176 = 1LL;
int64_t v177 = calc('+',v135,v176,93);
int64_t v178 = v177;
int64_t v179 = driverPeek(v178);
int64_t v180 = v179;
int64_t v181 = fn2(v140);
if (v181) {
for (;;) {
int64_t v182 = driverPeek(v178);
int64_t v183 = fn2(v182);
int64_t v184 = v183; if (!v184) {
int64_t v185 = driverPeek(v178);
int64_t v186 = 39LL;
int64_t v187 = v185 == v186;
v184 = v187; }
if (!v184) break;
int64_t v188 = 1LL;
int64_t v189 = calc('+',v178,v188,97);
v178 = v189;
}
int64_t v190 = calc('-',v178,v135,98);
int64_t v191 = 2LL;
int64_t v192 = v190 == v191;
int64_t v193 = v192; if (v193) {
static String literal194 = {0,"\151\156",2}; String *v194 = &literal194;
int64_t v195 = fn5(v135,v194);
v193 = v195; }
int64_t v196 = !v193;
if (v196) {
Enum0 v197 = {.tag=2};
v175 = v197;
int64_t v198 = fn0(v140);
int64_t v199 = v198; if (!v199) {
int64_t v200 = 95LL;
int64_t v201 = v140 == v200;
v199 = v201; }
int64_t v202 = v199; if (!v202) {
Enum0 v203 = {.tag=6};
int64_t v204 = equalEnum0(v131,v203);
v202 = v204; }
int64_t v205 = v202; if (!v205) {
Enum0 v206 = {.tag=0};
int64_t v207 = equalEnum0(v131,v206);
int64_t v208 = v207; if (v208) {
v208 = v119; }
v205 = v208; }
if (v205) {
Enum0 v209 = {.tag=1};
v175 = v209;
}
int64_t v210 = fn1(v140);
int64_t v211 = v210; if (!v211) {
int64_t v212 = calc('-',v178,v135,102);
int64_t v213 = 11LL;
int64_t v214 = v212 == v213;
int64_t v215 = v214; if (v215) {
static String literal216 = {0,"\101\106\106\111\122\115\101\124\111\126\105",11}; String *v216 = &literal216;
int64_t v217 = fn5(v135,v216);
v215 = v217; }
v211 = v215; }
int64_t v218 = v211; if (!v218) {
int64_t v219 = calc('-',v178,v135,102);
int64_t v220 = 8LL;
int64_t v221 = v219 == v220;
int64_t v222 = v221; if (v222) {
static String literal223 = {0,"\116\105\107\101\124\111\126\105",8}; String *v223 = &literal223;
int64_t v224 = fn5(v135,v223);
v222 = v224; }
v218 = v222; }
if (v218) {
Enum0 v225 = {.tag=3};
v175 = v225;
}
}
}
int64_t v226 = 46LL;
int64_t v227 = v140 == v226;
if (v227) {
int64_t v228 = 1LL;
v173 = v228;
Enum0 v229 = {.tag=6};
v175 = v229;
}
int64_t v230 = 123LL;
int64_t v231 = v140 == v230;
if (v231) {
int64_t v232 = 1LL;
int64_t v233 = calc('+',v133,v232,108);
v133 = v233;
Enum0 v234 = {.tag=4};
v175 = v234;
}
int64_t v235 = 125LL;
int64_t v236 = v140 == v235;
if (v236) {
int64_t v237 = 1LL;
int64_t v238 = calc('-',v133,v237,111);
v133 = v238;
}
int64_t v239 = 91LL;
int64_t v240 = v140 == v239;
if (v240) {
int64_t v241 = v173; if (!v241) {
Enum0 v242 = {.tag=1};
int64_t v243 = equalEnum0(v131,v242);
v241 = v243; }
int64_t v244 = v241; if (!v244) {
Enum0 v245 = {.tag=5};
int64_t v246 = equalEnum0(v131,v245);
int64_t v247 = v246; if (v247) {
int64_t v248 = !v129;
v247 = v248; }
v244 = v247; }
v173 = v244;
Enum0 v249 = {.tag=4};
v175 = v249;
}
int64_t v250 = 40LL;
int64_t v251 = v140 == v250;
if (v251) {
int64_t v252 = v173; if (!v252) {
Enum0 v253 = {.tag=1};
int64_t v254 = equalEnum0(v131,v253);
v252 = v254; }
int64_t v255 = v252; if (!v255) {
Enum0 v256 = {.tag=2};
int64_t v257 = equalEnum0(v131,v256);
int64_t v258 = v257; if (v258) {
int64_t v259 = fn6(v178);
v258 = v259; }
v255 = v258; }
v173 = v255;
Enum0 v260 = {.tag=4};
v175 = v260;
}
int64_t v261 = 41LL;
int64_t v262 = v140 == v261;
int64_t v263 = v262; if (!v263) {
int64_t v264 = 93LL;
int64_t v265 = v140 == v264;
v263 = v265; }
int64_t v266 = v263; if (!v266) {
int64_t v267 = 125LL;
int64_t v268 = v140 == v267;
v266 = v268; }
if (v266) {
int64_t v269 = 1LL;
v173 = v269;
Enum0 v270 = {.tag=5};
v175 = v270;
}
int64_t v271 = 44LL;
int64_t v272 = v140 == v271;
int64_t v273 = v272; if (!v273) {
int64_t v274 = 58LL;
int64_t v275 = v140 == v274;
v273 = v275; }
int64_t v276 = v273; if (!v276) {
int64_t v277 = 63LL;
int64_t v278 = v140 == v277;
v276 = v278; }
if (v276) {
int64_t v279 = 1LL;
v173 = v279;
}
int64_t v280 = 61LL;
int64_t v281 = v180 == v280;
int64_t v282 = v281; if (v282) {
int64_t v283 = 43LL;
int64_t v284 = v140 == v283;
int64_t v285 = v284; if (!v285) {
int64_t v286 = 45LL;
int64_t v287 = v140 == v286;
v285 = v287; }
int64_t v288 = v285; if (!v288) {
int64_t v289 = 42LL;
int64_t v290 = v140 == v289;
v288 = v290; }
int64_t v291 = v288; if (!v291) {
int64_t v292 = 47LL;
int64_t v293 = v140 == v292;
v291 = v293; }
int64_t v294 = v291; if (!v294) {
int64_t v295 = 61LL;
int64_t v296 = v140 == v295;
v294 = v296; }
int64_t v297 = v294; if (!v297) {
int64_t v298 = 60LL;
int64_t v299 = v140 == v298;
v297 = v299; }
int64_t v300 = v297; if (!v300) {
int64_t v301 = 62LL;
int64_t v302 = v140 == v301;
v300 = v302; }
int64_t v303 = v300; if (!v303) {
int64_t v304 = 33LL;
int64_t v305 = v140 == v304;
v303 = v305; }
v282 = v303; }
int64_t v306 = v282; if (!v306) {
int64_t v307 = 38LL;
int64_t v308 = v140 == v307;
int64_t v309 = v308; if (!v309) {
int64_t v310 = 124LL;
int64_t v311 = v140 == v310;
v309 = v311; }
int64_t v312 = v309; if (v312) {
int64_t v313 = v180 == v140;
v312 = v313; }
v306 = v312; }
if (v306) {
int64_t v314 = 1LL;
int64_t v315 = calc('+',v178,v314,124);
v178 = v315;
}
else {
int64_t v316 = 33LL;
int64_t v317 = v140 == v316;
int64_t v318 = v317; if (!v318) {
int64_t v319 = 45LL;
int64_t v320 = v140 == v319;
int64_t v321 = v320; if (v321) {
Enum0 v322 = {.tag=3};
int64_t v323 = !equalEnum0(v131,v322);
v321 = v323; }
int64_t v324 = v321; if (v324) {
Enum0 v325 = {.tag=1};
int64_t v326 = !equalEnum0(v131,v325);
v324 = v326; }
int64_t v327 = v324; if (v327) {
Enum0 v328 = {.tag=5};
int64_t v329 = !equalEnum0(v131,v328);
v327 = v329; }
v318 = v327; }
if (v318) {
Enum0 v330 = {.tag=6};
v175 = v330;
}
}
int64_t v331 = !v173;
int64_t v332 = v331; if (!v332) {
Enum0 v333 = {.tag=6};
int64_t v334 = equalEnum0(v131,v333);
int64_t v335 = v334; if (v335) {
int64_t v336 = 45LL;
int64_t v337 = v140 == v336;
v335 = v337; }
v332 = v335; }
if (v332) {
int64_t v338 = 32LL;
fn7(v338);
}
for (;;) {
int64_t v339 = v135 < v178;
if (!v339) break;
int64_t v340 = driverPeek(v135);
fn7(v340);
int64_t v341 = 1LL;
int64_t v342 = calc('+',v135,v341,132);
v135 = v342;
}
int64_t v343 = 34LL;
int64_t v344 = v140 == v343;
if (v344) {
int64_t v345 = fn8(v135,v120);
v135 = v345;
Enum0 v346 = {.tag=3};
v175 = v346;
}
v131 = v175;
int64_t v347 = fn4(v135);
v135 = v347;
}
int64_t v348 = 0LL;
int64_t v349 = v120 > v348;
if (v349) {
int64_t v350 = 7LL;
int64_t v351 = fn3(v350,v135);
return v351;
}
return v135;
}
static int64_t fn10(void) {
restart: ;
List v352 = {0};
int64_t v353 = 0LL;
List v354 = list_append(v352,&v353,sizeof v353,0);
arcList(v352,0);
List v355 = v354;
arcList(v355,1);
arcList(v354,0);
List v356 = {0};
int64_t v357 = 0LL;
List v358 = list_append(v356,&v357,sizeof v357,1);
arcList(v356,0);
List v359 = v358;
arcList(v359,1);
arcList(v358,0);
int64_t v360 = 0LL;
int64_t v361 = v360;
int64_t v362 = 0LL;
int64_t v363 = v362;
int64_t v364 = 0LL;
int64_t v365 = v364;
int64_t v366 = 1LL;
int64_t v367 = v366;
for (;;) {
int64_t v368 = driverLine();
int64_t v369 = 0LL;
int64_t v370 = v368 != v369;
if (!v370) break;
int64_t v371 = 0LL;
int64_t v372 = driverPeek(v371);
int64_t v373 = 0LL;
int64_t v374 = v372 == v373;
if (v374) {
int64_t v375 = 1LL;
v363 = v375;
}
else {
int64_t v376 = 0LL;
int64_t v377 = v376;
for (;;) {
int64_t v378 = driverPeek(v377);
int64_t v379 = 32LL;
int64_t v380 = v378 == v379;
if (!v380) break;
int64_t v381 = 1LL;
int64_t v382 = calc('+',v377,v381,155);
v377 = v382;
}
int64_t v383 = driverPeek(v377);
int64_t v384 = 9LL;
int64_t v385 = v383 == v384;
if (v385) {
int64_t v386 = 2LL;
int64_t v387 = fn3(v386,v377);
arcList(v359,0);
arcList(v355,0);
return v387;
}
int64_t v388 = driverPeek(v377);
int64_t v389 = 35LL;
int64_t v390 = v388 == v389;
int64_t v391 = v390;
int64_t v392 = v355.length;
int64_t v393 = 1LL;
int64_t v394 = calc('-',v392,v393,159);
int64_t v395 = v394;
for (;;) {
int64_t v396 = 0LL;
int64_t v397 = v395 > v396;
int64_t v398 = v397; if (v398) {
if (v395 < 0 || v395 >= v355.length) {fprintf(stderr,"line 160: list range out of bounds%c",10); exit(1);}
int64_t v399; memcpy(&v399,v355.store->items+v395*sizeof v399,sizeof v399);
int64_t v400 = v399 > v377;
v398 = v400; }
if (!v398) break;
int64_t v401 = 1LL;
int64_t v402 = calc('-',v395,v401,161);
v395 = v402;
}
if (v395 < 0 || v395 >= v355.length) {fprintf(stderr,"line 162: list range out of bounds%c",10); exit(1);}
int64_t v403; memcpy(&v403,v355.store->items+v395*sizeof v403,sizeof v403);
int64_t v404 = v377 > v403;
if (v404) {
int64_t v405 = !v391;
int64_t v406 = v405; if (v406) {
int64_t v407 = 1LL;
int64_t v408 = calc('+',v395,v407,163);
int64_t v409 = v355.length;
int64_t v410 = v408 < v409;
v406 = v410; }
if (v406) {
int64_t v411 = 3LL;
int64_t v412 = fn3(v411,v377);
arcList(v359,0);
arcList(v355,0);
return v412;
}
int64_t v413 = 1LL;
int64_t v414 = calc('+',v395,v413,165);
v395 = v414;
int64_t v415 = 128LL;
int64_t v416 = v395 > v415;
if (v416) {
int64_t v417 = 9LL;
int64_t v418 = fn3(v417,v377);
arcList(v359,0);
arcList(v355,0);
return v418;
}
}
int64_t v419 = driverHeader();
int64_t v420 = v419;
int64_t v421 = 0LL;
int64_t v422 = v395 == v421;
int64_t v423 = v422; if (v423) {
int64_t v424 = 1LL;
int64_t v425 = v420 == v424;
v423 = v425; }
if (v423) {
int64_t v426 = 0LL;
v367 = v426;
}
int64_t v427 = v361; if (v427) {
int64_t v428 = v363; if (!v428) {
int64_t v429 = 0LL;
int64_t v430 = v395 == v429;
int64_t v431 = v430; if (v431) {
int64_t v432 = !v365;
v431 = v432; }
v428 = v431; }
v427 = v428; }
if (v427) {
int64_t v433 = 10LL;
fn7(v433);
}
int64_t v434 = 0LL;
int64_t v435 = v434;
for (;;) {
int64_t v436 = 4LL;
int64_t v437 = calc('*',v395,v436,174);
int64_t v438 = v435 < v437;
if (!v438) break;
int64_t v439 = 32LL;
fn7(v439);
int64_t v440 = 1LL;
int64_t v441 = calc('+',v435,v440,176);
v435 = v441;
}
int64_t v442 = 0LL;
int64_t v443 = v395 > v442;
int64_t v444 = v443; if (v444) {
int64_t v445 = 1LL;
int64_t v446 = calc('-',v395,v445,177);
if (v446 < 0 || v446 >= v359.length) {fprintf(stderr,"line 177: list range out of bounds%c",10); exit(1);}
int64_t v447; memcpy(&v447,v359.store->items+v446*sizeof v447,sizeof v447);
v444 = v447; }
int64_t v448 = 0LL;
int64_t v449 = fn9(v377,v444,v448);
(void)v449;
int64_t v450 = 10LL;
fn7(v450);
int64_t v451 = !v391;
if (v451) {
int64_t v452 = 0LL;
int64_t v453 = v395 == v452;
int64_t v454 = v453; if (v454) {
int64_t v455 = 2LL;
int64_t v456 = v420 == v455;
v454 = v456; }
int64_t v457 = v454; if (!v457) {
int64_t v458 = 0LL;
int64_t v459 = v395 > v458;
int64_t v460 = v459; if (v460) {
int64_t v461 = 3LL;
int64_t v462 = v420 == v461;
v460 = v462; }
v457 = v460; }
int64_t v463 = v457;
int64_t v464 = v355.length;
int64_t v465 = 1LL;
int64_t v466 = calc('+',v395,v465,181);
int64_t v467 = v464 != v466;
int64_t v468 = v467; if (!v468) {
if (v395 < 0 || v395 >= v355.length) {fprintf(stderr,"line 181: list range out of bounds%c",10); exit(1);}
int64_t v469; memcpy(&v469,v355.store->items+v395*sizeof v469,sizeof v469);
int64_t v470 = v469 != v377;
v468 = v470; }
int64_t v471 = v468; if (!v471) {
if (v395 < 0 || v395 >= v359.length) {fprintf(stderr,"line 181: list range out of bounds%c",10); exit(1);}
int64_t v472; memcpy(&v472,v359.store->items+v395*sizeof v472,sizeof v472);
int64_t v473 = v472 != v463;
v471 = v473; }
if (v471) {
int64_t v474 = 0LL;
if (v474 < 0 || v395 < v474 || v395 > v355.length) {fprintf(stderr,"line 182: list range out of bounds%c",10); exit(1);}
List v475 = list_copy(v355,v474,v395,v395-v474,sizeof(int64_t),0);
List v476 = list_append(v475,&v377,sizeof v377,0);
arcList(v476,1);
arcList(v355,0);
v355 = v476;
arcList(v476,0);
arcList(v475,0);
int64_t v477 = 0LL;
if (v477 < 0 || v395 < v477 || v395 > v359.length) {fprintf(stderr,"line 183: list range out of bounds%c",10); exit(1);}
List v478 = list_copy(v359,v477,v395,v395-v477,sizeof(int64_t),1);
List v479 = list_append(v478,&v463,sizeof v463,1);
arcList(v479,1);
arcList(v359,0);
v359 = v479;
arcList(v479,0);
arcList(v478,0);
}
}
int64_t v480 = 1LL;
v361 = v480;
int64_t v481 = 0LL;
v363 = v481;
int64_t v482 = v391; if (v482) {
int64_t v483 = 0LL;
int64_t v484 = v395 == v483;
v482 = v484; }
v365 = v482;
}
}
arcList(v359,0);
arcList(v355,0);
return v367;
}
static void fn11(String * v485) {
arc(v485,1);
restart: ;
String *v486 = encode(v485);
#ifdef SIGPIPE
void (*handler487)(int) = signal(SIGPIPE,SIG_IGN);
#endif
OptIoError v487 = ioStderr(v486);
#ifdef SIGPIPE
if(!v487.present && handler487!=SIG_ERR) signal(SIGPIPE,handler487);
#endif
(void)v487;
arc(v486,0);
arc(v485,0);
return;
}
static void fn12(int64_t v488) {
restart: ;
int64_t v489 = driverField(v488);
int64_t v490 = v489;
int64_t v491 = 1LL;
int64_t v492 = calc('+',v488,v491,195);
int64_t v493 = driverField(v492);
int64_t v494 = v493;
int64_t v495 = 2LL;
int64_t v496 = calc('+',v488,v495,196);
int64_t v497 = driverField(v496);
int64_t v498 = v497;
int64_t v499 = 3LL;
int64_t v500 = calc('+',v488,v499,197);
int64_t v501 = driverField(v500);
int64_t v502 = v501;
static String literal503 = {0,"\042\154\151\156\145\042\072",7}; String *v503 = &literal503;
Part part504 = view(v503);
char tmp505[21]; Part part505 = decimal(tmp505,v490);
static String literal506 = {0,"\054\042\143\157\154\165\155\156\042\072",10}; String *v506 = &literal506;
Part part507 = view(v506);
char tmp508[21]; Part part508 = decimal(tmp508,v494);
static String literal509 = {0,"\054\042\163\164\141\162\164\042\072",9}; String *v509 = &literal509;
Part part510 = view(v509);
char tmp511[21]; Part part511 = decimal(tmp511,v498);
static String literal512 = {0,"\054\042\145\156\144\042\072",7}; String *v512 = &literal512;
Part part513 = view(v512);
char tmp514[21]; Part part514 = decimal(tmp514,v502);
Part parts515[] = {part504,part505,part507,part508,part510,part511,part513,part514,}; String *v515 = build_string(parts515,8,198,16,7597,7665);
fn11(v515);
arc(v515,0);
return;
}
static int64_t fn13(void) {
restart: ;
int64_t v516 = 12LL;
int64_t v517 = driverField(v516);
int64_t v518 = v517;
static String literal519 = {0,"\173\042\166\145\162\163\151\157\156\042\072\062\054\042\143\157\144\145\042\072\042\105",22}; String *v519 = &literal519;
fn11(v519);
int64_t v520 = 100LL;
int64_t v521 = v518 < v520;
if (v521) {
static String literal522 = {0,"\060",1}; String *v522 = &literal522;
fn11(v522);
}
int64_t v523 = 10LL;
int64_t v524 = v518 < v523;
if (v524) {
static String literal525 = {0,"\060",1}; String *v525 = &literal525;
fn11(v525);
}
char tmp526[21]; Part part526 = decimal(tmp526,v518);
static String literal527 = {0,"\042\054\042\146\151\154\145\042\072",9}; String *v527 = &literal527;
Part part528 = view(v527);
Part parts529[] = {part526,part528,}; String *v529 = build_string(parts529,2,209,16,8006,8026);
fn11(v529);
arc(v529,0);
int64_t v530 = 13LL;
int64_t v531 = driverField(v530);
(void)v531;
static String literal532 = {0,"\054",1}; String *v532 = &literal532;
fn11(v532);
int64_t v533 = 0LL;
fn12(v533);
static String literal534 = {0,"\054\042\155\145\163\163\141\147\145\042\072",11}; String *v534 = &literal534;
fn11(v534);
int64_t v535 = 14LL;
int64_t v536 = driverField(v535);
(void)v536;
static String literal537 = {0,"\054\042\162\145\154\141\164\145\144\042\072\133",12}; String *v537 = &literal537;
fn11(v537);
int64_t v538 = 4LL;
int64_t v539 = driverField(v538);
int64_t v540 = 0LL;
int64_t v541 = v539 != v540;
int64_t v542 = v541;
if (v542) {
static String literal543 = {0,"\173",1}; String *v543 = &literal543;
fn11(v543);
int64_t v544 = 15LL;
int64_t v545 = driverField(v544);
int64_t v546 = 0LL;
int64_t v547 = v545 != v546;
if (v547) {
static String literal548 = {0,"\042\146\151\154\145\042\072",7}; String *v548 = &literal548;
fn11(v548);
int64_t v549 = 16LL;
int64_t v550 = driverField(v549);
(void)v550;
static String literal551 = {0,"\054",1}; String *v551 = &literal551;
fn11(v551);
}
int64_t v552 = 4LL;
fn12(v552);
static String literal553 = {0,"\175",1}; String *v553 = &literal553;
fn11(v553);
}
int64_t v554 = 8LL;
int64_t v555 = driverField(v554);
int64_t v556 = 0LL;
int64_t v557 = v555 != v556;
if (v557) {
if (v542) {
static String literal558 = {0,"\054",1}; String *v558 = &literal558;
fn11(v558);
}
static String literal559 = {0,"\173",1}; String *v559 = &literal559;
fn11(v559);
int64_t v560 = 8LL;
fn12(v560);
static String literal561 = {0,"\175",1}; String *v561 = &literal561;
fn11(v561);
}
static String literal562 = {0,"\135\054\042\145\170\160\145\143\164\145\144\042\072",13}; String *v562 = &literal562;
fn11(v562);
int64_t v563 = 17LL;
int64_t v564 = driverField(v563);
(void)v564;
static String literal565 = {0,"\054\042\162\145\143\145\151\166\145\144\042\072",12}; String *v565 = &literal565;
fn11(v565);
int64_t v566 = 18LL;
int64_t v567 = driverField(v566);
(void)v567;
static String literal568 = {0,"\054\042\163\165\147\147\145\163\164\151\157\156\042\072",14}; String *v568 = &literal568;
fn11(v568);
int64_t v569 = 19LL;
int64_t v570 = driverField(v569);
(void)v570;
static String literal571 = {0,"\175\012",2}; String *v571 = &literal571;
fn11(v571);
int64_t v572 = 1LL;
return v572;
}
static int64_t fn14(int64_t v573) {
restart: ;
int64_t v574 = driverTemporary();
int64_t v575 = v574;
int64_t v576 = 0LL;
int64_t v577 = v575 != v576;
if (v577) {
return v575;
}
int64_t v578 = driverLink();
int64_t v579 = v578;
int64_t v580 = 0LL;
int64_t v581 = v579 == v580;
if (v581) {
if (v573) {
int64_t v582 = driverExecute();
v579 = v582;
}
else {
int64_t v583 = driverCases();
v579 = v583;
}
}
int64_t v584 = driverCleanup();
int64_t v585 = v584;
int64_t v586 = 0LL;
int64_t v587 = v579 == v586;
if (v587) {
return v585;
}
return v579;
}
static int64_t fn15(void) {
restart: ;
int64_t v588 = 0LL;
IoResult v589 = ioArgument(v588);
String * v590 = v589.r0;
OptIoError v591 = v589.r1;
int64_t v592 = v591.present;
if (v592) {
int64_t v593 = 2LL;
arc(v590,0);
return v593;
}
static String literal594 = {0,"\162\145\156\144\145\162",6}; String *v594 = &literal594;
int64_t v595 = same(v590,v594);
if (v595) {
int64_t v596 = fn13();
arc(v590,0);
return v596;
}
static String literal597 = {0,"\146\157\162\155\141\164",6}; String *v597 = &literal597;
int64_t v598 = same(v590,v597);
if (v598) {
int64_t v599 = fn10();
arc(v590,0);
return v599;
}
static String literal600 = {0,"\146\155\164",3}; String *v600 = &literal600;
int64_t v601 = same(v590,v600);
int64_t v602 = v601; if (!v602) {
static String literal603 = {0,"\146\155\164\055\144\162\151\166\145\162",10}; String *v603 = &literal603;
int64_t v604 = same(v590,v603);
v602 = v604; }
if (v602) {
int64_t v605 = driverFormat();
arc(v590,0);
return v605;
}
static String literal606 = {0,"\164\157\153\145\156\163",6}; String *v606 = &literal606;
int64_t v607 = same(v590,v606);
int64_t v608 = v607; if (!v608) {
static String literal609 = {0,"\160\141\162\163\145",5}; String *v609 = &literal609;
int64_t v610 = same(v590,v609);
v608 = v610; }
int64_t v611 = v608; if (!v611) {
static String literal612 = {0,"\164\171\160\145\143\150\145\143\153",9}; String *v612 = &literal612;
int64_t v613 = same(v590,v612);
v611 = v613; }
if (v611) {
int64_t v614 = driverScan();
arc(v590,0);
return v614;
}
static String literal615 = {0,"\160\141\162\151\164\171",6}; String *v615 = &literal615;
int64_t v616 = same(v590,v615);
if (v616) {
int64_t v617 = driverParity();
arc(v590,0);
return v617;
}
static String literal618 = {0,"\143\157\156\146\157\162\155\141\156\143\145",11}; String *v618 = &literal618;
int64_t v619 = same(v590,v618);
if (v619) {
int64_t v620 = driverConformance();
arc(v590,0);
return v620;
}
static String literal621 = {0,"\162\165\156",3}; String *v621 = &literal621;
int64_t v622 = same(v590,v621);
if (v622) {
int64_t v623 = 2LL;
IoResult v624 = ioArgument(v623);
String * v625 = v624.r0;
OptIoError v626 = v624.r1;
int64_t v627 = v626.present;
if (v627) {
IoError v628 = {.tag=0};
IoError v629 = v626.value;
int64_t v630 = !equalIoError(v629,v628);
if (v630) {
int64_t v631 = driverUsage();
arc(v625,0);
arc(v590,0);
return v631;
}
}
else {
static String literal632 = {0,"\055\055",2}; String *v632 = &literal632;
int64_t v633 = !same(v625,v632);
if (v633) {
int64_t v634 = driverUsage();
arc(v625,0);
arc(v590,0);
return v634;
}
}
arc(v625,0);
}
int64_t v635 = driverOpen();
int64_t v636 = v635;
int64_t v637 = 0LL;
int64_t v638 = v636 != v637;
if (v638) {
arc(v590,0);
return v636;
}
static String literal639 = {0,"\162\145\163\157\154\166\145",7}; String *v639 = &literal639;
int64_t v640 = same(v590,v639);
if (v640) {
int64_t v641 = driverResolve();
arc(v590,0);
return v641;
}
static String literal642 = {0,"\144\145\163\143\162\151\142\145",8}; String *v642 = &literal642;
int64_t v643 = same(v590,v642);
int64_t v644 = v643; if (!v644) {
static String literal645 = {0,"\143\157\156\164\145\170\164",7}; String *v645 = &literal645;
int64_t v646 = same(v590,v645);
v644 = v646; }
if (v644) {
int64_t v647 = driverCheck();
(void)v647;
int64_t v648 = driverInspect();
arc(v590,0);
return v648;
}
static String literal649 = {0,"\154\141\171\157\165\164",6}; String *v649 = &literal649;
int64_t v650 = same(v590,v649);
if (v650) {
int64_t v651 = driverCheck();
(void)v651;
int64_t v652 = driverLayout();
arc(v590,0);
return v652;
}
static String literal653 = {0,"\151\162",2}; String *v653 = &literal653;
int64_t v654 = same(v590,v653);
int64_t v655 = v654; if (!v655) {
static String literal656 = {0,"\151\162\055\157\160\164",6}; String *v656 = &literal656;
int64_t v657 = same(v590,v656);
v655 = v657; }
int64_t v658 = v655; if (!v658) {
static String literal659 = {0,"\145\155\151\164\055\151\162",7}; String *v659 = &literal659;
int64_t v660 = same(v590,v659);
v658 = v660; }
if (v658) {
int64_t v661 = driverCheck();
(void)v661;
int64_t v662 = driverIr();
arc(v590,0);
return v662;
}
static String literal663 = {0,"\143\150\145\143\153",5}; String *v663 = &literal663;
int64_t v664 = same(v590,v663);
if (v664) {
int64_t v665 = 2LL;
IoResult v666 = ioArgument(v665);
String * v667 = v666.r0;
OptIoError v668 = v666.r1;
int64_t v669 = driverCheck();
int64_t v670 = v669;
int64_t v671 = v668.present;
if (v671) {
arc(v667,0);
arc(v590,0);
return v670;
}
static String literal672 = {0,"\055\055\163\164\141\164\163",7}; String *v672 = &literal672;
int64_t v673 = same(v667,v672);
if (v673) {
int64_t v674 = driverStats();
arc(v667,0);
arc(v590,0);
return v674;
}
static String literal675 = {0,"\173\042\166\145\162\163\151\157\156\042\072\062\054\042\145\162\162\157\162\163\042\072\133\135\175\012",26}; String *v675 = &literal675;
String *v676 = encode(v675);
#ifdef SIGPIPE
void (*handler677)(int) = signal(SIGPIPE,SIG_IGN);
#endif
OptIoError v677 = ioStdout(v676);
#ifdef SIGPIPE
if(!v677.present && handler677!=SIG_ERR) signal(SIGPIPE,handler677);
#endif
OptIoError v678 = v677;
arc(v676,0);
int64_t v679 = v678.present;
if (v679) {
int64_t v680 = 2LL;
arc(v667,0);
arc(v590,0);
return v680;
}
int64_t v681 = 0LL;
arc(v667,0);
arc(v590,0);
return v681;
}
int64_t v682 = driverGenerate();
int64_t v683 = v682;
int64_t v684 = 0LL;
int64_t v685 = v683 != v684;
if (v685) {
arc(v590,0);
return v683;
}
static String literal686 = {0,"\145\155\151\164\055\143",6}; String *v686 = &literal686;
int64_t v687 = same(v590,v686);
int64_t v688 = v687; if (!v688) {
static String literal689 = {0,"\144\162\151\166\145\162\055\143",8}; String *v689 = &literal689;
int64_t v690 = same(v590,v689);
v688 = v690; }
if (v688) {
int64_t v691 = driverPublish();
arc(v590,0);
return v691;
}
static String literal692 = {0,"\142\165\151\154\144",5}; String *v692 = &literal692;
int64_t v693 = same(v590,v692);
if (v693) {
int64_t v694 = driverDestination();
int64_t v695 = v694;
int64_t v696 = 0LL;
int64_t v697 = v695 != v696;
if (v697) {
arc(v590,0);
return v695;
}
int64_t v698 = driverLink();
arc(v590,0);
return v698;
}
static String literal699 = {0,"\145\170\160\154\141\151\156",7}; String *v699 = &literal699;
int64_t v700 = same(v590,v699);
if (v700) {
int64_t v701 = driverFlush();
arc(v590,0);
return v701;
}
static String literal702 = {0,"\162\165\156",3}; String *v702 = &literal702;
int64_t v703 = same(v590,v702);
int64_t v704 = fn14(v703);
arc(v590,0);
return v704;
}
int main(int argc,char **argv){ioCount=argc-1;ioArgs=argv+1;
int64_t v705 = fn15();
ioStatus(v705);
#ifdef ARNIE_LIST_STATS
fprintf(stderr,"LIST copied_bytes=%zu capacity_changes=%zu%c",list_copied_bytes,list_capacity_changes,10);
#endif
#ifdef ARNIE_ARC_STATS
if(arc_report())return 1;
#endif
return ioExit;
return 0;
}
