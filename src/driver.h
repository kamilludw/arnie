#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#include "profile.h"

static void compile(void) {
    if (benchmarking) emit("#define _POSIX_C_SOURCE 200809L\n");
    emit("%s",
#include "../build/runtime.inc"
    );
    emit("%s","#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n"
    );
    if (testing || benchmarking) emit("%s",
          "static int column; static size_t start,end;\n"
          "static void location(int c,size_t a,size_t b){column=c;start=a;end=b;}\n"
          "static void failure(int line,int kind){fprintf(stderr,\"%d %d %zu %zu %d\\n\","
          "line,column,start,end,kind);exit(1);}\n");
    emit("%s",
          "static int64_t calc(char op,int64_t a,int64_t b,int line){\n"
          "  int64_t out; int err=checked(op,a,b,&out);\n"
    );
    if (testing || benchmarking) emit("  if(err) failure(line,err);\n");
    else emit("%s","  if(err){fprintf(stderr,\"line %d: %s\\n\",line,"
          "err==2?\"division by zero\":\"integer overflow\"); exit(1);}\n");
    emit("  return out;\n}\n");
    if (benchmarking) {
        emit("enum { WARMUPS=%d, SAMPLES=%d, BATCH=%d };\n",WARMUPS,SAMPLES,BATCH);
        emit("%s",
#include "../build/benchmark.inc"
        );
    }
    emit("%s",
#include "../build/strings.inc"
    );
    emit("static void bounds(int line){");
    if (testing || benchmarking) emit("failure(line,3);");
    else emit("fprintf(stderr,\"line %%d: byte range out of bounds%%c\",line,10); exit(1);");
    emit("}\n");
    if (cache_dir) prepare_cache();
    Phase declarations = {0};
    uint64_t start = 0;
    if (profiling) {
        allocation_calls = requested_bytes = 0;
        start = profile_clock();
    }
    collect();
    if (profiling) {
        declarations = finish_phase(start);
        start = profile_clock();
    }
    if (cache_dir) lookup_cache();
    if (!explain) {
        bodies();
        check_imports();
        if (profiling) print_profile(declarations,finish_phase(start));
        if (cache_dir) save_cache();
    } else fclose(shared_key);
    for (int i=1; i<input_count; i++) fclose(inputs[i].stream);
    source = inputs[0].stream;
    if (output && (fflush(output) || ferror(output))) { perror("generated C"); exit(2); }
    free(line);
}

// The generated driver owns sequencing. Only the host handles descriptors
// and raw paths. The bootstrap and test runner share the same process code.
static int launch(char **args, bool compiler) {
    if (compiler && fseek(output,0,SEEK_SET)) { perror("generated C"); return 2; }
    pid_t pid = fork();
    if (pid < 0) { perror("fork"); return 2; }
    if (!pid) {
        if (compiler && dup2(fileno(output),STDIN_FILENO)<0) { perror("dup2"); _exit(2); }
        if (compiler) execvp(args[0],args);
        else execv(args[0],args);
        perror(args[0]);
        _exit(2);
    }
    int status;
    while (waitpid(pid,&status,0)<0)
        if (errno != EINTR) { perror("waitpid"); return 2; }
    if (WIFEXITED(status)) return WEXITSTATUS(status);
    return WIFSIGNALED(status) ? 128+WTERMSIG(status) : 2;
}

static const char *destination;
static char run_directory[]="/tmp/arnie-XXXXXX", program[64];
static char **arguments;
static bool report_jobs;

int64_t driverUsage(void) {
    fputs("usage: arnie check FILE [--json|--stats] | bench FILE [--json] | test FILE [--json] | run FILE [-- ARG...] | build FILE [-o PATH] [--cache DIR|--rebuild DIR] [--jobs N [--stats]] [--manifest|--verify-manifest JSON] | explain FILE --cache DIR | describe FILE | context FILE | tokens FILE | parse FILE | ir FILE | ir-opt FILE | emit-ir FILE | scanner-ir FILE | driver-project-ir FILE | typecheck FILE | parity COMPILER FILE... | conformance [COMPILER] | check-arnie FILE | check-driver FILE | resolve FILE | layout FILE | emit-c FILE [--jobs N] | fmt FILE [--check|--stdout] | --build-info\n",stderr);
    return 2;
}

static bool folder;

int64_t driverOpen(void) {
    struct stat root;
    folder = !stat(path,&root) && S_ISDIR(root.st_mode);
    if (folder) start_inputs(true);
    else {
        source=fopen(path,"rb");
        if (!source) { perror(path); return 2; }
        start_inputs(false);
    }
    return 0;
}

int64_t driverCheck(void) {
    compile();
    if (report_jobs) fprintf(stderr,"{\"peak_jobs\":%d}\n",peak_jobs);
    fclose(source);
    return 0;
}

int64_t driverGenerate(void) {
    output=tmpfile();
    if (!output) { perror("tmpfile"); return 2; }
    return driverCheck();
}

int64_t driverStats(void) {
    printf("{\"name_probes\":%" PRIu64 ",\"emitted_bytes\":%" PRIu64
           ",\"match_dispatches\":%" PRIu64 ",\"match_branches\":%" PRIu64 "}\n",
           name_probes,emitted_bytes,match_dispatches,match_branches);
    return fflush(stdout) || ferror(stdout) ? 2 : 0;
}

int64_t driverJson(void) {
    puts("{\"version\":2,\"errors\":[]}");
    return fflush(stdout) || ferror(stdout) ? 2 : 0;
}

int64_t driverPublish(void) {
    if (fseek(output,0,SEEK_SET)) return 2;
    int c;
    while ((c=fgetc(output))!=EOF) putchar(c);
    return ferror(output) || fflush(stdout) || ferror(stdout) ? 2 : 0;
}

int64_t driverDestination(void) {
    if (!same_input(destination)) return 0;
    fputs("invalid output path or same file as source\n",stderr);
    return 2;
}

int64_t driverTemporary(void) {
    if (!mkdtemp(run_directory)) { perror("mkdtemp"); return 2; }
    snprintf(program,sizeof program,"%s/program",run_directory);
    destination = program;
    return 0;
}

#ifdef ARNIE_TOKENS
static bool manifest;
static char *expected_manifest;

static int record_build(void) {
    static const char script[] = {
#include "../build/manifest.inc"
    };
    char *args[9 + MAX_FILES] = {"python3","-I","-c",(char *)script,ARNIE_VERSION,
        *modules[0].directory ? modules[0].directory : "/", (char *)destination,
        expected_manifest ? expected_manifest : ""};
    for (int i=0; i<input_count; i++) args[8+i]=inputs[i].file;
    return launch(args,true);
}
#endif

int64_t driverLink(void) {
#ifdef ARNIE_TOKENS
    if (expected_manifest) return record_build();
#endif
    char *args[] = {"cc","-std=c17","-O2","-x","c","-","-o",(char *)destination,NULL};
    if (launch(args,true)) return 2;
#ifdef ARNIE_TOKENS
    if (manifest) return record_build();
#endif
    return 0;
}

int64_t driverExecute(void) {
    // Reuse the delimiter slot as argv[0]. Preserve even non-UTF-8 arguments.
    arguments[0] = program;
    return launch(arguments,false);
}

int64_t driverCleanup(void) {
    int failed = unlink(program) && errno != ENOENT;
    if (failed) perror(program);
    if (rmdir(run_directory)) { perror(run_directory); return 2; }
    return failed ? 2 : 0;
}

#include "runner.h"
#include "format.h"
#include "context.h"

#ifdef ARNIE_TOKENS
static char **command_args;
static int command_count;
#endif
static Query query;
static bool dry, preview;

int64_t driverFormat(void) {
    if (preview && !strcmp(path,"-")) {
        path = "<stdin>";
        source = stdin;
    } else source=fopen(path,"rb");
    if (!source) { perror(path); return 2; }
    return format_file(dry,preview);
}

#ifdef ARNIE_TOKENS
int arnie_tokens(int argc, char **argv);
int64_t driverCases(void) { return run_tests(program); }
int64_t driverInspect(void) { return report_symbols(query); }
int64_t driverFlush(void) { return fflush(stdout) || ferror(stdout) ? 2 : 0; }
int64_t driverLayout(void) { print_layouts(); return driverFlush(); }

int64_t driverParity(void) {
    static const char script[] = {
#include "../build/parity.inc"
    };
    char **args = calloc((size_t)command_count+4,sizeof *args);
    if (!args) return 2;
    args[0]="python3";
    args[1]="-I";
    args[2]="-c";
    args[3]=(char *)script;
    args[4]=command_args[0];
    for (int i=2; i<command_count; i++) args[i+3]=command_args[i];
    execvp(args[0],args);
    perror("python3");
    free(args);
    return 2;
}

int64_t driverConformance(void) {
    static const char script[] = {
#include "../build/conformance.inc"
    };
    execlp("python3","python3","-I","-c",script,command_args[0],command_args[2],(char *)NULL);
    perror("python3");
    return 2;
}

int64_t driverScan(void) {
    char **argv = command_args;
    if (!strcmp(argv[1],"tokens")) return arnie_tokens(2,argv+1);
    return arnie_tokens(3,(char *[]){argv[0],argv[2],argv[1],NULL});
}

static int graph_files(char **args, bool close_files) {
    int n = 2;
    for (int i=0; i<input_count; i++) {
        int id = inputs[i].module;
        args[n++] = id ? modules[id].directory + strlen(modules[0].directory)+1 : ".";
        args[n++] = inputs[i].file;
        if (close_files) fclose(inputs[i].stream);
    }
    return n;
}

// The experimental checker needs a file inventory, not a native pass.
// Read only import prefixes. Syntax, alias and cycle checks belong to Arnie.
static void project_files(void) {
    const char prefix[] = "I HAVE DETAILED FILES ";
    for (int i=0; i<input_count; i++) {
        while (getline(&line,&cap,inputs[i].stream)>=0) {
            if (strncmp(line,prefix,sizeof prefix-1)) continue;
            char *p = line+sizeof prefix-1;
            char *dir = modules[0].directory;
            for (;;) {
                p += strspn(p," ");
                size_t n = strspn(p,"abcdefghijklmnopqrstuvwxyz0123456789");
                if (!n || n>63) break;
                char component[64] = {0};
                memcpy(component,p,n);
                dir = join(dir,component);
                p += n;
                p += strspn(p," ");
                if (*p=='.') { p++; continue; }
                if (*p && !strchr("#\r\n",*p)) break;
                int id = 1;
                while (id<module_count && strcmp(modules[id].directory,dir)) id++;
                if (id==module_count) {
                    if (id==MAX_FILES) fail(8,"module graph exceeds 128 modules");
                    modules[module_count++].directory = dir;
                    directory(id,NULL);
                }
                break;
            }
        }
        if (ferror(inputs[i].stream)) { perror(inputs[i].file); exit(2); }
    }
}

int64_t driverResolve(void) {
    char *args[3 + 2*MAX_FILES] = {command_args[0],command_args[1]};
    if (!strcmp(command_args[1],"resolve")) {
        do next_line(); while (level >= 0);
    } else project_files();
    return arnie_tokens(graph_files(args,true),args);
}

int64_t driverIr(void) {
    char **argv = command_args;
    char *runtime[] = {
#include "../build/ir.inc"
        ,NULL};
    char *args[3 + 2*MAX_FILES + sizeof runtime / sizeof *runtime] = {argv[0],argv[1]};
    int n;
    if (!strcmp(argv[1],"driver-ir")) {
        args[1] = argv[2];
        args[2] = argv[1];
        n = 3;
    } else {
        bool independent = !strcmp(argv[1],"scanner-ir") || !strcmp(argv[1],"driver-project-ir");
        if (independent) project_files();
        n = graph_files(args,independent);
        args[n++] = "";
    }
    bool cases = testing || benchmarking;
    if (cases || !strcmp(argv[1],"scanner-ir") || !strcmp(argv[1],"driver-project-ir") || !strcmp(argv[1],"driver-ir") || !strcmp(argv[1],"emit-ir"))
        for (int i=0; runtime[i]; i++) args[n++] = runtime[i];
    if (!cases) return arnie_tokens(n,args);
    // Isolate the generated translation from the parent's case report.
    output = tmpfile();
    if (!output || fflush(stdout)) return 2;
    pid_t child = fork();
    if (!child) {
        if (dup2(fileno(output),STDOUT_FILENO)<0) _exit(2);
        if (benchmarking)
            printf("#define _POSIX_C_SOURCE 200809L\nenum { WARMUPS=%d, SAMPLES=%d, BATCH=%d };\n",
                   WARMUPS,SAMPLES,BATCH);
        int status = arnie_tokens(n,args);
        _exit(fflush(stdout) || ferror(stdout) ? 2 : status);
    }
    int status;
    if (child<0 || waitpid(child,&status,0)<0 || !WIFEXITED(status)) return 2;
    return WEXITSTATUS(status);
}
#endif

int main(int argc, char **argv) {
    if (argc>=2 && !strcmp(argv[1],"--build-info")) {
        if (argc!=2) return driverUsage();
#ifdef ARNIE_TOKENS
        const char *info = "driver=arnie scanner=arnie checker=c emitter=c";
#else
        const char *info = "driver=c scanner=c checker=c emitter=c";
#endif
        return puts(info)==EOF || fflush(stdout)==EOF ? 2 : 0;
    }
#ifdef ARNIE_TOKENS
    command_args = argv;
    command_count = argc;
    if ((argc>=4 && !strcmp(argv[1],"parity")) ||
        ((argc==2 || argc==3) && !strcmp(argv[1],"conformance")) ||
        (argc==3 && (!strcmp(argv[1],"tokens") || !strcmp(argv[1],"parse") || !strcmp(argv[1],"typecheck"))))
        return arnie_driver(argc,argv);
#endif
    query.api = argc>=3 && !strcmp(argv[1],"describe");
    bool inspect = query.api || (argc>=3 && !strcmp(argv[1],"context"));
    if (inspect) {
        if (!query_options(&query,argc,argv)) {
            fputs("expected [--module PATH] [--name NAME] [--bytes N >= 64]\n",stderr);
            return 2;
        }
        argc = 3;
    }
    bool fmt = argc>=3 && !strcmp(argv[1],"fmt");
    bool before = fmt && argc==4 && !strncmp(argv[2],"--",2);
    const char *flag = fmt && argc==4 ? argv[before ? 2 : 3] : "";
    dry = !strcmp(flag,"--check");
    driver_source = argc==3 && !strcmp(argv[1],"fmt-driver");
    fmt |= driver_source;
    preview = driver_source || !strcmp(flag,"--stdout");
    bool resolve = argc==3 && (!strcmp(argv[1],"resolve") || !strcmp(argv[1],"check-arnie") || !strcmp(argv[1],"check-driver") || !strcmp(argv[1],"scanner-ir") || !strcmp(argv[1],"driver-project-ir"));
    bool ir = argc==3 && (!strcmp(argv[1],"driver-ir") || !strcmp(argv[1],"ir") || !strcmp(argv[1],"ir-opt") || !strcmp(argv[1],"emit-ir"));
    bool check = ir || (argc>=3 && !strcmp(argv[1],"check"));
    bool run = argc>=3 && !strcmp(argv[1],"run");
    bool build = argc>=3 && !strcmp(argv[1],"build");
    bool show = argc>=3 && !strcmp(argv[1],"emit-c");
    profiling = argc==4 && (show || !strcmp(argv[1],"driver-c")) && !strcmp(argv[3],"--profile");
    if (profiling) argc--;
    if (argc==3 && !strcmp(argv[1],"driver-c")) driver_source = show = true;
#ifdef ARNIE_TOKENS
    // Build options take one operand each, except the trailing job stats flag.
    int next = 3;
    if (build) {
        while (next+1 < argc && (!strcmp(argv[next],"-o") || !strcmp(argv[next],"--cache") ||
               !strcmp(argv[next],"--rebuild") || !strcmp(argv[next],"--jobs"))) next+=2;
        if (next < argc && !strcmp(argv[next],"--stats")) next++;
    }
    if (build && argc==next+2 && !strcmp(argv[next],"--verify-manifest")) {
        expected_manifest=argv[argc-1];
        if (!*expected_manifest) return driverUsage();
        argc-=2;
    } else if (build && argc==next+1 && !strcmp(argv[next],"--manifest")) {
        manifest=true;
        argc--;
    }
#endif
    report_jobs = build && argc>=6 && !strcmp(argv[argc-1],"--stats") &&
                       !strcmp(argv[argc-3],"--jobs");
    if (report_jobs) argc--;
    if ((build || show) && argc>=5 && !strcmp(argv[argc-2],"--jobs")) {
        const char *n = argv[argc-1];
        jobs = 0;
        while (*n >= '0' && *n <= '9' && jobs <= MAX_JOBS) jobs = jobs*10 + (*n++ - '0');
        if (*n || !jobs || jobs > MAX_JOBS) {
            fprintf(stderr,"--jobs expects 1 through %d\n",MAX_JOBS);
            return 2;
        }
        argc -= 2;
    }
    explain = argc == 5 && !strcmp(argv[1],"explain") && !strcmp(argv[3],"--cache");
    if (explain || (build && (argc == 5 || argc == 7) &&
        (!strcmp(argv[argc-2],"--cache") || !strcmp(argv[argc-2],"--rebuild")))) {
        rebuild = !strcmp(argv[argc-2],"--rebuild");
        cache_dir = argv[argc-1];
        if (!*cache_dir) return 2;
        argc -= 2;
    }
    bool layout = argc==3 && !strcmp(argv[1],"layout");
    testing = argc>=3 && !strcmp(argv[1],"test");
    benchmarking = argc>=3 && !strcmp(argv[1],"bench");
#ifdef ARNIE_TOKENS
    testing |= argc>=3 && !strcmp(argv[1],"test-ir");
    benchmarking |= argc>=3 && !strcmp(argv[1],"bench-ir");
#endif
    json = (check || testing || benchmarking) && argc==4 && !strcmp(argv[3],"--json");
    bool stats = check && argc==4 && !strcmp(argv[3],"--stats");
    bool named = build && argc==5 && !strcmp(argv[3],"-o");
    if (!(resolve || inspect || explain || benchmarking || testing || check || run || build || show || layout || fmt) ||
        (argc!=3 && !run && !named && !stats && !json && !dry && !preview)) return driverUsage();
    path=argv[before ? 3 : 2];
    destination=named ? argv[4] : "a.out";
    if (run) arguments=argv+(argc==3 ? 2 : 3);
#ifndef ARNIE_TOKENS
    if (run && argc>3 && strcmp(argv[3],"--")) return driverUsage();
#endif
#ifdef ARNIE_TOKENS
    int status=arnie_driver(argc,argv);
    if (output && fclose(output) && !status) status=2;
    return status;
#else
    if (fmt) return driverFormat();
    if (driverOpen() || resolve) return 2;
    if (inspect || check || layout) driverCheck();
    else if (driverGenerate()) return 2;
    if (ir) return 2;
    if (inspect) return report_symbols(query);
    int rc=0;
    if (explain) {
        if (fflush(stdout) || ferror(stdout)) rc=2;
    } else if (layout) {
        print_layouts();
        if (fflush(stdout) || ferror(stdout)) rc=2;
    } else if (check) {
        if (stats) rc=driverStats();
        if (json) rc=driverJson();
    } else if (show) rc=driverPublish();
    else if (run || testing || benchmarking) {
        if (driverTemporary()) return 2;
        rc=driverLink();
        if (!rc) rc=run ? driverExecute() : run_tests(program);
        if (driverCleanup() && !rc) rc=2;
    } else {
        if (driverDestination()) return 2;
        rc=driverLink();
    }
    if (output) fclose(output);
    return rc;
#endif
}
