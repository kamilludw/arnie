// IR: io
// Embedded after the language's generated IoError declaration.
#include <signal.h>
#include <sys/stat.h>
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
    // One spare byte distinguishes EOF at capacity from a longer input.
    size_t used = 0, capacity = 8192, overhead = sizeof(String)+1;
    // A regular file's size is only a hint. Continue to EOF even if it changes.
    struct stat info;
    if (!fstat(fileno(file),&info) && S_ISREG(info.st_mode) && info.st_size >= 0 &&
        (uintmax_t)info.st_size <= SIZE_MAX-overhead && (uintmax_t)info.st_size <= INT64_MAX)
        capacity = (size_t)info.st_size;
    String *data = NULL;
    for (;;) {
        size_t size = overhead + capacity;
        data = arnie_request(realloc(data,size),size);
        if (!data) abort();
        used += fread((char *)(data+1)+used,1,capacity+1-used,file);
        if (used <= capacity) break;
        if (capacity > (SIZE_MAX-overhead)/2 || capacity > INT64_MAX/2) abort();
        capacity = capacity < 4096 ? 8192 : capacity*2;
    }
    int failed = ferror(file) || !feof(file);
    if (fclose(file)) failed = 1;
    if (failed) {
        free(data);
        return (IoResult){&ioEmpty,ioReadError};
    }
    if (used < capacity) {
        size_t size = overhead + used;
        data = arnie_request(realloc(data,size),size);
        if (!data) abort();
    }
    return (IoResult){finish_string(data,used,0,0,0,0),{0}};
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
