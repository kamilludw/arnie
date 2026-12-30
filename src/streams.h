// IR: io
#ifndef _DARWIN_C_SOURCE
#define _DARWIN_C_SOURCE 1
#endif
#include <fcntl.h>
// A POSIX wrapper may already have included fcntl.h without Darwin extensions.
#if defined(__APPLE__) && !defined(F_SETNOSIGPIPE)
#define F_SETNOSIGPIPE 73
#endif
#include <unistd.h>
#include <sys/stat.h>
typedef struct Stream Stream;
struct Stream {
    Stream *next, *newer, *child[2];
#ifdef ARNIE_XML
    struct XmlReader *xml;
#endif
#ifdef ARNIE_SQL
#ifdef ARNIE_SQL_POOL
    struct SqlPool *pool;
    int64_t deadline;
#endif
    sqlite3 *database;
    sqlite3_stmt *statement;
    uint64_t unbound;
    int step, constraint;
#endif
    FILE *file;
#ifdef ARNIE_FIXTURES
    size_t chunk;
#endif
    struct Http *http;
    int64_t id, offset;
    int writing, failed, borrowed, fd, listener, live;
    uint64_t line, field, issue_line;
    const char *issue, *json_issue;
    int64_t json_offset;
};
typedef struct { int64_t r0; OptIoError r1; } IoHandle;
#ifdef ARNIE_HTTP_THREADS
// Handle stacks are private, but integers must never alias across stacks.
static _Thread_local Stream *streams, *ioRoot;
static _Atomic int64_t ioSerial;
static int64_t ioNewId(void) {
    int64_t old = ioSerial;
    while (old < INT64_MAX) {
        if (atomic_compare_exchange_weak(&ioSerial,&old,old+1)) return old+1;
    }
    return 0;
}
#else
static Stream *streams, *ioRoot;
static int64_t ioSerial;

// Callers check exhaustion before acquiring the underlying resource.
static int64_t ioNewId(void) {
    if (ioSerial == INT64_MAX) return 0;
    ioSerial = arnie_runtime_next(ioSerial);
    return ioSerial;
}
#endif

// IR: io
// Each edge consumes one serial bit, low bit first to spread consecutive IDs.
// Every node stores a live handle. Even sparse serials need at most 64 probes.
static Stream **ioFind(int64_t id) {
    Stream **p = &ioRoot;
    uint64_t bits = (uint64_t)id;
    while (*p && (*p)->id != id) {
        p = &(*p)->child[bits & 1];
        bits >>= 1;
    }
    return p;
}

static void ioIndex(Stream *s) {
    *ioFind(s->id) = s;
    if (s->next) s->next->newer = s;
}

static void ioDetach(Stream **slot) {
    Stream *s = *slot;
    if (s->newer) s->newer->next = s->next;
    else streams = s->next;
    if (s->next) s->next->newer = s->newer;

    // Any descendant shares the path to this slot. Move a leaf here so
    // the remaining subtrees keep their depth and test the same bits.
    Stream **leaf = slot;
    while ((*leaf)->child[0] || (*leaf)->child[1])
        leaf = &(*leaf)->child[(*leaf)->child[0] == NULL];
    Stream *replacement = *leaf;
    *leaf = NULL;
    if (replacement != s) {
        replacement->child[0] = s->child[0];
        replacement->child[1] = s->child[1];
        *slot = replacement;
    }
}

static IoHandle ioOpen(String *path, int writing) {
    if (memchr(path->bytes,0,path->length)) return (IoHandle){0,ioPathError};
    if (ioSerial == INT64_MAX) return (IoHandle){0,ioOpenError};
    FILE *file =
#ifdef ARNIE_FIXTURES
        fixtureActive ? (writing ? NULL : fixtureOpen(path)) :
#endif
        fopen(path->bytes,writing ? "wb" : "rb");
    if (!file) return (IoHandle){0,ioOpenError};
    // Protect buffered submissions and the final flush without changing SIGPIPE.
    if (writing && fcntl(fileno(file),F_SETNOSIGPIPE,1) < 0) {
        fclose(file);
        return (IoHandle){0,ioOpenError};
    }
    int fd = writing ? -1 : fileno(file);
    int live = 0;
    if (fd >= 0) {
        struct stat info;
        int failed = fstat(fd,&info);
        if (!failed && S_ISDIR(info.st_mode)) {
            fclose(file);
            return (IoHandle){0,ioOpenError};
        }
        live = failed || !S_ISREG(info.st_mode);
    }
    Stream *s = malloc(sizeof *s);
    if (!s) { fclose(file); return (IoHandle){0,ioOpenError}; }
    *s = (Stream){.next=streams,.file=file,.id=ioNewId(),.writing=writing,.fd=-1,.line=1,.live=live};
    if (!s->id) { fclose(file); free(s); return (IoHandle){0,ioOpenError}; }
    streams = s;
    ioIndex(s);
#ifdef ARNIE_FIXTURES
    if (fixtureActive) s->chunk = (size_t)fixturePath(path,0)->chunk;
#endif
    return (IoHandle){s->id,{0}};
}
static IoHandle ioReader(String *path) { return ioOpen(path,0); }
static IoHandle ioWriter(String *path) { return ioOpen(path,1); }

enum { streamExclusive = 2 };
static Stream *ioFile(int64_t id) {
    Stream *s = *ioFind(id);
    return s && s->file && s->borrowed != streamExclusive ? s : NULL;
}

static IoHandle ioOffset(int64_t id) {
    Stream *s = ioFile(id);
    return s ? (IoHandle){s->offset,{0}} : (IoHandle){0,ioArgumentError};
}

// IR: io
// Darwin stdio owns read-ahead, including bytes left by line and chunk calls.
// Permit one refill, then drain only the bytes getc can return without another.
static size_t ioAvailable(FILE *file, char *buffer, size_t count) {
    int first = fgetc(file);
    if (first == EOF) return 0;
    buffer[0] = (char)first;
    size_t left = file->_r > 0 ? (size_t)file->_r : 0;
    if (left >= count) left = count-1;
    return 1 + fread(buffer+1,1,left,file);
}

enum { streamFill, streamRetry, streamSome };
static size_t ioReceiveBytes(Stream *s, char *buffer, size_t count, int mode) {
#ifdef ARNIE_FIXTURES
    if (mode != streamFill && s->chunk && count>s->chunk) count = s->chunk;
#endif
    if (count > (size_t)(INT64_MAX - s->offset)) s->failed = 1;
    if (s->failed) return 0;
    size_t n = mode == streamSome && s->live && count
        ? ioAvailable(s->file,buffer,count) : fread(buffer,1,count,s->file);
    s->offset += (int64_t)n;
    for (size_t i=0; i<n; ++i) if (buffer[i] == 10) ++s->line;
    if (ferror(s->file) || ((mode == streamFill || !n) && n < count && !feof(s->file)))
        s->failed = 1;
    return n;
}

static IoResult ioReceive(int64_t id, int64_t count, int mode) {
    Stream *s = ioFile(id);
    if (!s || s->writing || count < 0 || count > 65536)
        return (IoResult){&ioEmpty,ioArgumentError};
    char buffer[65536];
    size_t n = ioReceiveBytes(s,buffer,(size_t)count,mode);
    if (s->failed) return (IoResult){&ioEmpty,ioReadError};
    Part part = {buffer,n};
    return (IoResult){n ? build_string(&part,1,0,0,0,0) : &ioEmpty,{0}};
}

static IoResult ioReadChunk(int64_t id, int64_t count) { return ioReceive(id,count,streamFill); }
static IoResult ioReadSome(int64_t id, int64_t count) { return ioReceive(id,count,streamSome); }

// IR: -
// Each FILE is private to its I/O thread. Use the shared stdio cursor
// without taking the stream lock for every buffered byte.
static int ioReadByte(Stream *s) {
    if (s->offset == INT64_MAX) s->failed = 1;
    if (s->failed) return EOF;
    int c = getc_unlocked(s->file);
    if (c != EOF) ++s->offset;
    else if (ferror(s->file) || !feof(s->file)) s->failed = 1;
    return c;
}

typedef struct { String *r0; int r1; OptIoError r2; } IoLine;

static IoLine ioReadExact(int64_t id, int64_t count) {
    Stream *s = ioFile(id);
    if (!s || s->writing || count < 0 || count > 65536)
        return (IoLine){&ioEmpty,0,ioArgumentError};
    if (s->failed) return (IoLine){&ioEmpty,0,ioReadError};
    char buffer[65536];
    size_t used = 0;
    while (used < (size_t)count) {
        size_t n = ioReceiveBytes(s,buffer+used,(size_t)count-used,streamRetry);
        if (s->failed || (!n && used)) return (IoLine){&ioEmpty,0,ioReadError};
        if (!n) return (IoLine){&ioEmpty,0,{0}};
        used += n;
    }
    Part part = {buffer,used};
    return (IoLine){used ? build_string(&part,1,0,0,0,0) : &ioEmpty,1,{0}};
}

static IoLine ioReadLine(int64_t id, int64_t limit) {
    Stream *s = ioFile(id);
    if (!s || s->writing || limit < 0 || limit > 65536)
        return (IoLine){&ioEmpty,0,ioArgumentError};
    size_t used = 0, capacity = (size_t)limit + 1;
    char *buffer = malloc(capacity);
    if (!buffer) abort();
    int c;
    // Keep room for a possible CR. Drain even after a definite overflow.
    while ((c = ioReadByte(s)) != EOF && c != 10) {
        if (used < capacity) buffer[used] = (char)c;
        if (used <= capacity) ++used;
    }
    if (c == 10) {
        ++s->line;
        if (used && used <= capacity && buffer[used-1] == 13) --used;
    }
    IoLine result = {&ioEmpty,0,{0}};
    if (s->failed) result.r2 = ioReadError;
    else if (used > (size_t)limit) result.r2 = ioArgumentError;
    else {
        Part part = {buffer,used};
        if (used) result.r0 = build_string(&part,1,0,0,0,0);
        result.r1 = used || c == 10;
    }
    free(buffer);
    return result;
}

// IR: io
static IoHandle ioSubmitBytes(Stream *s, const char *bytes, size_t count, int allow_short) {
    if (allow_short && count > 65536) count = 65536;
    if (count > (size_t)(INT64_MAX - s->offset)) s->failed = 1;
    if (s->failed)
        return (IoHandle){0,ioWriteError};
    size_t n = fwrite(bytes,1,count,s->file);
    s->offset += (int64_t)n;
    if (ferror(s->file) || ((!allow_short || !n) && n < count)) {
        s->failed = 1;
        return (IoHandle){0,ioWriteError};
    }
    return (IoHandle){(int64_t)n,{0}};
}
static IoHandle ioSubmit(int64_t id, String *data, int allow_short) {
    Stream *s = ioFile(id);
    if (!s || !s->writing) return (IoHandle){0,ioArgumentError};
    return ioSubmitBytes(s,data->bytes,data->length,allow_short);
}
static OptIoError ioWriteChunk(int64_t id, String *data) { return ioSubmit(id,data,0).r1; }
static IoHandle ioWriteSome(int64_t id, String *data) {
    return ioSubmit(id,data,1);
}

// IR: -
static IoHandle ioCopy(int64_t reader, int64_t writer, int64_t limit) {
    Stream *r = ioFile(reader), *w = ioFile(writer);
    if (!r || r->writing || !w || !w->writing || limit < 0)
        return (IoHandle){0,ioArgumentError};
    if (r->failed) return (IoHandle){0,ioReadError};
    if (w->failed) return (IoHandle){0,ioWriteError};
    char buffer[65536];
    int64_t total = 0;
    while (total < limit) {
        int64_t left = limit - total;
        size_t count = left < (int64_t)sizeof buffer ? (size_t)left : sizeof buffer;
        size_t n = ioReceiveBytes(r,buffer,count,streamRetry);
        if (r->failed) return (IoHandle){0,ioReadError};
        if (!n) break;
        for (size_t sent = 0; sent < n;) {
            IoHandle step = ioSubmitBytes(w,buffer+sent,n-sent,1);
            if (step.r1.present) return step;
            sent += (size_t)step.r0;
        }
        total += (int64_t)n;
    }
    return (IoHandle){total,{0}};
}

// IR: io
#ifdef ARNIE_SQL_POOL
static OptIoError sqlPoolClose(Stream **link);
#endif
static OptIoError ioClose(int64_t id) {
    Stream **p = ioFind(id);
    Stream *s = *p;
    if (!s || s->borrowed) return ioArgumentError;
    int failed;
#ifdef ARNIE_SQL
#ifdef ARNIE_SQL_POOL
    if (s->pool) return sqlPoolClose(p);
#endif
    if (s->database) {
        // SQLITE_BUSY leaves the connection valid until its statements close.
        if (sqlite3_close(s->database) != SQLITE_OK) return ioArgumentError;
        failed = 0;
    } else if (s->statement) failed = sqlite3_finalize(s->statement) != SQLITE_OK;
    else
#endif
        failed = s->file ? fclose(s->file) || s->failed : close(s->fd);
    ioDetach(p);
    OptIoError error = s->writing ? ioWriteError : ioReadError;
    free(s->http);
#ifdef ARNIE_XML
    free(s->xml);
#endif
    free(s);
    return failed ? error : (OptIoError){0};
}

// Only explicit completion can return a close error to the caller.
static void ioCleanup(int64_t mark) {
    while (streams && streams->id > mark) ioClose(streams->id);
}
