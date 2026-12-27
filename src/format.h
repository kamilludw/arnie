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

// These keywords can introduce a grouped expression, list or unary minus.
static bool expression_keyword(const char *start, size_t n, int position, const char *first) {
    const char *tails[] = {"REPEAT","FEAR","BACK","HAND","LOOK","BABY","DREAM"};
    const char *heads[] = {"REPEAT","NO","TAKE","TALK","HOW","HASTA","WHAT"};
    const int positions[] = {1,2,3,4,4,5,6};
    for (int i=0; i<7; i++)
        if (positions[i] == position && strlen(tails[i]) == n && !strncmp(start,tails[i],n) &&
            !strncmp(first,heads[i],strlen(heads[i]))) return true;
    return false;
}

static void format_tokens(FILE *dst, bool variant_line, int nesting) {
    const char *first = cur;
    int braces = 0, position = 0;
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
        position++;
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
            bool uppercase = true;
            while (word(*cur) || *cur == '\'') {
                if (islower((unsigned char)*cur)) uppercase = false;
                cur++;
            }
            if (cur-start == 2 && !strncmp(start,"in",2)) kind = SYMBOL;
            else if (islower((unsigned char)c) || c == '_') kind = IDENT;
            else if (isdigit((unsigned char)c) ||
                     (cur-start == 11 && !strncmp(start,"AFFIRMATIVE",11)) ||
                     (cur-start == 8 && !strncmp(start,"NEGATIVE",8))) kind = OPERAND;
            else if (prev == PREFIX || (prev == FIRST && variant_line) ||
                     (uppercase && (nesting || !expression_keyword(start,(size_t)(cur-start),position,first)))) kind = IDENT;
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
        } else if ((c == '=' && *cur == '>') || (*cur == '=' && strchr("+-*/=<>!",c)) ||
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

#include "format_host.h"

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
        int extra = continuation(cur);
        if (extra) {
            if (blank) fputc('\n',dst);
            for (int j=0; j<indent-1-extra; j++) fputs("    ",dst);
            format_tokens(dst,false,0);
            blank = false;
            continue;
        }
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

static void format_root(const char *leaf, bool siblings) {
    struct stat marker;
    if ((root_test(leaf) || !strcmp(leaf,"main.arn")) &&
        !lstat(join(modules[0].directory,"arnie.mod"),&marker)) {
        root_mode = SELECT_TEST;
        validate_root(false);
    } else if (siblings) directory(0,leaf);
    else if (!strcmp(leaf,"main.arn")) read_identity(0);
}

// The candidate and its private siblings stay together. Only the import
// base moves to the nearest project, independent of the caller's cwd.
static void format_imports(const char *leaf) {
    char *dir = realpath(path,NULL);
    if (!dir) { perror(path); exit(2); }
    *strrchr(dir,'/') = 0;
    char *owner = path_buffer((int)strlen(dir)+1);
    strcpy(owner,dir);
    char *slash;
    while ((slash = strrchr(owner,'/'))) {
        *slash = 0;
        struct stat st;
        char *entry = join(owner,"main.arn");
        if (lstat(entry,&st)) {
            if (errno == ENOENT) continue;
            perror(entry);
            exit(2);
        }
        if (!S_ISREG(st.st_mode)) break;
        directory(0,leaf);
        modules[0].directory = owner;
        read_identity(0);
        directory_identity(dir,true);
        free(dir);
        return;
    }
    free(dir);
    format_root(leaf,true);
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
    const char *leaf = input_leaf(path);
    if (siblings && original != stdin) format_imports(leaf);
    else format_root(leaf,false);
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
