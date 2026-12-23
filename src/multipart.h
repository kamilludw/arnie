// The unread tail can hold a full delimiter across a 4096-byte refill.
typedef struct {
    Stream *reader;
    MultipartVisitor visit;
    int64_t remaining;
    size_t pos, end, width;
    char buffer[4096+78], marker[78];
    OptIoError error;
} Multipart;

static int multipartHave(Multipart *m, size_t n) {
    if (m->end-m->pos >= n) return 1;
    size_t left = m->end-m->pos;
    memmove(m->buffer,m->buffer+m->pos,left);
    m->pos = 0;
    size_t count = m->remaining < 4096 ? (size_t)m->remaining : 4096;
    size_t got = count ? ioReceiveBytes(m->reader,m->buffer+left,count,1) : 0;
    m->remaining -= got;
    m->end = left+got;
    if (m->reader->failed) m->error = ioReadError;
    return !m->reader->failed && m->end >= n;
}

static int multipartToken(int c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
           (c >= '0' && c <= '9') || strchr("!#$%&'*+-.^_`|~",c);
}

static int multipartMatch(char **cursor, const char *word) {
    char *p = *cursor;
    while (*word) {
        int c = *p++;
        if (c >= 'A' && c <= 'Z') c += 32;
        if (c != *word++) return 0;
    }
    while (*p == ' ') ++p;
    *cursor = p;
    return 1;
}

static int multipartDisposition(char *p, char **name, char **file) {
    if (!multipartMatch(&p,"form-data")) return 0;
    while (*p) {
        if (!multipartMatch(&p,";")) return 0;
        char **target;
        if (multipartMatch(&p,"name=")) target = name;
        else if (multipartMatch(&p,"filename=")) target = file;
        else return 0;
        if (*target || *p++ != 34) return 0;
        *target = p;
        p = strchr(p,34);
        if (!p) return 0;
        *p++ = 0;
        while (*p == ' ') ++p;
    }
    return *name && **name;
}

static int multipartHeaders(Multipart *m, char *header, size_t limit, char **name, char **file) {
    size_t used = 0;
    for (;;) {
        char *line = header+used;
        for (;;) {
            if (used >= limit || !multipartHave(m,1)) return 0;
            int c = m->buffer[m->pos++];
            if (c == 13) {
                if (used+2 > limit || !multipartHave(m,1) || m->buffer[m->pos++] != 10) return 0;
                header[used] = 0;
                used += 2;
                break;
            }
            if (c < 32 || c > 126) return 0;
            header[used++] = (char)c;
        }
        if (!*line) return *name != NULL;
        char *colon = strchr(line,':');
        if (!colon || colon == line) return 0;
        for (char *p=line; p<colon; ++p) if (!multipartToken(*p)) return 0;
        if (multipartMatch(&line,"content-disposition:") &&
            (*name || !multipartDisposition(line,name,file))) return 0;
    }
}

static String *multipartString(char *s, size_t n) {
    Part part = {s,n};
    return n ? build_string(&part,1,0,0,0,0) : &ioEmpty;
}

// Return 1 for another part or 2 for the close delimiter. A prefix with
// any other suffix belongs to the payload, including overlapping prefixes.
static int multipartBody(Multipart *m, String *name, String *file, int64_t limit) {
    char chunk[4096];
    size_t used = 0;
    while (multipartHave(m,1)) {
        int next = 0;
        if (m->buffer[m->pos] == 13 && multipartHave(m,m->width+2) &&
            !memcmp(m->buffer+m->pos,m->marker,m->width)) {
            char *suffix = m->buffer+m->pos+m->width;
            if (suffix[0] == 13 && suffix[1] == 10) next = 1;
            else if (!memcmp(suffix,"--",2) && multipartHave(m,m->width+4) &&
                     m->buffer[m->pos+m->width+2] == 13 && m->buffer[m->pos+m->width+3] == 10)
                next = 2;
        }
        if (m->reader->failed) return 0;
        if (used == sizeof chunk || next) {
            String *data = multipartString(chunk,used);
            int64_t status = multipartVisit(m->visit,name,file,data,next != 0);
            arc(data,0);
#ifdef ARNIE_EXITING
            if (ARNIE_EXITING) return 0;
#endif
            if (status) {
                m->error = ioArgumentError;
                return 0;
            }
            used = 0;
            if (next) {
                m->pos += m->width + 2*next;
                return next;
            }
        }
        if (!limit) return 0;
        --limit;
        chunk[used++] = m->buffer[m->pos++];
    }
    return 0;
}

static IoHandle ioMultipart(int64_t id, String *boundary, int64_t part, int64_t headers,
                            int64_t total, MultipartVisitor visit) {
    Stream *s = ioFile(id);
    IoHandle invalid = {0,ioArgumentError};
    size_t n = boundary->length;
    if (!s || s->writing || !n || n > 70 || part < 0 || headers < 0 || headers > 8192 || total < 0)
        return invalid;
    for (size_t i=0; i<n; ++i) {
        unsigned char c = boundary->bytes[i];
        if (!c || c > 126 || !multipartToken(c)) return invalid;
    }
    Multipart m = {.reader=s,.visit=visit,.remaining=total,.width=n+4,.error=ioEncodingError,
                   .marker={13,10,'-','-'}};
    memcpy(m.marker+4,boundary->bytes,n);
    m.marker[n+4] = 13;
    m.marker[n+5] = 10;
    if (!multipartHave(&m,n+4) || memcmp(m.buffer,m.marker+2,n+4)) return (IoHandle){0,m.error};
    m.pos = n+4;
    int64_t count = 0;
    int next = 1;
    while (next == 1) {
        char header[8192], *name = NULL, *file = NULL;
        if (!multipartHeaders(&m,header,(size_t)headers,&name,&file)) return (IoHandle){0,m.error};
        String *key = multipartString(name,strlen(name));
        String *filename = multipartString(file,file ? strlen(file) : 0);
        int borrowed = s->borrowed;
        s->borrowed = streamExclusive;
        next = multipartBody(&m,key,filename,part);
        s->borrowed = borrowed;
        arc(key,0);
        arc(filename,0);
        ++count;
    }
    if (!next || m.pos != m.end || ioReadByte(s) != EOF) return (IoHandle){0,m.error};
    return s->failed ? (IoHandle){0,ioReadError} : (IoHandle){count,{0}};
}
