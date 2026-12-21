// Registry names are logical module paths. Keep physical paths separate so
// the experimental inventory and native checker agree on import identities.
enum { MAX_ASSETS = 64 };
static void read_asset(char *name);
enum { PACKAGE_FILES = 128, PACKAGES = 64, REQUIREMENTS = 256, RELEASES = 128 };
typedef struct {
    char name[64], *dir, *file;
    uint64_t version;
    char *files[PACKAGE_FILES+1];
    int file_count;
} Package;
typedef struct {
    int owner, target;
    uint64_t low, high;
    char range[48];
} Requirement;
static Package packages[PACKAGES+1];
static Requirement requirements[REQUIREMENTS];
static int package_count, requirement_count, attempts;
static char conflict[512];

// Pack three six-digit components so integer ordering is version ordering.
static bool parse_release(const char **cursor, uint64_t *version) {
    const char *p = *cursor;
    *version = 0;
    for (int i=0; i<3; i++) {
        if (i && *p++!='.') return false;
        size_t n = strspn(p,"0123456789");
        if (!n || n>6 || (n>1 && *p=='0')) return false;
        *version = *version*1000000 + strtoul(p,NULL,10);
        p += n;
    }
    *cursor = p;
    return true;
}

#include "locks.h"

static int package_id(const char *name) {
    for (int i=1; i<=package_count; i++)
        if (!strcmp(packages[i].name,name)) return i;
    return 0;
}

static void require_package(int owner, char *s) {
    if (strncmp(s,"require ",8)) fail(7,"invalid module manifest");
    char *name = s+8, *space = strchr(name,' ');
    if (!space) fail(7,"invalid requirement");
    *space = 0;
    Requirement edge = {.owner=owner};
    const char *p = space+1;
    if (!screaming(name) || strlen(name)>63 || strncmp(p,">=",2)) fail(7,"invalid requirement");
    p += 2;
    if (!parse_release(&p,&edge.low) || strncmp(p," <",2)) fail(7,"invalid requirement");
    p += 2;
    if (!parse_release(&p,&edge.high) || *p || edge.low>=edge.high)
        fail(7,"invalid requirement");
    strcpy(edge.range,space+1);
    edge.target = package_id(name);
    if (!edge.target && strcmp(name,packages[0].name)) {
        if (package_count==PACKAGES) fail(8,"more than 64 packages");
        edge.target = ++package_count;
        strcpy(packages[edge.target].name,name);
    }
    if (requirement_count==REQUIREMENTS) fail(8,"more than 256 requirements");
    requirements[requirement_count++] = edge;
}

static void read_manifest(char *file, int owner, const char *expected) {
    struct stat st;
    if (lstat(file,&st) || !S_ISREG(st.st_mode)) fail(7,"expected regular module manifest");
    FILE *f = fopen(file,"rb");
    if (!f) { perror(file); exit(2); }
    char data[16385];
    size_t n = fread(data,1,sizeof data,f);
    bool error = ferror(f);
    if (fclose(f) || error) { perror(file); exit(2); }
    if (n<9 || n==sizeof data || memcmp(data,"module ",7) ||
        data[n-1]!='\n' || memchr(data,0,n))
        fail(7,"invalid module manifest");
    char *identity = data+7, *next = strchr(identity,'\n');
    *next++ = 0;
    if (!owner) {
        if (!screaming(identity) || strlen(identity)>63) fail(7,"invalid module manifest");
        strcpy(packages[0].name,identity);
    } else if (strcmp(expected,identity)) fail(7,"module identity mismatch");
    while (next<data+n) {
        if (owner<0) fail(7,"invalid module manifest");
        char *end = strchr(next,'\n');
        *end = 0;
        if (!owner && !strncmp(next,"asset ",6)) read_asset(next+6);
        else require_package(owner,next);
        next = end+1;
    }
}

static int newest_first(const void *a, const void *b) {
    uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b;
    return (x<y)-(x>y);
}

static int releases(char *dir, uint64_t *values) {
    DIR *d = opendir(dir);
    if (!d && errno==ENOENT) return 0;
    if (!d) { perror(dir); exit(2); }
    int n = 0;
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(d);
        if (!entry) {
            if (errno) { perror(dir); exit(2); }
            break;
        }
        const char *p = entry->d_name;
        uint64_t v;
        if (!parse_release(&p,&v) || *p) continue;
        if (n==RELEASES) fail(8,"more than 128 releases");
        values[n++] = v;
    }
    closedir(d);
    qsort(values,(size_t)n,sizeof *values,newest_first);
    return n;
}

static bool cyclic(int id, int *mark) {
    mark[id] = 1;
    for (int i=0; i<requirement_count; i++) {
        Requirement *e = &requirements[i];
        if (e->owner!=id) continue;
        int next = e->target;
        if (mark[next]==1) {
            snprintf(conflict,sizeof conflict,"dependency cycle from %s to %s",
                     packages[id].name,packages[next].name);
            return true;
        }
        if (!mark[next] && cyclic(next,mark)) return true;
    }
    mark[id] = 2;
    return false;
}

// The first id-1 choices are fixed for this call. A newly read manifest
// can constrain an earlier choice, so recheck all ranges on descent.
static bool solve_versions(int id) {
    Requirement *lower[PACKAGES+1] = {0}, *upper[PACKAGES+1] = {0};
    for (int i=0; i<requirement_count; i++) {
        Requirement *e = &requirements[i];
        int t = e->target;
        if (!lower[t] || lower[t]->low<e->low) lower[t] = e;
        if (!upper[t] || upper[t]->high>e->high) upper[t] = e;
    }
    int mark[PACKAGES+1] = {0};
    if (cyclic(0,mark)) return false;
    int t = 1;
    for (; t<id; t++)
        if (packages[t].version<lower[t]->low || packages[t].version>=upper[t]->high) break;
    if (t>package_count) return true;
    Package *pkg = &packages[t];
    Requirement *lo = lower[t], *hi = upper[t];
    bool tried = false;
    if (t==id && lo->low<hi->high) {
        char *store = vendored ? vendor_path : join(modules[0].directory,"registry");
        char *dir = join(store,pkg->name);
        if (vendored) vendor_directory(dir);
        uint64_t values[RELEASES];
        int count = 1;
        if (pinned) values[0] = pin_version(pkg->name);
        else count = releases(dir,values);
        for (int i=0; i<count; i++) {
            uint64_t v = values[i];
            if (v<lo->low || v>=hi->high) continue;
            if (++attempts>4096) fail(8,"dependency search exceeds 4096 attempts");
            tried = true;
            char version[24];
            snprintf(version,sizeof version,"%u.%u.%u",(unsigned)(v/1000000000000ULL),
                     (unsigned)(v/1000000%1000000),(unsigned)(v%1000000));
            pkg->version = v;
            pkg->dir = join(dir,version);
            if (vendored) vendor_directory(pkg->dir);
            pkg->file = join(pkg->dir,"arnie.mod");
            if (pinned) {
                struct stat st;
                if (lstat(pkg->file,&st) || !S_ISREG(st.st_mode)) fail(7,"missing locked release");
                lock_record(id,version);
            }
            int names = package_count, edges = requirement_count;
            read_manifest(pkg->file,id,pkg->name);
            if (solve_versions(id+1)) return true;
            package_count = names;
            requirement_count = edges;
        }
    }
    if (tried) return false;
    if (lo==hi)
        snprintf(conflict,sizeof conflict,"version conflict: %s requires %s %s but no release matches",
                 packages[lo->owner].name,pkg->name,lo->range);
    else
        snprintf(conflict,sizeof conflict,"version conflict: %s requires %s %s, %s requires %s %s",
                 packages[lo->owner].name,pkg->name,lo->range,
                 packages[hi->owner].name,pkg->name,hi->range);
    return false;
}
