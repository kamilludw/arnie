// Embedded in native programs using ioLog. Each field borrows its argument.
typedef struct {
    String *key;
    char kind;
    union { int64_t integer; double real; String *text; };
} LogField;

static int logLevel(String *s) {
    static const char *const names[] = {"debug","info","warn","error"};
    for (int i=0; i<4; i++)
        if (s->length == strlen(names[i]) && !memcmp(s->bytes,names[i],s->length)) return i;
    return -1;
}

static void logInteger(JsonBuffer *b, int64_t n) {
    char buffer[21];
    Part p = decimal(buffer,n);
    jsonAppend(b,p.bytes,p.length);
}

static OptIoError ioLog(String *minimum, String *level, LogClock clock, LogSink sink,
                        String *message, int count, const LogField *fields) {
    int low = logLevel(minimum), rank = logLevel(level);
    if (low < 0 || rank < 0) return ioArgumentError;
    if (rank < low) return (OptIoError){0};
    for (int i=0; i<count; i++) {
        if (fields[i].kind == 'f' && !isfinite(fields[i].real)) return ioArgumentError;
        for (int j=0; j<i; j++)
            if (same(fields[j].key,fields[i].key)) return ioArgumentError;
    }
    int64_t now = logClock(clock);
#ifdef ARNIE_EXITING
    if (ARNIE_EXITING) return (OptIoError){0};
#endif
    JsonBuffer b = {0};
    jsonText(&b,"{\"time\":");
    logInteger(&b,now);
    jsonText(&b,",\"level\":");
    jsonQuote(&b,level);
    jsonText(&b,",\"message\":");
    jsonQuote(&b,message);
    jsonText(&b,",\"fields\":{");
    for (int i=0; i<count; i++) {
        const LogField *f = &fields[i];
        if (i) jsonText(&b,",");
        jsonQuote(&b,f->key);
        jsonText(&b,":");
        if (f->kind == 's') jsonQuote(&b,f->text);
        else if (f->kind == 'i') logInteger(&b,f->integer);
        else if (f->kind == 'b') jsonText(&b,f->integer ? "true" : "false");
        else {
            char buffer[32];
            int n = snprintf(buffer,sizeof buffer,"%.17g",f->real);
            if (n <= 0 || n >= (int)sizeof buffer) abort();
            jsonAppend(&b,buffer,(size_t)n);
        }
    }
    jsonText(&b,"}}\n");
    Part part = {b.data,b.used};
    String *line = build_string(&part,1,0,0,0,0);
    free(b.data);
    int ok = logSink(sink,line);
    arc(line,0);
    return ok ? (OptIoError){0} : ioWriteError;
}
