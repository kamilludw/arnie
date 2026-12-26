// IR: io
// Embedded after the language's generated IoError declaration.
#include <signal.h>
typedef struct { String *r0; OptIoError r1; } IoResult;
static int ioCount;
#ifdef ARNIE_HTTP_THREADS
static _Thread_local int ioExit;
#else
static int ioExit;
#endif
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

typedef struct { String *r0; int r1; OptIoError r2; } IoLookup;

static IoLookup ioLookupEnv(String *name) {
    if (!name->length || memchr(name->bytes,'=',name->length) ||
        memchr(name->bytes,0,name->length))
        return (IoLookup){&ioEmpty,0,ioArgumentError};
    const char *value = getenv(name->bytes);
    if (!value) return (IoLookup){&ioEmpty,0,{0}};
    Part p = text_part(value);
    if (utf8_length((const unsigned char *)p.bytes,p.length) < 0)
        return (IoLookup){&ioEmpty,0,ioEncodingError};
    return (IoLookup){build_string(&p,1,0,0,0,0),1,{0}};
}

static IoResult ioRead(String *path) {
    if (memchr(path->bytes,0,path->length))
        return (IoResult){&ioEmpty,ioPathError};
    FILE *file =
#ifdef ARNIE_FIXTURES
        fixtureActive ? fixtureOpen(path) :
#endif
        fopen(path->bytes,"rb");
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
#ifdef ARNIE_FIXTURES
    if (fixtureActive) return ioOpenError;
#endif
    if (memchr(path->bytes,0,path->length)) return ioPathError;
    FILE *file = fopen(path->bytes,"wb");
    return file ? ioSend(file,data,1) : ioOpenError;
}
static OptIoError ioStdout(String *data) { return ioSend(stdout,data,0); }
static OptIoError ioStderr(String *data) { return ioSend(stderr,data,0); }
static void ioStatus(int64_t code) { ioExit = code < 0 || code > 255 ? 1 : (int)code; }
