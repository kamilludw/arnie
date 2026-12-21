static IoScope tempScope(String *parent, TempBody body, int directory) {
#ifdef ARNIE_FIXTURES
    if (fixtureActive) return (IoScope){0,{0},ioOpenError};
#endif
    if (!parent->length || memchr(parent->bytes,0,parent->length))
        return (IoScope){0,{0},ioPathError};
    static const char pattern[] = ".arnie.XXXXXXXXXXXX";
    if (parent->length > SIZE_MAX-sizeof pattern-1) abort();
    char *path = malloc(parent->length+1+sizeof pattern);
    if (!path) abort();
    size_t n = parent->length;
    memcpy(path,parent->bytes,n);
    if (path[n-1] != '/') path[n++] = '/';
    memcpy(path+n,pattern,sizeof pattern);
    IoScope result = {0};
    int fd = -1;
    if (directory) {
        if (mkdtemp(path)) {
            fd = open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
            if (fd < 0) rmdir(path);
        }
    } else fd = mkstemp(path);
    if (fd < 0) result.r2 = ioOpenError;
    else {
        Part part = text_part(path);
        String *argument = build_string(&part,1,0,0,0,0);
        result.r0 = tempBody(body,argument);
        arc(argument,0);

        // Hold the original inode across the callback to detect replacements.
        struct stat original, current;
        int failed = fstat(fd,&original) || lstat(path,&current) ||
                     original.st_dev != current.st_dev || original.st_ino != current.st_ino;
        if (directory && !failed) {
            if (tempClear(fd,128) || rmdir(path)) failed = 1;
        } else {
            if (!failed && unlink(path)) failed = 1;
            if (close(fd)) failed = 1;
        }
        if (failed) result.r1 = ioWriteError;
    }
    free(path);
    return result;
}

static IoScope ioWithTempDir(String *parent, TempBody body) {
    return tempScope(parent,body,1);
}

static IoScope ioWithTempFile(String *parent, TempBody body) {
    return tempScope(parent,body,0);
}
