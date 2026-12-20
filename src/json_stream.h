typedef struct { List r0; int r1; OptIoError r2; } IoJson;

static int jsonNextByte(void *source) {
    Stream *s = source;
    int c = ioReadByte(s);
    if (c == 10) ++s->line;
    return c;
}

static IoJson ioJsonRead(int64_t id, int64_t limit) {
    Stream *s = ioFile(id);
    if (!s || s->writing || limit < 1 || limit > 65536)
        return (IoJson){{0},0,ioArgumentError};
    s->json_issue = NULL;
    int c;
    do c = jsonNextByte(s); while (c == ' ' || c == 9 || c == 10 || c == 13);
    if (s->failed) return (IoJson){{0},0,ioReadError};
    if (c == EOF) return (IoJson){0};

    int64_t base = s->offset-1;
    JsonInput in = {.limit=(size_t)limit,.source=s,.next=jsonNextByte};
    jsonAppend(&in.bytes,(char[]){(char)c},1);
    JsonReader r = {.data=in.bytes.data,.size=1,.input=&in};
    const char *error = jsonValue(&r,0);
    if (r.pos > in.limit || (error && r.pos == in.limit && r.size > in.limit)) {
        r.pos = in.limit;
        error = "size";
    }
    // Restore a numeric delimiter to the shared stdio cursor.
    if (!error && r.pos < r.size) {
        int look = (unsigned char)r.data[r.pos];
        if (ungetc(look,s->file) == EOF) s->failed = 1;
        else {
            --s->offset;
            if (look == 10) --s->line;
        }
    }
    free(in.bytes.data);
    if (!error && !s->failed) return (IoJson){r.tokens,1,{0}};
    arcList(r.tokens,0);
    if (s->failed) return (IoJson){{0},0,ioReadError};
    s->json_issue = error;
    s->json_offset = base+(int64_t)r.pos;
    return (IoJson){{0},0,ioEncodingError};
}

static IoResult ioJsonIssue(int64_t id) {
    Stream *s = ioFile(id);
    if (!s || s->writing) return (IoResult){&ioEmpty,ioArgumentError};
    if (!s->json_issue) return (IoResult){&ioEmpty,{0}};
    char buf[128];
    int n = snprintf(buf,sizeof buf,"byte %lld: %s",(long long)s->json_offset,s->json_issue);
    if (n < 0 || (size_t)n >= sizeof buf) abort();
    Part p = {buf,(size_t)n};
    return (IoResult){build_string(&p,1,0,0,0,0),{0}};
}
