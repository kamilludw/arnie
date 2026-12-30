// Append directories in import order, sorting files within each one.
#include <dirent.h>
#include <fcntl.h>
#include <sys/stat.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif

typedef struct {
    char *file;
    FILE *stream;
    int module, base;
    bool declarations;
} Input;
static Input inputs[MAX_FILES];
static FILE *open_input(int i) {
    FILE *f = fopen(inputs[i].file,"rb");
    if (!f) { perror(inputs[i].file); exit(2); }
    return f;
}

static char *join(const char *dir, const char *leaf) {
    char *s = path_buffer((int)(strlen(dir)+strlen(leaf)+2));
    sprintf(s,"%s/%s",dir,leaf);
    return s;
}

static bool screaming(const char *s) {
    if (*s < 'A' || *s > 'Z') return false;
    for (const char *p=s; *p; p++) {
        if (*p == '_') {
            if (!p[1] || p[1] == '_') return false;
        } else if ((*p < 'A' || *p > 'Z') && (*p < '0' || *p > '9')) return false;
    }
    return true;
}

static bool source_name(const char *name) {
    size_t n = strlen(name);
    return n>4 && !strcmp(name+n-4,".arn");
}

#include "project.h"

// The independent host and production commands default to the entry alone.
static enum { ENTRY_ONLY, SELECT_TEST, DISCOVER_TESTS } root_mode;

static const char *input_leaf(const char *file) {
    const char *slash = strrchr(file,'/');
    return slash ? slash+1 : file;
}

static bool root_test(const char *file) {
    size_t n = strlen(file);
    return n >= 9 && !strcmp(file+n-9,"_test.arn");
}

static int compare_files(const void *a, const void *b) {
    return strcmp(((const Input *)a)->file,((const Input *)b)->file);
}

static int compare_root_files(const void *a, const void *b) {
    const Input *x = a, *y = b;
    int order = root_test(x->file) - root_test(y->file);
    return order ? order : compare_files(a,b);
}

static void directory(int id, const char *skip) {
    char *dir = id ? read_identity(id) : modules[0].directory;
    DIR *d = opendir(dir);
    if (!d) fail(7,"cannot open imported module");
    // Probe only for selection. Read the manifest after assigning the diagnostic path.
    struct stat marker;
    bool project = !id && (manifests[0] || (!skip && !fstatat(dirfd(d),"arnie.mod",&marker,0)));
    int first = input_count;
    for (;;) {
        errno = 0;
        struct dirent *e = readdir(d);
        if (!e) {
            if (errno) { perror(dir); exit(2); }
            break;
        }
        if (skip && !strcmp(skip,e->d_name)) continue;
        if (!source_name(e->d_name)) continue;
        char *file = join(dir,e->d_name);
        struct stat st;
        if (lstat(file,&st) || !S_ISREG(st.st_mode)) fail(7,"expected regular module source");
        if (project && root_test(file) && root_mode != DISCOVER_TESTS) continue;
        if (input_count == file_limit)
            fail(8,file_limit == 128 ? "module graph exceeds 128 files" : "module graph exceeds 10000 files");
        inputs[input_count++] = (Input){.file=file,.module=id,.base=INT_MAX};
    }
    closedir(d);
    if (!skip && first == input_count) fail(7,"empty module");
    qsort(inputs+first,(size_t)(input_count-first),sizeof *inputs,project ? compare_root_files : compare_files);
    // Native passes keep only the entry and current source open.
    for (int i=first; i<input_count && (!i || file_limit == 128); i++)
        inputs[i].stream = open_input(i);
}

static void start_inputs(bool folder) {
    module_count = 1;
    discovering = true;
    if (folder) {
        modules[0].directory = (char *)path;
        directory(0,NULL);
        source = inputs[0].stream;
    } else {
        inputs[input_count++] = (Input){(char *)path,source,0,0,false};
        const char *slash = strrchr(path,'/');
        int n = slash ? (int)(slash-path) : 1;
        modules[0].directory = path_buffer(n+1);
        memcpy(modules[0].directory,slash ? path : ".",n);
    }
    inputs[0].base = 0;
}

static void validate_root(bool folder) {
    read_identity(0);
    if (!manifests[0]) return;
    if (!folder) {
        struct stat st;
        if (lstat(path,&st) || !S_ISREG(st.st_mode)) fail(7,"expected regular module source");
        const char *leaf = input_leaf(path);
        if (root_test(leaf) && root_mode != ENTRY_ONLY) root_mode = SELECT_TEST;
        else if (strcmp(leaf,"main.arn")) fail(7,"project root requires main.arn");
        directory(0,leaf);
    }
    bool entry = false;
    for (int i=0; i<input_count; i++) {
        const char *leaf = input_leaf(inputs[i].file);
        if (!strcmp(leaf,"main.arn")) entry = true;
        else if (!root_test(leaf)) fail(7,"project root requires main.arn and optional *_test.arn files");
    }
    if (!entry) fail(7,"project root requires main.arn");
}

// A failed identity check must block the link just like an actual alias.
static bool same_file(const struct stat *a, const struct stat *b) {
    return a->st_dev == b->st_dev && a->st_ino == b->st_ino;
}

static const char *input_conflict(int fd, const char *name, const struct stat *dest) {
    struct stat input;
    if (fstatat(fd,name,&input,0)) return "invalid";
    return same_file(&input,dest) ? "input" : NULL;
}

static const char *output_conflict(const char *dest) {
    struct stat target;
    if (stat(dest,&target)) return errno == ENOENT ? NULL : "invalid";
#ifdef __APPLE__
    // Linking over any installed hard link would invalidate its package receipt.
    struct stat compiler;
    uint32_t size = 0;
    _NSGetExecutablePath(NULL,&size);
    char *executable = malloc(size);
    if (!executable) return "invalid";
    bool failed = _NSGetExecutablePath(executable,&size) || stat(executable,&compiler);
    free(executable);
    if (failed) return "invalid";
    if (same_file(&compiler,&target)) return "compiler";
#endif
    const char *reason = NULL;
    // Guard omitted test sources without adding them to the production graph.
    if (manifests[0]) {
        DIR *d = opendir(modules[0].directory);
        if (!d) return "invalid";
        struct dirent *e;
        while ((errno = 0, e = readdir(d))) {
            if (!root_test(e->d_name)) continue;
            reason = input_conflict(dirfd(d),e->d_name,&target);
            if (reason) break;
        }
        if (!e && errno) reason = "invalid";
        closedir(d);
        if (reason) return reason;
    }
    // The lock also covers sources in packages with no reachable import.
    for (int i=1; i<=package_count; i++)
        for (int j=0; j<packages[i].file_count; j++) {
            reason = input_conflict(AT_FDCWD,packages[i].files[j],&target);
            if (reason) return reason;
        }
    for (int i=0; i<manifest_count; i++)
        if (manifests[i]) {
            reason = input_conflict(AT_FDCWD,manifests[i],&target);
            if (reason) return reason;
        }
    for (int i=0; i<input_count; i++) {
        reason = input_conflict(AT_FDCWD,inputs[i].file,&target);
        if (reason) return reason;
    }
    return NULL;
}
