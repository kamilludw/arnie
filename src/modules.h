// Keep every input open for the declaration and body passes. Append newly
// discovered directories in import order, sorting files within each one.
#include <dirent.h>
#include <sys/stat.h>

enum { MAX_FILES = 128 };
typedef struct {
    char *file;
    FILE *stream;
    int module, base;
    bool declarations;
} Input;
typedef struct {
    char alias[64];
    int target;
    Span at;
    bool used;
} Import;
typedef struct {
    char *directory;
    Import *imports;
    int size, capacity;
    bool reaches[MAX_FILES];
} Module;
static Input inputs[MAX_FILES];
static Module modules[MAX_FILES];
static int input_count, module_count, input, module;
static bool discovering, exported, library;

static int origin(int n) {
    int i = input_count-1;
    while (i > 0 && inputs[i].base >= n) i--;
    return i < 0 ? 0 : i;
}

static const char *filename(int n) {
    return input_count ? inputs[origin(n)].file : path;
}

static int local_line(int n) { return n-inputs[origin(n)].base; }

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

static void select_input(int i) {
    input = i;
    module = inputs[i].module;
    source = inputs[i].stream;
    inputs[i].base = row;
    next_start = 0;
    if (!discovering && fseek(source,0,SEEK_SET)) { perror(path); exit(2); }
}

static Import *imported(int owner, const char *alias) {
    Module *m = &modules[owner];
    for (int i=0; i<m->size; i++)
        if (!strcmp(alias,m->imports[i].alias)) return &m->imports[i];
    return NULL;
}

static void add_import(void) {
    if (inputs[input].declarations) fail(3,"imports must come before declarations");
    Module *m = &modules[module];
    char *dir = modules[0].directory;
    Import edge = {0};
    spaces();
    char *start = cur;
    do {
        name(edge.alias);
        if (strpbrk(edge.alias,"ABCDEFGHIJKLMNOPQRSTUVWXYZ") ||
            !strcmp(edge.alias,"list") || !strcmp(edge.alias,"map"))
            fail(4,"expected lowercase module name other than list or map");
        dir = join(dir,edge.alias);
    } while (take("."));
    edge.at = expression(start);
    if (more()) fail(3,"unexpected text after import");
    if (imported(module,edge.alias)) fail(9,"duplicate import name");
    int target = 1;
    while (target < module_count && strcmp(modules[target].directory,dir)) target++;
    if (target == module_count) {
        if (module_count == MAX_FILES) fail(8,"module graph exceeds 128 modules");
        modules[module_count++].directory = dir;
        directory(target,NULL);
    }
    if (target == module || modules[target].reaches[module]) fail(9,"import cycle");
    for (int i=0; i<module_count; i++) {
        if (i != module && !modules[i].reaches[module]) continue;
        modules[i].reaches[target] = true;
        for (int j=0; j<module_count; j++)
            modules[i].reaches[j] |= modules[target].reaches[j];
    }
    edge.target = target;
    if (m->size == m->capacity) m->imports = grow(m->imports,&m->capacity,sizeof edge);
    m->imports[m->size++] = edge;
}

static void check_imports(void) {
    for (int i=0; i<module_count; i++)
        for (int j=0; j<modules[i].size; j++) {
            Import *e = &modules[i].imports[j];
            if (!e->used) diagnostic(14,e->at,none,"unused import");
        }
}

static bool same_input(const char *dest) {
    struct stat a,b;
    if (stat(dest,&b)) return errno != ENOENT;
    for (int i=0; i<input_count; i++)
        if (stat(inputs[i].file,&a) || (a.st_dev == b.st_dev && a.st_ino == b.st_ino)) return true;
    return false;
}
