static int64_t median(int64_t values[SAMPLES]) {
    for (int i=1; i<SAMPLES; i++) {
        int64_t n = values[i];
        int j = i;
        while (j && values[j-1]>n) {
            values[j] = values[j-1];
            j--;
        }
        values[j] = n;
    }
    return values[SAMPLES/2];
}

static int report_measurement(FILE *capture) {
    int64_t checksum, samples[SAMPLES];
    size_t allocations;
    if (fscanf(capture,"%" SCNd64 " %zu",&checksum,&allocations)!=2) return 2;
    if (json) printf(",\"checksum\":%" PRId64 ",\"warmups\":%d,\"operations_per_sample\":%d,"
                     "\"operations\":%d,\"allocations\":%zu,\"samples_ns\":[",
                     checksum,WARMUPS,BATCH,BATCH*SAMPLES,allocations);
    for (int j=0; j<SAMPLES; j++) {
        if (fscanf(capture,"%" SCNd64,&samples[j])!=1 || samples[j]<0) return 2;
        if (json) printf("%s%" PRId64,j ? "," : "",samples[j]);
    }
    int64_t mid = median(samples);
    for (int j=0; j<SAMPLES; j++) samples[j] = llabs(samples[j]-mid);
    int64_t mad = median(samples);
    if (json) printf("],\"median_ns\":%" PRId64 ",\"mad_ns\":%" PRId64 "}",mid,mad);
    else printf("%d operations/sample, median %" PRId64 " ns, MAD %" PRId64
                " ns, checksum %" PRId64 "\n",BATCH,mid,mad,checksum);
    return ferror(capture) || ferror(stdout) ? 2 : 0;
}

#include "random_at.h"
#include "temp_clear.h"

typedef struct {
    Span at;
    int kind;
    const char *message;
} Failure;

// Each child writes program output and private failure metadata separately.
// Seekable files avoid a pipe's capacity limit while waiting for the child.
static int execute_case(const char *dest, int value, FILE *capture, FILE *details, Failure *error) {
    char index[32];
    snprintf(index,sizeof index,"%d",value);
    char scratch[64];
    int dir = -1;
    if (deterministic) {
        snprintf(scratch,sizeof scratch,"%s/case-XXXXXX",run_directory);
        if (!mkdtemp(scratch)) return 2;
        dir = open(scratch,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        if (dir < 0) {
            rmdir(scratch);
            return 2;
        }
    }
    pid_t pid = fork();
    if (!pid) {
        if (deterministic && (fchdir(dir) || setenv("TMPDIR",scratch,1) ||
                              unsetenv("ARNIE_TASK_TRACE"))) _exit(2);
        if (dup2(fileno(capture),STDOUT_FILENO)<0 || dup2(fileno(details),STDERR_FILENO)<0)
            _exit(2);
        if (coverage_file && fileno(coverage_file) != 3) {
            if (dup2(fileno(coverage_file),3)<0) _exit(2);
            close(fileno(coverage_file));
        }
        execl(dest,dest,index,(char *)NULL);
        _exit(2);
    }
    int status;
    pid_t waited = -1;
    if (pid > 0) {
        do waited = waitpid(pid,&status,0); while (waited < 0 && errno == EINTR);
    }
    if (deterministic && (tempClear(dir,128) || rmdir(scratch))) return 2;
    if (waited < 0 || fseek(capture,0,SEEK_SET)) return 2;
    bool passed = WIFEXITED(status) && !WEXITSTATUS(status);
    Span at = {0};
    int kind = -1;
    const char *message = "abnormal termination";
    if (!passed && WIFEXITED(status)) {
        if (WEXITSTATUS(status)!=1 || fseek(details,0,SEEK_SET) ||
            fscanf(details,"%d %d %zu %zu %d",&at.line,&at.column,&at.start,&at.end,&kind)!=5)
            return 2;
        if (kind == EXPLICIT_TRAP && fgetc(details) != '\n') return 2;
        message = kind == EXPLICIT_TRAP ? "trap: " :
                  kind == 0 ? "expected AFFIRMATIVE, received NEGATIVE" :
                  kind == CHARACTER_RANGE ? "character range out of bounds" :
                  kind == SHIFT_RANGE ? shift_error :
                  kind == 5 ? "nonzero explicit exit" :
                  kind == 4 ? "list range out of bounds" :
                  kind == 3 ? "byte range out of bounds" :
                  kind == 2 ? "division by zero" : "integer overflow";
    }
    if (!passed) *error = (Failure){at,kind,message};
    return !passed;
}

// An explicit trap appends its raw string bytes after the metadata line.
static void report_failure(FILE *out, Failure error, FILE *details, bool as_json) {
    if (as_json) fputc('"',out);
    fputs(error.message,out);
    if (error.kind == EXPLICIT_TRAP) {
        int c;
        while ((c=fgetc(details)) != EOF) {
            if (as_json) escaped(out,(unsigned char)c);
            else fputc(c,out);
        }
    }
    fputc(as_json ? '"' : '\n',out);
}

static int probe(const char *dest, int value, Failure *error, FILE **original) {
    FILE *capture = tmpfile(), *details = tmpfile();
    int result = capture && details ? execute_case(dest,value,capture,details,error) : 2;
    if (capture) fclose(capture);
    if (original && result == 1) *original = details;
    else if (details) fclose(details);
    if (result == 2) fputs("cannot execute or capture property\n",stderr);
    return result;
}

// Keep a known failing endpoint. A different trap cannot replace the failure.
static int run_property(const char *dest) {
    static const int edges[] = {0,1,-1,1000,-1000};
    for (int i=0; i<100; i++) {
        int input = i<95 ? (int)(random_at(property_seed,i)%2001)-1000 : edges[i-95];
        Failure failure = {0};
        FILE *original = NULL;
        int status = probe(dest,input,&failure,&original);
        if (status == 2) return 2;
        if (!status) continue;
        int bad = input, good = 0;
        for (int n=0; bad != good; n++) {
            int mid = n ? (good+bad)/2 : 0;
            if (mid == good && n) break;
            Failure other = {0};
            status = probe(dest,mid,&other,NULL);
            if (status == 2) { fclose(original); return 2; }
            if (status && other.kind == failure.kind && other.at.line == failure.at.line &&
                other.at.start == failure.at.start && other.at.end == failure.at.end)
                bad = mid;
            else good = mid;
        }
        printf("FAIL %s seed=%" PRId64 " trial=%d input=%d fixture=%s(%d)\n",
               property_name,property_seed,i+1,input,property_name,bad);
        if (failure.kind) {
            if (failure.at.line) printf("%s:%d:%d: ",filename(failure.at.line),
                                        local_line(failure.at.line),failure.at.column);
            report_failure(stdout,failure,original,false);
        }
        fclose(original);
        return fflush(stdout) || ferror(stdout) ? 2 : 1;
    }
    printf("PASS %s seed=%" PRId64 " trials=100\n",property_name,property_seed);
    return fflush(stdout) || ferror(stdout) ? 2 : 0;
}

static int run_case(const char *dest, int i, FILE *capture, FILE *details) {
    Failure error = {0};
    int result = execute_case(dest,i,capture,details,&error);
    if (result == 2) return 2;
    bool passed = !result;
    Span at = error.at;
    int kind = error.kind;
    bool checked = (kind >= 1 && kind <= 4) || kind == SHIFT_RANGE || kind == CHARACTER_RANGE;
    int line_number = checked || kind == EXPLICIT_TRAP ? local_line(at.line) : at.line;
    if (documenting) {
        if (!passed) {
            fprintf(stderr,"%s:%d:%d: ",filename(at.line),local_line(at.line),at.column);
            report_failure(stderr,error,details,false);
        }
        return !passed;
    }
    if (benchmarking && passed) {
        if (json) {
            if (i) putchar(',');
            fputs("{\"name\":",stdout);
            quoted(stdout,test_names[i]);
        } else {
            quoted(stdout,test_names[i]);
            putchar(' ');
        }
        return report_measurement(capture);
    }
    if (json) {
        if (i) putchar(',');
        fputs("{\"name\":",stdout);
        quoted(stdout,test_names[i]);
        printf(",\"passed\":%s",passed ? "true" : "false");
        if (!passed) {
            fputs(",\"message\":",stdout);
            report_failure(stdout,error,details,true);
            if (at.line) printf(",\"line\":%d,\"column\":%d,\"start\":%zu,\"end\":%zu",
                                line_number,at.column,at.start,at.end);
            if (!kind) fputs(",\"expected\":true,\"actual\":false",stdout);
        }
        fputs(",\"output\":\"",stdout);
    } else {
        fputs(passed ? "PASS " : "FAIL ",stdout);
        for (const char *p=test_names[i]; *p; p++) {
            if (*p == '\n') fputs("\\n",stdout);
            else if (*p == '\r') fputs("\\r",stdout);
            else escaped(stdout,*p);
        }
        putchar('\n');
        if (at.line && checked && input_count > 1) {
            int file = origin(at.line);
            if (inputs[file].module) printf("./%s/",runtime_directory(file));
            printf("%s:%d:%d: ",runtime_name(file),line_number,at.column);
        } else if (at.line) {
            printf("%s:%d:%d: ",kind == EXPLICIT_TRAP ? filename(at.line) : path,line_number,at.column);
        }
        if (!passed) report_failure(stdout,error,details,false);
    }
    int c;
    while ((c=fgetc(capture))!=EOF) {
        if (json) escaped(stdout,(unsigned char)c);
        else putchar(c);
    }
    if (json) fputs("\"}",stdout);
    return ferror(capture) || ferror(stdout) ? 2 : !passed;
}

static int run_cases(const char *dest) {
    if (property) return run_property(dest);
    int failed = 0;
    if (json) fputs(benchmarking ? "{\"benchmarks\":[" : "{\"tests\":[",stdout);
    for (int i=0; i<test_count; i++) {
        FILE *capture = tmpfile(), *details = tmpfile();
        int result = capture && details ? run_case(dest,i,capture,details) : 2;
        if (capture) fclose(capture);
        if (details) fclose(details);
        if (result == 2) {
            fputs("cannot execute or capture test\n",stderr);
            return 2;
        }
        failed += result;
    }
    if (documenting) return failed ? 1 : publish_page();
    if (coverage) {
        for (int i=0; i<point_count; i++) {
            int byte = fgetc(coverage_file);
            if (byte == EOF) { perror("coverage"); return 2; }
            points[i].hit = byte != 0;
        }
    }
    printf(json ? "],\"passed\":%d,\"failed\":%d" : "%d passed, %d failed\n",
           test_count-failed,failed);
    if (coverage) report_coverage();
    if (json) puts("}");
    return fflush(stdout) || ferror(stdout) ? 2 : failed != 0;
}

// A single zero-filled file survives exec on descriptor 3. Children set
// idempotent flags, including on paths that terminate via failure().
static int run_tests(const char *dest) {
    if (!point_count) return run_cases(dest);
    coverage_file = tmpfile();
    if (!coverage_file || ftruncate(fileno(coverage_file),point_count)) {
        perror("coverage");
        if (coverage_file) fclose(coverage_file);
        return 2;
    }
    int status = run_cases(dest);
    fclose(coverage_file);
    return status;
}
