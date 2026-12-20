// The callback's cleanup mark includes the borrowed stream.
typedef struct { int64_t r0; OptIoError r1, r2; } IoScope;

static IoScope ioWithStream(String *path, int writing, StreamBody body) {
    IoHandle opened = ioOpen(path,writing);
    if (opened.r1.present) return (IoScope){0,{0},opened.r1};
    Stream *owned = streams;
    owned->borrowed = 1;
    int64_t status = streamBody(body,opened.r0);
    owned->borrowed = 0;
#ifdef SIGPIPE
    void (*saved)(int) = signal(SIGPIPE,SIG_IGN);
#endif
    OptIoError closed = ioClose(opened.r0);
#ifdef SIGPIPE
    if (saved != SIG_ERR) signal(SIGPIPE,saved);
#endif
    return (IoScope){status,closed,{0}};
}
