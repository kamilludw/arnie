// Host inventory only. The translated scanner checks and resolves each module.
#define _DARWIN_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <limits.h>
#include <stdbool.h>
#define main target_scanner
#include "generated.c"
#undef main

enum { MAX_FILES = 128 };
typedef struct { char *directory; } Module;
static Module modules[MAX_FILES];
static int input_count, module_count;
static bool discovering;
static FILE *source;
static char *line, *path;
static size_t cap;

static _Noreturn void fail(int code, const char *message) {
    fprintf(stderr, "%s: E%03d: %s\n", path, code, message);
    exit(1);
}

static char *path_buffer(int n) {
    char *s = calloc(n, 1);
    if (!s) { perror("calloc"); exit(2); }
    return s;
}

#include "inputs.h"

// stat alone accepts a different spelling on a case-insensitive volume.
static bool exact_directory(const char *parent, const char *name) {
    DIR *d = opendir(*parent ? parent : "/");
    if (!d) return false;
    bool found = false;
    for (struct dirent *e; (e = readdir(d)); ) {
        if (strcmp(e->d_name, name)) continue;
        struct stat st;
        char *child = join(parent, name);
        found = !lstat(child, &st) && S_ISDIR(st.st_mode);
        free(child);
        break;
    }
    closedir(d);
    return found;
}

#include "inventory.h"

int main(int argc, char **argv) {
    char *action = NULL;
    if (argc == 3) {
        if (!strcmp(argv[1], "check")) action = "check-json";
        if (!strcmp(argv[1], "emit-c")) action = "scanner-ir";
        if (!strcmp(argv[1], "check-driver")) action = "check-driver";
        if (!strcmp(argv[1], "driver-c")) action = "driver-c";
    }
    if (!action) {
        fputs("usage: target check FILE | emit-c FILE | check-driver FILE | driver-c FILE\n", stderr);
        return 2;
    }
    path = argv[2];
    struct stat st;
    if (stat(path, &st)) { perror(path); return 2; }
    bool folder = S_ISDIR(st.st_mode);
    if (!folder && !(source = fopen(path, "rb"))) { perror(path); return 2; }
    start_inputs(folder);
    project_files(true);
    free(line);

    bool emit = !strcmp(action, "scanner-ir") || !strcmp(action, "driver-c");
    char *runtime[] = { "",
#include "ir.inc"
    };
    char *args[2 + 2 * MAX_FILES + sizeof runtime / sizeof *runtime + 1];
    args[0] = argv[0];
    args[1] = action;
    int n = graph_files(args, true);
    if (emit) {
        memcpy(args + n, runtime, sizeof runtime);
        n += sizeof runtime / sizeof *runtime;
    }
    args[n] = NULL;
    int result = target_scanner(n, args);
    for (int i = folder ? 0 : 1; i < input_count; i++) free(inputs[i].file);
    for (int i = folder ? 1 : 0; i < module_count; i++) free(modules[i].directory);
    return result;
}
