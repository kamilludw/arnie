enum { MAX_FILES = 128 };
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

static Module modules[MAX_FILES];
static int input_count, module_count, input, module;
static bool discovering, exported, library;

static char *path_buffer(int n) { return resize(NULL,0,n,1); }
#include "inputs.h"

static int origin(int n) {
    int i = input_count-1;
    while (i > 0 && inputs[i].base >= n) i--;
    return i < 0 ? 0 : i;
}

static const char *filename(int n) {
    return input_count ? inputs[origin(n)].file : path;
}

static int local_line(int n) { return n-inputs[origin(n)].base; }

static void select_input(int i) {
    input = i;
    module = inputs[i].module;
    source = inputs[i].stream;
    if (name_sites) {
        quoted(stdout,inputs[i].file);
        putchar('\n');
    }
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
