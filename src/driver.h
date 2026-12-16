#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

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
    collect();
    if (cache_dir) lookup_cache();
    if (!explain) {
        bodies();
        check_imports();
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
    fputs("usage: arnie check FILE [--json|--stats] | bench FILE [--json] | test FILE [--json] | run FILE [-- ARG...] | build FILE [-o PATH] [--cache DIR|--rebuild DIR] [--jobs N [--stats]] | explain FILE --cache DIR | describe FILE | context FILE | tokens FILE | parse FILE | ir FILE | ir-opt FILE | emit-ir FILE | typecheck FILE | conformance [COMPILER] | resolve FILE | layout FILE | emit-c FILE [--jobs N] | fmt FILE [--check|--stdout]\n",stderr);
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

int64_t driverLink(void) {
    char *args[] = {"cc","-std=c17","-O2","-x","c","-","-o",(char *)destination,NULL};
    return launch(args,true) ? 2 : 0;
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
int arnie_driver(int argc, char **argv);
int arnie_tokens(int argc, char **argv);
#endif

int main(int argc, char **argv) {
#ifdef ARNIE_TOKENS
    if ((argc == 2 || argc == 3) && !strcmp(argv[1],"conformance")) {
        static const char script[] = {
#include "../build/conformance.inc"
        };
        execlp("python3","python3","-I","-c",script,argv[0],argv[2],(char *)NULL);
        perror("python3");
        return 2;
    }
    if (argc == 3 && !strcmp(argv[1],"tokens")) return arnie_tokens(argc-1,argv+1);
    if (argc == 3 && (!strcmp(argv[1],"parse") || !strcmp(argv[1],"typecheck"))) return arnie_tokens(3,(char *[]){argv[0],argv[2],argv[1],NULL});
#endif
    Query query = {.api=argc>=3 && !strcmp(argv[1],"describe")};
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
    bool dry = !strcmp(flag,"--check"), preview = !strcmp(flag,"--stdout");
    bool resolve = argc==3 && !strcmp(argv[1],"resolve");
    bool ir = argc==3 && (!strcmp(argv[1],"ir") || !strcmp(argv[1],"ir-opt") || !strcmp(argv[1],"emit-ir"));
    bool check = ir || (argc>=3 && !strcmp(argv[1],"check"));
    bool run = argc>=3 && !strcmp(argv[1],"run");
    bool build = argc>=3 && !strcmp(argv[1],"build");
    bool show = argc>=3 && !strcmp(argv[1],"emit-c");
#ifndef ARNIE_TOKENS
    driver_source = argc==3 && !strcmp(argv[1],"driver-c");
    show |= driver_source;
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
    if ((check && !ir) || show || build || run) {
        int status=arnie_driver(argc,argv);
        if (output && fclose(output) && !status) status=2;
        return status;
    }
#endif
    if (fmt) {
        if (preview && !strcmp(path,"-")) {
            path = "<stdin>";
            source = stdin;
        } else source=fopen(path,"rb");
        if (!source) { perror(path); return 2; }
        return format_file(dry,preview);
    }
    if (driverOpen()) return 2;
    if (resolve) {
#ifdef ARNIE_TOKENS
        // Reuse the host directory walker, without checking declarations or bodies.
        char *args[3 + 2*MAX_FILES] = {argv[0],"resolve"};
        int n = 2;
        do next_line(); while (level >= 0);
        for (int i=0; i<input_count; i++) {
            int id = inputs[i].module;
            args[n++] = id ? modules[id].directory + strlen(modules[0].directory)+1 : ".";
            args[n++] = inputs[i].file;
            fclose(inputs[i].stream);
        }
        return arnie_tokens(n,args);
#else
        return 2;
#endif
    }
    if (inspect || check || layout) driverCheck();
    else if (driverGenerate()) return 2;
    if (ir) {
#ifdef ARNIE_TOKENS
        if (!folder && input_count == 1 && !strcmp(argv[1],"emit-ir"))
        {
            char *args[] = {argv[0],argv[2],argv[1],
#include "../build/ir.inc"
                ,NULL};
            return arnie_tokens((int)(sizeof args / sizeof *args)-1,args);
        }
        if (!folder && input_count == 1)
            return arnie_tokens(3,(char *[]){argv[0],argv[2],argv[1],NULL});
#endif
        fputs("ir requires one source file\n",stderr);
        return 2;
    }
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
}
