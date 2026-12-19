#include <unistd.h>

// Stage in the destination directory so rename is the only commit point.
static OptIoError ioReplace(String *path, String *data) {
    if (!path->length || path->bytes[path->length-1] == '/' ||
        memchr(path->bytes,0,path->length)) return ioPathError;
    const char *slash = strrchr(path->bytes,'/');
    size_t prefix = slash ? (size_t)(slash-path->bytes)+1 : 0;
    static const char pattern[] = ".arnie.XXXXXX";
    if (prefix > SIZE_MAX-sizeof pattern) abort();
    char *tmp = malloc(prefix+sizeof pattern);
    if (!tmp) abort();
    memcpy(tmp,path->bytes,prefix);
    memcpy(tmp+prefix,pattern,sizeof pattern);
    int fd = mkstemp(tmp);
    OptIoError error = ioOpenError;
    if (fd >= 0) {
        FILE *file = fdopen(fd,"wb");
        if (!file) close(fd);
        else {
            error = ioSend(file,data,1);
            if (!error.present && rename(tmp,path->bytes)) error = ioWriteError;
        }
        if (error.present) unlink(tmp);
    }
    free(tmp);
    return error;
}
