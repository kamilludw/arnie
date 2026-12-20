// Consume exactly one record through stdio. Leave read-ahead in the FILE
// so chunk reads and CSV reads share one logical cursor.
static int csvByte(Stream *s) {
    if (s->offset == INT64_MAX) s->failed = 1;
    if (s->failed) return EOF;
    int c = fgetc(s->file);
    if (c != EOF) ++s->offset;
    else if (ferror(s->file) || !feof(s->file)) s->failed = 1;
    return c;
}

static IoNames ioCsvRead(int64_t id) {
    Stream *s = *ioFind(id);
    if (!s || s->writing) return (IoNames){{0},ioArgumentError};
    enum { START, PLAIN, QUOTED, CLOSED } state = START;
    IoNames out = {0};
    size_t used = 0, capacity = 128;
    uint64_t first_line = s->line;
    char *buf = malloc(capacity);
    if (!buf) abort();
    s->issue = NULL;
    for (;;) {
        s->issue_line = s->line;
        int c = csvByte(s);
        if (s->failed) { s->issue = "read failed"; break; }
        if (c == EOF && state == START && !out.r0.length) break;
        if (state == QUOTED) {
            if (c == EOF) { s->issue = "unterminated quote"; break; }
            if (c == '"') { state = CLOSED; continue; }
            if (c == '\n') ++s->line;
        } else if (c == '"') {
            if (state == PLAIN) { s->issue = "unexpected quote"; break; }
            int escaped = state == CLOSED;
            state = QUOTED;
            if (!escaped) continue;
        } else if (c == ',' || c == '\n' || c == '\r' || c == EOF) {
            if (c == '\r' && csvByte(s) != '\n') {
                s->issue = s->failed ? "read failed" : "expected LF after CR";
                break;
            }
            if (utf8_length((const unsigned char *)buf,used) < 0) {
                // Only rescan on failure. LF cannot split a valid scalar.
                s->issue_line = first_line;
                size_t start = 0;
                for (size_t i=0; i<used; ++i) {
                    if (buf[i] != '\n') continue;
                    if (utf8_length((const unsigned char *)buf+start,i-start) < 0) break;
                    ++s->issue_line;
                    start = i+1;
                }
                s->issue = "invalid UTF-8";
                if (c == '\n' || c == '\r') ++s->line;
                break;
            }
            Part part = {buf,used};
            String *value = build_string(&part,1,0,0,0,0);
            List next = list_append(out.r0,&value,sizeof value,IO_STRING);
            arc(value,0);
            arcList(out.r0,0);
            out.r0 = next;
            if (c != ',') {
                if (c != EOF) ++s->line;
                break;
            }
            first_line = s->line;
            used = 0;
            state = START;
            continue;
        } else {
            if (state == CLOSED) { s->issue = "unexpected byte after quote"; break; }
            state = PLAIN;
        }
        if (used == capacity) {
            if (capacity > SIZE_MAX/2) abort();
            buf = realloc(buf,capacity *= 2);
            if (!buf) abort();
        }
        buf[used++] = (char)c;
    }
    free(buf);
    if (s->issue) {
        s->field = (uint64_t)out.r0.length+1;
        arcList(out.r0,0);
        return (IoNames){{0},s->failed ? ioReadError : ioEncodingError};
    }
    return out;
}

static IoResult ioCsvIssue(int64_t id) {
    Stream *s = *ioFind(id);
    if (!s || s->writing) return (IoResult){&ioEmpty,ioArgumentError};
    if (!s->issue) return (IoResult){&ioEmpty,{0}};
    char buf[128];
    int n = snprintf(buf,sizeof buf,"line %llu, field %llu: %s",
                     (unsigned long long)s->issue_line,(unsigned long long)s->field,s->issue);
    if (n < 0 || (size_t)n >= sizeof buf) abort();
    Part p = {buf,(size_t)n};
    return (IoResult){build_string(&p,1,0,0,0,0),{0}};
}

// Quote every field. Write contiguous spans, doubling embedded quotes.
static OptIoError ioCsvWrite(int64_t id, List row) {
    Stream *s = *ioFind(id);
    if (!s || !s->writing || !row.length) return ioArgumentError;
    for (int64_t i=0; i<row.length; ++i) {
        String *v = ((String **)row.store->items)[i];
        if (ioSubmitBytes(s,"\"",1,0).r1.present) return ioWriteError;
        size_t start = 0;
        for (size_t j=0; j<v->length; ++j) {
            if (v->bytes[j] != '"') continue;
            if (ioSubmitBytes(s,v->bytes+start,j-start+1,0).r1.present) return ioWriteError;
            start = j;
        }
        if (ioSubmitBytes(s,v->bytes+start,v->length-start,0).r1.present) return ioWriteError;
        int last = i == row.length-1;
        if (ioSubmitBytes(s,last ? "\"\r\n" : "\",",last ? 3 : 2,0).r1.present) return ioWriteError;
    }
    return (OptIoError){0};
}
