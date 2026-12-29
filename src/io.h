// IR: io
// Embedded after the language's generated IoError declaration.
#include <signal.h>
#include <sys/stat.h>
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
    const size_t overhead = sizeof(String)+1;
    const size_t limit = SIZE_MAX-overhead < INT64_MAX ? SIZE_MAX-overhead : INT64_MAX;
    size_t used = 0, capacity = 8192;
    struct stat info;
    int fd = fileno(file);
    if (fd>=0 && !fstat(fd,&info) && S_ISREG(info.st_mode) &&
        info.st_size>=0 && (uintmax_t)info.st_size<=limit)
        capacity = (size_t)info.st_size;
    String *data = takeSmall(overhead+capacity);
    int reused = data != NULL;
    if (!data) data = malloc(overhead+capacity);
    if (!data) abort();
    for (;;) {
        // The terminator slot doubles as a one-byte probe for more input.
        size_t n = fread((char *)(data+1)+used,1,capacity-used+1,file);
        used += n;
        if (!n || ferror(file) || feof(file)) break;
        if (used<=capacity) continue;
        if (used>limit) abort();
        capacity = used>limit/2 ? limit : 2*used;
        data = realloc(data,overhead+capacity);
        if (!data) abort();
    }
    int failed = ferror(file) || !feof(file);
    if (fclose(file)) failed = 1;
    if (failed) {
        if (reused) dropSmall(data,overhead+capacity);
        else free(data);
        return (IoResult){&ioEmpty,ioReadError};
    }
    if (used>limit) abort();
    if (used!=capacity) {
        data = realloc(data,overhead+used);
        if (!data) abort();
    }
    data = finish_string(data,(char *)(data+1),used,overhead+used,0,0,0,0);
    return (IoResult){data,{0}};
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
