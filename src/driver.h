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

static int native(const char *dest, bool run) {
    if (fseek(output,0,SEEK_SET)) return 2;
    pid_t pid = fork();
    if (pid == 0) {
        if (dup2(fileno(output),STDIN_FILENO)<0) _exit(2);
        execlp("cc","cc","-std=c17","-O2","-x","c","-","-o",dest,(char *)NULL);
        perror("cc");
        _exit(2);
    }
    int status;
    if (pid < 0 || waitpid(pid,&status,0)<0 || !WIFEXITED(status) || WEXITSTATUS(status)) return 2;
    if (!run) return 0;
    pid = fork();
    if (pid == 0) {
        execl(dest,dest,(char *)NULL);
        perror(dest);
        _exit(2);
    }
    if (pid < 0 || waitpid(pid,&status,0)<0) return 2;
    return WIFEXITED(status) ? WEXITSTATUS(status) : 128+WTERMSIG(status);
}

#include "runner.h"
#include "format.h"
#include "context.h"

#ifdef ARNIE_TOKENS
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
    bool report_jobs = build && argc>=6 && !strcmp(argv[argc-1],"--stats") &&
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
    if (!(resolve || inspect || explain || benchmarking || testing || check || run || build || show || layout || fmt) || (argc!=3 && !named && !stats && !json && !dry && !preview)) {
        fputs("usage: arnie check FILE [--json|--stats] | bench FILE [--json] | test FILE [--json] | run FILE | build FILE [-o PATH] [--cache DIR|--rebuild DIR] [--jobs N [--stats]] | explain FILE --cache DIR | describe FILE | context FILE | tokens FILE | parse FILE | ir FILE | ir-opt FILE | emit-ir FILE | typecheck FILE | conformance [COMPILER] | resolve FILE | layout FILE | emit-c FILE [--jobs N] | fmt FILE [--check|--stdout]\n",stderr);
        return 2;
    }
    path=argv[before ? 3 : 2];
    struct stat root;
    bool folder = !fmt && !stat(path,&root) && S_ISDIR(root.st_mode);
    if (folder) start_inputs(true);
    else if (preview && !strcmp(path,"-")) {
        path = "<stdin>";
        source = stdin;
    } else source=fopen(path,"rb");
    if (!source) { perror(path); return 2; }
    if (fmt) return format_file(dry,preview);
    if (!folder) start_inputs(false);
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
    if (!inspect && !check && !layout) {
        output=tmpfile();
        if (!output) { perror("tmpfile"); return 2; }
    }
    compile();
    if (report_jobs) fprintf(stderr,"{\"peak_jobs\":%d}\n",peak_jobs);
    fclose(source);
    if (ir) {
#ifdef ARNIE_TOKENS
        if (!folder && input_count == 1 && !strcmp(argv[1],"emit-ir"))
            return arnie_tokens(6,(char *[]){argv[0],argv[2],argv[1],
#include "../build/runtime.inc"
                ,
#include "../build/strings.inc"
                ,
#include "../build/bytes.inc"
                ,NULL});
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
        if (stats) printf("{\"name_probes\":%" PRIu64 ",\"emitted_bytes\":%" PRIu64
                          ",\"match_dispatches\":%" PRIu64 ",\"match_branches\":%" PRIu64 "}\n",
                          name_probes,emitted_bytes,match_dispatches,match_branches);
        if (json) puts("{\"version\":2,\"errors\":[]}");
    } else if (show) {
        rewind(output);
        int c;
        while ((c=fgetc(output))!=EOF) putchar(c);
        if (ferror(output) || fflush(stdout)) rc=2;
    } else if (run || testing || benchmarking) {
        char dir[]="/tmp/arnie-XXXXXX", dest[64];
        if (!mkdtemp(dir)) { perror("mkdtemp"); return 2; }
        snprintf(dest,sizeof dest,"%s/program",dir);
        rc=native(dest,run);
        if (!rc && (testing || benchmarking)) rc=run_tests(dest);
        unlink(dest);
        rmdir(dir);
    } else {
        const char *dest=named ? argv[4] : "a.out";
        // Avoid writing to the input or a linked alias.
        if (same_input(dest)) {
            fputs("invalid output path or same file as source\n",stderr);
            return 2;
        }
        rc=native(dest,false);
    }
    if (output) fclose(output);
    return rc;
}
