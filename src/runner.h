// Each child writes program output and private failure metadata separately.
// Seekable files avoid a pipe's capacity limit while waiting for the child.
static int run_case(const char *dest, int i, FILE *capture, FILE *details) {
    char index[32];
    snprintf(index,sizeof index,"%d",i);
    pid_t pid = fork();
    if (!pid) {
        if (dup2(fileno(capture),STDOUT_FILENO)<0 || dup2(fileno(details),STDERR_FILENO)<0)
            _exit(2);
        execl(dest,dest,index,(char *)NULL);
        _exit(2);
    }
    int status;
    if (pid<0 || waitpid(pid,&status,0)<0 || fseek(capture,0,SEEK_SET)) return 2;
    bool passed = WIFEXITED(status) && !WEXITSTATUS(status);
    Span at = {0};
    int kind = -1;
    const char *message = "abnormal termination";
    if (!passed && WIFEXITED(status)) {
        if (WEXITSTATUS(status)!=1 || fseek(details,0,SEEK_SET) ||
            fscanf(details,"%d %d %zu %zu %d",&at.line,&at.column,&at.start,&at.end,&kind)!=5)
            return 2;
        message = kind == 0 ? "expected AFFIRMATIVE, received NEGATIVE" :
                  kind == 2 ? "division by zero" : "integer overflow";
    }
    if (json) {
        if (i) putchar(',');
        fputs("{\"name\":",stdout);
        quoted(stdout,test_names[i]);
        printf(",\"passed\":%s",passed ? "true" : "false");
        if (!passed) {
            fputs(",\"message\":",stdout);
            quoted(stdout,message);
            if (at.line) printf(",\"line\":%d,\"column\":%d,\"start\":%zu,\"end\":%zu",
                                at.line,at.column,at.start,at.end);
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
        if (at.line) printf("%s:%d:%d: ",path,at.line,at.column);
        if (!passed) puts(message);
    }
    int c;
    while ((c=fgetc(capture))!=EOF) {
        if (json) escaped(stdout,(unsigned char)c);
        else putchar(c);
    }
    if (json) fputs("\"}",stdout);
    return ferror(capture) || ferror(stdout) ? 2 : !passed;
}

static int run_tests(const char *dest) {
    int failed = 0;
    if (json) fputs("{\"tests\":[",stdout);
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
    printf(json ? "],\"passed\":%d,\"failed\":%d}\n" : "%d passed, %d failed\n",
           test_count-failed,failed);
    return fflush(stdout) || ferror(stdout) ? 2 : failed != 0;
}
