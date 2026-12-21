typedef struct { PathPattern pattern; List paths; } Glob;

static int64_t globVisit(void *context, String *path, mode_t mode) {
    (void)mode;
    Glob *g = context;
    if (pathMatches(&g->pattern,path)) {
        List next = list_append(g->paths,&path,sizeof path,IO_STRING);
        arcList(g->paths,0);
        g->paths = next;
    }
    return 0;
}

static IoNames ioGlob(String *root, String *pattern, int64_t depth, int64_t limit) {
    Glob g = {0};
    if (!pathCompile(pattern,&g.pattern)) return (IoNames){{0},ioArgumentError};
    Walk walk = {globVisit,&g,0,limit};
    IoMetadata result = walkRoot(root,depth,&walk);
    pathRelease(&g.pattern);
    if (result.r1.present) {
        arcList(g.paths,0);
        return (IoNames){{0},result.r1};
    }
    if (g.paths.length > 1)
        qsort(g.paths.store->items,(size_t)g.paths.length,sizeof(String *),compareNames);
    return (IoNames){g.paths,{0}};
}
