enum { WARMUPS = 2, SAMPLES = 9, BATCH = 64 };
typedef struct { int line, column; size_t start, end; } Span;

static void escaped(FILE *out, unsigned char c) {
    if (c < 32) fprintf(out,"\\u%04x",c);
    else {
        if (c == '"' || c == '\\') fputc('\\',out);
        fputc(c,out);
    }
}

static void quoted(FILE *out, const char *p) {
    fputc('"',out);
    while (*p) escaped(out,*p++);
    fputc('"',out);
}
