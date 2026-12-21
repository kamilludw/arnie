#include <unistd.h>

// Stage in the destination directory so rename is the only commit point.
static OptIoError ioReplace(String *path, String *data) {
#ifdef ARNIE_FIXTURES
    if (fixtureActive) return ioOpenError;
#endif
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
#ifdef ARNIE_FIXTURES
    if (fixtureActive) {
        Fixture *n = fixturePath(path,0);
        if (!n) return (IoMetadata){0,ioOpenError};
        return (IoMetadata){n->data ? (int64_t)n->data->length : 0,{0}};
    }
#endif
    struct stat st;
    if (lstat(path->bytes,&st)) return (IoMetadata){0,ioOpenError};
    return (IoMetadata){st.st_size,{0}};
}

static String *fileKind(mode_t mode) {
    Part kind = text_part(S_ISREG(mode) ? "file" : S_ISDIR(mode) ? "directory" :
                          S_ISLNK(mode) ? "link" : "other");
    return build_string(&kind,1,0,0,0,0);
}

static IoResult ioKind(String *path) {
    if (memchr(path->bytes,0,path->length)) return (IoResult){&ioEmpty,ioPathError};
#ifdef ARNIE_FIXTURES
    if (fixtureActive) {
        Fixture *n = fixturePath(path,0);
        if (!n) return (IoResult){&ioEmpty,ioOpenError};
        return (IoResult){fileKind(n->data ? S_IFREG : S_IFDIR),{0}};
    }
#endif
    struct stat st;
    if (lstat(path->bytes,&st)) return (IoResult){&ioEmpty,ioOpenError};
    return (IoResult){fileKind(st.st_mode),{0}};
}

static String *ioJoin(String *a, String *b) {
    if (!a->length || (b->length && b->bytes[0] == '/')) {
        arc(b,1);
        return b;
    }
    Part parts[] = {view(a),{"/",b->length && a->bytes[a->length-1] != '/'},view(b)};
    return build_string(parts,3,0,0,0,0);
}

// Keep borrowed components until the final string copy. No C string scans:
// an embedded zero is just another byte in a lexical path.
typedef struct { Part *items; size_t count; int rooted; } PathParts;

static int pathParent(Part p) {
    return p.length == 2 && !memcmp(p.bytes,"..",2);
}

static PathParts pathSplit(String *s) {
    size_t capacity = s->length/2 + 1;
    if (capacity > SIZE_MAX/sizeof(Part)) abort();
    PathParts path = {malloc(capacity*sizeof(Part)),0,s->length && s->bytes[0] == '/'};
    if (!path.items) abort();
    for (size_t i=0; i<s->length;) {
        if (s->bytes[i] == '/') { i++; continue; }
        size_t start = i;
        while (i<s->length && s->bytes[i] != '/') i++;
        Part p = {s->bytes+start,i-start};
        if (p.length == 1 && p.bytes[0] == '.') continue;
        if (pathParent(p)) {
            if (path.count && !pathParent(path.items[path.count-1])) {
                path.count--;
                continue;
            }
            if (path.rooted) continue;
        }
        path.items[path.count++] = p;
    }
    return path;
}

static String *pathRender(int rooted, size_t parents, const Part *items, size_t count) {
    if (parents > SIZE_MAX/2/sizeof(Part)-1 || count > SIZE_MAX/2/sizeof(Part)-1-parents) abort();
    Part *parts = malloc(2*(parents+count+1)*sizeof(Part));
    if (!parts) abort();
    size_t n = 0;
    for (size_t i=0; i<parents+count; i++) {
        if (rooted || i) parts[n++] = (Part){"/",1};
        parts[n++] = i<parents ? (Part){"..",2} : items[i-parents];
    }
    if (!n) parts[n++] = (Part){rooted ? "/" : ".",1};
    String *out = build_string(parts,n,0,0,0,0);
    free(parts);
    return out;
}

static String *ioClean(String *s) {
    PathParts path = pathSplit(s);
    String *out = pathRender(path.rooted,0,path.items,path.count);
    free(path.items);
    return out;
}

static String *ioBase(String *s) {
    size_t end = s->length;
    while (end && s->bytes[end-1] == '/') end--;
    size_t start = end;
    while (start && s->bytes[start-1] != '/') start--;
    Part p = end ? (Part){s->bytes+start,end-start} : (Part){s->length ? "/" : ".",1};
    return build_string(&p,1,0,0,0,0);
}

static String *ioExt(String *s) {
    Part p = {"",0};
    for (size_t i=s->length; i && s->bytes[i-1] != '/'; i--) {
        if (s->bytes[i-1] == '.') {
            p = (Part){s->bytes+i-1,s->length-i+1};
            break;
        }
    }
    return build_string(&p,1,0,0,0,0);
}

static IoResult ioRel(String *base, String *target) {
    PathParts a = pathSplit(base), b = pathSplit(target);
    size_t i = 0;
    while (i<a.count && i<b.count && a.items[i].length == b.items[i].length &&
           !memcmp(a.items[i].bytes,b.items[i].bytes,a.items[i].length)) i++;
    IoResult result = {&ioEmpty,ioPathError};
    // An unmatched base parent would require knowing the current directory.
    if (a.rooted == b.rooted && (i == a.count || !pathParent(a.items[i])))
        result = (IoResult){pathRender(0,a.count-i,b.items+i,b.count-i),{0}};
    free(a.items);
    free(b.items);
    return result;
}
