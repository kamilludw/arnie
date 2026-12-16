// Arnie stage zero. Single-file, fail-fast checker and native compiler.
#define _DARWIN_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <errno.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "runtime.h"

static FILE *source, *output;
static const char *path;
static char *line, *cur;
static size_t cap;
static int row, level, temp, depth;
static bool json;
static uint64_t name_probes, emitted_bytes;

static void emit(const char *fmt, ...) {
    if (!output) return;
    va_list args;
    va_start(args,fmt);
    int n = vfprintf(output,fmt,args);
    va_end(args);
    if (n < 0) { perror("generated C"); exit(2); }
    emitted_bytes += (uint64_t)n;
}

static void quote(const char *p) {
    fputc('"', stderr);
    for (; *p; p++) {
        unsigned char c = *p;
        if (c < 32) fprintf(stderr, "\\u%04x", c);
        else {
            if (c == '"' || c == '\\') fputc('\\', stderr);
            fputc(c, stderr);
        }
    }
    fputc('"', stderr);
}

static _Noreturn void diagnostic(int code, int ln, int col, const char *msg) {
    if (json) {
        fprintf(stderr, "{\"version\":1,\"code\":\"E%03d\",\"file\":", code);
        quote(path);
        fprintf(stderr, ",\"line\":%d,\"column\":%d,\"message\":", ln, col);
        quote(msg);
        fputs("}\n", stderr);
    } else fprintf(stderr, "%s:%d:%d: E%03d: %s\n", path, ln, col, code, msg);
    exit(1);
}

static _Noreturn void fail(int code, const char *msg) {
    diagnostic(code, row ? row : 1, cur ? (int)(cur-line)+1 : 1, msg);
}

static void validate_utf8(const unsigned char *p) {
    while (*p) {
        unsigned char first = *p++;
        if (first < 128) continue;
        if (first < 0xc2 || first > 0xf4 ||
            (first == 0xe0 && *p < 0xa0) || (first == 0xed && *p >= 0xa0) ||
            (first == 0xf0 && *p < 0x90) || (first == 0xf4 && *p >= 0x90))
            fail(1,"invalid UTF-8");
        int rest = first < 0xe0 ? 1 : first < 0xf0 ? 2 : 3;
        while (rest--) if ((*p++ & 0xc0) != 0x80) fail(1,"invalid UTF-8");
    }
}

static void next_line(void) {
    ssize_t len;
    while ((len = getline(&line, &cap, source)) >= 0) {
        row++;
        cur = line;
        if (len > 65536 || memchr(line, 0, len)) fail(1, "oversized line or NUL byte");
        if (len && line[len-1] == '\n') line[--len] = 0;
        if (len && line[len-1] == '\r') line[--len] = 0;
        validate_utf8((unsigned char *)line);
        while (*cur == ' ') cur++;
        if (!*cur || *cur == '#') continue;
        if (*cur == '\t' || (cur-line)%4) fail(2, "indent with four spaces per level");
        level = (int)(cur-line)/4;
        return;
    }
    cur = NULL;
    if (ferror(source)) { perror(path); exit(2); }
    level = -1;
}

static void spaces(void) { while (*cur == ' ') cur++; }
static bool more(void) { spaces(); return *cur && *cur != '#'; }
static void end(void) {
    if (more()) fail(3, "unexpected text after statement");
    next_line();
}
static bool word(char c) { return isalnum((unsigned char)c) || c == '_'; }
static bool take(const char *s) {
    spaces();
    size_t n = strlen(s);
    if (strncmp(cur, s, n) || (word(s[n-1]) && word(cur[n]))) return false;
    cur += n;
    return true;
}
static void name(char *buf) {
    spaces();
    if (*cur < 'a' || *cur > 'z') fail(4, "expected a lowerCamelCase name");
    size_t n = 0;
    while (word(*cur)) {
        if (*cur == '_' || n >= 63) fail(4, "expected a lowerCamelCase name of at most 63 bytes");
        buf[n++] = *cur++;
    }
    buf[n] = 0;
    const char *reserved[] = {"int","float","string","bool","bytes","void","self","in","for",NULL};
    for (int i=0; reserved[i]; i++)
        if (!strcmp(buf, reserved[i])) fail(4, "reserved name");
}

typedef int Type;
enum { INT, BOOL, STR, VOID, RECORD };
typedef struct { Type type; int id; bool known; int64_t value; } Value;
typedef struct { char name[64]; Value v; int ln, col, previous; bool mut, read; } Local;
static Local locals[4096];
static int count;
// Bucket heads and links are one-based indices into the declaration stack.
static int heads[8192];

static unsigned bucket(const char *s) {
    uint32_t h = 2166136261u;
    while (*s) h = (h ^ (unsigned char)*s++) * 16777619u;
    return h % 8192;
}

static void push_local(const char *s, Local l) {
    unsigned b = bucket(s);
    strcpy(l.name,s);
    l.previous = heads[b];
    locals[count++] = l;
    heads[b] = count;
}

static Local *pop_local(void) {
    Local *l = &locals[--count];
    heads[bucket(l->name)] = l->previous;
    return l;
}

static Local *find(const char *s) {
    for (int i=heads[bucket(s)]; i; i=locals[i-1].previous) {
        name_probes++;
        if (!strcmp(s,locals[i-1].name)) return &locals[i-1];
    }
    return NULL;
}
static void expect(Value v, Type t) {
    if (v.type != t) fail(10, t == BOOL ? "expected bool" : "expected int");
}
static Value number(int64_t x, Type t) {
    Value v = { t, ++temp, true, x };
    if (x == INT64_MIN) emit("int64_t v%d = INT64_MIN;\n", v.id);
    else emit("int64_t v%d = %" PRId64 "LL;\n", v.id, x);
    return v;
}
static Value arithmetic(Value a, char op, Value b) {
    expect(a, INT);
    expect(b, INT);
    if ((op == '/' || op == '%') && b.known && !b.value) fail(12, "division by zero");
    if (a.known && b.known) {
        int64_t x;
        if (checked(op, a.value, b.value, &x)) fail(11, "integer overflow");
        return number(x, INT);
    }
    Value v = { INT, ++temp, false, 0 };
    emit("int64_t v%d = calc('%c',v%d,v%d,%d);\n",v.id,op,a.id,b.id,row);
    return v;
}

static Value expr(int min);
#include "records.h"
#include "functions.h"

static Value atom(void) {
    if (take("(")) {
        Value v = expr(1);
        if (!take(")")) fail(5, "missing closing parenthesis");
        return v;
    }
    if (take("AFFIRMATIVE")) return number(1, BOOL);
    if (take("NEGATIVE")) return number(0, BOOL);
    if (take("!")) {
        Value v = expr(6);
        expect(v, BOOL);
        int id = ++temp;
        emit("int64_t v%d = !v%d;\n", id, v.id);
        return (Value){BOOL,id,v.known,!v.value};
    }
    bool minus = take("-");
    spaces();
    if (isdigit((unsigned char)*cur)) {
        errno = 0;
        uint64_t n = strtoull(cur, &cur, 10);
        if (errno || n > (uint64_t)INT64_MAX + minus) fail(11, "integer literal out of range");
        if (n > INT64_MAX) return number(INT64_MIN, INT);
        return number(minus ? -(int64_t)n : (int64_t)n, INT);
    }
    if (minus) {
        Value a = expr(6);
        return arithmetic(number(0, INT), '-', a);
    }
    if (take("\"")) {
        Value v = {STR,++temp,false,0};
        emit("const char *v%d = \"", v.id);
        while (*cur && *cur != '"') {
            unsigned char c = *cur++;
            if (c == '{' || c == '}') fail(6, "interpolation is not implemented yet");
            if (c == '\\') {
                c = *cur++;
                if (c == 'n') c = '\n';
                else if (c == 't') c = '\t';
                else if (c == 'r') c = '\r';
                else if (!c || !strchr("\"\\{}",c)) fail(6, "invalid string escape");
            }
            emit("\\%03o", (unsigned)c);
        }
        if (!*cur) fail(6, "unterminated string");
        cur++;
        emit("\";\n");
        return v;
    }
    if (capital()) return construct();
    char *start = cur;
    char s[64];
    name(s);
    if (take("(")) return call(s,start,false);
    Local *l = find(s);
    if (!l) fail(7, "unknown local");
    l->read = true;
    return l->v;
}

static Value expr(int min) {
    if (++depth > 128) fail(8, "expression nesting exceeds bootstrap limit");
    Value a = atom();
    while (take(".")) a = read_field(a);
    bool compared = false;
    static const char *ops[] = {"||","&&","==","!=","<=",">=","<",">","+","-","*","/","%",NULL};
    static const int prec[] = {1,2,3,3,3,3,3,3,4,4,5,5,5};
    for (;;) {
        spaces();
        int i=0;
        while (ops[i] && strncmp(cur,ops[i],strlen(ops[i]))) i++;
        if (!ops[i] || prec[i] < min) break;
        const char *op = ops[i];
        cur += strlen(op);
        if (prec[i] < 3) {
            expect(a,BOOL);
            int id = ++temp;
            emit("int64_t v%d = v%d; if (%sv%d) {\n",id,a.id,i ? "" : "!",id);
            Value b = expr(prec[i]+1);
            expect(b,BOOL);
            emit("v%d = v%d; }\n",id,b.id);
            a = (Value){BOOL,id,false,0};
        } else if (prec[i] == 3) {
            if (compared) fail(10,"comparisons cannot chain");
            compared = true;
            Value b = expr(4);
            if (a.type >= RECORD || a.type != b.type || (i > 3 && a.type != INT)) fail(10,"incompatible comparison");
            int id = ++temp;
            if (a.type == STR) emit("int64_t v%d = strcmp(v%d,v%d)%s0;\n",id,a.id,b.id,op);
            else emit("int64_t v%d = v%d %s v%d;\n",id,a.id,op,b.id);
            a = (Value){BOOL,id,false,0};
        } else {
            Value b = expr(prec[i]+1);
            a = arithmetic(a,*op,b);
        }
    }
    depth--;
    return a;
}

static void binding(bool mut) {
    char s[64];
    spaces();
    if (!mut && take("_")) {
        if (!take("=")) fail(3,"expected '=' after discard");
        Value v = expr(1);
        emit("(void)v%d;\n",v.id);
        return;
    }
    int col = (int)(cur-line)+1;
    name(s);
    if (find(s) || lookup(s)) fail(9,"duplicate or shadowed name");
    if (count == 4096) fail(8,"too many active locals");
    int annotation = -1;
    if (take(":")) annotation = parse_type(false);
    if (!take("=")) fail(3,"binding needs an initializer");
    Value v = expr(1);
    if (annotation >= 0 && (int)v.type != annotation) fail(10,"initializer does not match type");
    int id = ++temp;
    emit("%s v%d = v%d;\n",ctype_name(v.type),id,v.id);
    v.id = id;
    if (mut) v.known = false;
    push_local(s,(Local){.v=v,.mut=mut,.ln=row,.col=col});
}

static void assign(void) {
    char *start = cur;
    char s[64];
    name(s);
    Local *l = find(s);
    if (take("(")) { call(s,start,true); return; }
    if (!l) fail(7,"unknown assignment target");
    if (take(".")) {
        name(s);
        if (take("(")) fail(24,"record methods are unsupported");
        fail(13,"record fields are immutable");
    }
    if (!l->mut) fail(13,"immutable binding, declare with LIQUID METAL to reassign");
    spaces();
    char op = 0;
    if (*cur && strchr("+-*/",*cur)) op = *cur++;
    if (*cur != '=' || cur[1] == '=') fail(3,"expected assignment");
    cur++;
    Value v = expr(1);
    if (op) {
        l->read = true;
        v = arithmetic(l->v,op,v);
    }
    if (v.type != l->v.type) fail(10,"assignment changes type");
    emit("v%d = v%d;\n",l->v.id,v.id);
}

static bool suite(int indent, bool *has_break) {
    if (indent > 128) fail(8,"block nesting exceeds bootstrap limit");
    if (level != indent) fail(2,"expected an indented block");
    int start = count;
    bool stopped = false;
    while (level >= indent) {
        if (level != indent) fail(2,"unexpected indentation");
        if (stopped) fail(15,"unreachable statement");
        if (take("WHAT IF THIS IS A DREAM")) {
            Value cond = expr(1);
            expect(cond,BOOL);
            emit("if (v%d) {\n",cond.id);
            end();
            bool left = suite(indent+1,has_break);
            emit("}\n");
            if (level == indent && take("I GUESS NOT")) {
                emit("else {\n");
                end();
                stopped = suite(indent+1,has_break) && left;
                emit("}\n");
            }
            continue;
        }
        if (take("REPEAT")) {
            emit("for (;;) {\n");
            bool conditional = more(), exits = false;
            if (conditional) {
                Value cond = expr(1);
                expect(cond,BOOL);
                emit("if (!v%d) break;\n",cond.id);
            }
            end();
            suite(indent+1,&exits);
            stopped = !conditional && !exits;
            emit("}\n");
            continue;
        }
        if (take("TAKE IT BACK")) {
            return_statement();
            stopped = true;
        } else if (take("STAY HERE")) binding(false);
        else if (take("LIQUID METAL")) binding(true);
        else if (take("TALK TO THE HAND")) {
            require_effect(indent*4+1);
            if (current) current->uses_io = true;
            Value v = expr(1);
            if (v.type >= RECORD) fail(10,"cannot print a record. Select a field");
            if (v.type == STR) emit("puts(v%d);\n",v.id);
            else if (v.type == BOOL) emit("puts(v%d ? \"AFFIRMATIVE\" : \"NEGATIVE\");\n",v.id);
            else emit("printf(\"%%lld\\n\",(long long)v%d);\n",v.id);
        } else if (take("ABORT MISSION")) {
            if (!has_break) fail(16,"ABORT MISSION requires REPEAT");
            *has_break = true;
            emit("break;\n");
            stopped = true;
        } else if (take("GO ON")) {
            if (!has_break) fail(16,"GO ON requires REPEAT");
            emit("continue;\n");
            stopped = true;
        } else if (islower((unsigned char)*cur)) assign();
        else fail(3,"unknown or unsupported statement");
        end();
    }
    while (count > start) {
        Local *l = pop_local();
        if (!l->read) diagnostic(14,l->ln,l->col,"unused local");
    }
    return stopped;
}
static void bodies(void) {
    int index = 0;
    next_line();
    while (level >= 0) {
        if (take("WHAT'S IN THIS")) { skip_record(); continue; }
        if (row == entry_line) {
            current = NULL;
            emit("int main(void){\n");
            next_line();
            suite(1,NULL);
            emit("return 0;\n}\n");
        } else {
            if (index >= function_count || functions[index].ln != row) fail(3,"unexpected declaration");
            current = &functions[index++];
            prototype(current,true);
            emit(" {\nrestart: ;\n");
            next_line();
            if (!suite(1,NULL))
                diagnostic(22,current->ln,1,"function can reach its end. Add TAKE IT BACK on every path");
            while (count) {
                Local *p = pop_local();
                if (!p->read && p->name[0] != '_') diagnostic(14,p->ln,p->col,"unused parameter. Use _ to ignore it explicitly");
            }
            emit("}\n");
        }
    }
    validate_effects();
}
#include "driver.h"
