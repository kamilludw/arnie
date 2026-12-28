// stdout's recursive stream lock protects the shared buffer, including in
// parallel HTTP handlers. Never retain a pointer to a caller's bytes.
static char fragmentBytes[8192];
static size_t fragmentCount;
static int fragmentActive, fragmentPrintError;

// Caller holds the stdout lock. A failed transfer may have sent a prefix,
// so remove the attempted bytes even on failure.
static OptIoError fragmentDrain(void) {
    size_t count = fragmentCount;
    fragmentCount = 0;
    int failed = fragmentPrintError;
    fragmentPrintError = 0;
    void (*saved)(int) = signal(SIGPIPE,SIG_IGN);
    if (saved == SIG_ERR) return ioWriteError;
    if (count && fwrite(fragmentBytes,1,count,stdout) != count) failed = 1;
    if (fflush(stdout) || ferror(stdout)) failed = 1;
    if (!failed) signal(SIGPIPE,saved);
    return failed ? ioWriteError : (OptIoError){0};
}

static OptIoError ioStdoutFragment(String *data) {
    flockfile(stdout);
    fragmentActive = 1;
    OptIoError error = {0};
    for (size_t at = 0; at < data->length;) {
        size_t n = sizeof fragmentBytes - fragmentCount;
        if (n > data->length-at) n = data->length-at;
        memcpy(fragmentBytes+fragmentCount,data->bytes+at,n);
        fragmentCount += n;
        at += n;
        if (fragmentCount == sizeof fragmentBytes) {
            error = fragmentDrain();
            if (error.present) break;
        }
    }
    funlockfile(stdout);
    return error;
}

static OptIoError ioStdoutFlush(void) {
    flockfile(stdout);
    OptIoError error = fragmentDrain();
    funlockfile(stdout);
    return error;
}

static OptIoError ioOrderedStdout(String *data) {
    flockfile(stdout);
    OptIoError error = {0};
    if (fragmentCount || fragmentPrintError) error = fragmentDrain();
    if (!error.present) error = ioStdout(data);
    funlockfile(stdout);
    return error;
}

// A print has no error result. Keep failures for the next checked drain.
static void (*fragmentHandler)(int);
static void fragmentBeforePrint(void) {
    flockfile(stdout);
    if (!fragmentActive) return;
    fragmentHandler = signal(SIGPIPE,SIG_IGN);
    if (fragmentCount && fragmentDrain().present) fragmentPrintError = 1;
}
static void fragmentAfterPrint(void) {
    if (fragmentActive) {
        if (fflush(stdout) || ferror(stdout)) fragmentPrintError = 1;
        if (!fragmentPrintError && fragmentHandler != SIG_ERR) signal(SIGPIPE,fragmentHandler);
    }
    funlockfile(stdout);
}

static int fragmentFinish(void) {
    flockfile(stdout);
    int failed = (fragmentCount || fragmentPrintError) && fragmentDrain().present;
    funlockfile(stdout);
    return failed;
}
