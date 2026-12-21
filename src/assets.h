// Snapshot only named regular files. As for sources, the project tree must
// stay stable during compilation, including while producing a build report.
enum { ASSET_BYTES = 1024*1024 };
typedef struct {
    char *path;
    unsigned char *data;
    int size;
} Asset;
static Asset assets[MAX_ASSETS];
static int asset_count, asset_bytes;

static void read_asset(char *name) {
    if (asset_count == MAX_ASSETS) fail(8,"more than 64 assets");
    if (strlen(name)>255) fail(8,"asset path exceeds 255 bytes");
    for (int i=0; i<asset_count; i++)
        if (!strcmp(assets[i].path,name)) fail(7,"duplicate asset path");
    char *file = join(modules[0].directory,name);
    char *relative = file+strlen(modules[0].directory)+1;
    struct stat st;
    for (char *part=relative;;) {
        char *end = strchr(part,'/');
        if (end) *end = 0;
        if (!*part || !strcmp(part,".") || !strcmp(part,"..") ||
            part[strspn(part,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-")])
            fail(7,"invalid asset path");
        if (lstat(file,&st) || (end ? !S_ISDIR(st.st_mode) : !S_ISREG(st.st_mode)))
            fail(7,"expected regular asset without symlinks");
        if (!end) break;
        *end = '/';
        part = end+1;
    }
    if (st.st_size<0 || st.st_size>ASSET_BYTES-asset_bytes)
        fail(8,"assets exceed 1048576 bytes");
    int n = (int)st.st_size;
    unsigned char *bytes = (unsigned char *)path_buffer(n+1);
    FILE *f = fopen(file,"rb");
    if (!f) { perror(file); exit(2); }
    bool ok = fread(bytes,1,n,f)==(size_t)n && getc(f)==EOF && !ferror(f);
    if (fclose(f) || !ok) fail(7,"cannot read asset");
    assets[asset_count++] = (Asset){relative,bytes,n};
    asset_bytes += n;
    manifests[manifest_count++] = file;
}
