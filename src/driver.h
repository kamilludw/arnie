#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#include "profile.h"
#include "context.h"
#include "documentation.h"

static bool deterministic;

// Both emitters must see the counters before any allocating runtime helper.
static const char bench_allocations[] =
    "#include <stdlib.h>\n"
    "#include <stdatomic.h>\n"
    "static _Atomic size_t benchAllocations;\n"
    "static void benchCount(void){atomic_fetch_add_explicit(&benchAllocations,1,memory_order_relaxed);}\n"
    "static void *benchMalloc(size_t n){benchCount();return malloc(n);}\n"
    "static void *benchCalloc(size_t n,size_t w){benchCount();return calloc(n,w);}\n"
    "static void *benchRealloc(void *p,size_t n){benchCount();return realloc(p,n);}\n"
    "#define malloc benchMalloc\n#define calloc benchCalloc\n#define realloc benchRealloc\n";

// Rebuild file identities outside cached bodies, even for a path-only rename.
static void checked_reporter(void) {
    emit("static void checkedFailure(uint64_t site,const char *message){\n"
         "  int line=(int)(uint32_t)site; flockfile(stderr);\n");
    if (input_count > 1) {
        emit("  static const struct {int base; const char *file;} files[]={\n");
        for (int i=0; i<input_count; i++) {
            emit("    {%d,\"",inputs[i].base);
            emit_runtime_file(i);
            emit("\"},\n");
        }
        emit("  };\n  int i=%d; while(i && files[i].base>=line) i--;\n",input_count-1);
        emit("%s","  fprintf(stderr,\"%s:%d:%u: %s\\n\",files[i].file,line-files[i].base,"
                  "(unsigned)(site>>32),message);\n");
    } else emit("%s","  fprintf(stderr,\"line %d: %s\\n\",line,message);\n");
    emit("  exit(1);\n}\n");
}

// Emit after host discovery so only live servers need a recovery boundary.
static void checked_helpers(void) {
    if (has_listener) {
        emit("#define ARNIE_HANDLER 1\n"
             "static _Thread_local int handling, handlerFailed;\n"
             "static int handlerTrap(void){if(!handling)return 0; handlerFailed=1; return 1;}\n");
    }
    if (!testing && !benchmarking) checked_reporter();
    emit("%s",
          "static int64_t calc(char op,int64_t a,int64_t b,uint64_t site){\n"
          "  int64_t out; int err=arnie_runtime_checked(op,a,b,&out);\n"
    );
    if (has_listener) emit("  if(err && handlerTrap()) return 0;\n");
    if (testing || benchmarking) emit("  if(err) failure((int)site,err);\n");
    else emit("  if(err) checkedFailure(site,err==2?\"division by zero\":\"integer overflow\");\n");
    emit("  return out;\n}\n");
    if (benchmarking) {
        emit("enum { WARMUPS=%d, SAMPLES=%d, BATCH=%d };\n",WARMUPS,SAMPLES,BATCH);
        emit("%s",
#include "../build/benchmark.inc"
        );
    }
    if (has_bits) {
        emit("static void shiftRange(uint64_t site){");
        if (has_listener) emit("if(handlerTrap())return;");
        if (testing || benchmarking) emit("failure((int)site,%d);",SHIFT_RANGE);
        else emit("checkedFailure(site,\"%s\");",shift_error);
        emit("}\n");
    }
    if (has_character_slice) {
        emit("static void characterBounds(uint64_t site){");
        if (has_listener) emit("if(handlerTrap())return;");
        if (testing || benchmarking) emit("failure((int)site,%d);",CHARACTER_RANGE);
        else emit("checkedFailure(site,\"character range out of bounds\");");
        emit("}\n");
    }
    emit("static void bounds(uint64_t site){");
    if (has_listener) emit("if(handlerTrap())return;");
    if (testing || benchmarking) emit("failure((int)site,3);");
    else emit("checkedFailure(site,\"byte range out of bounds\");");
    emit("}\n");
}

static void compile(void) {
    if (native_profile) emit("#define _DARWIN_C_SOURCE\n");
    emit("#define _POSIX_C_SOURCE 200809L\n");
    if (benchmarking) emit("%s",bench_allocations);
    emit("%s",
#include "../build/runtime.inc"
    );
    emit("%s","#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n"
    );
    if (execution_trace) {
        static const char runtime_trace[] = {
#include "../build/execution_trace.inc"
        };
        emit("%s",runtime_trace);
    }
    if (native_profile) {
        static const char runtime_profile[] = {
#include "../build/native_profile.inc"
        };
        emit("%s",runtime_profile);
    }
    // The deterministic runner already unsets ARNIE_TASK_TRACE. Its generated
    // executable can still be replayed directly with scheduler tracing enabled.
    if (deterministic) emit("#define ARNIE_DETERMINISTIC 1\n");
    else if (testing || benchmarking) emit("#define ARNIE_CASE 1\n");
    if (coverage) emit("%s",
          "#include <sys/mman.h>\n#include <unistd.h>\n"
          "static _Atomic unsigned char *covHits;\n"
          "static int covBranch(int id,int value){covHits[id+!value]=1;return value;}\n");
    // Hold stderr from the first diagnostic byte through exit. A second
    // failing task must neither append a report nor terminate the writer.
    if (testing || benchmarking) emit("%s",
          "static _Thread_local int column; static _Thread_local size_t start,end;\n"
          "static void location(int c,size_t a,size_t b){column=c;start=a;end=b;}\n"
          "static void failure(int line,int kind){flockfile(stderr);fprintf(stderr,\"%d %d %zu %zu %d\\n\","
          "line,column,start,end,kind);exit(1);}\n");
    if (cache_dir) prepare_cache();
    Phase declarations = {0};
    uint64_t start = 0;
    if (profiling) {
        allocation_calls = requested_bytes = 0;
        start = profile_clock();
    }
    if (execution_trace) start = profile_clock();
    collect();
    if (has_exit || has_listener) {
        emit("static %sint programExit = -1;\n#define ARNIE_EXITING (programExit >= 0%s)\n",
             has_parallel_server ? "_Thread_local " : "", has_listener ? " || handlerFailed" : "");
        if (testing) emit("static %sint exitLine;\n",has_parallel_server ? "_Thread_local " : "");
    }
    if (native_profile) {
        emit("static Profile profileRows[] = {\n");
        for (int i=0; i<=function_count; i++) {
            Function *f = i < function_count ? &functions[i] : NULL;
            int at = f ? f->decl.line : entry_line;
            const char *name = !f ? "IT'S SHOWTIME" : f->contract ? f->method : f->name;
            emit("{.file=\"");
            for (const unsigned char *s=(const unsigned char *)filename(at); *s; s++)
                emit("\\%03o",(unsigned)*s);
            emit("\",.name=\"%s\",.line=%d},\n",name,local_line(at));
        }
        emit("};\n");
    }
    if (has_lists && has_chains) list_callbacks();
    if (has_multipart) multipart_callback();
    if (has_walk) walk_callback();
    if (has_glob) emit("%s",
#include "../build/glob.inc"
    );
    if (has_scope || has_temporary)
        emit("typedef struct { int64_t r0; OptIoError r1, r2; } IoScope;\n");
    if (has_scope) stream_callback();
    if (has_temporary) temporary_callback();
    if (has_server) server_callback();
    if (has_logging) logging_callbacks();
    if (profiling) {
        declarations = finish_phase(start);
        start = profile_clock();
    }
    uint64_t body_start = execution_trace ? profile_clock() : 0;
    if (cache_dir) lookup_cache();
    if (!explain) {
        if (documenting) {
            page = tmpfile();
            if (!page) { perror("tmpfile"); exit(2); }
            fputs("<!doctype html>\n<meta charset=utf-8>\n<title>API</title>\n<h1>Public API</h1>\n",page);
        }
        bodies();
        if (page && doc_body) fputs("</pre>\n",page);
        check_imports();
        if (execution_trace)
            emit("static void traceBegin(void){traceInit(%" PRIu64 "ULL,%" PRIu64 "ULL);}\n",
                 body_start-start,profile_clock()-start);
        if (profiling) print_profile(declarations,finish_phase(start));
        if (cache_dir) save_cache();
    } else fclose(shared_key);
    for (int i=1; i<input_count; i++) if (inputs[i].stream) fclose(inputs[i].stream);
    source = inputs[0].stream;
    if (output && (fflush(output) || ferror(output))) { perror("generated C"); exit(2); }
    free(ahead);
    free(line);
}

#include "process.h"
static bool report_jobs;

int64_t driverUsage(void) {
    fputs("usage: arnie check FILE [--json|--stats] | bench FILE [--json] | test FILE [--json|--coverage|--deterministic] | test FILE --property NAME --seed INT | run FILE [-- ARG...] | build FILE [-o PATH] [--cache DIR|--rebuild DIR] [--jobs N [--stats]] [--debug|--release] [--manifest|--verify-manifest JSON] | build FILE [-o PATH] --profile | build FILE [-o PATH] --trace | explain FILE --cache DIR | vet FILE | doc FILE | lsp | migrate SOURCE [--output DIR] | compat OLD NEW | describe FILE | context FILE | tokens FILE | parse FILE | ir FILE | ir-opt FILE | emit-ir FILE | scanner-ir FILE | driver-project-ir FILE | typecheck FILE | parity COMPILER FILE... | conformance [COMPILER] | conformance --frozen COMPILER | check-arnie FILE | check-driver FILE | resolve FILE | layout FILE | emit-c FILE [--jobs N] | fmt FILE [--check|--stdout] | lock FILE | vendor FILE | upgrade FILE | new [DIR [NAME]] | provenance ROOT [--verify JSON] | --version | --build-info\n",stderr);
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
    validate_root(folder);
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

static char *optimization = "-O2";

#ifdef ARNIE_TOKENS
static bool manifest;
static char *expected_manifest;

static int record_build(void) {
    static const char script[] = {
#include "../build/manifest.inc"
    };
    char libraries[40];
    snprintf(libraries,sizeof libraries,"%s%s%s",has_archives || has_compression || has_png ? "-lz " : "",
             has_https ? "-lcurl " : "", has_sql ? "-lsqlite3" : "");
    char *args[12 + MAX_FILES + sizeof manifests / sizeof *manifests] = {"python3","-I","-c",(char *)script,ARNIE_VERSION,
        *modules[0].directory ? modules[0].directory : "/", (char *)destination,
        expected_manifest ? expected_manifest : "", libraries, ARNIE_TARGET, optimization};
    for (int i=0; i<input_count; i++) args[11+i]=inputs[i].file;
    if (manifests[0])
        for (int i=0; i<manifest_count; i++) args[11+input_count+i]=manifests[i];
    return launch(args,true);
}
#endif

int64_t driverLink(void) {
#ifdef ARNIE_TOKENS
    if (expected_manifest) return record_build();
#endif
    char *args[14] = {"cc","-target",ARNIE_TARGET,"-std=c17",optimization,"-x","c","-","-o",(char *)destination};
    int n = 10;
    if (has_archives || has_compression || has_png) args[n++] = "-lz";
    if (has_https) args[n++] = "-lcurl";
    if (has_sql) args[n++] = "-lsqlite3";
    if (launch(args,true)) return 2;
#ifdef ARNIE_TOKENS
    if (manifest) return record_build();
#endif
    return 0;
}

#include "runner.h"
#include "format.h"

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

#include "inventory.h"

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
        if (benchmarking) fputs(bench_allocations,stdout);
        int status = arnie_tokens(n,args);
        _exit(fflush(stdout) || ferror(stdout) ? 2 : status);
    }
    int status;
    if (child<0 || waitpid(child,&status,0)<0 || !WIFEXITED(status)) return 2;
    return WEXITSTATUS(status);
}
#endif

#include "new.h"

static void copy_dependency(const char *from, const char *to) {
    FILE *in = fopen(from,"rb");
    if (!in) { perror(from); exit(2); }
    FILE *out = fopen(to,"wbx");
    if (!out) { perror(to); exit(2); }
    unsigned char block[16384];
    size_t n;
    while ((n=fread(block,1,sizeof block,in)))
        if (fwrite(block,1,n,out)!=n) { perror(to); exit(2); }
    bool error = ferror(in);
    if (fclose(in) || error) { perror(from); exit(2); }
    if (fclose(out)) { perror(to); exit(2); }
}

// Publish only after copying the exact inventory verified by hash_package.
static int vendor_project(void) {
    char *tmp = join(modules[0].directory,".arnie.vendor.XXXXXX");
    if (!mkdtemp(tmp)) { perror(tmp); return 2; }
    for (int i=1; i<=package_count; i++) {
        Package *pkg = &packages[i];
        char *name = join(tmp,pkg->name);
        char *dir = join(name,strrchr(pkg->dir,'/')+1);
        if (mkdir(name,0777) || mkdir(dir,0777)) { perror(dir); return 2; }
        for (int j=0; j<pkg->file_count; j++) {
            char *file = pkg->files[j];
            copy_dependency(file,join(dir,strrchr(file,'/')+1));
        }
    }
    if (rename(tmp,vendor_path)) { perror(vendor_path); return 2; }
    return 0;
}

static int lock_project(void) {
    if (driverOpen()) return 2;
    if (!lock_path) fail(7,"lock requires a module manifest");
    driverCheck();
    if (vendoring && !vendored) return vendor_project();
    if (pinned) return 0;
    char *tmp = join(modules[0].directory,".arnie.lock.XXXXXX");
    int fd = mkstemp(tmp);
    if (fd<0) { perror(tmp); return 2; }
    bool error = write(fd,lock_data,lock_size)!=(ssize_t)lock_size;
    if (close(fd) || error || rename(tmp,lock_path)) {
        perror(lock_path);
        unlink(tmp);
        return 2;
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc==4 && !strcmp(argv[1],"conformance") && !strcmp(argv[2],"--frozen")) {
        static const unsigned char script[] = {
#include "../build/frozen.inc"
        };
        execlp("python3","python3","-I","-c",(const char *)script,argv[3],(char *)NULL);
        perror("python3");
        return 2;
    }
    if (argc>=2 && !strcmp(argv[1],"provenance")) {
        if ((argc!=3 && !(argc==5 && !strcmp(argv[3],"--verify") && *argv[4])) || !*argv[2])
            return driverUsage();
        static const unsigned char script[] = {
#include "../build/provenance.inc"
        };
        execlp("python3","python3","-I","-c",(const char *)script,ARNIE_TARGET,argv[2],
               argc==5 ? argv[4] : "",(char *)NULL);
        perror("python3");
        return 2;
    }
    if (argc>=2 && !strcmp(argv[1],"migrate")) {
        if (argc!=3 && !(argc==5 && !strcmp(argv[3],"--output"))) return driverUsage();
        static const unsigned char script[] = {
#include "../build/migrate.inc"
        };
        execlp("python3","python3","-I","-c",(const char *)script,argv[0],argv[2],
               argc==5 ? argv[4] : (char *)NULL,(char *)NULL);
        perror("python3");
        return 2;
    }
    if (argc==4 && !strcmp(argv[1],"compat")) {
        static const unsigned char script[] = {
#include "../build/compat.inc"
        };
        execlp("python3","python3","-I","-c",(const char *)script,argv[0],argv[2],argv[3],(char *)NULL);
        perror("python3");
        return 2;
    }
    if (argc==3 && !strcmp(argv[1],"--compat-api")) {
        query.compat = true;
        argv[1] = "describe";
    }
    if (argc==2 && !strcmp(argv[1],"lsp")) {
        static const unsigned char script[] = {
#include "../build/lsp.inc"
        };
        execlp("python3","python3","-I","-c",(const char *)script,argv[0],(char *)NULL);
        perror("python3");
        return 2;
    }
    if (argc>=2 && !strcmp(argv[1],"new")) {
        if (argc>4) return driverUsage();
        return new_project(argc>=3 ? argv[2] : ".",argc==4 ? argv[3] : "APP");
    }
    const char *policy = getenv("ARNIE_NAMES");
    strict_names = !policy || strcmp(policy,"compat");
    if (argc >= 4) {
        name_sites = argc == 4 && !strcmp(argv[1],"--name-sites") && !strcmp(argv[2],"check");
        bindings = argc == 4 && !strcmp(argv[1],"--bindings") && !strcmp(argv[2],"check");
        bool strict = !strcmp(argv[1],"--strict-names");
        legacy_names = !strcmp(argv[1],"--legacy-names");
        if (strict || legacy_names || name_sites || bindings) {
            strict_names = strict || bindings;
            argv[1] = argv[0];
            argv++;
            argc--;
        }
    }
    if (argc==3 && !strcmp(argv[1],"vet")) {
        path = argv[2];
        vetting = true;
        if (driverOpen()) return 2;
        driverCheck();
        for (int i=0; i<finding_count; i++) {
            Finding f = findings[i];
            printf("%s:%d:%d: %s\n",filename(f.line),local_line(f.line),f.column,f.message);
        }
        return fflush(stdout) || ferror(stdout) ? 2 : 0;
    }
    if (argc==3 && (!strcmp(argv[1],"lock") || !strcmp(argv[1],"vendor") || !strcmp(argv[1],"upgrade"))) {
        path = argv[2];
        vendoring = !strcmp(argv[1],"vendor");
        locking = true;
        upgrading = !strcmp(argv[1],"upgrade");
        return lock_project();
    }
    if (argc>=2 && !strcmp(argv[1],"--version")) {
        if (argc!=2) return driverUsage();
        return puts("arnie " ARNIE_VERSION " " ARNIE_TARGET)==EOF || fflush(stdout)==EOF ? 2 : 0;
    }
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
    if (argc==2 && !strcmp(argv[1],"independent-host")) {
        static const unsigned char host[] = {
#include "../build/host.inc"
        };
        return fwrite(host,1,sizeof host,stdout)!=sizeof host || fflush(stdout) ? 2 : 0;
    }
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
    bool before = fmt && argc==4 && (!strcmp(argv[2],"--check") || !strcmp(argv[2],"--stdout"));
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
    native_profile = build && (argc==4 || (argc==6 && !strcmp(argv[3],"-o"))) &&
                     !strcmp(argv[argc-1],"--profile");
    execution_trace = build && (argc==4 || (argc==6 && !strcmp(argv[3],"-o"))) &&
                      !strcmp(argv[argc-1],"--trace");
    bool build_json = build && (argc==4 || (argc==6 && !strcmp(argv[3],"-o"))) &&
                      !strcmp(argv[argc-1],"--json");
    if (native_profile || execution_trace || build_json) argc--;
    bool show = argc>=3 && !strcmp(argv[1],"emit-c");
    profiling = argc==4 && (show || !strcmp(argv[1],"driver-c")) && !strcmp(argv[3],"--profile");
    if (profiling) argc--;
    if (argc==3 && !strcmp(argv[1],"driver-c")) driver_source = show = true;
    // Skip operands, including literal output names such as --release.
    int next = 3;
    if (build) {
        while (next+1 < argc && (!strcmp(argv[next],"-o") || !strcmp(argv[next],"--cache") ||
               !strcmp(argv[next],"--rebuild") || !strcmp(argv[next],"--jobs"))) next+=2;
        if (next < argc && !strcmp(argv[next],"--stats")) next++;
    }
    bool selected = build && next < argc &&
                    (!strcmp(argv[next],"--debug") || !strcmp(argv[next],"--release"));
    if (selected) {
        if (!strcmp(argv[next],"--debug")) optimization = "-O0";
        next++;
    }
#ifdef ARNIE_TOKENS
    if (build && argc==next+2 && !strcmp(argv[next],"--verify-manifest")) {
        expected_manifest=argv[argc-1];
        if (!*expected_manifest) return driverUsage();
        argc-=2;
    } else if (build && argc==next+1 && !strcmp(argv[next],"--manifest")) {
        manifest=true;
        argc--;
    }
#endif
    if (selected) {
        if (argc != next) return driverUsage();
        argc--;
    }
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
    documenting = argc==3 && !strcmp(argv[1],"doc");
    testing = documenting || (argc>=3 && !strcmp(argv[1],"test"));
    if (testing && !documenting) root_mode = DISCOVER_TESTS;
    else if (check && !ir) root_mode = SELECT_TEST;
    if (testing && argc==7 && !strcmp(argv[3],"--property") && !strcmp(argv[5],"--seed")) {
        const char *digits = argv[6] + (argv[6][0] == '-');
        errno = 0;
        intmax_t seed = strtoimax(argv[6],NULL,10);
        if (!*digits || digits[strspn(digits,"0123456789")] || errno == ERANGE ||
            seed < INT64_MIN || seed > INT64_MAX) {
            fputs("expected signed decimal int seed\n",stderr);
            return 2;
        }
        if (!*argv[4]) return driverUsage();
        property_name = argv[4];
        property_seed = seed;
        argc = 3;
    }
    benchmarking = argc>=3 && !strcmp(argv[1],"bench");
#ifdef ARNIE_TOKENS
    testing |= argc>=3 && !strcmp(argv[1],"test-ir");
    benchmarking |= argc>=3 && !strcmp(argv[1],"bench-ir");
#endif
    deterministic = argc==4 && !strcmp(argv[1],"test") && !strcmp(argv[3],"--deterministic");
    coverage = argc==4 && !strcmp(argv[1],"test") && !strcmp(argv[3],"--coverage");
    json = build_json || coverage || ((check || testing || benchmarking) && argc==4 && !strcmp(argv[3],"--json"));
    bool stats = check && argc==4 && !strcmp(argv[3],"--stats");
    bool named = build && argc==5 && !strcmp(argv[3],"-o");
    if (!(resolve || inspect || explain || benchmarking || testing || check || run || build || show || layout || fmt) ||
        (argc!=3 && !run && !named && !stats && !deterministic && !json && !dry && !preview)) return driverUsage();
    if ((check && !ir) || run || build || show || explain) file_limit = MAX_FILES;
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
