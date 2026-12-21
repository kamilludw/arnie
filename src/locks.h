// macOS provides SHA-256 in libSystem. Hash raw bytes, including line endings.
#include <CommonCrypto/CommonDigest.h>
#include <unistd.h>

enum { LOCK_BYTES = 16384 };
static bool locking, upgrading, pinned, vendoring, vendored;
static char *vendor_path;

static void vendor_directory(const char *dir) {
    struct stat st;
    if (lstat(dir,&st) || !S_ISDIR(st.st_mode)) fail(7,"expected vendor directory");
}

static void find_vendor(const char *dir) {
    vendor_path = join(dir,"arnie.vendor");
    struct stat st;
    if (lstat(vendor_path,&st)) {
        if (errno!=ENOENT) { perror(vendor_path); exit(2); }
        return;
    }
    vendor_directory(vendor_path);
    vendored = true;
    if (upgrading) fail(7,"move arnie.vendor aside before upgrade");
}
static char *lock_path, lock_data[LOCK_BYTES+1], *next_pin;
static size_t lock_size;

static void hash_file(const char *file, unsigned char *digest) {
    FILE *f = fopen(file,"rb");
    if (!f) { perror(file); exit(2); }
    CC_SHA256_CTX context;
    CC_SHA256_Init(&context);
    unsigned char block[16384];
    size_t n;
    while ((n=fread(block,1,sizeof block,f))) CC_SHA256_Update(&context,block,(CC_LONG)n);
    bool error = ferror(f);
    if (fclose(f) || error) { perror(file); exit(2); }
    CC_SHA256_Final(digest,&context);
}

static int by_name(const void *left, const void *right) {
    return strcmp(*(char *const *)left,*(char *const *)right);
}

// Frame each filename with a NUL and follow it with a fixed-width raw digest.
static void hash_package(Package *pkg, unsigned char *digest) {
    DIR *d = opendir(pkg->dir);
    if (!d) fail(7,"missing locked release");
    char **files = pkg->files;
    files[0] = pkg->file;
    int count = 1;
    for (;;) {
        errno = 0;
        struct dirent *e = readdir(d);
        if (!e) {
            if (errno) { perror(pkg->dir); exit(2); }
            break;
        }
        if (!source_name(e->d_name)) continue;
        if (count==PACKAGE_FILES+1) fail(8,"more than 128 package sources");
        char *file = join(pkg->dir,e->d_name);
        struct stat st;
        if (lstat(file,&st) || !S_ISREG(st.st_mode)) fail(7,"expected regular module source");
        files[count++] = file;
    }
    closedir(d);
    pkg->file_count = count;
    qsort(files,(size_t)count,sizeof *files,by_name);
    CC_SHA256_CTX context;
    CC_SHA256_Init(&context);
    for (int i=0; i<count; i++) {
        char *name = files[i]+strlen(pkg->dir)+1;
        CC_SHA256_Update(&context,name,(CC_LONG)strlen(name)+1);
        hash_file(files[i],digest);
        CC_SHA256_Update(&context,digest,CC_SHA256_DIGEST_LENGTH);
    }
    CC_SHA256_Final(digest,&context);
}

static void open_lock(void) {
    lock_path = join(modules[0].directory,"arnie.lock");
    struct stat st;
    if (lstat(lock_path,&st)) {
        if (errno!=ENOENT) { perror(lock_path); exit(2); }
        return;
    }
    if (!S_ISREG(st.st_mode)) fail(7,"expected regular lockfile");
    if (upgrading) return;
    FILE *f = fopen(lock_path,"rb");
    if (!f) { perror(lock_path); exit(2); }
    lock_size = fread(lock_data,1,sizeof lock_data,f);
    bool error = ferror(f);
    if (fclose(f) || error) { perror(lock_path); exit(2); }
    if (!lock_size || lock_size>LOCK_BYTES || memchr(lock_data,0,lock_size))
        fail(7,"invalid lockfile");
    pinned = true;
    next_pin = lock_data;
}

static uint64_t pin_version(const char *name) {
    size_t n = strlen(name);
    if (strncmp(next_pin,name,n) || next_pin[n]!=' ') fail(7,"invalid lockfile package");
    const char *p = next_pin+n+1;
    uint64_t version;
    if (!parse_release(&p,&version) || *p!=' ') fail(7,"invalid lockfile version");
    return version;
}

// Consume records in resolver discovery order. The pinned solver has one
// candidate per package and never needs to rewind the lock cursor.
static void lock_record(int id, const char *version) {
    if (!pinned && !locking) return;
    unsigned char digest[CC_SHA256_DIGEST_LENGTH];
    char record[160];
    int n;
    if (id) {
        Package *pkg = &packages[id];
        hash_package(pkg,digest);
        n = snprintf(record,sizeof record,"%s %s ",pkg->name,version);
    } else {
        hash_file(packages[0].file,digest);
        n = snprintf(record,sizeof record,"root ");
    }
    for (size_t i=0; i<sizeof digest; i++) {
        snprintf(record+n,3,"%02x",digest[i]);
        n+=2;
    }
    record[n++] = '\n';
    if (pinned) {
        if (strncmp(record,next_pin,(size_t)n)) fail(7,"lockfile digest mismatch");
        next_pin+=n;
    } else {
        if (lock_size+(size_t)n>LOCK_BYTES) fail(8,"lockfile too large");
        memcpy(lock_data+lock_size,record,(size_t)n);
        lock_size+=(size_t)n;
    }
}
