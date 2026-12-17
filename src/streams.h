// IR: io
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
