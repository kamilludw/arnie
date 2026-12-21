// One token per literal, wildcard or class. Class ranges occupy the
// following slots. Every slot consumes at least one pattern byte.
enum { PATH_LITERAL, PATH_ANY, PATH_STAR, PATH_CLASS, PATH_NEGATED };
typedef struct { uint32_t low, high; int kind; size_t width; } PathToken;
typedef struct { PathToken *tokens; size_t count; unsigned char *row; } PathPattern;
typedef struct { int r0; OptIoError r1; } IoMatch;

static int pathAtom(String *s, size_t *i, uint32_t *cp) {
    if (*i == s->length || s->bytes[*i] == ']' || s->bytes[*i] == '-') return 0;
    if (s->bytes[*i] == '\\' && ++*i == s->length) return 0;
    *cp = next_scalar((const unsigned char *)s->bytes,i);
    return 1;
}

static int pathCompile(String *s, PathPattern *pattern) {
    if (s->length > 4096) return 0;
    PathToken *tokens = calloc(s->length+1,sizeof *tokens);
    if (!tokens) abort();
    const unsigned char *bytes = (const unsigned char *)s->bytes;
    size_t n = 0;
    for (size_t i=0; i<s->length;) {
        size_t start = n;
        PathToken *t = &tokens[n++];
        uint32_t c = next_scalar(bytes,&i);
        if (c == '*') t->kind = PATH_STAR;
        else if (c == '?') t->kind = PATH_ANY;
        else if (c == '[') {
            t->kind = PATH_CLASS;
            if (i<s->length && bytes[i] == '^') {
                t->kind = PATH_NEGATED;
                ++i;
            }
            do {
                PathToken *range = &tokens[n++];
                if (!pathAtom(s,&i,&range->low)) goto invalid;
                range->high = range->low;
                if (i<s->length && bytes[i] == '-') {
                    ++i;
                    if (!pathAtom(s,&i,&range->high) || range->high < range->low) goto invalid;
                }
            } while (i<s->length && bytes[i] != ']');
            if (i == s->length) goto invalid;
            ++i;
        } else {
            if (c == '\\') {
                if (i == s->length) goto invalid;
                c = next_scalar(bytes,&i);
            }
            t->low = c;
        }
        t->width = n-start;
    }
    *pattern = (PathPattern){tokens,n,malloc(n+1)};
    if (!pattern->row) abort();
    return 1;
invalid:
    free(tokens);
    return 0;
}

static void pathRelease(PathPattern *p) {
    free(p->row);
    free(p->tokens);
}

static int pathAccept(PathToken *t, uint32_t c) {
    if (t->kind == PATH_LITERAL) return c == t->low;
    if (c == '/') return 0;
    if (t->kind == PATH_ANY) return 1;
    for (size_t i=1; i<t->width; ++i) {
        if (c >= t[i].low && c <= t[i].high) return t->kind == PATH_CLASS;
    }
    return t->kind == PATH_NEGATED;
}

// row[j] recognizes the first j token slots. Only a star can extend
// its own previous match or take the new left neighbor without input.
static int pathMatches(PathPattern *p, String *path) {
    unsigned char *row = p->row;
    row[0] = 1;
    for (size_t j=0; j<p->count; j+=p->tokens[j].width)
        row[j+p->tokens[j].width] = row[j] && p->tokens[j].kind == PATH_STAR;
    for (size_t i=0; i<path->length;) {
        uint32_t c = next_scalar((const unsigned char *)path->bytes,&i);
        int diagonal = row[0];
        row[0] = 0;
        for (size_t j=0; j<p->count;) {
            PathToken *t = &p->tokens[j];
            size_t next = j+t->width;
            int old = row[next];
            row[next] = t->kind == PATH_STAR ? row[j] || (old && c != '/') :
                        diagonal && pathAccept(t,c);
            diagonal = old;
            j = next;
        }
    }
    return row[p->count];
}

static IoMatch ioMatch(String *pattern, String *path) {
    PathPattern p;
    if (!pathCompile(pattern,&p)) return (IoMatch){0,ioArgumentError};
    int result = pathMatches(&p,path);
    pathRelease(&p);
    return (IoMatch){result,{0}};
}
