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
static bool has_asset_call;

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
    unsigned char *bytes = resize(NULL,0,n+1,1);
    FILE *f = fopen(file,"rb");
    if (!f) { perror(file); exit(2); }
    bool ok = fread(bytes,1,n,f)==(size_t)n && getc(f)==EOF && !ferror(f);
    if (fclose(f) || !ok) fail(7,"cannot read asset");
    assets[asset_count++] = (Asset){relative,bytes,n};
    asset_bytes += n;
    manifests[manifest_count++] = file;
}

// Static String headers with zero references use the runtime's immortal
// representation. Fixed-width octal escapes preserve every byte including NUL.
static void emit_assets(void) {
    if (!output || (!asset_count && !has_asset_call)) return;
    emit("static OptBytes embedded_asset(String *key){\n");
    for (int i=0; i<asset_count; i++) {
        Asset a = assets[i];
        emit("if(key->length==%zu && !memcmp(key->bytes,\"%s\",%zu)){\n",
             strlen(a.path),a.path,strlen(a.path));
        emit("static String value={.length=%d,.bytes=\"\"",a.size);
        for (int j=0; j<a.size; j+=64) {
            char buf[257];
            int n = a.size-j < 64 ? a.size-j : 64;
            for (int k=0; k<n; k++) sprintf(buf+4*k,"\\%03o",(unsigned)a.data[j+k]);
            emit("\n\"%s\"",buf);
        }
        emit("};return (OptBytes){1,&value};}\n");
    }
    emit("return (OptBytes){0};}\n");
}
