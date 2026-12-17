// Keep every input open for the declaration and body passes. Append newly
// discovered directories in import order, sorting files within each one.
#include <dirent.h>
#include <sys/stat.h>

typedef struct {
    char *file;
    FILE *stream;
    int module, base;
    bool declarations;
} Input;
static Input inputs[MAX_FILES];
static char *join(const char *dir, const char *leaf) {
    char *s = resize(NULL,0,(int)(strlen(dir)+strlen(leaf)+2),1);
    sprintf(s,"%s/%s",dir,leaf);
    return s;
}

static int compare_files(const void *a, const void *b) {
    return strcmp(((const Input *)a)->file,((const Input *)b)->file);
}

static void directory(int id, const char *skip) {
    char *dir = modules[id].directory;
    DIR *d = opendir(dir);
    if (!d) fail(7,"cannot open imported module");
    int first = input_count;
    for (;;) {
        errno = 0;
        struct dirent *e = readdir(d);
        if (!e) {
            if (errno) { perror(dir); exit(2); }
            break;
        }
        if (skip && !strcmp(skip,e->d_name)) continue;
        size_t n = strlen(e->d_name);
        if (n <= 4 || strcmp(e->d_name+n-4,".arn")) continue;
        if (input_count == MAX_FILES) fail(8,"module graph exceeds 128 files");
        char *file = join(dir,e->d_name);
        struct stat st;
        if (lstat(file,&st) || !S_ISREG(st.st_mode)) fail(7,"expected regular module source");
        inputs[input_count++] = (Input){.file=file,.module=id,.base=INT_MAX};
    }
    closedir(d);
    if (!skip && first == input_count) fail(7,"empty module");
    qsort(inputs+first,(size_t)(input_count-first),sizeof *inputs,compare_files);
    for (int i=first; i<input_count; i++) {
        inputs[i].stream = fopen(inputs[i].file,"rb");
        if (!inputs[i].stream) { perror(inputs[i].file); exit(2); }
    }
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
        modules[0].directory = resize(NULL,0,n+1,1);
        memcpy(modules[0].directory,slash ? path : ".",n);
    }
    inputs[0].base = 0;
}

static bool same_input(const char *dest) {
    struct stat a,b;
    if (stat(dest,&b)) return errno != ENOENT;
    for (int i=0; i<input_count; i++)
        if (stat(inputs[i].file,&a) || (a.st_dev == b.st_dev && a.st_ino == b.st_ino)) return true;
    return false;
}
