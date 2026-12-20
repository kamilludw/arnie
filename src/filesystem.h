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
    // A missing destination must never double as the staging file.
    if (path->bytes[prefix] == '.') tmp[prefix] = '_';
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

#include <sys/stat.h>
typedef struct { int64_t r0; OptIoError r1; } IoMetadata;

static IoMetadata ioSize(String *path) {
    if (memchr(path->bytes,0,path->length)) return (IoMetadata){0,ioPathError};
    struct stat st;
    if (lstat(path->bytes,&st)) return (IoMetadata){0,ioOpenError};
    return (IoMetadata){st.st_size,{0}};
}

static IoResult ioKind(String *path) {
    if (memchr(path->bytes,0,path->length)) return (IoResult){&ioEmpty,ioPathError};
    struct stat st;
    if (lstat(path->bytes,&st)) return (IoResult){&ioEmpty,ioOpenError};
    Part kind = text_part(S_ISREG(st.st_mode) ? "file" : S_ISDIR(st.st_mode) ? "directory" :
                          S_ISLNK(st.st_mode) ? "link" : "other");
    return (IoResult){build_string(&kind,1,0,0,0,0),{0}};
}

static String *ioJoin(String *a, String *b) {
    if (!a->length || (b->length && b->bytes[0] == '/')) {
        arc(b,1);
        return b;
    }
    Part parts[] = {view(a),{"/",b->length && a->bytes[a->length-1] != '/'},view(b)};
    return build_string(parts,3,0,0,0,0);
}
