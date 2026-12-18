// The generated runner lists the same root cases as its index dispatch.
// Capture first, then read NUL-terminated titles so names can include newlines.
static bool testing, benchmarking, json;
static int test_count;
static char **test_names;
#include "runner.h"

static int read_titles(FILE *names) {
    pid_t child = fork();
    if (!child) {
        if (dup2(fileno(names),STDOUT_FILENO)<0) _exit(2);
        execl(program,program,(char *)NULL);
        _exit(2);
    }
    int status;
    if (child<0 || waitpid(child,&status,0)<0 || !WIFEXITED(status) ||
        WEXITSTATUS(status) || fseek(names,0,SEEK_SET)) return 2;
    size_t capacity = 0;
    for (;;) {
        char *title = NULL;
        size_t size = 0;
        ssize_t n = getdelim(&title,&size,0,names);
        if (n<0) { free(title); break; }
        if (title[n-1] || test_count==INT_MAX) { free(title); return 2; }
        if ((size_t)test_count == capacity) {
            capacity = capacity ? 2*capacity : 8;
            char **next = realloc(test_names,capacity*sizeof *next);
            if (!next) { free(title); return 2; }
            test_names = next;
        }
        test_names[test_count++] = title;
    }
    if (ferror(names) || !feof(names)) return 2;
    if (test_count) return 0;
    const char *message = testing ? "expected COME OVER AND FIND OUT" : "expected LET'S KICK SOME ICE";
    if (json) fprintf(stderr,"{\"code\":\"E003\",\"message\":\"%s\"}\n",message);
    else fprintf(stderr,"%s: E003 %s\n",path,message);
    return 1;
}

int64_t driverCases(void) {
    FILE *names = tmpfile();
    if (!names) return 2;
    int status = read_titles(names);
    if (fclose(names)) status=2;
    if (!status) status = run_tests(program);
    for (int i=0; i<test_count; i++) free(test_names[i]);
    free(test_names);
    return status;
}

// The project checker writes a compact span followed by a path. The parser
// and resolver instead give a textual reason and a byte position.
static int case_pass(int argc, char **argv) {
    if (!json) return arnie_tokens(argc,argv);
    FILE *errors = tmpfile();
    if (!errors) return 2;
    int saved = dup(STDERR_FILENO);
    if (saved<0 || dup2(fileno(errors),STDERR_FILENO)<0) return 2;
    int status = arnie_tokens(argc,argv);
    int bad = fflush(stderr);
    if (dup2(saved,STDERR_FILENO)<0 || close(saved) || bad) return 2;
    if (status) {
        if (fseek(errors,0,SEEK_SET) || getline(&line,&cap,errors)<0) return 2;
        if (!strncmp(line,"{\"code\":",8) || !strncmp(line,"{\"version\":",11)) fputs(line,stderr);
        else {
            line[strcspn(line,"\n")] = 0;
            char *at = strstr(line," at byte ");
            fputc('{',stderr);
            if (at && strstr(at,": unknown name ")) fputs("\"code\":\"E007\",",stderr);
            else if (at && !strncmp(line,"expected ",9)) fputs("\"code\":\"E003\",",stderr);
            fputs("\"message\":",stderr);
            quoted(stderr,line);
            if (at) fprintf(stderr,",\"start\":%zu",(size_t)strtoull(at+9,NULL,10));
            fputs("}\n",stderr);
        }
    }
    return fclose(errors) ? 2 : status;
}
