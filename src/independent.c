// POSIX host for the two translated roots. No bootstrap compiler passes.
#define _DARWIN_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <limits.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#include "native.h"

int arnie_driver(int, char **);
int arnie_tokens(int, char **);
static FILE *source, *output;
static char *line, *path;
static size_t cap;
static char **command_args;

static _Noreturn void fail(int code, const char *message) {
    fprintf(stderr,"%s: E%03d %s\n",path,code,message);
    exit(1);
}

static void *resize(void *ptr, int old, int n, size_t width) {
    (void)old;
    (void)ptr;
    void *p = calloc(n,width);
    if (!p) { perror("calloc"); exit(2); }
    return p;
}

typedef struct { char *directory; } Module;
enum { MAX_FILES = 128 };
static Module modules[MAX_FILES];
static int input_count, module_count;
static bool discovering;
#include "inputs.h"
#include "inventory.h"
#include "process.h"

int64_t driverUsage(void) {
    fputs("usage: arnie build FILE [-o PATH] | --build-info\n",stderr);
    return 2;
}

int64_t driverOpen(void) {
    struct stat st;
    if (stat(path,&st)) { perror(path); return 2; }
    bool folder = S_ISDIR(st.st_mode);
    if (!folder && !(source=fopen(path,"rb"))) { perror(path); return 2; }
    start_inputs(folder);
    project_files();
    return 0;
}

int64_t driverGenerate(void) {
    char *runtime[] = {
#include "../build/ir.inc"
    };
    size_t count = sizeof runtime / sizeof *runtime;
    char *args[4 + 2*MAX_FILES + sizeof runtime / sizeof *runtime] = {command_args[0],"scanner-ir"};
    int n = graph_files(args,true);
    args[n++] = "";
    for (size_t i=0; i<count; i++) args[n++] = runtime[i];
    output = tmpfile();
    if (!output || fflush(stdout)) return 2;
    pid_t child = fork();
    if (!child) {
        if (dup2(fileno(output),STDOUT_FILENO)<0) _exit(2);
        int status = arnie_tokens(n,args);
        _exit(fflush(stdout) || ferror(stdout) ? 2 : status);
    }
    int status;
    if (child<0 || waitpid(child,&status,0)<0 || !WIFEXITED(status)) return 2;
    return WEXITSTATUS(status);
}

int64_t driverLink(void) {
    char *args[] = {"cc","-std=c17","-O2","-x","c","-","-o",(char *)destination,NULL};
    return launch(args,true) ? 2 : 0;
}

#define UNSUPPORTED(name) int64_t name(void) { return driverUsage(); }
UNSUPPORTED(driverCheck)
UNSUPPORTED(driverStats)
UNSUPPORTED(driverLine)
UNSUPPORTED(driverHeader)
UNSUPPORTED(driverFormat)
UNSUPPORTED(driverCases)
UNSUPPORTED(driverInspect)
UNSUPPORTED(driverLayout)
UNSUPPORTED(driverFlush)
UNSUPPORTED(driverResolve)
UNSUPPORTED(driverIr)
UNSUPPORTED(driverParity)
UNSUPPORTED(driverScan)
UNSUPPORTED(driverConformance)
#define INDEXED(name) int64_t name(int64_t i) { (void)i; return driverUsage(); }
DRIVER_INDEXED(INDEXED)

int main(int argc, char **argv) {
    if (argc==2 && !strcmp(argv[1],"--build-info"))
        return puts("driver=arnie scanner=arnie checker=arnie emitter=arnie")==EOF || fflush(stdout) ? 2 : 0;
    if (argc<3 || strcmp(argv[1],"build") || (argc!=3 && !(argc==5 && !strcmp(argv[3],"-o"))))
        return driverUsage();
    command_args = argv;
    destination = argc==5 ? argv[4] : "a.out";
    path = argv[2];
    int status = arnie_driver(argc,argv);
    if (output && fclose(output) && !status) status=2;
    return status;
}
