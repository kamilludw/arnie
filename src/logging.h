// Embedded in native programs using ioLog. Each field borrows its argument.
typedef struct {
    String *key;
    char kind;
    union { int64_t integer; double real; String *text; };
} LogField;

typedef struct { char *data; size_t used, capacity; } LogBuffer;

static void logAppend(LogBuffer *b, const char *data, size_t n) {
    if (n > INT64_MAX - b->used) abort();
    size_t total = b->used + n;
    if (total > b->capacity) {
        b->capacity = total > SIZE_MAX / 2 ? total : total * 2;
        b->data = realloc(b->data,b->capacity);
        if (!b->data) abort();
    }
    memcpy(b->data+b->used,data,n);
    b->used = total;
}

static void logText(LogBuffer *b, const char *text) {
    logAppend(b,text,strlen(text));
}

static void logQuote(LogBuffer *b, String *s) {
    static const char hex[] = "0123456789abcdef";
    logText(b,"\"");
    size_t from = 0;
    for (size_t i=0; i<s->length; i++) {
        unsigned char c = s->bytes[i];
        if (c >= 32 && c != 34 && c != 92) continue;
        logAppend(b,s->bytes+from,i-from);
        if (c < 32) {
            char escape[] = {92,'u','0','0',hex[c/16],hex[c%16]};
            logAppend(b,escape,sizeof escape);
        } else logAppend(b,(char[]){92,(char)c},2);
        from = i+1;
    }
    logAppend(b,s->bytes+from,s->length-from);
    logText(b,"\"");
}

static int logLevel(String *s) {
    static const char *const names[] = {"debug","info","warn","error"};
    for (int i=0; i<4; i++)
        if (s->length == strlen(names[i]) && !memcmp(s->bytes,names[i],s->length)) return i;
    return -1;
}

static void logInteger(LogBuffer *b, int64_t n) {
    char buffer[21];
    Part p = decimal(buffer,n);
    logAppend(b,p.bytes,p.length);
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
    LogBuffer b = {0};
    logText(&b,"{\"time\":");
    logInteger(&b,now);
    logText(&b,",\"level\":");
    logQuote(&b,level);
    logText(&b,",\"message\":");
    logQuote(&b,message);
    logText(&b,",\"fields\":{");
    for (int i=0; i<count; i++) {
        const LogField *f = &fields[i];
        if (i) logText(&b,",");
        logQuote(&b,f->key);
        logText(&b,":");
        if (f->kind == 's') logQuote(&b,f->text);
        else if (f->kind == 'i') logInteger(&b,f->integer);
        else if (f->kind == 'b') logText(&b,f->integer ? "true" : "false");
        else {
            char buffer[32];
            int n = snprintf(buffer,sizeof buffer,"%.17g",f->real);
            if (n <= 0 || n >= (int)sizeof buffer) abort();
            logAppend(&b,buffer,(size_t)n);
        }
    }
    logText(&b,"}}\n");
    Part part = {b.data,b.used};
    String *line = build_string(&part,1,0,0,0,0);
    free(b.data);
    int ok = logSink(sink,line);
    arc(line,0);
    return ok ? (OptIoError){0} : ioWriteError;
}
