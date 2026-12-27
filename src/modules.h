enum { MAX_FILES = 10000 };
static int file_limit = 128;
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
    int visited, first;
} Module;

static Module modules[MAX_FILES];
static int input_count, module_count, input, module;
static bool discovering, exported, library;

static char *path_buffer(int n) { return resize(NULL,0,n,1); }
#include "inputs.h"

static int origin(int n) {
    int lo = 0, hi = input_count;
    while (lo+1 < hi) {
        int mid = lo+(hi-lo)/2;
        if (inputs[mid].base < n) lo = mid;
        else hi = mid;
    }
    return lo;
}

static const char *filename(int n) {
    return input_count && inputs[0].base != INT_MAX ? inputs[origin(n)].file : path;
}

// Registry and vendored copies share one logical import path.
static const char *runtime_directory(int i) {
    return modules[inputs[i].module].directory + strlen(modules[0].directory)+1;
}

static const char *runtime_name(int i) {
    const char *slash = strrchr(inputs[i].file,'/');
    return slash ? slash+1 : inputs[i].file;
}

static void emit_path_bytes(const char *name) {
    for (const unsigned char *p=(const unsigned char *)name; *p; p++)
        emit("\\%03o",(unsigned)*p);
}

static void emit_runtime_file(int i) {
    if (inputs[i].module) {
        emit("./");
        emit_path_bytes(runtime_directory(i));
        emit("/");
    }
    emit_path_bytes(runtime_name(i));
}

static int local_line(int n) {
    // Root directory enumeration can fail before any source has a line base.
    return inputs[0].base == INT_MAX ? n : n-inputs[origin(n)].base;
}

static void select_input(int i) {
    if (file_limit > 128 && input) {
        fclose(inputs[input].stream);
        inputs[input].stream = NULL;
    }
    if (!inputs[i].stream) inputs[i].stream = open_input(i);
    input = i;
    module = inputs[i].module;
    source = inputs[i].stream;
    if (name_sites) {
        quoted(stdout,inputs[i].file);
        putchar('\n');
    }
    inputs[i].base = row;
    next_start = 0;
    pending = breaks = 0;
    if (!discovering && fseek(source,0,SEEK_SET)) { perror(path); exit(2); }
}

static Import *imported(int owner, const char *alias) {
    Module *m = &modules[owner];
    for (int i=0; i<m->size; i++)
        if (!strcmp(alias,m->imports[i].alias)) return &m->imports[i];
    return NULL;
}

// A new edge closes a cycle iff its target already leads to the owner.
// Walk only discovered edges, without a quadratic transitive-closure table.
static bool closes_cycle(int target) {
    static int stack[MAX_FILES], visit;
    int count = 0;
    stack[count++] = target;
    modules[target].visited = ++visit;
    while (count) {
        int id = stack[--count];
        if (id == module) return true;
        Module *m = &modules[id];
        for (int i=0; i<m->size; i++) {
            int next = m->imports[i].target;
            if (modules[next].visited == visit) continue;
            modules[next].visited = visit;
            stack[count++] = next;
        }
    }
    return false;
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
        if ((!screaming(edge.alias) && strpbrk(edge.alias,"ABCDEFGHIJKLMNOPQRSTUVWXYZ")) ||
            !strcmp(edge.alias,"list") || !strcmp(edge.alias,"map"))
            fail(4,"expected lowercase module name other than list or map");
        dir = join(dir,edge.alias);
    } while (take("."));
    edge.at = expression(start);
    declaration_site("global",module,edge.alias,edge.at);
    if (more()) fail(3,"unexpected text after import");
    if (imported(module,edge.alias)) fail(9,"duplicate import name");
    int target = 1;
    while (target < module_count && strcmp(modules[target].directory,dir)) target++;
    if (target == module_count) {
        if (module_count == file_limit)
            fail(8,file_limit == 128 ? "module graph exceeds 128 modules" : "module graph exceeds 10000 modules");
        modules[target].first = input_count;
        modules[module_count++].directory = dir;
        directory(target,NULL);
    }
    if (closes_cycle(target)) fail(9,"import cycle");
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
