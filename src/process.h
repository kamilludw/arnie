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
int64_t driverPublish(void) {
    if (fseek(output,0,SEEK_SET)) return 2;
    int c;
    while ((c=fgetc(output))!=EOF) putchar(c);
    return ferror(output) || fflush(stdout) || ferror(stdout) ? 2 : 0;
}

int64_t driverDestination(void) {
    const char *reason = output_conflict(destination);
    if (!reason) return 0;
#ifdef ARNIE_BUILD_JSON
    if (json) {
        fputs("{\"version\":2,\"code\":\"InvalidOutput\",\"output\":",stderr);
        if (utf8_length((const unsigned char *)destination,strlen(destination)) < 0)
            fputs("null",stderr);
        else quote(destination);
        fputs(",\"reason\":",stderr);
        quote(reason);
        fputs(",\"suggestion\":\"Choose a separate output file.\"}\n",stderr);
        return 2;
    }
#endif
    fputs("invalid output path or same file as source\n",stderr);
    return 2;
}

int64_t driverTemporary(void) {
    if (!mkdtemp(run_directory)) { perror("mkdtemp"); return 2; }
    snprintf(program,sizeof program,"%s/program",run_directory);
    destination = program;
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
