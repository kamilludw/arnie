// Shared storage for checked C bodies. Each emitter supplies its own declaration key.
#include <sys/utsname.h>
#include "../build/version.inc"
#include <unistd.h>

static struct {
    char *file;
    long start, end;
    bool hit;
} entries[MAX_FILES];
static bool explain, rebuild;
static FILE *shared_key, *module_key;

static void cache_error(void) {
    perror(cache_dir);
    exit(2);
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

static void prepare_cache(void) {
    struct utsname target;
    if (uname(&target)) cache_error();
    if (!explain && mkdir(cache_dir,0700) && errno != EEXIST) cache_error();
    shared_key = tmpfile();
    if (!shared_key || fprintf(shared_key,"arnie " ARNIE_VERSION " %s %s cc -std=c17 -O2\n",
                               target.sysname,target.machine)<0) cache_error();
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
    long common = length(shared_key);
    transfer(shared_key,common,module_key,NULL,NULL);
    if (fprintf(module_key,"module %d\n",id)<0) cache_error();
    for (int i=0; i<input_count; i++) {
        if (inputs[i].module != id) continue;
        FILE *s = inputs[i].stream;
        long n = length(s);
        if (fprintf(module_key,"%d %ld\n",inputs[i].base,n)<0) cache_error();
        transfer(s,n,module_key,NULL,NULL);
        rewind(s);
    }
    *size = length(module_key);
    uint64_t key = UINT64_C(14695981039346656037);
    transfer(module_key,*size,NULL,NULL,&key);
    rewind(module_key);
    return key;
}

static void lookup_entries(void) {
    for (int id=0; id<module_count; id++) {
        long size;
        uint64_t key = make_key(id,&size);
        char leaf[32];
        snprintf(leaf,sizeof leaf,"%016" PRIx64 ".body",key);
        entries[id].file = join(cache_dir,leaf);
        entries[id].start = ftell(output);
        entries[id].hit = !rebuild && read_entry(id,key,size);
        entries[id].end = ftell(output);
        if (entries[id].start < 0 || entries[id].end < 0) cache_error();
        fclose(module_key);
        if (explain) printf("%s %s\n",entries[id].hit ? "hit" : "miss",
                            id ? modules[id].directory+strlen(modules[0].directory)+1 : "root");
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
        char *name = join(cache_dir,"pending-XXXXXX");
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
