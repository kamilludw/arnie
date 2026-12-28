// Cache checked module bodies. The generated C preamble and declarations
// remain shared, so changes to global numbering must invalidate all users.
#include <sys/utsname.h>
#include <signal.h>
#include <fcntl.h>
#include "../build/version.inc"
#include <unistd.h>

static struct {
    char *file;
    long start, end;
    bool hit;
} entries[MAX_FILES];
static bool explain, rebuild, trap_path[MAX_FILES];
static FILE *shared_key, *module_key;
static unsigned char graph_digest[CC_SHA256_DIGEST_LENGTH];

static void cache_error(void) {
    perror(cache_dir);
    exit(2);
}

// During discovery capture declarations, including member signatures
// but excluding method bodies. Imports bind names throughout a directory.
static void cache_declaration(void) {
    static bool members;
    // A trap embeds the source path. Invalidate a cached body on rename.
    if (level && !strncmp(cur,"trap",4)) trap_path[input] = true;
    if (!level)
        members = !strncmp(cur,"WHAT'S IN THIS",14) || !strncmp(cur,"WHAT THE HELL ARE YOU",21)
            || !strncmp(cur,"TRUST ME",8) || !strncmp(cur,"YOU ARE JOHN CONNOR",19);
    if (!level || (level == 1 && members))
        if (fprintf(shared_key,"%d %s\n",module,line)<0) cache_error();
}

static uint64_t digest(uint64_t h, const unsigned char *p, size_t n) {
    while (n--) h = (h ^ *p++) * UINT64_C(1099511628211);
    return h;
}

// Hash for lookup, then compare the actual key bytes on every hit.
static bool transfer(FILE *from, long size, FILE *to, FILE *compare, uint64_t *hash) {
    unsigned char block[8192], other[8192];
    while (size > 0) {
        size_t n = size > (long)sizeof block ? sizeof block : (size_t)size;
        if (fread(block,1,n,from)!=n) cache_error();
        if (compare && (fread(other,1,n,compare)!=n || memcmp(block,other,n))) return false;
        if (to && fwrite(block,1,n,to)!=n) cache_error();
        if (hash) *hash = digest(*hash,block,n);
        size -= (long)n;
    }
    return true;
}

static long length(FILE *f) {
    if (fseek(f,0,SEEK_END)) cache_error();
    long n = ftell(f);
    if (n < 0 || fseek(f,0,SEEK_SET)) cache_error();
    return n;
}

// Only reclaim our own temporary name format on a single host. A reused
// PID or a failed permission check leaves cleanup for another build.
static void discard_abandoned_writes(void) {
    DIR *dir = opendir(cache_dir);
    if (!dir) return;
    struct dirent *entry;
    while ((entry = readdir(dir))) {
        const char *name = entry->d_name;
        static const char prefix[] = "pending-arnie-";
        if (strncmp(name,prefix,sizeof prefix-1)) continue;
        const char *owner = name + sizeof prefix-1;
        if (*owner<'1' || *owner>'9') continue;
        char *end;
        errno = 0;
        long pid = strtol(owner,&end,10);
        if (errno || pid>INT_MAX || *end!='-' || strlen(end+1)!=6 ||
            strspn(end+1,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")!=6)
            continue;
        if (kill((pid_t)pid,0)==0 || errno!=ESRCH) continue;
        struct stat st;
        if (!fstatat(dirfd(dir),name,&st,AT_SYMLINK_NOFOLLOW) && S_ISREG(st.st_mode))
            unlinkat(dirfd(dir),name,0);
    }
    closedir(dir);
}

static void prepare_cache(void) {
    struct utsname target;
    if (uname(&target)) cache_error();
    if (!explain && mkdir(cache_dir,0700) && errno != EEXIST) cache_error();
    if (!explain) discard_abandoned_writes();
    shared_key = tmpfile();
    if (!shared_key || fprintf(shared_key,"arnie " ARNIE_VERSION " %s %s names=%d%d cc -target " ARNIE_TARGET " -std=c17 -O2\n",
                               target.sysname,target.machine,strict_names,legacy_names)<0) cache_error();
    for (int i=0; i<asset_count; i++) {
        Asset a = assets[i];
        if (fprintf(shared_key,"asset %s %d\n",a.path,a.size)<0 ||
            fwrite(a.data,1,a.size,shared_key)!=(size_t)a.size) cache_error();
    }
}

static bool read_entry(int id, uint64_t key, long key_size) {
    FILE *f = fopen(entries[id].file,"rb");
    if (!f) return false;
    long size;
    uint64_t expected;
    bool ok = fread(&size,sizeof size,1,f) && fread(&expected,sizeof expected,1,f)
        && size>=0 && transfer(module_key,key_size,NULL,f,NULL);
    long start = ftell(f);
    if (ok && start>=0 && !fseek(f,0,SEEK_END) && ftell(f)-start == size &&
        !fseek(f,start,SEEK_SET)) {
        transfer(f,size,NULL,NULL,&key);
        ok = key == expected && !fseek(f,start,SEEK_SET);
        if (ok) transfer(f,size,output,NULL,NULL);
    } else ok = false;
    fclose(f);
    return ok;
}

static uint64_t make_key(int id, long *size) {
    module_key = tmpfile();
    if (!module_key) cache_error();
    if (!fwrite(graph_digest,sizeof graph_digest,1,module_key)) cache_error();
    if (fprintf(module_key,"module %d\n",id)<0) cache_error();
    for (int i=modules[id].first; i<input_count && inputs[i].module==id; i++) {
        FILE *s = open_input(i);
        long n = length(s);
        if (fprintf(module_key,"%d %ld\n",inputs[i].base,n)<0) cache_error();
        if (trap_path[i] && fprintf(module_key,"trap %zu %s\n",strlen(inputs[i].file),inputs[i].file)<0)
            cache_error();
        transfer(s,n,module_key,NULL,NULL);
        fclose(s);
    }
    *size = length(module_key);
    uint64_t key = UINT64_C(14695981039346656037);
    transfer(module_key,*size,NULL,NULL,&key);
    rewind(module_key);
    return key;
}

static void lookup_cache(void) {
    if (fprintf(shared_key,"features %d%d%d%d%d%d%d%d%d%d%d%d\n",has_fragments,has_listener,has_exit,has_lists,has_maps,has_optional,
                has_interfaces,!!io_error,has_streams,has_tcp,timeout_enabled(),has_tasks)<0) cache_error();
    // Frame each key with one fixed-size digest of the shared declarations.
    CC_SHA256_CTX context;
    CC_SHA256_Init(&context);
    unsigned char block[16384];
    size_t n;
    if (fseek(shared_key,0,SEEK_SET)) cache_error();
    while ((n=fread(block,1,sizeof block,shared_key))) CC_SHA256_Update(&context,block,(CC_LONG)n);
    if (ferror(shared_key)) cache_error();
    CC_SHA256_Final(graph_digest,&context);
    for (int id=0; id<module_count; id++) {
        long size;
        uint64_t key = make_key(id,&size);
        char leaf[32];
        snprintf(leaf,sizeof leaf,"%016" PRIx64 ".body",key);
        entries[id].file = join(cache_dir,leaf);
        entries[id].hit = !rebuild && read_entry(id,key,size);
        fclose(module_key);
        if (explain) printf("%s %s\n",entries[id].hit ? "hit" : "miss",
                            id ? modules[id].directory+strlen(modules[0].directory)+1 : "root");
        // A validated entry proves every import used and every declared
        // effect reachable. Acyclic imports preclude a proof through a caller.
        if (entries[id].hit)
            for (int j=0; j<modules[id].size; j++) modules[id].imports[j].used = true;
    }
}

static void save_cache(void) {
    for (int id=0; id<module_count; id++) {
        if (entries[id].hit) continue;
        long n;
        uint64_t hash = make_key(id,&n);
        char leaf[32];
        snprintf(leaf,sizeof leaf,"%016" PRIx64 ".body",hash);
        if (strcmp(strrchr(entries[id].file,'/')+1,leaf)) {
            fputs("source changed during build\n",stderr);
            exit(2);
        }
        long size = entries[id].end-entries[id].start;
        snprintf(leaf,sizeof leaf,"pending-arnie-%ld-XXXXXX",(long)getpid());
        char *name = join(cache_dir,leaf);
        int fd = mkstemp(name);
        FILE *f = fd<0 ? NULL : fdopen(fd,"wb");
        if (!f || fseek(f,sizeof size+sizeof hash,SEEK_SET)) cache_error();
        transfer(module_key,n,f,NULL,NULL);
        fclose(module_key);
        if (fseek(output,entries[id].start,SEEK_SET)) cache_error();
        transfer(output,size,f,NULL,&hash);
        if (fseek(f,0,SEEK_SET) || !fwrite(&size,sizeof size,1,f) ||
            !fwrite(&hash,sizeof hash,1,f) || fclose(f) || rename(name,entries[id].file)) cache_error();
    }
    fclose(shared_key);
}
