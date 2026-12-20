// A manifest at the operand root opts the reachable graph into project mode.
static char *manifests[MAX_FILES];
static char project_name[64];

static void read_identity(int id) {
    if (id && !manifests[0]) return;
    char *dir = modules[id].directory;
    char *file = join(dir,"arnie.mod");
    struct stat st;
    if (lstat(file,&st)) {
        if (errno != ENOENT) { perror(file); exit(2); }
        if (!id) return;
        fail(7,"missing module manifest");
    }
    if (!S_ISREG(st.st_mode)) fail(7,"expected regular module manifest");
    FILE *f = fopen(file,"rb");
    if (!f) { perror(file); exit(2); }
    char data[7+255+2];
    size_t n = fread(data,1,sizeof data,f);
    bool error = ferror(f);
    if (fclose(f) || error) { perror(file); exit(2); }
    if (n<9 || n==sizeof data || memcmp(data,"module ",7) ||
        data[n-1]!='\n' || memchr(data,0,n))
        fail(7,"invalid module manifest");
    data[n-1] = 0;
    char *identity = data+7;
    if (!id) {
        if (!screaming(identity) || strlen(identity)>63) fail(7,"invalid module manifest");
        strcpy(project_name,identity);
    } else {
        const char *relative = dir+strlen(modules[0].directory)+1;
        char expected[256];
        if (snprintf(expected,sizeof expected,"%s.%s",project_name,relative)>255)
            fail(8,"module identity exceeds 255 bytes");
        for (char *p=expected; *p; p++) if (*p=='/') *p='.';
        if (strcmp(expected,identity)) fail(7,"module identity mismatch");
    }
    manifests[id] = file;
}

static void validate_root(void) {
    read_identity(0);
    if (!manifests[0]) return;
    const char *slash = strrchr(inputs[0].file,'/');
    if (input_count!=1 || strcmp(slash ? slash+1 : inputs[0].file,"main.arn"))
        fail(7,"project root requires only main.arn");
}
