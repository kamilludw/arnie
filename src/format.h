// Format token boundaries, retaining original literal bytes and comment text.
// Validate the entire candidate before exporting it or replacing the source.
#ifndef ARNIE_TOKENS
typedef enum { FIRST, IDENT, UPPER, OPERAND, OPEN, CLOSE, PREFIX, SYMBOL } TokenKind;

// Named arguments distinguish a constructor from grouping after a keyword.
static bool starts_fields(const char *p) {
    p += strspn(p," \t");
    if (!islower((unsigned char)*p)) return false;
    while (word(*p)) p++;
    p += strspn(p," \t");
    return p[0] == '=' && p[1] != '=';
}

static void format_tokens(FILE *dst, bool variant_line, int nesting) {
    int braces = 0;
    TokenKind prev = FIRST;
    bool signature = !strncmp(cur,"TURN ",5) || !strncmp(cur,"LEARN",5) || !strncmp(cur,"DO ",3);
    for (;;) {
        while (*cur == ' ' || *cur == '\t') cur++;
        if (nesting && !braces && *cur == '}') return;
        if (nesting && (!*cur || *cur == '#')) fail(6,"unterminated interpolation");
        if (!*cur) break;
        if (*cur == '#') {
            if (prev != FIRST) fputs("  ",dst);
            fputs(cur,dst);
            break;
        }

        const char *start = cur;
        char c = *cur++;
        bool tight = prev == FIRST || prev == OPEN || prev == PREFIX;
        TokenKind kind = SYMBOL;
        if (c == '"') {
            if (!tight) fputc(' ',dst);
            while (*cur && *cur != '"') {
                if (*cur == '\\' && cur[1]) cur++;
                else if (*cur == '{') {
                    if (nesting >= 128) fail(8,"expression nesting exceeds bootstrap limit");
                    cur++;
                    fwrite(start,1,(size_t)(cur-start),dst);
                    format_tokens(dst,false,nesting+1);
                    start = cur; // Include the closing brace in the next literal slice.
                }
                cur++;
            }
            if (!*cur) fail(6,"unterminated string");
            cur++;
            fwrite(start,1,(size_t)(cur-start),dst);
            prev = OPERAND;
            continue;
        } else if (word(c)) {
            while (word(*cur) || *cur == '\'') cur++;
            if (cur-start == 2 && !strncmp(start,"in",2)) kind = SYMBOL;
            else if (islower((unsigned char)c) || c == '_') kind = IDENT;
            else if (isdigit((unsigned char)c) ||
                     (cur-start == 11 && !strncmp(start,"AFFIRMATIVE",11)) ||
                     (cur-start == 8 && !strncmp(start,"NEGATIVE",8))) kind = OPERAND;
            else if (prev == PREFIX || (prev == FIRST && variant_line)) kind = IDENT;
            else kind = UPPER;
        } else if (c == '.') {
            tight = true;
            kind = PREFIX;
        } else if (c == '{') {
            braces++;
            kind = OPEN;
        } else if (c == '}') {
            braces--;
            tight = true;
            kind = CLOSE;
        } else if (c == '[') {
            if (prev == IDENT || (prev == CLOSE && !signature)) tight = true;
            kind = OPEN;
        } else if (c == '(') {
            if (prev == IDENT || (prev == UPPER && starts_fields(cur))) tight = true;
            kind = OPEN;
        } else if (c == ')' || c == ']' || c == ',' || c == ':' || c == '?') {
            tight = true;
            if (c == ')' || c == ']') kind = CLOSE;
        } else if ((*cur == '=' && strchr("+-*/=<>!",c)) ||
                   ((c == '&' || c == '|') && *cur == c)) {
            cur++;
        } else if (c == '!' || (c == '-' && prev != OPERAND && prev != IDENT && prev != CLOSE)) {
            kind = PREFIX;
        }
        if (prev == PREFIX && c == '-') tight = false;
        if (!tight) fputc(' ',dst);
        fwrite(start,1,(size_t)(cur-start),dst);
        prev = kind;
    }
    fputc('\n',dst);
}

#endif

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

static bool format_source(FILE *dst) {
#ifdef ARNIE_TOKENS
    formatted = dst;
    bool standalone = !arnie_driver(2,(char *[]){"arnie","format",NULL});
#else
    bool standalone = false;
    int widths[129] = {0}, indent = 0;
    static const char *enumeration[] = {"WHAT","THE","HELL","ARE","YOU",NULL};
    static const char *match_words[] = {"HOW","DO","I","LOOK",NULL};
    bool variants[129] = {false};
    bool any = false, blank = false, top_comment = false;
    ssize_t n;
    while ((n=getline(&line,&cap,source)) >= 0) {
        row++;
        cur = line;
        if (n > 65536 || memchr(line,0,n)) fail(1,"oversized line or NUL byte");
        while (n && strchr(" \t\r\n",line[n-1])) line[--n] = 0;
        if (!n) { blank = true; continue; }
        while (*cur == ' ') cur++;
        if (*cur == '\t') fail(2,"tab indentation is ambiguous. Use spaces");
        bool comment = *cur == '#';
        int width = (int)(cur-line);
        int d = indent;
        while (d && widths[d] > width) d--;
        if (width > widths[d]) {
            if (!comment && d < indent) fail(2,"indentation must return to an earlier level");
            if (++d > 128) fail(8,"block nesting exceeds bootstrap limit");
            if (!comment) widths[d] = width;
        }
        if (!comment) indent = d;
        if (!d && (header(cur,(const char *[]){"IT'S","SHOWTIME",NULL}) ||
                   header(cur,(const char *[]){"COME","OVER","AND","FIND","OUT",NULL}) ||
                   header(cur,(const char *[]){"LET'S","KICK","SOME","ICE",NULL}))) standalone = true;
        if (any && (blank || (!d && !top_comment))) fputc('\n',dst);
        for (int j=0; j<d; j++) fputs("    ",dst);
        if (!comment) variants[d] = d ? header(cur,match_words) : header(cur,enumeration);
        format_tokens(dst,d && variants[d-1],0);
        any = true;
        top_comment = comment && !d;
        blank = false;
    }
#endif
    if (ferror(source) || fflush(dst) || ferror(dst)) { perror(path); exit(2); }
    row = 0;
    rewind(dst);
    return !standalone;
}

static int format_file(bool check_only, bool to_stdout) {
    FILE *original = source, *candidate = tmpfile();
    struct stat info = {0};
    if (!candidate || (source != stdin && lstat(path,&info))) { perror(path); return 2; }
    if (source != stdin && !S_ISREG(info.st_mode)) {
        fputs("fmt requires a regular file, not a link or stream\n",stderr);
        return 2;
    }
    bool siblings = format_source(candidate);
    source = candidate;
    start_inputs(false);
    if (siblings && original != stdin) {
        const char *slash = strrchr(path,'/');
        directory(0,slash ? slash+1 : path);
    }
    compile();
    rewind(candidate);
    int c;
    if (to_stdout) {
        fclose(original);
        while ((c=fgetc(candidate))!=EOF) putchar(c);
        bool bad = ferror(candidate) || fflush(stdout) || ferror(stdout);
        fclose(candidate);
        return bad ? 2 : 0;
    }
    rewind(original);
    bool changed = false;
    while ((c=fgetc(candidate))!=EOF) {
        if (c != fgetc(original)) changed = true;
    }
    if (fgetc(original)!=EOF) changed = true;
    if (ferror(original) || ferror(candidate) || fflush(stdout)) return 2;
    fclose(original);
    if (!changed || check_only) {
        fclose(candidate);
        if (check_only && changed) { fprintf(stderr,"%s needs formatting\n",path); return 1; }
        return 0;
    }

    // Write next to the original so rename is atomic on the same filesystem.
    char *tmp = malloc(strlen(path)+16);
    if (!tmp) return 2;
    sprintf(tmp,"%s.fmt.XXXXXX",path);
    int fd = mkstemp(tmp);
    if (fd < 0) { perror(path); free(tmp); return 2; }
    FILE *dst = fdopen(fd,"wb");
    if (!dst) { close(fd); unlink(tmp); free(tmp); return 2; }
    rewind(candidate);
    while ((c=fgetc(candidate))!=EOF) fputc(c,dst);
    bool bad = ferror(candidate) || ferror(dst) || fchmod(fd,info.st_mode & 0777);
    if (fclose(dst)) bad = true;
    fclose(candidate);
    struct stat now;
    if (bad || lstat(path,&now) || now.st_dev != info.st_dev || now.st_ino != info.st_ino ||
        now.st_size != info.st_size || now.st_mtime != info.st_mtime || rename(tmp,path)) {
        fprintf(stderr,"%s: write failed or file changed during formatting\n",path);
        unlink(tmp);
        free(tmp);
        return 2;
    }
    free(tmp);
    return 0;
}
