// POSIX host for the two translated roots. No bootstrap compiler passes.
#define _DARWIN_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <errno.h>
#include <limits.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#include "native.h"
#include "target.h"

int arnie_driver(int, char **);
int arnie_tokens(int, char **);
static FILE *source, *output;
static char *line, *path;
static size_t cap;
static char **command_args;
static bool structured;
static int error_code;
static const char *error_message;

// Inventory failures precede scanning, so use a point at the start of the input.
int64_t driverField(int64_t i) {
    if (i<12) return i==0 || i==1;
    if (i==12) return error_code;
    if (i==15) return 0;
    if (i!=13 && i!=14) { fputs("null",stderr); return 0; }
    fputc('"',stderr);
    const char *s = i==13 ? path : error_message;
    for (; *s; ++s) {
        unsigned char c = *s;
        if (c<32) fprintf(stderr,"\\u%04x",c);
        else {
            if (c=='"' || c=='\\') fputc('\\',stderr);
            fputc(c,stderr);
        }
    }
    fputc('"',stderr);
    return 0;
}

static _Noreturn void fail(int code, const char *message) {
    if (structured) {
        error_code = code;
        error_message = message;
        exit(arnie_driver(2,(char *[]){"arnie","render",NULL}));
    }
    fprintf(stderr,"%s: E%03d %s\n",path,code,message);
    exit(1);
}

static char *path_buffer(int n) {
    char *p = calloc(n,1);
    if (!p) { perror("calloc"); exit(2); }
    return p;
}

typedef struct { char *directory; } Module;
enum { MAX_FILES = 128 };
static int file_limit = MAX_FILES;
static Module modules[MAX_FILES];
static int input_count, module_count;
static bool discovering;
#include "inputs.h"
#include "inventory.h"
#include "process.h"

int64_t driverUsage(void) {
    fputs("usage: arnie check FILE [--json] | build FILE [-o PATH] | run FILE [-- ARG...] | emit-c FILE | scanner-ir FILE | driver-project-ir FILE | fmt FILE --check|--stdout | fmt-driver FILE | rebuild-c | --build-info\n",stderr);
    return 2;
}

int64_t driverOpen(void) {
    struct stat st;
    if (stat(path,&st)) { perror(path); return 2; }
    bool folder = S_ISDIR(st.st_mode);
    if (!folder && !(source=fopen(path,"rb"))) { perror(path); return 2; }
    start_inputs(folder);
    validate_root(folder);
    project_files();
    return 0;
}

static int translate(const char *action, bool capture) {
    char *runtime[] = {
#include "../build/ir.inc"
    };
    size_t count = sizeof runtime / sizeof *runtime;
    char *args[4 + 2*MAX_FILES + sizeof runtime / sizeof *runtime] = {command_args[0],(char *)action};
    int n;
    if (!strcmp(action,"driver-ir")) {
        args[1] = path;
        args[2] = "driver-ir";
        n = 3;
    } else {
        n = graph_files(args,true);
        args[n++] = "";
    }
    for (size_t i=0; i<count; i++) args[n++] = runtime[i];
    if (!capture) return arnie_tokens(n,args);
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
    char *args[] = {"cc","-target",ARNIE_TARGET,"-std=c17","-O2","-x","c","-","-o",(char *)destination,NULL};
    return launch(args,true) ? 2 : 0;
}

int64_t driverGenerate(void) { return translate("scanner-ir",true); }
int64_t driverIr(void) { return translate(command_args[1],false); }
int64_t driverResolve(void) {
    char *args[3 + 2*MAX_FILES] = {command_args[0],command_args[1]};
    return arnie_tokens(graph_files(args,true),args);
}
int64_t driverCheck(void) {
    bool dump = !strcmp(command_args[1],"ir") || !strcmp(command_args[1],"ir-opt");
    char *args[3 + 2*MAX_FILES] = {command_args[0],structured ? "check-json" : "check-arnie"};
    int result = arnie_tokens(graph_files(args,!dump),args);
    if (result && (dump || structured)) exit(result);
    return result;
}

int64_t driverScan(void) {
    if (!strcmp(command_args[1],"tokens")) return arnie_tokens(2,command_args+1);
    return arnie_tokens(3,(char *[]){command_args[0],path,command_args[1],NULL});
}

#define ARNIE_TOKENS
static int row;
static char *cur;
static bool word(char c) { return isalnum((unsigned char)c) || c=='_'; }
#include "layout.h"
#include "format_host.h"

// Validate the formatted bytes before publishing. Keep the original import root.
int64_t driverFormat(void) {
    bool private = !strcmp(command_args[1],"fmt-driver");
    struct stat st;
    if (lstat(path,&st) || !S_ISREG(st.st_mode)) {
        fputs("fmt requires a regular file\n",stderr);
        return 2;
    }
    source = fopen(path,"rb");
    if (!source) { perror(path); return 2; }
    output = formatted = tmpfile();
    if (!formatted) return 2;
    bool siblings = arnie_driver(2,(char *[]){"arnie","format",NULL});
    if (ferror(source) || ferror(formatted) || fflush(formatted)) return 2;
    bool changed = false;
    if (!private && !strcmp(command_args[3],"--check")) {
        if (fseek(source,0,SEEK_SET) || fseek(formatted,0,SEEK_SET)) return 2;
        int c;
        do {
            c = fgetc(source);
            if (c!=fgetc(formatted)) { changed=true; break; }
        } while (c!=EOF);
        if (ferror(source) || ferror(formatted)) return 2;
    }
    char candidate[64];
    snprintf(candidate,sizeof candidate,"/dev/fd/%d",fileno(formatted));
    if (fseek(formatted,0,SEEK_SET)) return 2;
    if (fclose(source)) return 2;
    source = fopen(candidate,"rb");
    if (!source) return 2;
    start_inputs(false);
    const char *leaf = strrchr(path,'/');
    if (!strcmp(leaf ? leaf+1 : path,"main.arn")) read_identity(0);
    if (siblings) {
        const char *slash = strrchr(path,'/');
        directory(0,slash ? slash+1 : path);
    }
    project_files();
    if (fseek(formatted,0,SEEK_SET)) return 2;
    inputs[0].file = candidate;
    command_args[1] = private ? "check-driver" : "check-arnie";
    int status = driverResolve();
    if (status) return status;
    if (private || !strcmp(command_args[3],"--stdout")) return driverPublish();
    if (changed) fprintf(stderr,"%s needs formatting\n",path);
    return changed;
}

// The translated driver references the whole ABI. Reject unavailable services.
#define UNSUPPORTED(name) int64_t name(void) { return driverUsage(); }
UNSUPPORTED(driverStats)
UNSUPPORTED(driverCases)
UNSUPPORTED(driverInspect)
UNSUPPORTED(driverLayout)
UNSUPPORTED(driverFlush)
UNSUPPORTED(driverParity)
UNSUPPORTED(driverConformance)

// Each translated root needs a fresh driver and input inventory. Stage both
// outputs in one stream so a rejected driver cannot publish half a rebuild.
static int append_root(char *action, char *file) {
    if (fflush(output)) return 2;
    pid_t child = fork();
    if (!child) {
        if (dup2(fileno(output),STDOUT_FILENO)<0) _exit(2);
        char *args[] = {command_args[0],action,file,NULL};
        command_args = args;
        path = file;
        int status = arnie_driver(3,args);
        _exit(fflush(stdout) || ferror(stdout) ? 2 : status);
    }
    int status;
    if (child<0 || waitpid(child,&status,0)<0 || !WIFEXITED(status)) return 2;
    return fseek(output,0,SEEK_END) ? 2 : WEXITSTATUS(status);
}

static int rebuild(void) {
    output = tmpfile();
    if (!output) return 2;
    int status = 2;
    if (fputs("#ifdef ARNIE_SCANNER\n",output)>=0) {
        status = append_root("scanner-ir","src/scanner.arn");
        if (!status && fputs("#else\n",output)<0) status=2;
        if (!status) status = append_root("driver-project-ir","src/driver.arn");
        if (!status && fputs("#endif\n",output)<0) status=2;
        if (!status) status = driverPublish();
    }
    return fclose(output) ? 2 : status;
}

int main(int argc, char **argv) {
    if (argc==2 && !strcmp(argv[1],"--build-info"))
        return puts("driver=arnie scanner=arnie checker=arnie emitter=arnie")==EOF || fflush(stdout) ? 2 : 0;
    command_args = argv;
    if (argc==2 && !strcmp(argv[1],"rebuild-c")) return rebuild();
    if (argc<3) return driverUsage();
    if (!strcmp(argv[1],"emit-ir")) argv[1]="scanner-ir";
    const char *action = argv[1];
    structured = argc==4 && !strcmp(action,"check") && !strcmp(argv[3],"--json");
    bool valid = structured;
    if (!strcmp(action,"run")) {
        arguments = argv + (argc==3 ? 2 : 3);
        valid = true;
    }
    if (argc==3) {
        const char *commands[] = {"build","check","check-arnie","check-driver","emit-c",
            "ir","ir-opt","driver-ir","scanner-ir","driver-project-ir","tokens","parse","typecheck","resolve","fmt-driver",NULL};
        for (int i=0; commands[i]; i++) if (!strcmp(action,commands[i])) valid=true;
    }
    if (argc==5 && !strcmp(action,"build") && !strcmp(argv[3],"-o")) valid=true;
    if (argc==4 && !strcmp(action,"fmt") &&
        (!strcmp(argv[3],"--stdout") || !strcmp(argv[3],"--check"))) valid=true;
    if (!valid) return driverUsage();
    destination = argc==5 ? argv[4] : "a.out";
    path = argv[2];
    int status = arnie_driver(argc,argv);
    if (output && fclose(output) && !status) status=2;
    return status;
}
