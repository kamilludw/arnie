#include <fcntl.h>

typedef struct {
    int64_t (*visit)(void *,String *,mode_t);
    void *context;
    int64_t count, limit;
} Walk;

static int walkOpen(int parent, const char *name) {
    return openat(parent,name,O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
}

// Consume fd even when fdopendir fails. Keep the parent open across
// visits so a changed pathname cannot redirect a later child lookup.
static OptIoError walkDirectory(Walk *walk, int fd, String *prefix, int64_t depth) {
    DIR *dir = fdopendir(fd);
    if (!dir) {
        close(fd);
        return ioOpenError;
    }
    IoNames names = directoryNames(dir);
    OptIoError error = names.r1;
    for (int64_t i=0; !error.present && i<names.r0.length && walk->count<walk->limit; ++i) {
        String *name = ((String **)names.r0.store->items)[i];
        struct stat st;
        if (fstatat(dirfd(dir),name->bytes,&st,AT_SYMLINK_NOFOLLOW)) {
            error = ioOpenError;
            break;
        }
        String *path = ioJoin(prefix,name);
        int64_t action = walk->visit(walk->context,path,st.st_mode);
        ++walk->count;
        if (action == 2) walk->limit = walk->count;
        else if (action < 0 || action > 2) error = ioArgumentError;
        else if (!action && S_ISDIR(st.st_mode) && depth>1 && walk->count<walk->limit) {
            int child = walkOpen(dirfd(dir),name->bytes);
            error = child < 0 ? ioOpenError : walkDirectory(walk,child,path,depth-1);
        }
        arc(path,0);
    }
    arcList(names.r0,0);
    if (closedir(dir) && !error.present) error = ioReadError;
    return error;
}

#ifdef ARNIE_FIXTURES
static OptIoError fixtureWalk(Walk *walk, Fixture *dir, String *prefix, int64_t depth) {
    OptIoError error = {0};
    for (Fixture *n=dir->children; n && walk->count<walk->limit; n=n->next) {
        String *path = ioJoin(prefix,n->name);
        int64_t action = walk->visit(walk->context,path,n->data ? S_IFREG : S_IFDIR);
        ++walk->count;
        if (action == 2) walk->limit = walk->count;
        else if (action < 0 || action > 2) error = ioArgumentError;
        else if (!action && !n->data && depth>1)
            error = fixtureWalk(walk,n,path,depth-1);
        arc(path,0);
        if (error.present) break;
    }
    return error;
}
#endif

static IoMetadata walkRoot(String *root, int64_t depth, Walk *walk) {
    int64_t limit = walk->limit;
    if (depth < 0 || depth > 128 || limit < 0) return (IoMetadata){0,ioArgumentError};
    if (!root->length || memchr(root->bytes,0,root->length)) return (IoMetadata){0,ioPathError};
#ifdef ARNIE_FIXTURES
    if (fixtureActive) {
        Fixture *dir = fixturePath(root,0);
        if (!dir || dir->data) return (IoMetadata){0,ioOpenError};
        OptIoError error = {0};
        if (depth && limit) error = fixtureWalk(walk,dir,&ioEmpty,depth);
        return (IoMetadata){error.present ? 0 : walk->count,error};
    }
#endif
    // O_NOFOLLOW applies to the last component only. Open each in turn.
    int fd = walkOpen(AT_FDCWD,root->bytes[0] == '/' ? "/" : ".");
    char *copy = strdup(root->bytes), *state;
    if (!copy) abort();
    OptIoError error = {0};
    for (char *part=strtok_r(copy,"/",&state); fd>=0 && part; part=strtok_r(NULL,"/",&state)) {
        int next = walkOpen(fd,part);
        if (close(fd)) {
            if (next>=0) close(next);
            error = ioReadError;
            break;
        }
        fd = next;
    }
    free(copy);
    if (error.present) return (IoMetadata){0,error};
    if (fd<0) return (IoMetadata){0,ioOpenError};
    if (depth && limit) error = walkDirectory(walk,fd,&ioEmpty,depth);
    else if (close(fd)) error = ioReadError;
    return (IoMetadata){error.present ? 0 : walk->count,error};
}

static int64_t walkEntry(void *context, String *path, mode_t mode) {
    String *kind = fileKind(mode);
    int64_t action = walkVisit(*(WalkVisitor *)context,path,kind);
    arc(kind,0);
#ifdef ARNIE_EXITING
    if (ARNIE_EXITING) return 2;
#endif
    return action;
}

static IoMetadata ioWalk(String *root, int64_t depth, int64_t limit, WalkVisitor visitor) {
    Walk walk = {walkEntry,&visitor,0,limit};
    return walkRoot(root,depth,&walk);
}
