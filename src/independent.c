#define ARNIE_UPPERCASE 1
// POSIX host for the two translated roots. No bootstrap compiler passes.
#define _DARWIN_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <errno.h>
#include <limits.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#include "native.h"
#include "query.h"

int arnie_driver(int, char **);
int arnie_tokens(int, char **);
static FILE *source, *output;
static char *line, *path;
static size_t cap;
static char **command_args;
static int command_count;
static bool rebuilding, check_stats, inspecting;
static Query query;
static int row;
static char *cur;

static _Noreturn void fail(int code, const char *message) {
    if (row) fprintf(stderr,"%s:%d:%td: E%03d: %s\n",path,row,cur-line+1,code,message);
    else fprintf(stderr,"%s: E%03d: %s\n",path,code,message);
    exit(1);
}

static char *path_buffer(int n) {
    char *p = calloc(n,1);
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
#include "report.h"
#include "case_host.h"
#include "comparison.h"

static const char *cache_dir;
#include "cache_io.h"

#include "usage.h"

// The first translation by the pinned predecessor predates runtime observers.
// A new scanner provides the strong definition of this optional callback.
void (*arnie_tokens_observe)(const char *,size_t) __attribute__((weak));
static bool profiling, checking_bodies;
static uint64_t allocation_calls, requested_bytes, phase_start;
#include "profile.h"
static Phase declarations;

static void observe_translation(const char *function, size_t bytes) {
    if (!function) {
        allocation_calls++;
        requested_bytes += bytes;
    } else if (!checking_bodies && (!strcmp(function,"SYNTAX.PROJECT_BODIES") ||
                                    !strcmp(function,"syntax.projectBodies"))) {
        declarations = finish_phase(phase_start);
        checking_bodies = true;
        phase_start = profile_clock();
    }
}

int64_t driverOpen(void) {
    struct stat st;
    if (stat(path,&st)) { perror(path); return 2; }
    bool folder = S_ISDIR(st.st_mode);
    if (!folder && !(source=fopen(path,"rb"))) { perror(path); return 2; }
    start_inputs(folder);
    project_files(json && !testing && !benchmarking);
    return 0;
}

enum { MAX_JOBS = 32 };
static int jobs = 1, peak_jobs;
static bool report_jobs;

typedef struct {
    int first, limit;
    pid_t pid;
    FILE *body, *errors;
} Emission;

static int dispatch(const char *action, bool capture, Emission *worker) {
    char *runtime[] = {
#include "../build/ir.inc"
    };
    size_t count = sizeof runtime / sizeof *runtime;
    char *args[5 + 2*MAX_FILES + sizeof runtime / sizeof *runtime] = {command_args[0],(char *)action};
    // Public programs share verified lowering. Explicit scanner-ir retains
    // its narrower compiler translation contract.
    if (!strcmp(command_args[1],"run") || !strcmp(command_args[1],"build") ||
        !strcmp(command_args[1],"emit-c")) {
        if (!strcmp(action,"scanner-ir")) args[1] = "program-ir";
        if (!strcmp(action,"cache-ir")) args[1] = "program-cache-ir";
    }
    char hits[MAX_FILES+1];
    int n;
    if (!strcmp(action,"driver-ir")) {
        args[1] = path;
        args[2] = "driver-ir";
        n = 3;
    } else {
        n = graph_files(args,!cache_dir && !worker && !profiling);
        args[n++] = "";
        if (!strcmp(action,"cache-ir")) {
            for (int i=0; i<input_count; i++) {
                int id = inputs[i].module;
                bool assigned = !worker || (id>=worker->first && id<worker->limit);
                hits[i] = assigned && !entries[id].hit ? '0' : '1';
            }
            hits[input_count] = 0;
            args[n++] = hits;
        }
    }
    for (size_t i=0; i<count; i++) args[n++] = runtime[i];
    if (!capture) return arnie_tokens(n,args);
    if (worker) {
        worker->body = tmpfile();
        worker->errors = tmpfile();
        if (!worker->body || !worker->errors) return 2;
    } else if (!(output=tmpfile())) return 2;
    if (fflush(stdout)) return 2;
    pid_t child = fork();
    if (child<0) return 2;
    if (!child) {
        if (worker && dup2(fileno(worker->errors),STDERR_FILENO)<0) _exit(2);
        if (dup2(fileno(worker ? worker->body : output),STDOUT_FILENO)<0) _exit(2);
        if (benchmarking)
            printf("#define _POSIX_C_SOURCE 200809L\nenum { WARMUPS=%d, SAMPLES=%d, BATCH=%d };\n",
                   WARMUPS,SAMPLES,BATCH);
        if (profiling) {
            arnie_tokens_observe = observe_translation;
            phase_start = profile_clock();
        }
        int status = case_pass(n,args);
        if (fflush(stdout) || ferror(stdout)) status = 2;
        if (!status && profiling) {
            if (!checking_bodies) _exit(2);
            print_profile(declarations,finish_phase(phase_start));
        }
        _exit(fflush(stderr) ? 2 : status);
    }
    if (worker) {
        worker->pid = child;
        return 0;
    }
    int status;
    if (waitpid(child,&status,0)<0 || !WIFEXITED(status)) return 2;
    return WEXITSTATUS(status);
}

static int translate(const char *action, bool capture) {
    return dispatch(action,capture,NULL);
}

#include "manifest.h"
#include "cache_host.h"

int64_t driverGenerate(void) {
    int status;
    if (!strcmp(command_args[1],"driver-c")) status = translate("driver-c",true);
    else if (cache_dir) status = cached_translation();
    else if (jobs>1 && module_count>1) {
        status = emit_modules(NULL);
        for (int i=0; i<input_count; i++) fclose(inputs[i].stream);
    } else {
        peak_jobs = 1;
        status = translate("scanner-ir",true);
    }
    if (profiling) for (int i=0; i<input_count; i++) fclose(inputs[i].stream);
    if (!status && report_jobs && fprintf(stderr,"{\"peak_jobs\":%d}\n",peak_jobs)<0) return 2;
    return status;
}
int64_t driverFlush(void) { return fflush(stdout) || ferror(stdout) ? 2 : 0; }
int64_t driverIr(void) {
    const char *action = command_args[1];
    if (rebuilding && !strcmp(action,"scanner-ir")) action = "rebuild-scanner";
    return translate(action,testing || benchmarking);
}
int64_t driverResolve(void) {
    char *args[3 + 2*MAX_FILES] = {command_args[0],command_args[1]};
    return arnie_tokens(graph_files(args,true),args);
}
int64_t driverCheck(void) {
    bool dump = !strcmp(command_args[1],"ir") || !strcmp(command_args[1],"ir-opt") || !strcmp(command_args[1],"emit-ir");
    char *args[7 + 2*MAX_FILES] = {command_args[0],"check-arnie"};
    if (inspecting) {
        args[1] = command_args[1];
        int n = graph_files(args,true);
        char limit[32];
        snprintf(limit,sizeof limit,"%zu",query.budget > INT64_MAX ? (size_t)INT64_MAX : query.budget);
        args[n++] = "";
        args[n++] = (char *)(query.module ? query.module : "");
        args[n++] = (char *)(query.name ? query.name : "");
        args[n++] = limit;
        return arnie_tokens(n,args);
    }
    if (testing || benchmarking) {
        args[1] = "compact-check";
        return case_pass(graph_files(args,false),args);
    }
    if (!strcmp(command_args[1],"layout")) args[1] = "layout";
    else if (json) args[1] = "check-json";
    else if (check_stats) args[1] = "check-stats";
    int result = case_pass(graph_files(args,!dump),args);
    if (result && dump) exit(result);
    return result;
}

// The project checker writes reports only after the last semantic pass.
int64_t driverInspect(void) { return fflush(stdout) || ferror(stdout) ? 2 : 0; }
int64_t driverStats(void) { return fflush(stdout) || ferror(stdout) ? 2 : 0; }

int64_t driverScan(void) {
    if (!strcmp(command_args[1],"tokens")) return arnie_tokens(2,command_args+1);
    return arnie_tokens(3,(char *[]){command_args[0],path,command_args[1],NULL});
}

#define ARNIE_TOKENS
static bool word(char c) { return isalnum((unsigned char)c) || c=='_'; }
#include "format_host.h"
#include "format_write.h"

// The formatter validates a temporary descriptor while diagnostics refer to
// the caller's input. Preserve notes and paths belonging to imported files.
static int check_preview(const char *candidate) {
    FILE *errors = tmpfile();
    if (!errors) return 2;
    int saved = dup(STDERR_FILENO);
    if (saved < 0 || dup2(fileno(errors),STDERR_FILENO) < 0) return 2;
    int status = driverResolve();
    int bad = fflush(stderr);
    if (dup2(saved,STDERR_FILENO) < 0 || close(saved) || bad) return 2;
    if (status) {
        if (fseek(errors,0,SEEK_SET)) return 2;
        size_t n = strlen(candidate);
        while (getline(&line,&cap,errors)>=0) {
            const char *text = line;
            if (!strncmp(line,candidate,n) && (line[n]==':' || line[n]==' ')) {
                fputs(path,stderr);
                text += n;
            }
            fputs(text,stderr);
        }
        if (ferror(errors) || ferror(stderr)) status=2;
    }
    return fclose(errors) ? 2 : status;
}

// Validate the formatted bytes before publishing. Keep the original import root.
int64_t driverFormat(void) {
    bool private = !strcmp(command_args[1],"fmt-driver");
    bool preview = private || (command_args[3] && !strcmp(command_args[3],"--stdout"));
    bool stream = !private && preview && !strcmp(path,"-");
    struct stat st = {0};
    if (!stream && (lstat(path,&st) || !S_ISREG(st.st_mode))) {
        fputs("fmt requires a regular file\n",stderr);
        return 2;
    }
    if (stream) {
        path = "<stdin>";
        source = stdin;
    } else source = fopen(path,"rb");
    if (!source) { perror(path); return 2; }
    output = formatted = tmpfile();
    if (!formatted) return 2;
    bool siblings = arnie_driver(2,(char *[]){"arnie","format",NULL});
    if (ferror(source) || ferror(formatted) || fflush(formatted)) return 2;
    bool changed = false;
    row = 0;
    if (!preview) {
        if (fseek(source,0,SEEK_SET) || fseek(formatted,0,SEEK_SET)) return 2;
        unsigned char original[8192], rendered[sizeof original];
        for (;;) {
            size_t n = fread(original,1,sizeof original,source);
            size_t m = fread(rendered,1,sizeof rendered,formatted);
            if (ferror(source) || ferror(formatted)) return 2;
            if (n != m || memcmp(original,rendered,n)) {
                changed = true;
                break;
            }
            if (n < sizeof original) break;
        }
    }
    char candidate[64];
    snprintf(candidate,sizeof candidate,"/dev/fd/%d",fileno(formatted));
    if (fseek(formatted,0,SEEK_SET)) return 2;
    if (!stream && fclose(source)) return 2;
    source = fopen(candidate,"rb");
    if (!source) return 2;
    start_inputs(false);
    if (siblings && !stream) {
        const char *slash = strrchr(path,'/');
        directory(0,slash ? slash+1 : path);
    }
    project_files(false);
    if (fseek(formatted,0,SEEK_SET)) return 2;
    inputs[0].file = candidate;
    command_args[1] = private ? "check-driver" : "check-arnie";
    int status = check_preview(candidate);
    if (status) return status;
    if (preview) return driverPublish();
    if (!changed) return 0;
    if (!command_args[3]) return replace_formatted(formatted,st);
    fprintf(stderr,"%s needs formatting\n",path);
    return 1;
}

int64_t driverLayout(void) { return driverFlush(); }
int64_t driverField(int64_t i) { (void)i; return driverUsage(); }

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

static int rebuild_roots(void) {
    rebuilding = true;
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
    command_count = argc;
#ifdef ARNIE_DUAL_NAMES
    if (argc==4 && !strcmp(argv[1],"conformance") &&
        !strncmp(argv[2],"--candidate-names=",18))
        return arnie_driver(argc,argv);
#endif
    if ((argc>=4 && !strcmp(argv[1],"parity")) ||
        ((argc==2 || argc==3) && !strcmp(argv[1],"conformance")))
        return arnie_driver(argc,argv);
    if (argc==2 && !strcmp(argv[1],"rebuild-c")) return rebuild_roots();
    if (argc<3) return driverUsage();
    if (!strcmp(argv[1],"test")) argv[1]="test-ir";
    if (!strcmp(argv[1],"bench")) argv[1]="bench-ir";
    const char *action = argv[1];
    bool build = !strcmp(action,"build");
    bool emit = !strcmp(action,"emit-c");
    profiling = argc==4 && (emit || !strcmp(action,"driver-c")) && !strcmp(argv[3],"--profile");
    if (profiling) argc--;
    if (build && (argc=manifest_options(argc,argv))<0) return driverUsage();
    report_jobs = build && argc>=6 && !strcmp(argv[argc-1],"--stats") &&
                  !strcmp(argv[argc-3],"--jobs");
    if (report_jobs) argc--;
    if ((build || emit) && argc>=5 && !strcmp(argv[argc-2],"--jobs")) {
        const char *digits = argv[argc-1];
        jobs = 0;
        while (*digits>='0' && *digits<='9' && jobs<=MAX_JOBS)
            jobs = jobs*10 + (*digits++ - '0');
        if (*digits || !jobs || jobs>MAX_JOBS) {
            fprintf(stderr,"--jobs expects 1 through %d\n",MAX_JOBS);
            return 2;
        }
        argc -= 2;
    }
    testing = !strcmp(action,"test-ir");
    benchmarking = !strcmp(action,"bench-ir");
    json = (testing || benchmarking || !strcmp(action,"check")) && argc==4 && !strcmp(argv[3],"--json");
    check_stats = !strcmp(action,"check") && argc==4 && !strcmp(argv[3],"--stats");
    inspecting = !strcmp(action,"describe") || !strcmp(action,"context");
    if (inspecting && !query_options(&query,argc,argv)) {
        fputs("expected [--module PATH] [--name NAME] [--bytes N >= 64]\n",stderr);
        return 2;
    }
    bool valid = inspecting || json || check_stats || ((testing || benchmarking) && argc==3);
    if (!strcmp(action,"run")) {
        arguments = argv + (argc==3 ? 2 : 3);
        valid = true;
    }
    if (argc==3) {
        if (build || emit || !strcmp(action,"check")) valid=true;
        for (int i=0; passes[i]; i++) if (!strcmp(action,passes[i])) valid=true;
    }
    bool named = build && argc>=5 && !strcmp(argv[3],"-o");
    int next = named ? 5 : 3;
    if (named && argc==next) valid=true;
    explain = !strcmp(action,"explain");
    if ((build || explain) && argc==next+2 &&
        (!strcmp(argv[next],"--cache") || (build && !strcmp(argv[next],"--rebuild")))) {
        rebuild = !strcmp(argv[next],"--rebuild");
        cache_dir = argv[next+1];
        if (!*cache_dir) return 2;
        valid = true;
    }
    if (!strcmp(action,"fmt")) {
        if (argc==4 && !strncmp(argv[2],"--",2)) {
            char *flag = argv[2];
            argv[2] = argv[3];
            argv[3] = flag;
        }
        valid = strncmp(argv[2],"--",2) && (argc==3 || (argc==4 &&
            (!strcmp(argv[3],"--stdout") || !strcmp(argv[3],"--check"))));
    }
    if (!valid) return driverUsage();
    destination = named ? argv[4] : "a.out";
    path = argv[2];
    int status = arnie_driver(argc,argv);
    if (output && fclose(output) && !status) status=2;
    return status;
}
