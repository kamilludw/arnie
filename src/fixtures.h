// Nodes stay at stable addresses while readers and walk callbacks borrow them.
#include <errno.h>
#define ARNIE_FIXTURES 1
typedef struct Fixture Fixture;
struct Fixture {
    Fixture *next, *children;
    String *name, *data;
    int64_t chunk, failure;
    int close_error;
};
static Fixture fixtureRoot;
static int fixtureActive;

static void fixtureFree(Fixture *node) {
    while (node) {
        Fixture *next = node->next;
        fixtureFree(node->children);
        arc(node->name,0);
        if (node->data) arc(node->data,0);
        free(node);
        node = next;
    }
}

static void fixtureClear(void) {
    fixtureFree(fixtureRoot.children);
    fixtureRoot.children = NULL;
    fixtureActive = 0;
}

// Validate the entire path before inserting any implicit directories.
static Fixture *fixturePath(String *path, int create) {
    if (!create && !strcmp(path->bytes,".")) return &fixtureRoot;
    const char *start = path->bytes;
    int depth = 0;
    for (size_t i=0; i<=path->length; i++) {
        if (i<path->length && path->bytes[i]!='/') continue;
        size_t n = (size_t)(path->bytes+i-start);
        if (!n || (n==1 && *start=='.') || (n==2 && !memcmp(start,"..",2)) ||
            ++depth>128) return NULL;
        start = path->bytes+i+1;
    }
    Fixture *parent = &fixtureRoot;
    start = path->bytes;
    for (;;) {
        const char *slash = strchr(start,'/');
        size_t n = slash ? (size_t)(slash-start) : strlen(start);
        Fixture **slot = &parent->children;
        while (*slot && strncmp((*slot)->name->bytes,start,n)<0)
            slot = &(*slot)->next;
        Fixture *node = *slot;
        if (!node || node->name->length!=n || memcmp(node->name->bytes,start,n)) {
            if (!create) return NULL;
            node = calloc(1,sizeof *node);
            if (!node) abort();
            Part p = {start,n};
            node->name = build_string(&p,1,0,0,0,0);
            node->next = *slot;
            *slot = node;
        } else if (create && !slash) return NULL;
        if (!slash) return node;
        if (node->data) return NULL;
        parent = node;
        start = slash+1;
    }
}

static OptIoError ioFixture(String *path, String *data, int64_t chunk, int64_t failure, int close_error) {
    fixtureActive = 1;
    if (chunk<0 || chunk>65536 || failure < -1) return ioArgumentError;
    if (memchr(path->bytes,0,path->length)) return ioPathError;
    Fixture *node = fixturePath(path,1);
    if (!node) return ioPathError;
    arc(data,1);
    node->data = data;
    node->chunk = chunk;
    node->failure = failure;
    node->close_error = close_error;
    return (OptIoError){0};
}

// Use Darwin stdio cookies so even byte readers and codecs share the cursor.
// The POSIX prelude includes stdio before host feature discovery.
extern FILE *funopen(const void *, int (*)(void *,char *,int),
                     int (*)(void *,const char *,int),
                     fpos_t (*)(void *,fpos_t,int), int (*)(void *));
typedef struct { Fixture *node; size_t pos; } FixtureReader;

static int fixtureRead(void *context, char *out, int count) {
    FixtureReader *reader = context;
    Fixture *node = reader->node;
    size_t end = node->data->length;
    if (node->failure>=0 && (uint64_t)node->failure<=end) {
        end = (size_t)node->failure;
        if (reader->pos==end) { errno = EIO; return -1; }
    }
    size_t n = end-reader->pos;
    if (n>(size_t)count) n = (size_t)count;
    memcpy(out,node->data->bytes+reader->pos,n);
    reader->pos += n;
    return (int)n;
}

static int fixtureClose(void *context) {
    FixtureReader *reader = context;
    int failed = reader->node->close_error;
    free(reader);
    if (failed) { errno = EIO; return -1; }
    return 0;
}

static FILE *fixtureOpen(String *path) {
    Fixture *node = fixturePath(path,0);
    if (!node || !node->data) return NULL;
    FixtureReader *reader = calloc(1,sizeof *reader);
    if (!reader) abort();
    reader->node = node;
    FILE *file = funopen(reader,fixtureRead,NULL,NULL,fixtureClose);
    if (!file) free(reader);
    return file;
}
