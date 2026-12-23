// Match the words with the same whitespace normalization as format_tokens.
static bool header(const char *p, const char **words) {
    for (int i=0; words[i]; i++) {
        p += strspn(p," \t");
        size_t n = strlen(words[i]);
        if (strncmp(p,words[i],n) || word(p[n])) return false;
        p += n;
    }
    return true;
}

// Negative headers encode a continuation at -1 minus the extra indentation.
// A leading dot starts a hanging indent that lasts through its arguments.
static int continuation(char *p) {
    static int open, hanging;
    bool dot = member_line(p);
    if (!open) hanging = dot;
    int indent = open + hanging;
    for (char *q=p; indent && *q && strchr(")]}",*q); q++) indent--;
    bool continued = open || dot;
    scan_layout(p,&open);
    if (open > 128) { cur = p; fail(8,"expression nesting exceeds bootstrap limit"); }
    return continued ? -1-indent : 0;
}

#ifdef ARNIE_TOKENS
static FILE *formatted;
static ssize_t line_length;

int64_t driverLine(void) {
    ssize_t n = getline(&line,&cap,source);
    if (n < 0) return 0;
    row++;
    cur = line;
    if (n > 65536 || memchr(line,0,n)) fail(1,"oversized line or NUL byte");
    while (n && strchr(" \t\r\n",line[n-1])) line[--n] = 0;
    line_length = n;
    return 1;
}

int64_t driverPeek(int64_t i) {
    return i < 0 || i >= line_length ? 0 : (unsigned char)line[i];
}

int64_t driverPut(int64_t c) { return fputc((int)c,formatted); }

int64_t driverHeader(void) {
    int extra = continuation(line+strspn(line," "));
    if (extra) return extra;
    if (header(line,(const char *[]){"IT'S","SHOWTIME",NULL}) ||
        header(line,(const char *[]){"COME","OVER","AND","FIND","OUT",NULL}) ||
        header(line,(const char *[]){"LET'S","KICK","SOME","ICE",NULL})) return 1;
    if (header(line,(const char *[]){"WHAT","THE","HELL","ARE","YOU",NULL})) return 2;
    if (header(line,(const char *[]){"HOW","DO","I","LOOK",NULL})) return 3;
    return 0;
}

int64_t driverMark(int64_t offset) {
    if (offset >= 0 && offset <= line_length) cur = line + offset;
    return 0;
}

int64_t driverFault(int64_t fault) {
    if (fault == 2) fail(2,"tab indentation is ambiguous. Use spaces");
    if (fault == 3) fail(2,"indentation must return to an earlier level");
    if (fault == 9) fail(8,"block nesting exceeds bootstrap limit");
    if (fault == 6) fail(6,"unterminated string");
    if (fault == 7) fail(6,"unterminated interpolation");
    fail(8,"expression nesting exceeds bootstrap limit");
}
#endif
