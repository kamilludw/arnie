// Arnie stage zero. Fail-fast checker and native compiler.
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
#include "literal.h"

static FILE *source, *output;
static const char *path;
static char *line, *cur;
static size_t cap;
static int row, level, temp, depth, repeat_depth;
enum { WARMUPS = 2, SAMPLES = 9, BATCH = 64, MAX_EXPR_DEPTH = 128 };
static bool native_profile, execution_trace, has_exit, has_listener, has_parallel_server;
#define CONSTANT_KEYWORD "JUDGMENT DAY IS INEVITABLE"
#define EXIT_KEYWORD "HASTA LA VISTA, BABY"
static bool has_asset_call, has_timers, has_queues, has_workers, has_deadlines, has_tasks, benchmarking, testing, in_test, json, has_optional, has_lists, has_maps, has_chains, has_sort;
static bool has_toml, has_codec, has_json, has_numeric, has_priority, has_bits, has_decimal, has_graphemes, has_case, has_points, has_text, has_short_bytes, has_from_ints, has_character_slice, has_table, has_quote, has_urls, has_media, has_cookies, has_mail, has_html, has_regex, has_fields, has_raster, has_ip, has_sha256, has_hmac_sha256, has_equal_constant_time, has_password, has_bases, has_clocks, has_zones, has_random;
static uint64_t name_probes, emitted_bytes, match_dispatches, match_branches;

static void emit(const char *fmt, ...) {
    if (!output) return;
    va_list args;
    va_start(args,fmt);
    int n = vfprintf(output,fmt,args);
    va_end(args);
    if (n < 0) { perror("generated C"); exit(2); }
    emitted_bytes += (uint64_t)n;
}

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

static void quote(const char *p) { quoted(stderr,p); }

typedef struct { int line, column; size_t start, end; } Span;
static size_t line_start, next_start;
static size_t *starts;
static int breaks;
static ssize_t pending;
static const Span none = {0};

static Span span(const char *start, size_t length) {
    size_t offset = (size_t)(start-line);
    int lo = 0, hi = breaks;
    while (lo < hi) {
        int mid = lo+(hi-lo)/2;
        if (starts[mid] <= offset) lo = mid+1;
        else hi = mid;
    }
    size_t column = offset - (lo ? starts[lo-1] : 0);
    return (Span){row+lo,(int)column+1,line_start+offset,line_start+offset+length};
}

static Span expression(const char *start) {
    char *end = cur;
    while (end > start && end[-1] == ' ') --end;
    return span(start,(size_t)(end-start));
}

static int local_line(int n);
static const char *filename(int n);

#ifdef ARNIE_TOKENS
int arnie_driver(int argc, char **argv);
static Span locations[3];
static int diagnostic_code;
static const char *fields[7];

int64_t driverField(int64_t i) {
    if (i < 12) {
        Span s = locations[i/4];
        switch (i%4) {
        case 0: return s.line ? local_line(s.line) : 0;
        case 1: return s.column;
        case 2: return s.start;
        default: return s.end;
        }
    }
    if (i == 12) return diagnostic_code;
    if (i == 15) return fields[0] != fields[3];
    if (fields[i-13]) quote(fields[i-13]);
    else fputs("null",stderr);
    return 0;
}
#else
static void coordinates(Span at) {
    fprintf(stderr,"\"line\":%d,\"column\":%d,\"start\":%zu,\"end\":%zu",
            local_line(at.line),at.column,at.start,at.end);
}

#endif

static _Noreturn void report_at(const char *label, Span producer, int code, Span at, Span related, const char *msg,
                             const char *expected, const char *received, const char *hint) {
    if (json) {
#ifdef ARNIE_TOKENS
        locations[0] = at;
        locations[1] = related;
        locations[2] = producer;
        diagnostic_code = code;
        fields[0] = filename(at.line);
        fields[1] = msg;
        fields[3] = related.line ? filename(related.line) : NULL;
        fields[4] = expected;
        fields[5] = received;
        fields[6] = hint;
        arnie_driver(2,(char *[]){"arnie","render",NULL});
#else
        fprintf(stderr, "{\"version\":2,\"code\":\"E%03d\",\"file\":", code);
        quote(filename(at.line));
        fputc(',',stderr);
        coordinates(at);
        fputs(",\"message\":",stderr);
        quote(msg);
        fputs(",\"related\":[",stderr);
        if (related.line) {
            fputc('{',stderr);
            if (filename(related.line) != filename(at.line)) {
                fputs("\"file\":",stderr);
                quote(filename(related.line));
                fputc(',',stderr);
            }
            coordinates(related);
            fputc('}',stderr);
        }
        if (producer.line) {
            if (related.line) fputc(',',stderr);
            fputc('{',stderr);
            coordinates(producer);
            fputc('}',stderr);
        }
        fputs("],\"expected\":",stderr);
        if (expected) quote(expected); else fputs("null",stderr);
        fputs(",\"received\":",stderr);
        if (received) quote(received); else fputs("null",stderr);
        fputs(",\"suggestion\":",stderr);
        if (hint) quote(hint); else fputs("null",stderr);
        fputs("}\n", stderr);
#endif
    } else {
        fprintf(stderr,"%s:%d:%d: E%03d: %s\n",filename(at.line),local_line(at.line),at.column,code,msg);
        if (expected) fprintf(stderr,"expected %s, received %s\n",expected,received);
        if (related.line) fprintf(stderr,"%s:%d:%d: %s\n",filename(related.line),local_line(related.line),related.column,label);
        if (producer.line) fprintf(stderr,"%s:%d:%d: produced here\n",filename(producer.line),local_line(producer.line),producer.column);
        if (hint) fprintf(stderr,"help: %s\n",hint);
    }
    exit(1);
}

static _Noreturn void report(int code, Span at, Span related, const char *msg,
                             const char *expected, const char *received, const char *hint) {
    report_at("declared here",none,code,at,related,msg,expected,received,hint);
}

static _Noreturn void diagnostic(int code, Span at, Span related, const char *msg) {
    const char *hint = NULL;
    switch (code) {
        case 7: hint = "Declare the name in this scope before using it."; break;
        case 9: hint = "Choose a different name."; break;
        case 13: hint = "Create a new binding for the changed value."; break;
        case 14: hint = "Read the value or use _ to discard it."; break;
        case 15: hint = "Remove the unreachable statement."; break;
        case 16: hint = "Move the statement inside REPEAT."; break;
        case 18: hint = "Add DO IT before LEARN IT WELL."; break;
        case 19: hint = "Check the function name and declaration."; break;
        case 21: hint = "Match the argument count to the signature."; break;
        case 23: hint = "Remove DO IT."; break;
    }
    report(code,at,related,msg,NULL,NULL,hint);
}

static _Noreturn void fail(int code, const char *msg) {
    Span at = cur ? span(cur,0) : (Span){row ? row : 1,1,line_start,line_start};
    diagnostic(code,at,none,msg);
}

static bool word(char c) { return isalnum((unsigned char)c) || c == '_'; }
static void spaces(void);
static bool more(void);
static void name(char *);
static bool strict_names, legacy_names, name_sites, bindings;
static void declaration_site(const char *, int, const char *, Span);
#include <limits.h>
#include "storage.h"

// Keep advisories private until the entire project has passed checking.
typedef struct { int line, column; const char *message; } Finding;
static Finding *findings;
static int finding_count, finding_capacity, vet_close, vet_conditions;
static bool vetting;

static void advise(Span at, const char *message) {
    if (finding_count == finding_capacity)
        findings = grow(findings,&finding_capacity,sizeof *findings);
    findings[finding_count++] = (Finding){at.line,at.column,message};
}

static bool empty_literal(Span at) {
    return at.end-at.start == 2 && !memcmp(line+(at.start-line_start),"\"\"",2);
}

static bool take(const char *);
#include "modules.h"

static int worker_module = -1;
static const char *cache_dir;
static void cache_declaration(void);

// Optional numeric results can be inferred without a '?' anywhere in the source.
static bool numeric_call(const char *p, bool decimal) {
    static const char *names[] = {
        "sqrt","log","exp","sin","cos","hypot","atan2","asin","acos","atan","tan","pow","cbrt",
        "fromIntExact","fromFloatExact","fromFloatShortest"
    };
    static const char *decimals[] = {"parseBase","fromIntBase","parseDecimal","rescaleExact","roundDecimal"};
    const char **calls = decimal ? decimals : names;
    size_t count = decimal ? sizeof decimals/sizeof *decimals : sizeof names/sizeof *names;
    for (size_t i=0; i<count; ++i) {
        size_t n = strlen(calls[i]);
        if (strncmp(p,calls[i],n)) continue;
        p += n;
        while (*p == ' ') p++;
        return *p == '(';
    }
    return false;
}

static bool documenting;
static FILE *page;
static char doc_text[65537];
static void document_line(void);

#include "layout.h"

// Keep the first row as the statement identity for all compiler passes.
// One reusable lookahead line distinguishes a member from a new statement.
static char *ahead;
static size_t ahead_cap;
static int break_capacity;

static bool logical_line(void) {
    row += breaks;
    breaks = 0;
    ssize_t n;
    if (pending) {
        n = pending;
        pending = 0;
        char *swap = line; line = ahead; ahead = swap;
        size_t size = cap; cap = ahead_cap; ahead_cap = size;
    } else n = getline(&line,&cap,source);
    if (n < 0) return false;
    row++;
    line_start = next_start;
    int open = 0;
    size_t offset = 0;
    for (;;) {
        cur = line+offset;
        next_start += (size_t)n;
        if (n > 65536 || memchr(cur,0,n)) fail(1,"oversized line or NUL byte");
        if (n && cur[n-1] == '\n') cur[--n] = 0;
        if (n && cur[n-1] == '\r') cur[--n] = 0;
        if (utf8_length((unsigned char *)cur,(size_t)n) < 0) fail(1,"invalid UTF-8");
        while (*cur == ' ') cur++;
        if (!breaks && (!*cur || *cur == '#')) break;
        if (*cur == '\t') fail(2,"indent with four spaces per level");
        char *end = scan_layout(cur,&open);
        if (!end) break;
        n = getline(&ahead,&ahead_cap,source);
        if (n < 0) break;
        if (!open && !member_line(ahead)) { pending = n; break; }
        offset = next_start-line_start;
        if (n > 65536 || memchr(ahead,0,n))
            diagnostic(1,(Span){row+breaks+1,1,next_start,next_start},none,"oversized line or NUL byte");
        if (offset+(size_t)n > STORAGE_BYTES) fail(8,"logical line exceeds bootstrap limit");
        if (breaks == break_capacity) starts = grow(starts,&break_capacity,sizeof *starts);
        starts[breaks++] = offset;
        // Preserve every source byte offset, including both bytes of CRLF.
        memset(end,' ',offset-(size_t)(end-line));
        if (cap <= offset+(size_t)n) {
            cap = 2*(offset+(size_t)n);
            char *grown = realloc(line,cap);
            if (!grown) { perror("realloc"); exit(2); }
            line = grown;
        }
        memcpy(line+offset,ahead,(size_t)n+1);
    }
    cur = line;
    while (*cur == ' ') cur++;
    return true;
}

static void next_line(void) {
    bool doc = false;
    exported = false;
    for (;;) {
        while (logical_line()) {
            if (!*cur || *cur == '#') {
                doc = cur == line && !strncmp(cur,"##",2) && cur[2+strspn(cur+2," #\t")];
                if (page && doc) strcpy(doc_text,cur+2+strspn(cur+2," "));
                continue;
            }
            if (!strncmp(cur,EXIT_KEYWORD,sizeof EXIT_KEYWORD-1)) has_exit = true;
            if (!strncmp(cur,"HE HAD TO SPLIT",15)) has_tasks = true;
            if (*cur == '\t' || (cur-line)%4) fail(2, "indent with four spaces per level");
            for (char *p=cur; (!has_lists || !has_asset_call || !has_timers || !has_queues || !has_workers || !has_deadlines || !has_toml || !has_codec || !has_chains || !has_sort || !has_numeric || !has_bits || !has_decimal || !has_graphemes || !has_case || !has_points || !has_text || !has_short_bytes || !has_from_ints || !has_character_slice || !has_table || !has_quote || !has_urls || !has_media || !has_cookies || !has_mail || !has_html || !has_regex || !has_fields || !has_raster || !has_ip || !has_sha256 || !has_hmac_sha256 || !has_equal_constant_time || !has_password || !has_bases || !has_priority || !has_zones || !has_random) && (p=strchr(p,'.'));) {
                if (!has_priority || !has_zones || !has_random || !has_numeric || !has_character_slice) {
                    const char *end = p;
                    while (end > cur && end[-1] == ' ') --end;
                    if (!has_character_slice && end-cur >= 6 && !memcmp(end-6,"string",6) &&
                        (end-cur == 6 || !word(end[-7]))) {
                        const char *name = p+1;
                        while (*name == ' ') ++name;
                        if (!strncmp(name,"slice",5)) has_character_slice = true;
                    }
                    if (!has_numeric && end-cur >= 5 && !memcmp(end-5,"float",5) &&
                        (end-cur == 5 || !word(end[-6]))) {
                        const char *name = p+1;
                        while (*name == ' ') ++name;
                        if (!strncmp(name,"parse",5)) has_numeric = true;
                    }
                    if (end-cur >= 8 && !memcmp(end-8,"priority",8) &&
                        (end-cur == 8 || !word(end[-9]))) has_priority = has_lists = true;
                    if (end-cur >= 6 && !memcmp(end-6,"random",6) &&
                        (end-cur == 6 || !word(end[-7]))) has_random = true;
                    if (end-cur >= 4 && !memcmp(end-4,"time",4) &&
                        (end-cur == 4 || !word(end[-5]))) {
                        has_clocks = true;
                        const char *name = p+1;
                        while (*name == ' ') ++name;
                        if (!strncmp(name,"parseLocal",10) || !strncmp(name,"offsetSeconds",13))
                            has_zones = true;
                    }
                }
                p++;
                while (*p == ' ') p++;
                if (!strncmp(p,"fill",4)) has_lists = true;
                if (!strncmp(p,"asset",5)) has_asset_call = true;
                if (!strncmp(p,"queue",5)) has_queues = has_lists = has_optional = true;
                if (!strncmp(p,"workers",7)) has_workers = has_tasks = has_lists = true;
                if (!strncmp(p,"wait",4)) has_timers = has_clocks = has_optional = true;
                if (!strncmp(p,"deadline",8)) has_deadlines = true;
                if (!has_bits && (!strncmp(p,"toBits",6) || !strncmp(p,"fromBits",8) ||
                    !strncmp(p,"onesCount",9) || !strncmp(p,"leadingZeros",12) ||
                    !strncmp(p,"trailingZeros",13) || !strncmp(p,"rotateLeft",10) ||
                    !strncmp(p,"wrapping",8) || !strncmp(p,"shiftLeft",9) || !strncmp(p,"shiftRight",10) ||
                    !strncmp(p,"bitAnd",6) || !strncmp(p,"bitOr",5) ||
                    !strncmp(p,"bitXor",6) || !strncmp(p,"bitNot",6))) has_bits = true;
                if (!has_numeric && numeric_call(p,false)) has_numeric = true;
                if (!has_decimal && numeric_call(p,true)) has_decimal = true;
                if (!strncmp(p,"passwordHash",12) || !strncmp(p,"passwordVerify",14))
                    has_password = has_optional = true;
                if (!strncmp(p,"equalConstantTime",17)) has_equal_constant_time = true;
                if (!strncmp(p,"hmacSha256",10)) has_hmac_sha256 = true;
                if (!strncmp(p,"sha256",6)) has_sha256 = true;
                if (!strncmp(p,"baseEncode",10) || !strncmp(p,"baseDecode",10))
                    has_lists = has_bases = true;
                if (!strncmp(p,"raster",6)) has_raster = has_optional = true;
                if (!strncmp(p,"parseIP",7) || !strncmp(p,"parseCIDR",9) ||
                    !strncmp(p,"formatIP",8) || !strncmp(p,"formatCIDR",10) || !strncmp(p,"ipContains",10))
                    has_ip = has_optional = true;
                if (!strncmp(p,"readScalar",10) ||
                    !strncmp(p,"readVarint",10) || !strncmp(p,"writeVarint",11) ||
                    !strncmp(p,"readBE",6) || !strncmp(p,"readLE",6) ||
                    !strncmp(p,"writeBE",7) || !strncmp(p,"writeLE",7))
                    has_fields = true;
                if (!strncmp(p,"html",4) && p[4+strspn(p+4," ")]=='(')
                    has_html = has_urls = has_lists = has_optional = true;
                if (!strncmp(p,"parseMediaType",14) || !strncmp(p,"formatMediaType",15))
                    has_media = has_lists = has_optional = true;
                if (!strncmp(p,"parseCookie",11) || !strncmp(p,"parseSetCookie",14))
                    has_cookies = has_lists = true;
                if (!strncmp(p,"parseAddressList",16) || !strncmp(p,"formatAddressList",17))
                    has_mail = has_lists = has_optional = true;
                if (!strncmp(p,"route",5) || !strncmp(p,"urlParse",8) || !strncmp(p,"urlResolve",10) ||
                    !strncmp(p,"formEncode",10) || !strncmp(p,"formDecode",10) ||
                    !strncmp(p,"queryEncode",11) || !strncmp(p,"queryDecode",11))
                    has_lists = has_urls = true;
                if ((!strncmp(p,"regex",5) && p[5+strspn(p+5," ")] == '(') ||
                    (!strncmp(p,"regexAll",8) && p[8+strspn(p+8," ")] == '('))
                    has_lists = has_regex = true;
                if (!strncmp(p,"tomlDecode",10) || !strncmp(p,"tomlIssue",9) || !strncmp(p,"tomlWrite",9))
                    has_toml = has_codec = has_optional = has_lists = has_maps = has_json = true;
                if (!strncmp(p,"jsonDecode",10) || !strncmp(p,"jsonIssue",9) || !strncmp(p,"jsonWrite",9))
                    has_codec = has_optional = has_lists = has_maps = has_json = true;
                if (!strncmp(p,"jsonParse",9) || !strncmp(p,"jsonEncode",10) || !strncmp(p,"jsonError",9))
                    has_lists = has_maps = has_json = true;
                if (!strncmp(p,"table",5) && p[5+strspn(p+5," ")] == '(')
                    has_table = has_points = has_lists = has_optional = true;
                if ((!strncmp(p,"lower",5) || !strncmp(p,"upper",5)) &&
                    p[5+strspn(p+5," ")] == '(') has_case = true;
                if (!strncmp(p,"quote",5) || !strncmp(p,"unquote",7)) has_quote = true;
                if (!strncmp(p,"slice",5) || !strncmp(p,"fromInt",7)) has_short_bytes = true;
                if (!strncmp(p,"fromInts",8) && p[8+strspn(p+8," ")] == '(')
                    has_lists = has_from_ints = true;
                if (!has_text) {
                    static const char *const names[] = {"join","trim","fields","cut","cutLast","split","search","searchFrom","searchLast","replace"};
                    for (size_t i=0; i<sizeof names/sizeof *names; ++i) {
                        size_t n = strlen(names[i]);
                        if (!strncmp(p,names[i],n) && p[n+strspn(p+n," ")] == '(')
                            has_lists = has_text = true;
                    }
                }
                if (!strncmp(p,"codePoints",10) && p[10+strspn(p+10," ")] == '(')
                    has_lists = has_points = true;
                if (!strncmp(p,"fromCodePoints",14) && p[14+strspn(p+14," ")] == '(')
                    has_lists = has_points = true;
                if (!strncmp(p,"graphemes",9) && p[9+strspn(p+9," ")] == '(')
                    has_lists = has_graphemes = true;
                bool sort = !strncmp(p,"sortby",6);
                if (sort) p += 6;
                else if (!strncmp(p,"lowerbound",10)) p += 10;
                else if (!strncmp(p,"filter",6)) p += 6;
                else if (!strncmp(p,"map",3)) p += 3;
                else if (!strncmp(p,"fold",4)) p += 4;
                else continue;
                while (*p == ' ') p++;
                if (*p == '(') {
                    has_chains = true;
                    if (sort) has_sort = true;
                }
            }
            if (strchr(cur,'[')) has_lists = true;
            if (strchr(cur,'{')) has_maps = has_optional = true;
            if (strchr(cur,'?')) has_optional = true;
            level = (int)(cur-line)/4;
            if (!level && take("I HAVE DETAILED FILES")) {
                if (discovering && cache_dir) cache_declaration();
                if (discovering) add_import();
                doc = false;
                continue;
            }
            if (discovering) {
                if (level && !inputs[input].declarations) fail(2,"unexpected top-level indentation");
                inputs[input].declarations = true;
            }
            if (!level && take("TURN IT ON")) {
                if (!doc) fail(3,"public declaration requires a preceding ## documentation comment");
                exported = true;
                if (!module) library = true;
                spaces();
                char *start = cur;
                if (!(take("LEARN IT WELL") || take("DO IT") || take("WHAT'S IN THIS") ||
                      take("WHAT THE HELL ARE YOU") || take("TRUST ME") || take(CONSTANT_KEYWORD)))
                    fail(3,"expected public function or type");
                cur = start;
            }
            if (discovering && cache_dir) cache_declaration();
            if (page) document_line();
            return;
        }
        cur = NULL;
        if (ferror(source)) { perror(path); exit(2); }
        if (input+1 == input_count ||
            (worker_module >= 0 && inputs[input+1].module != worker_module)) break;
        select_input(input+1);
        doc = false;
    }
    level = -1;
}

static void spaces(void) { while (*cur == ' ') cur++; }
static bool more(void) { spaces(); return *cur && *cur != '#'; }
static void end(void) {
    if (more()) fail(3, "unexpected text after statement");
    next_line();
}
static bool take(const char *s) {
    spaces();
    size_t n = strlen(s);
    if (strncmp(cur, s, n) || (word(s[n-1]) && word(cur[n]))) return false;
    cur += n;
    return true;
}
// Private editor stream. Byte offsets identify declarations in a checked snapshot.
static size_t caller_start;
static void binding_site(Span use, Span decl, bool call) {
    if (bindings && decl.line)
        printf("[%zu,%zu,%lld]\n",use.start,decl.start,call ? (long long)caller_start : -1LL);
}

// The migration tool consumes these events only after a full successful check.
static void declaration_site(const char *kind, int owner, const char *key, Span at) {
    if ((!name_sites && !bindings) || !strcmp(key,"_") || !strcmp(key,"self")) return;
    if (bindings) {
        printf("[%zu,\"%s\",\"%s\"]\n",at.start,kind,key);
        return;
    }
    printf("[\"%s\",%d,",kind,owner);
    quoted(stdout,filename(at.line));
    printf(",%d,%d,",local_line(at.line),at.column);
    quoted(stdout,key);
    puts("]");
}

static bool reserved_token(const char *key) {
    return !strcmp(key,"AFFIRMATIVE") || !strcmp(key,"NEGATIVE") || !strcmp(key,"REPEAT");
}

static void identifier(char *buf, bool nominal, bool host) {
    spaces();
    char *start = cur;
    while (word(*cur)) cur++;
    size_t n = (size_t)(cur-start);
    Span at = expression(start);
    if (!n || n > 63)
        diagnostic(4,at,none,"expected identifier of at most 63 bytes");
    memcpy(buf,start,n);
    buf[n] = 0;
    if (host) return;
    if (name_sites) {
        fputc('[',stdout);
        quoted(stdout,inputs[input].file);
        printf(",%zu,%d,%d,",at.start,local_line(at.line),at.column);
        quoted(stdout,buf);
        puts("]");
    }
    if (!legacy_names && screaming(buf)) {
        if (reserved_token(buf)) diagnostic(4,at,none,"reserved name");
        return;
    }
    if (strict_names) {
        char suggestion[128], msg[200];
        int j = 0;
        for (size_t i=0; i<n; i++) {
            if (i && isupper(buf[i]) && (islower(buf[i-1]) || isdigit(buf[i-1]) ||
                (isupper(buf[i-1]) && islower(buf[i+1])))) suggestion[j++] = '_';
            suggestion[j++] = (char)toupper(buf[i]);
        }
        suggestion[j] = 0;
        if (j <= 63 && screaming(suggestion) && !reserved_token(suggestion)) {
            snprintf(msg,sizeof msg,"expected SCREAMING_SNAKE_CASE, try %s",suggestion);
            diagnostic(4,at,none,msg);
        }
        diagnostic(4,at,none,"expected SCREAMING_SNAKE_CASE");
    }
    if (strchr(buf,'_') || !(nominal ? isupper(buf[0]) : islower(buf[0])))
        diagnostic(4,at,none,nominal ? "expected a PascalCase name" : "expected a lowerCamelCase name");
    const char *reserved[] = {"int","float","string","bool","bytes","void","self","in","for",NULL};
    for (int i=0; reserved[i]; i++)
        if (!strcmp(buf, reserved[i])) fail(4, "reserved name");
}

static void name(char *buf) { identifier(buf,false,false); }

typedef int Type;
// Optional T is encoded as -1-T. void? is reserved for untyped absence.
enum { INT, BOOL, STR, BYTES, FLOAT, VOID, RECORD, LIST = 1<<28, MAP_LIST = LIST+LIST/2,
       MAP = 1<<29, INT_MAP = MAP+LIST/4, SET = MAP+LIST, CALLBACK = 1<<30, ABSENT = -1-VOID };
// The map offset survives conversion to a list element. Bit 26 selects
// integer keys, leaving the low bits for scalar and nominal value types.
static Type map_key(Type t) { return t >= INT_MAP ? INT : STR; }
static Type map_value(Type t) { return t - (t >= INT_MAP ? INT_MAP : MAP); }
static const char *key_field(Type key) { return key == INT ? "number" : "text"; }
static Type list_type(Type item) { return item >= MAP ? MAP_LIST+(item-MAP) : LIST+item; }
static Type list_element(Type t) { return t >= MAP_LIST ? MAP+(t-MAP_LIST) : t-LIST; }
static bool buffer_type(Type t) { return t == STR || t == BYTES; }
static Type wrapped(Type t) { return -1-t; }
// Only immutable locals and their projections outlive statement cleanup.
enum { NO_OWNER, SCOPE_OWNER, INDEX_OWNER, PARAM_OWNER };
typedef struct { Type type; int id; bool known, local_handle; unsigned char owner; int append_item, assertion_guard, update_slot; int64_t value; Span at; int fact, proofs; } Value;
// A positive flow is a one-based witness index, shared by nested snapshots.
typedef int Flow;
enum { UNKNOWN = 0, PRESENT = -1, CLEAR = -2, CHECKED = -3,
       REPLACED = -4, NEW_PRESENT = -5, NO_PATH = -6, MAYBE_REPLACED = -7 };

static bool unchecked(Flow f) { return f == UNKNOWN || f == MAYBE_REPLACED; }
static bool replaced(Flow f) { return f == REPLACED || f == NEW_PRESENT || f == MAYBE_REPLACED; }
typedef struct { Span at; bool loop; } Witness;
typedef struct { char name[64]; Value v; Flow flow; bool mut, read, deadline, queue, borrowed, scope_borrow; int previous_optional, guard, error_origin; } Local;

static Witness *witnesses;
static int witness_count, witness_capacity;

static Flow save_witness(Span at, bool loop) {
    if (witness_count == witness_capacity)
        witnesses = grow(witnesses,&witness_capacity,sizeof *witnesses);
    witnesses[witness_count++] = (Witness){at,loop};
    return witness_count;
}

static Local *locals;

static void check_result(const Local *l, Span use, const char *msg) {
    if (!l->guard) return;
    const Local *error = &locals[l->guard-1];
    if (error->flow != CLEAR)
        report_at("error bound here",witnesses[error->error_origin-1].at,10,use,error->v.at,msg,NULL,NULL,NULL);
}

static int count, local_capacity;
static Index local_names;
// Intrusive stack of optional slots, stable across local table growth.
static int last_optional = -1, optional_count;

static void push_local(const char *s, Local l) {
    if (count == local_capacity) locals = grow(locals,&local_capacity,sizeof *locals);
    declaration_site("push",module,s,l.v.at);
    l.v.update_slot = 0;
    strcpy(l.name,s);
    if (l.v.type < 0) {
        l.previous_optional = last_optional;
        last_optional = count;
        optional_count++;
    }
    locals[count] = l;
    insert_name(&local_names,locals,sizeof *locals,count++);
}

static Local *pop_local(void) {
    Local *l = &locals[--count];
    if (name_sites) declaration_site("pop",inputs[origin(l->v.at.line)].module,l->name,l->v.at);
    if (l->v.type < 0) {
        last_optional = l->previous_optional;
        optional_count--;
    }
    local_names.heads[bucket(l->name,local_names.capacity)] = local_names.links[count];
    return l;
}

static Local *find(const char *s) {
    int i = resolve(&local_names,locals,sizeof *locals,s,&name_probes);
    return i < 0 ? NULL : &locals[i];
}
static const char *type_name(Type t);
static const char *ctype_name(Type t);
static _Noreturn void mismatch(int code, Value v, Type t, Span decl, const char *msg) {
    report(code,v.at,decl,msg,type_name(t),type_name(v.type),"Use a value of the expected type.");
}

static void expect(Value v, Type t) {
    if (v.type == t) return;
    char message[64];
    snprintf(message,sizeof message,"expected %s",type_name(t));
    mismatch(10,v,t,none,message);
}
static Value number(int64_t x, Type t) {
    Value v = {.type=t,.id=++temp,.known=true,.value=x};
    if (x == INT64_MIN) emit("int64_t v%d = INT64_MIN;\n", v.id);
    else emit("int64_t v%d = %" PRId64 "LL;\n", v.id, x);
    return v;
}
// An optional reference carries its one-based local slot. Direct comparisons
// reuse the signed slot to mark which branch proves presence.
static Value read_value(Value v) {
    if (v.type >= 0) return v;
    if (v.type == ABSENT) diagnostic(10,v.at,none,"NO CHANCE requires an optional type");
    Local *l = v.fact ? &locals[v.fact-1] : NULL;
    if (!l || (l->flow != PRESENT && l->flow != NEW_PRESENT)) {
        const char *msg = "check against NO CHANCE before reading an optional";
        if (l && l->flow > UNKNOWN) {
            Witness w = witnesses[l->flow-1];
            const char *label = w.loop ? "loop invalidated optional proof here"
                                                      : "reassignment invalidated optional proof here";
            report_at(label,none,10,v.at,w.at,msg,NULL,NULL,NULL);
        }
        diagnostic(10,v.at,l ? l->v.at : none,msg);
    }
    Value out = {.type=wrapped(v.type),.id=++temp,.at=v.at,.local_handle=v.local_handle};
    emit("%s v%d = v%d.value;\n",ctype_name(out.type),out.id,v.id);
    return out;
}

static Value convert_interface(Value v, Type t);
static Value contextual(Value v, Type t) {
    if (t >= 0) return convert_interface(read_value(v),t);
    if (v.type != ABSENT && v.type != wrapped(t)) return v;
    Value out = {.type=t,.id=++temp,.at=v.at,.local_handle=v.local_handle};
    if (v.type == ABSENT) emit("%s v%d = {0};\n",ctype_name(t),out.id);
    else emit("%s v%d = {1,v%d};\n",ctype_name(t),out.id,v.id);
    return out;
}

static void propagate_exit(void);
static void checked_helpers(void);

// Keep the private runner protocol intact. In programs, pass both coordinates
// by value so concurrent and nested calls never share a current location.
static uint64_t checked_site(Span at) {
    if (testing || benchmarking) return at.line;
    return ((uint64_t)at.column << 32) | (uint32_t)at.line;
}

static Value arithmetic(Value a, char op, Value b, const char *start) {
    a = read_value(a);
    b = read_value(b);
    if (a.type == FLOAT) {
        expect(b,FLOAT);
        if (op == '%') fail(10,"remainder requires int");
        Value v = {.type=FLOAT,.id=++temp};
        emit("double v%d = v%d %c v%d;\n",v.id,a.id,op,b.id);
        return v;
    }
    expect(a, INT);
    expect(b, INT);
    if ((op == '/' || op == '%') && b.known && !b.value) fail(12, "division by zero");
    if (a.known && b.known) {
        int64_t x;
        if (checked(op, a.value, b.value, &x)) fail(11, "integer overflow");
        return number(x, INT);
    }
    Value v = {.type=INT,.id=++temp};
    Span at = expression(start);
    if (testing || benchmarking) {
        emit("location(%d,%zu,%zu);\n",at.column,at.start,at.end);
    }
    emit("int64_t v%d = calc('%c',v%d,v%d,%" PRIu64 ");\n",v.id,op,a.id,b.id,checked_site(at));
    if (has_listener) propagate_exit();
    return v;
}

static bool asserting;
typedef struct { int lo, hi; } SliceBounds;
typedef struct { SliceBounds range; int text; size_t items; } IterationSource;
static Value parse_expr(int min, Type context, IterationSource *iteration, bool read_only);
static Value expected_expr(int min, Type context) { return parse_expr(min,context,NULL,false); }
static Value expr(int min) { return expected_expr(min,VOID); }
// Only the outer argument of a read-only operation may omit the field pin.
// Nested calls choose their own context, including updates inside a read.
static Value collection_argument(Type context, bool read_only) {
    return read_value(parse_expr(1,read_only ? VOID : context,NULL,read_only));
}
#include "records.h"
static size_t literal(char *dst) {
    size_t length = 0;
    while (*cur && *cur != '"') {
        if (*cur == '{' && !dst) return length;
        if (*cur == '{' || *cur == '}') fail(6, "unexpected string brace");
        unsigned char c = *cur++;
        if (c == '\\') {
            int decoded = literal_decode(*cur++);
            if (decoded < 0 || (!decoded && dst)) fail(6, "invalid string escape");
            c = (unsigned char)decoded;
        }
        length++;
        if (dst) *dst++ = (char)c;
        else emit("\\%03o", (unsigned)c);
    }
    if (!*cur) fail(6, "unterminated string");
    if (dst) { cur++; *dst = 0; }
    return length;
}

static const char *assignment_rhs;
static int assignment_id, assignment_reads;

// A field write starts in copying mode. Only the immediately following
// presence guard and first assignment can authorize destructive reuse.
typedef struct { int source, result; long flag; } FieldWrite;
static FieldWrite last_write, pending_update;

#include "arc.h"
#include "functions.h"

static const char *reuse_flag(int id, long *position) {
    static char flag[32];
    snprintf(flag,sizeof flag,"move%d",id);
    emit("int %s = ",flag);
    *position = ftell(output);
    emit("0;\n");
    return flag;
}

// Start in copying mode when an inner call takes the assignment target.
// The final result must descend from that call through first arguments only.
// A later reference to the target, including in interpolation, cancels reuse.
static const char *update_mode(Value a, Value result, const char *start) {
    if (a.update_slot) return "1";
    if (!output || !assignment_rhs || captures || a.id != assignment_id) return "0";
    if (start == assignment_rhs) return more() ? "0" : "1";
    pending_update = (FieldWrite){a.id,result.id,0};
    return reuse_flag(result.id,&pending_update.flag);
}

// Field reads borrow storage. Leave both the source record and the returned
// owner live through subsequent replacements and normal statement cleanup.
static const char *replacement_mode(Value a, Value result, const char *start) {
    if (field_update.input && a.id == field_update.input) {
        field_update.replacement = result.id;
        return reuse_flag(result.id,&field_update.flag);
    }
    return update_mode(a,result,start);
}

static void enable_reuse(long flag) {
    long resume = ftell(output);
    if (flag < 0 || resume < 0 || fseek(output,flag,SEEK_SET) ||
        fputc('1',output) == EOF || fseek(output,resume,SEEK_SET)) {
        perror("generated C");
        exit(2);
    }
}

// Save part ids across nested expressions. Every effect runs in a separate
// statement before the final array of borrowed byte pointers is assembled.
static Value string_expression(const char *start) {
    int *parts = NULL, count = 0, capacity = 0;
    while (true) {
        Value v;
        if (*cur != '{') {
            v = (Value){.type=STR,.id=++temp};
            emit("static String literal%d = {0,\"",v.id);
            size_t n = literal(NULL);
            emit("\",%zu}; String *v%d = &literal%d;\n",n,v.id,v.id);
            if (!count && *cur == '"') { cur++; return v; }
        } else {
            cur++;
            spaces();
            if (!*cur || *cur == '}' || (*cur == '"' && !cur[1]))
                fail(6,"expected interpolation expression");
            v = read_value(expr(1));
            if (!take("}")) fail(6,"expected '}' after interpolation");
            if (v.type != STR && v.type != BOOL && v.type != FLOAT && v.type != INT)
                diagnostic(10,v.at,none,"expected string, bool, float or int in interpolation");
        }
        int id = ++temp;
        if (v.type == STR) emit("Part part%d = view(v%d);\n",id,v.id);
        else if (v.type == BOOL)
            emit("Part part%d = text_part(v%d ? \"AFFIRMATIVE\" : \"NEGATIVE\");\n",id,v.id);
        else if (v.type == FLOAT)
            emit("char tmp%d[32]; Part part%d = float_part(tmp%d,v%d);\n",id,id,id,v.id);
        else
            emit("char tmp%d[21]; Part part%d = decimal(tmp%d,v%d);\n",id,id,id,v.id);
        if (count == capacity) parts = grow(parts,&capacity,sizeof *parts);
        parts[count++] = id;
        if (*cur == '"') { cur++; break; }
    }
    Value result = {.type=STR,.id=++temp};
    Span site = expression(start);
    emit("Part parts%d[] = {",result.id);
    for (int i=0; i<count; ++i) emit("part%d,",parts[i]);
    resize(parts,capacity,0,sizeof *parts);
    emit("}; String *v%d = build_string(parts%d,%d,%d,%d,%zu,%zu);\n",
         result.id,result.id,count,site.line,site.column,site.start,site.end);
    temporary(result);
    return result;
}

// All operands become temporaries before the generated runtime call.
enum { TIME_SCOPE = -100, RANDOM_SCOPE = -101, PRIORITY_SCOPE = -102 };
// Probe only the call shape on paths where a strict user identifier would
// otherwise fail. Actual operation lookup stays with the expression checker.
static bool qualified_builtin(char *start) {
    if (!strict_names || !islower((unsigned char)*start)) return false;
    char *save = cur;
    cur = start;
    bool scope = take("map") || take("list") || take("set") || take("string") ||
                 take("bytes") || take("int") || take("float") || take("time") ||
                 take("priority") || take("random");
    bool call = false;
    if (scope && take(".")) {
        spaces();
        char *member = cur;
        while (word(*cur)) cur++;
        call = islower((unsigned char)*member) && cur-member <= 63 && take("(");
    }
    cur = save;
    return call;
}

static _Noreturn void builtin_arity(const char *start, const char *message) {
    diagnostic(21,builtin_name(start),none,message);
}

static Value typed_codec(const char *start, bool toml, bool write, bool issue) {
    if (!take("(")) fail(4,"expected a built-in call");
    if (take(")")) builtin_arity(start,"missing built-in argument");
    Value arg = read_value(expr(1));
    Type type = arg.type;
    if (!write) {
        expect(arg,STR);
        if (!take(",")) builtin_arity(start,toml ? "expected a TOML target type" : "expected a JSON target type");
        type = parse_type(false);
    }
    if (toml && !toml_supported(type))
        fail(17,"expected a TOML record with string, int or bool fields");
    if (type < RECORD || !json_supported(type))
        fail(17,"expected a JSON record or enum without bytes or collections");
    if (!take(")")) builtin_arity(start,"expected ')' after built-in arguments");
    Span site = expression(start);
    Value v = {.type=wrapped(write || issue ? STR : type),.id=++temp};
    if (write) {
        emit("OptString v%d=%sWrite(%d,&v%d,%d,%d,%zu,%zu);\n",
             v.id,toml ? "toml" : "json",type,arg.id,site.line,site.column,site.start,site.end);
    } else {
        int value = issue ? ++temp : v.id;
        int error = issue ? v.id : ++temp;
        emit("%s v%d={0};\n",ctype_name(wrapped(type)),value);
        emit("OptString v%d=%sLoad(v%d,%d,&v%d.value,%d,%d,%zu,%zu);\n",
             error,toml ? "toml" : "json",arg.id,type,value,site.line,site.column,site.start,site.end);
        if (issue) emit("if(!v%d.present) element_arc(%d,&v%d.value,0);\n",error,type,value);
        else emit("if(v%d.present) arc(v%d.value,0); else v%d.present=1;\n",error,error,value);
    }
    temporary(v);
    return v;
}

static Function *byte_reader(void) {
    if (take("readScalar")) return &scalar_reader;
    if (take("readVarint")) return &varint_reader;
    return NULL;
}

static const char shift_error[] = "shift count must be in 0..63";

// Inspect checked arguments only. Parentheses are transparent, interpolation
// and every other expression keep their ordinary runtime calls.
static bool split_literal(Span at, unsigned char *bytes, size_t *length) {
    const char *p = line+(at.start-line_start), *end = p+(at.end-at.start);
    while (p < end && (*p == '(' || *p == ' ')) ++p;
    if (p == end || *p++ != '"') return false;
    size_t n = 0;
    while (p < end && *p != '"') {
        if (*p == '{') return false;
        unsigned char c = *p++;
        if (c == '\\') c = (unsigned char)literal_decode(*p++);
        if (bytes) bytes[n] = c;
        ++n;
    }
    if (p == end) return false;
    ++p;
    while (p < end && (*p == ')' || *p == ' ')) ++p;
    *length = n;
    return p == end;
}

static void split_field(const unsigned char *s, size_t lo, size_t hi) {
    emit("{0,\"");
    for (size_t i=lo; i<hi; ++i) emit("\\%03o",(unsigned)s[i]);
    emit("\",%zu},\n",hi-lo);
}

static size_t split_fields(const unsigned char *s, size_t n, const unsigned char *q, size_t m) {
    size_t count = 0;
    size_t lo = 0;
    if (!m) {
        while (lo < n) {
            size_t hi = lo+1;
            while (hi < n && (s[hi]&192) == 128) ++hi;
            split_field(s,lo,hi);
            ++count;
            lo = hi;
        }
    } else {
        // KMP failure links preserve linear matching on long, periodic inputs.
        size_t *prefix = resize(NULL,0,(int)m,sizeof *prefix);
        for (size_t i=1, j=0; i<m; ++i) {
            while (j && q[i] != q[j]) j = prefix[j-1];
            if (q[i] == q[j]) ++j;
            prefix[i] = j;
        }
        for (size_t i=0, j=0; i<n; ++i) {
            while (j && s[i] != q[j]) j = prefix[j-1];
            if (s[i] == q[j]) ++j;
            if (j != m) continue;
            split_field(s,lo,i+1-m);
            ++count;
            lo = i+1;
            j = 0;
        }
        resize(prefix,(int)m,0,sizeof *prefix);
        split_field(s,lo,n);
        ++count;
    }
    return count;
}

static bool constant_split(Value v, Value text, Value separator) {
    size_t width = text.at.end-text.at.start;
    size_t total = width + (separator.at.end-separator.at.start);
    // Scratch is bounded by the logical line. If it cannot fit, use the
    // runtime path without changing which programs the compiler accepts.
    if (total > STORAGE_BYTES-used_bytes) return false;
    unsigned char *s = resize(NULL,0,(int)total,1), *q = s+width;
    size_t n, m;
    if (!split_literal(text.at,s,&n) || !split_literal(separator.at,q,&m) ||
        m > (STORAGE_BYTES-used_bytes)/sizeof(size_t)) {
        resize(s,(int)total,0,1);
        return false;
    }
    emit("(void)v%d; (void)v%d;\n",text.id,separator.id);
    if (n || m) {
        emit("static String fields%d[] = {\n",v.id);
        size_t count = split_fields(s,n,q,m);
        emit("};\nstatic String *const items%d[] = {\n",v.id);
        for (size_t i=0; i<count; ++i) emit("&fields%d[%zu],\n",v.id,i);
        emit("};\nstatic Storage store%d = {0,%zu,%zu,sizeof items%d[0],%d,0,0,(unsigned char *)items%d};\n",
             v.id,count,count,v.id,STR,v.id);
        emit("List v%d = {&store%d,%zu};\n",v.id,v.id,count);
    } else emit("List v%d = {0};\n",v.id);
    resize(s,(int)total,0,1);
    temporary(v);
    return true;
}

static Value builtin(Type scope, char *start, IterationSource *iteration) {
    typedef struct {
        Type scope;
        const char *name, *runtime;
        Type result, args[5];
        int arity;
        bool checked, allocates;
    } Builtin;
    static const Builtin calls[] = {
        {PRIORITY_SCOPE,"new","priority_new",LIST+INT,{INT},1,false,false},
        {PRIORITY_SCOPE,"length","priority_length",INT,{LIST+INT},1,false,false},
        {PRIORITY_SCOPE,"push","priority_push",LIST+INT,{LIST+INT,INT,INT},3,false,false},
        {PRIORITY_SCOPE,"pop","priority_pop",LIST+INT,{LIST+INT},1,false,false},
        {PRIORITY_SCOPE,"peek","priority_peek",-1-INT,{LIST+INT},1,false,false},
        {RANDOM_SCOPE,"at","random_at",INT,{INT,INT},2,false,false},
        {RANDOM_SCOPE,"entropy","random_entropy",-1-INT,{0},0,false,false},
        {TIME_SCOPE,"wall","wall_ms",-1-INT,{0},0,false,false},
        {TIME_SCOPE,"monotonic","monotonic_ms",-1-INT,{0},0,false,false},
        {TIME_SCOPE,"elapsed","elapsed_ms",-1-INT,{INT,INT},2,false,false},
        {TIME_SCOPE,"parseLocal","parse_local",-1-INT,{STR,STR},2,false,false},
        {TIME_SCOPE,"offsetSeconds","offset_seconds",-1-INT,{INT,STR},2,false,false},
        {TIME_SCOPE,"parseDuration","parse_duration",-1-INT,{STR},1,false,false},
        {TIME_SCOPE,"formatDuration","format_duration",STR,{INT},1,false,true},
        {TIME_SCOPE,"parse","parse_time",-1-INT,{STR},1,false,false},
        {TIME_SCOPE,"format","format_time",-1-STR,{INT},1,false,true},
        {STR,"jsonParse","jsonParse",LIST+STR,{STR},1,false,true},
        {STR,"jsonEncode","jsonEncode",-1-STR,{LIST+STR},1,false,true},
        {STR,"jsonError","jsonError",-1-STR,{STR},1,false,true},
        {STR,"hasPrefix","has_prefix",BOOL,{STR,STR},2,false,false},
        {STR,"hasSuffix","has_suffix",BOOL,{STR,STR},2,false,false},
        {STR,"concat","concat",STR,{STR,STR},2,false,true},
        {STR,"html","html_render",-1-STR,{STR,LIST+STR,LIST+INT},3,false,true},
        {STR,"route","url_route",LIST+STR,{STR,LIST+STR},2,false,true},
        {STR,"urlParse","url_parse",LIST+STR,{STR},1,false,true},
        {STR,"urlResolve","url_resolve",-1-STR,{STR,STR},2,false,true},
        {STR,"parseCookie","cookie_request",LIST+STR,{STR},1,false,true},
        {STR,"parseSetCookie","cookie_response",LIST+STR,{STR},1,false,true},
        {STR,"parseAddressList","mail_parse",LIST+STR,{STR},1,false,true},
        {STR,"formatAddressList","mail_format",-1-STR,{LIST+STR},1,false,true},
        {STR,"parseMediaType","media_parse",LIST+STR,{STR},1,false,true},
        {STR,"formatMediaType","media_format",-1-STR,{LIST+STR},1,false,true},
        {STR,"formDecode","form_decode",LIST+STR,{STR},1,false,true},
        {STR,"formEncode","form_encode",-1-STR,{LIST+STR},1,false,true},
        {STR,"table","text_table",-1-STR,{LIST+STR,LIST+INT,INT,INT},4,false,true},
        {STR,"lower","text_lower",STR,{STR},1,false,true},
        {STR,"upper","text_upper",STR,{STR},1,false,true},
        {STR,"quote","quote_string",STR,{STR},1,false,true},
        {STR,"unquote","unquote_string",-1-STR,{STR},1,false,true},
        {STR,"queryEncode","query_encode",STR,{STR},1,false,true},
        {STR,"queryDecode","query_decode",-1-STR,{STR},1,false,true},
        {STR,"regexAll","text_regex_all",LIST+INT,{STR,STR,INT},3,false,false},
        {STR,"regex","text_regex",LIST+INT,{STR,STR},2,false,false},
        {STR,"search","text_search",-1-INT,{STR,STR},2,false,false},
        {STR,"fields","text_fields",LIST+STR,{STR},1,false,true},
        {STR,"cut","text_cut",LIST+STR,{STR,STR},2,false,true},
        {STR,"cutLast","text_cut_last",LIST+STR,{STR,STR},2,false,true},
        {STR,"slice","character_slice",STR,{STR,INT,INT},3,true,true},
        {STR,"split","text_split",LIST+STR,{STR,STR},2,false,true},
        {STR,"replace","text_replace",STR,{STR,STR,STR},3,false,true},
        {STR,"trim","text_trim",STR,{STR},1,false,true},
        {STR,"join","text_join",STR,{LIST+STR,STR},2,false,true},
        {STR,"codePoints","code_points",LIST+INT,{STR},1,false,false},
        {STR,"fromCodePoints","from_code_points",-1-STR,{LIST+INT},1,false,true},
        {STR,"graphemes","graphemes",LIST+STR,{STR},1,false,true},
        {STR,"length","codepoints",INT,{STR},1,false,false},
        {STR,"decode","decode",-1-STR,{BYTES},1,false,false},
        {STR,"fromInt","from_int",STR,{INT},1,false,true},
        {FLOAT,"parse","parse_float",-1-FLOAT,{STR},1,false,false},
        {FLOAT,"fromInt","to_float",FLOAT,{INT},1,false,false},
        {FLOAT,"toBits","float_to_bits",INT,{FLOAT},1,false,false},
        {FLOAT,"fromBits","float_from_bits",FLOAT,{INT},1,false,false},
        {INT,"fromFloat","to_int",-1-INT,{FLOAT},1,false,false},
        {FLOAT,"fromIntExact","exact_float",-1-FLOAT,{INT},1,false,false},
        {INT,"fromFloatExact","exact_int",-1-INT,{FLOAT},1,false,false},
        {FLOAT,"abs","fabs",FLOAT,{FLOAT},1,false,false},
        {FLOAT,"floor","floor",FLOAT,{FLOAT},1,false,false},
        {FLOAT,"ceil","ceil",FLOAT,{FLOAT},1,false,false},
        {FLOAT,"round","round",FLOAT,{FLOAT},1,false,false},
        {FLOAT,"trunc","trunc",FLOAT,{FLOAT},1,false,false},
        {FLOAT,"sqrt","checked_sqrt",-1-FLOAT,{FLOAT},1,false,false},
        {FLOAT,"log","checked_log",-1-FLOAT,{FLOAT},1,false,false},
        {FLOAT,"exp","checked_exp",-1-FLOAT,{FLOAT},1,false,false},
        {FLOAT,"sin","checked_sin",-1-FLOAT,{FLOAT},1,false,false},
        {FLOAT,"cos","checked_cos",-1-FLOAT,{FLOAT},1,false,false},
        {FLOAT,"hypot","checked_hypot",-1-FLOAT,{FLOAT,FLOAT},2,false,false},
        {FLOAT,"atan2","checked_atan2",-1-FLOAT,{FLOAT,FLOAT},2,false,false},
        {FLOAT,"asin","checked_asin",-1-FLOAT,{FLOAT},1,false,false},
        {FLOAT,"acos","checked_acos",-1-FLOAT,{FLOAT},1,false,false},
        {FLOAT,"atan","checked_atan",-1-FLOAT,{FLOAT},1,false,false},
        {FLOAT,"tan","checked_tan",-1-FLOAT,{FLOAT},1,false,false},
        {FLOAT,"pow","checked_pow",-1-FLOAT,{FLOAT,FLOAT},2,false,false},
        {FLOAT,"cbrt","checked_cbrt",-1-FLOAT,{FLOAT},1,false,false},
        {STR,"fromFloatShortest","from_float_shortest",STR,{FLOAT},1,false,true},
        {STR,"fromFloat","from_float",STR,{FLOAT},1,false,true},
        {INT,"onesCount","ones_count",INT,{INT},1,false,false},
        {INT,"leadingZeros","leading_zeros",INT,{INT},1,false,false},
        {INT,"trailingZeros","trailing_zeros",INT,{INT},1,false,false},
        {INT,"bitAnd","bit_and",INT,{INT,INT},2,false,false},
        {INT,"bitOr","bit_or",INT,{INT,INT},2,false,false},
        {INT,"bitXor","bit_xor",INT,{INT,INT},2,false,false},
        {INT,"bitNot","bit_not",INT,{INT},1,false,false},
        {INT,"wrappingAdd","wrapping_add",INT,{INT,INT},2,false,false},
        {INT,"wrappingSub","wrapping_sub",INT,{INT,INT},2,false,false},
        {INT,"wrappingMul","wrapping_mul",INT,{INT,INT},2,false,false},
        {INT,"shiftLeft","shift_left",INT,{INT,INT},2,true,false},
        {INT,"shiftRight","shift_right",INT,{INT,INT},2,true,false},
        {INT,"rotateLeft","rotate_left",INT,{INT,INT},2,false,false},
        {INT,"parseBase","parse_base",-1-INT,{STR,INT},2,false,false},
        {STR,"fromIntBase","from_int_base",-1-STR,{INT,INT},2,false,true},
        {INT,"parseDecimal","parse_decimal",-1-INT,{STR,INT},2,false,false},
        {INT,"rescaleExact","rescale_exact",-1-INT,{INT,INT,INT},3,false,false},
        {INT,"roundDecimal","round_decimal",-1-INT,{INT,INT,INT},3,false,false},
        {INT,"parse","parse_int",-1-INT,{STR},1,false,false},
        {BYTES,"asset","embedded_asset",-1-BYTES,{STR},1,false,false},
        {BYTES,"encode","encode",BYTES,{STR},1,false,false},
        {BYTES,"length","byte_length",INT,{BYTES},1,false,false},
        {BYTES,"hasPrefix","has_prefix",BOOL,{BYTES,BYTES},2,false,false},
        {BYTES,"hasSuffix","has_suffix",BOOL,{BYTES,BYTES},2,false,false},
        {BYTES,"search","byte_search",-1-INT,{BYTES,BYTES},2,false,false},
        {BYTES,"searchFrom","byte_search_from",-1-INT,{BYTES,BYTES,INT},3,false,false},
        {BYTES,"searchLast","byte_search_last",-1-INT,{BYTES,BYTES},2,false,false},
        {BYTES,"split","byte_split",LIST+BYTES,{BYTES,BYTES},2,false,true},
        {BYTES,"concat","concat",BYTES,{BYTES,BYTES},2,false,true},
        {BYTES,"fromInt","octet",BYTES,{INT},1,true,true},
        {BYTES,"fromInts","from_ints",BYTES,{LIST+INT},1,true,true},
        {BYTES,"sha256","bytes_sha256",BYTES,{BYTES},1,false,true},
        {BYTES,"passwordHash","password_hash",-1-BYTES,{BYTES,INT},2,false,true},
        {BYTES,"passwordVerify","password_verify",-1-BOOL,{BYTES,BYTES},2,false,false},
        {BYTES,"equalConstantTime","bytes_equal_constant_time",BOOL,{BYTES,BYTES},2,false,false},
        {BYTES,"hmacSha256","bytes_hmac_sha256",BYTES,{BYTES,BYTES},2,false,true},
        {BYTES,"baseEncode","base_encode",-1-STR,{BYTES,STR},2,false,true},
        {BYTES,"baseDecode","base_decode",-1-BYTES,{STR,STR},2,false,true},
        {BYTES,"baseEncodeChunks","base_encode_chunks",-1-STR,{LIST+BYTES,STR},2,false,true},
        {BYTES,"baseDecodeChunks","base_decode_chunks",-1-BYTES,{LIST+STR,STR},2,false,true},
        {BYTES,"raster","raster",-1-BYTES,{BYTES,INT,INT,INT},4,false,true},
        {BYTES,"rasterWidth","raster_width",-1-INT,{BYTES},1,false,false},
        {BYTES,"rasterHeight","raster_height",-1-INT,{BYTES},1,false,false},
        {BYTES,"rasterRow","raster_row",-1-BYTES,{BYTES,INT},2,false,true},
        {BYTES,"rasterOver","raster_over",-1-BYTES,{BYTES,BYTES,INT,INT},4,false,true},
        {BYTES,"rasterCrop","raster_crop",-1-BYTES,{BYTES,INT,INT,INT,INT},5,false,true},
        {BYTES,"parseIP","parse_ip",-1-BYTES,{STR},1,false,true},
        {BYTES,"parseCIDR","parse_cidr",-1-BYTES,{STR},1,false,true},
        {STR,"formatIP","format_ip",-1-STR,{BYTES},1,false,true},
        {STR,"formatCIDR","format_cidr",-1-STR,{BYTES},1,false,true},
        {BYTES,"ipContains","ip_contains",-1-BOOL,{BYTES,BYTES},2,false,false},
        {BYTES,"writeVarint","write_varint",BYTES,{INT},1,false,true},
        {BYTES,"readBE","read_be",-1-INT,{BYTES,INT,INT},3,false,false},
        {BYTES,"readLE","read_le",-1-INT,{BYTES,INT,INT},3,false,false},
        {BYTES,"writeBE","write_be",-1-BYTES,{BYTES,INT,INT,INT},4,false,true},
        {BYTES,"writeLE","write_le",-1-BYTES,{BYTES,INT,INT,INT},4,false,true},
        {BYTES,"at","at_byte",INT,{BYTES,INT},2,true,false},
        {BYTES,"slice","slice",BYTES,{BYTES,INT,INT},3,true,true}
    };
    if (!take(".")) fail(4,"expected a built-in operation");
    if (scope == BYTES) {
        Function *f = byte_reader();
        if (f) {
            if (!take("(")) fail(21,"expected '(' after bytes reader");
            return invoke(f,"bytes",start,false,0,(Value){0});
        }
    }
    if (scope == STR && take("jsonDecode")) return typed_codec(start,false,false,false);
    if (scope == STR && take("tomlDecode")) return typed_codec(start,true,false,false);
    if (scope == STR && take("jsonIssue")) return typed_codec(start,false,false,true);
    if (scope == STR && take("tomlIssue")) return typed_codec(start,true,false,true);
    if (scope == STR && take("jsonWrite")) return typed_codec(start,false,true,false);
    if (scope == STR && take("tomlWrite")) return typed_codec(start,true,true,false);
    const Builtin *op = NULL;
    for (size_t i=0; i<sizeof calls/sizeof *calls; ++i)
        if (calls[i].scope == scope && take(calls[i].name)) { op = &calls[i]; break; }
    if (!op && qualified_builtin(start)) unknown_builtin(builtin_name(start));
    if (!op || !take("(")) fail(4,"expected a built-in call");
    if (((scope == TIME_SCOPE || scope == RANDOM_SCOPE) && !op->arity) ||
        (scope == BYTES && !strcmp(op->name,"passwordHash"))) {
        require_effect((int)(start-line)+1);
        if (current) current->uses_io = true;
    }
    Value args[5];
    for (int i=0; i<op->arity; ++i) {
        if ((i && !take(",")) || take(")")) builtin_arity(start,"missing built-in argument");
        args[i] = read_value(expected_expr(1,op->args[i] >= LIST ? op->args[i] : VOID));
        expect(args[i],op->args[i]);
    }
    if (!take(")")) builtin_arity(start,"expected ')' after built-in arguments");
    if (scope == INT && op->checked && args[1].known && (uint64_t)args[1].value >= 64)
        diagnostic(11,args[1].at,none,shift_error);
    Value v = {.type=op->result,.id=++temp};
    Span site = expression(start);
    // Only the outer call ending a loop header can omit the list.
    if (iteration && scope == STR && !more() &&
        (!strcmp(op->name,"codePoints") ||
         (!strcmp(op->name,"split") && empty_literal(args[1].at)))) {
        iteration->text = args[0].id;
        if (op->arity == 2) emit("(void)v%d;\n",args[1].id);
        return v;
    }
    // Only sites that can repeat justify permanent storage.
    if (output && (current || repeat_depth) && scope == STR &&
        !strcmp(op->name,"split") && constant_split(v,args[0],args[1]))
        return v;
    if (vetting && scope == STR && !strcmp(op->name,"concat") &&
        (empty_literal(args[0].at) || empty_literal(args[1].at)))
        advise(site,"V003: concatenating an empty string, use the other operand");
    if (op->checked && (testing || benchmarking))
        emit("location(%d,%zu,%zu);\n",site.column,site.start,site.end);
    const char *runtime = op->runtime;
    if (scope == BYTES && !strcmp(op->name,"concat") &&
        start == assignment_rhs && args[0].id == assignment_id && !more())
        runtime = "append_bytes";
    bool heap_update = scope == PRIORITY_SCOPE && op->args[0] == LIST+INT && v.type == LIST+INT;
    const char *replace = heap_update ? replacement_mode(args[0],v,start) : NULL;
    emit("%s%sv%d = %s(",ctype_name(v.type),buffer_type(v.type) ? "" : " ",v.id,runtime);
    for (int i=0; i<op->arity; ++i) emit("%sv%d",i ? "," : "",args[i].id);
    if (scope == BYTES && (!strcmp(op->name,"writeBE") || !strcmp(op->name,"writeLE"))) {
        emit(",");
        if (output && !captures)
            last_write = (FieldWrite){args[0].id,v.id,ftell(output)};
        emit("0");
    }
    if (heap_update) emit(",%s",replace);
    if (op->checked) emit(",%" PRIu64,checked_site(site));
    if (op->allocates) emit(",%d,%d,%zu,%zu",site.line,site.column,site.start,site.end);
    emit(");\n");
    if (has_listener && op->checked) propagate_exit();
    if (heap_update) update_owner(args[0],&v);
    else temporary(v);
    return v;
}

#include "set_expr.h"
#include "map_expr.h"

static int64_t integer_literal(bool minus) {
    errno = 0;
    uint64_t n = strtoull(cur, &cur, 10);
    if (errno || n > (uint64_t)INT64_MAX + minus) fail(11, "integer literal out of range");
    if (n > INT64_MAX) return INT64_MIN;
    return minus ? -(int64_t)n : (int64_t)n;
}

static double float_literal(bool minus, char *dot) {
    char *end = dot + 1 + strspn(dot+1,"0123456789");
    if (end == dot+1) fail(5,"expected digits after decimal point");
    double x = strtod(cur,&cur);
    if (cur != end) fail(5,"expected decimal float without exponent");
    if (!isfinite(x)) fail(11,"float literal out of range");
    return minus ? -x : x;
}

#include "list_expr.h"

static bool task_prefix(void) {
    bool matched = take("task") && !imported(module,"task") && !find("task") && take(".");
    if (matched && current) current->nested = true;
    return matched;
}

static Local *queue_handle(void) {
    if (!take("(")) fail(5,"expected '(' before queue handle");
    spaces();
    char key[64], *start = cur;
    reference_name(key);
    Local *l = find(key);
    Span at = span(start,strlen(key));
    if (!l) diagnostic(7,at,none,"unknown queue handle");
    binding_site(at,l->v.at,false);
    if (!l->queue) diagnostic(10,at,l->v.at,"expected a queue handle");
    if (!take(")")) fail(5,"expected ')' after queue handle");
    l->read = true;
    return l;
}

static int deadline_handle(void) {
    char key[64];
    spaces();
    char *start = cur;
    reference_name(key);
    Local *l = find(key);
    Span at = span(start,strlen(key));
    if (!l) diagnostic(7,at,none,"unknown cancellation handle");
    binding_site(at,l->v.at,false);
    if (!l->deadline) diagnostic(10,at,l->v.at,"expected a cancellation handle");
    l->read = true;
    return l->v.id;
}

static Value atom(Type context, IterationSource *iteration) {
    if (!evaluating && take("{")) return map_literal(context);
    if (!evaluating && take("[")) return list_literal(context,iteration);
    if (take("(")) {
        Value v = expected_expr(1,context);
        if (!take(")")) fail(5, "missing closing parenthesis");
        return v;
    }
    if (!evaluating && take("NO CHANCE")) return (Value){.type=ABSENT};
    if (take("AFFIRMATIVE")) return number(1, BOOL);
    if (take("NEGATIVE")) return number(0, BOOL);
    if (take("!")) {
        Value v = read_value(expr(6));
        expect(v, BOOL);
        int id = ++temp;
        emit("int64_t v%d = !v%d;\n", id, v.id);
        return (Value){.type=BOOL,.id=id,.known=v.known,.value=!v.value,.fact=-v.fact,.proofs=-v.proofs};
    }
    char *prefix = cur;
    bool minus = take("-");
    spaces();
    if (isdigit((unsigned char)*cur)) {
        char *dot = cur + strspn(cur,"0123456789");
        if (*dot == '.' && dot[1] != '.') {
            if (evaluating) fail(10,"expected an int or bool constant");
            double x = float_literal(minus,dot);
            Value v = {.type=FLOAT,.id=++temp};
            emit("double v%d = %a;\n",v.id,x);
            return v;
        }
        return number(integer_literal(minus),INT);
    }
    if (minus) {
        Value a = read_value(expr(6));
        if (a.type == FLOAT) {
            Value v = {.type=FLOAT,.id=++temp};
            emit("double v%d = -v%d;\n",v.id,a.id);
            return v;
        }
        return arithmetic(number(0, INT), '-', a, prefix);
    }
    if (evaluating) return constant_reference();
    if (take("\"")) return string_expression(prefix);
    if (take("set") && take(".") && !imported(module,"set")) {
        static const char *ops[] = {"length","add","delete","contains","union","intersection","difference"};
        for (int i=SET_LENGTH; i<=SET_DIFFERENCE; i++) {
            if (!take(ops[i])) continue;
            if (take("(")) return set_builtin(context,i,prefix);
            if (!find("set")) fail(21,"expected '(' after set operation");
            break; // Permit field access on a legacy local named set.
        }
    }
    cur = prefix;
    if (take("map") && take(".")) {
        bool put = take("put");
        bool del = !put && take("delete");
        if ((put || del || take("length")) && take("(")) return map_builtin(context,put,del,prefix);
    }
    cur = prefix;
    if (take("list") && take(".")) {
        // A field of a local named list remains valid without a call.
        char *member = cur;
        if ((take("length") || take("append") || (take("put") && !list_method("put")) ||
             (take("concat") && !list_method("concat")) || (take("fill") && !list_method("fill"))) && take("(")) {
            cur = member;
            return list_builtin(context,prefix);
        }
    }
    cur = prefix;
    if ((has_timers || has_queues || has_workers || has_deadlines) && task_prefix()) {
        if (take("receive")) {
            Local *q = queue_handle();
            Value v = {.type=wrapped(q->v.type),.id=++temp};
            emit("%s v%d={0}; v%d.present=queueReceive(&q%d,&v%d.value);\n",
                 ctype_name(v.type),v.id,v.id,q->v.id,v.id);
            return v;
        }
        if (take("workers")) return bounded_workers();
        if (take("wait")) {
            require_effect((int)(prefix-line)+1);
            if (current) current->uses_io = true;
            if (!take("(")) fail(3,"expected '(' before timer arguments");
            int handle = deadline_handle();
            if (!take(",")) fail(3,"expected a delay after the cancellation handle");
            Value delay = read_value(expr(1));
            expect(delay,INT);
            if (!take(")")) fail(5,"missing closing parenthesis");
            emit("OptBool v%d = taskWait(taskSnapshot(&d%d),v%d);\n",++temp,handle,delay.id);
            return (Value){.type=wrapped(BOOL),.id=temp};
        }
        if (!has_deadlines || !take("snapshot") || !take("(")) fail(3,"expected task.snapshot(handle)");
        int handle = deadline_handle();
        if (!take(")")) fail(5,"missing closing parenthesis");
        emit("int64_t v%d = taskSnapshot(&d%d);\n",++temp,handle);
        return (Value){.type=INT,.id=temp};
    }
    cur = prefix;
    if (take("priority") && !imported(module,"priority") && !find("priority")) {
        spaces();
        if (*cur == '.') return builtin(PRIORITY_SCOPE,prefix,NULL);
    }
    cur = prefix;
    if (take("random") && !imported(module,"random") && !find("random")) {
        spaces();
        if (*cur == '.') return builtin(RANDOM_SCOPE,prefix,NULL);
    }
    cur = prefix;
    if (take("time") && !imported(module,"time") && !find("time")) {
        spaces();
        if (*cur == '.') return builtin(TIME_SCOPE,prefix,NULL);
    }
    cur = prefix;
    if (take("string")) return builtin(STR,prefix,iteration);
    if (take("bytes")) return builtin(BYTES,prefix,NULL);
    if (take("float")) return builtin(FLOAT,prefix,NULL);
    if (take("int")) return builtin(INT,prefix,NULL);
    if (qualified_builtin(prefix)) unknown_builtin(builtin_name(prefix));
    if (declared_type()) {
        char *save = cur;
        Type t = record_type();
        if (interface_type(t)) return qualified(t,false);
        cur = save;
        return construct();
    }
    char *start = cur;
    char s[64];
    if (current && current->contract && take("self")) strcpy(s,"self");
    else reference_name(s);
    if (imported(module,s)) return module_call(s,start,false,0,NULL);
    if (take("(")) return call(s,start,false,0);
    Constant *c = constant_in(module,s);
    if (c) return read_constant(c,span(start,strlen(s)),false);
    Local *l = find(s);
    if (!l) l = capture(captures,s,span(start,strlen(s)));
    if (!l) diagnostic(7,span(start,strlen(s)),none, "unknown local");
    binding_site(span(start,strlen(s)),l->v.at,false);
    if (l->queue) diagnostic(10,span(start,strlen(s)),l->v.at,"use task.receive to read a queue");
    if (l->deadline) diagnostic(10,span(start,strlen(s)),l->v.at,"use task.snapshot to read a cancellation handle");
    if (l->v.type >= CALLBACK && context != VOID && context < CALLBACK) fail(10,"expected a scalar value");
    check_result(l,span(start,strlen(s)),"check that the error is NO CHANCE before reading a result");
    l->read = true;
    Value v = l->v;
    v.owner = l->mut ? NO_OWNER : l->borrowed ? PARAM_OWNER : SCOPE_OWNER;
    if (assignment_rhs && l->v.id == assignment_id) assignment_reads++;
    if (l->v.id == field_update.target) field_update.reads++;
    if (l->v.id == pending_update.source) pending_update = (FieldWrite){0};
    v.assertion_guard = v.proofs = 0;
    v.fact = v.type < 0 ? (int)(l-locals)+1 : 0;
    return v;
}

// Only the original error can establish success. Rechecking a replacement
// may prove its own presence but cannot unlock the other results.
static void prove(int fact) {
    if (!fact) return;
    Local *l = &locals[abs(fact)-1];
    if (replaced(l->flow))
        l->flow = fact > 0 ? NEW_PRESENT : REPLACED;
    else if (fact > 0) l->flow = PRESENT;
    else if (l->error_origin) l->flow = CLEAR;
}

// A positive list head applies on true, a negative one on false.
// Keep ordinary presence separate from direct checks of guarded errors.
typedef struct { int slot, previous; Flow saved; } Proof;
static Proof *proofs;
static int proof_count, proof_capacity;

static int assume_present(int head, int slot) {
    if (slot <= 0 || locals[slot-1].error_origin || locals[slot-1].flow == PRESENT) return head;
    if (proof_count == proof_capacity)
        proofs = grow(proofs,&proof_capacity,sizeof *proofs);
    proofs[proof_count++] = (Proof){slot,head,locals[slot-1].flow};
    locals[slot-1].flow = PRESENT;
    return proof_count;
}

static int extend_proofs(int head, Value v, bool truth) {
    head = assume_present(head,truth ? v.fact : -v.fact);
    for (int n=truth ? v.proofs : -v.proofs; n>0; n=proofs[n-1].previous)
        head = assume_present(head,proofs[n-1].slot);
    return head;
}

static void prove_path(Value v, bool truth) {
    prove(truth ? v.fact : -v.fact);
    for (int n=truth ? v.proofs : -v.proofs; n>0; n=proofs[n-1].previous)
        prove(proofs[n-1].slot);
}

// Keep the prefix active until the end of a flat chain. Each later operand
// runs only after every earlier one was true for && or false for ||.
static Value logical_chain(Value a, const char *op, int precedence) {
    bool conjunction = *op == '&';
    a = read_value(a);
    expect(a,BOOL);
    int head = extend_proofs(0,a,conjunction);
    do {
        int id = ++temp;
        emit("int64_t v%d = v%d; if (%sv%d) {\n",id,a.id,conjunction ? "" : "!",id);
        int proof = conjunction ? a.fact : -a.fact;
        if (conjunction && a.assertion_guard) proof = -a.assertion_guard;
        Flow saved = proof ? locals[abs(proof)-1].flow : UNKNOWN;
        prove(proof);
        int base = owner_count;
        Value b = read_value(expr(precedence+1));
        if (proof) locals[abs(proof)-1].flow = saved;
        expect(b,BOOL);
        head = extend_proofs(head,b,conjunction);
        drop_temporaries(base);
        emit("v%d = v%d; }\n",id,b.id);
        bool result = conjunction ? a.value && b.value : a.value || b.value;
        int guard = asserting && conjunction && proof < 0 && locals[-proof-1].error_origin ? -proof : 0;
        a = (Value){.type=BOOL,.id=id,.known=evaluating,.value=result,.assertion_guard=guard};
    } while (take(op));
    for (int n=head; n; n=proofs[n-1].previous)
        locals[proofs[n-1].slot-1].flow = proofs[n-1].saved;
    a.proofs = conjunction ? head : -head;
    return a;
}

static Value parse_expr(int min, Type context, IterationSource *iteration, bool read_only) {
    if (++depth > MAX_EXPR_DEPTH) fail(8, "expression nesting exceeds bootstrap limit");
    spaces();
    char *start = cur;
    Value a = atom(context,iteration);
    while (!evaluating) {
        if (take("[")) { a = subscript(a,start,iteration ? &iteration->range : NULL); continue; }
        if (cur[0] != '.' || cur[1] == '.') break;
        cur++;
        a.at = span(start,(size_t)(cur-start-1));
        a = read_value(a);
        spaces();
        char *member = cur, s[64];
        if (a.type >= LIST && a.type < MAP) {
            a = list_chain(a);
            continue;
        }
        name(s);
        if (take("(")) {
            a = method_call(0,a,member,s,false);
            continue;
        }
        a = read_field(a,s,member);
        // Sharing an outer container does not increment its fields' counts.
        // Immediate collection reads finish before the enclosing owner is dropped.
        // Keep the pin for updates so children cannot see a sole owner.
        Type field = a.type < 0 ? wrapped(a.type) : a.type;
        if (has_tasks && field >= LIST && field < CALLBACK) {
            if (*cur == '[' || (read_only && (*cur == ')' || *cur == ','))) continue;
            ownership(a,true);
            temporary(a);
        }
    }
    bool compared = false;
    static const char *ops[] = {"||","&&","==","!=","<=",">=","<",">","+","-","*","/","%",NULL};
    static const int prec[] = {1,2,3,3,3,3,3,3,4,4,5,5,5};
    for (;;) {
        a.at = expression(start);
        spaces();
        int i=0;
        while (ops[i] && strncmp(cur,ops[i],strlen(ops[i]))) i++;
        if (!ops[i] || prec[i] < min) break;
        const char *op = ops[i];
        cur += strlen(op);
        if (prec[i] < 3) {
            a = logical_chain(a,op,prec[i]);
        } else if (prec[i] == 3) {
            if (compared) fail(10,"comparisons cannot chain");
            compared = true;
            Value b = expr(4);
            if (a.type == ABSENT || b.type == ABSENT) {
                Value ref = a.type == ABSENT ? b : a;
                if (i > 3 || ref.type >= 0 || ref.type == ABSENT)
                    diagnostic(10,ref.at,none,"compare NO CHANCE with an optional using == or !=");
                int id = ++temp;
                emit("int64_t v%d = %sv%d.present;\n",id,i == 2 ? "!" : "",ref.id);
                a = (Value){.type=BOOL,.id=id,.fact=i == 2 ? -ref.fact : ref.fact};
                continue;
            }
            a = read_value(a);
            b = read_value(b);
            if (i > 3 && a.type != INT && a.type != FLOAT && a.type != STR) mismatch(10,a,INT,none,"incompatible comparison");
            if (!comparable(a.type)) fail(10,"incompatible comparison");
            if (a.type != b.type) mismatch(10,b,a.type,none,"incompatible comparison");
            int id = ++temp;
            if (a.type >= RECORD) {
                char left[16], right[16];
                snprintf(left,sizeof left,"v%d",a.id);
                snprintf(right,sizeof right,"v%d",b.id);
                declare_equality(a.type,module);
                emit("int64_t v%d = %s",id,*op == '!' ? "!" : "");
                emit_equal(a.type,module,left,right);
                emit(";\n");
            } else if (i > 3 && a.type == STR)
                emit("int64_t v%d = string_order(v%d,v%d) %s 0;\n",id,a.id,b.id,op);
            else if (buffer_type(a.type)) emit("int64_t v%d = %ssame(v%d,v%d);\n",id,*op == '!' ? "!" : "",a.id,b.id);
            else emit("int64_t v%d = v%d %s v%d;\n",id,a.id,op,b.id);
            if (evaluating) {
                int64_t x = a.value, y = b.value;
                bool result = i == 2 ? x == y : i == 3 ? x != y : i == 4 ? x <= y :
                              i == 5 ? x >= y : i == 6 ? x < y : x > y;
                a = number(result,BOOL);
            } else a = (Value){.type=BOOL,.id=id};
        } else {
            Value b = expr(prec[i]+1);
            a = arithmetic(a,*op,b,start);
        }
    }
    depth--;
    return a;
}

static void check_name(const char *s, Span decl) {
    check_constant_name(module,s,decl);
    int type = type_index(module,s);
    if (type >= 0) diagnostic(9,decl,records[type].decl,"local shadows type");
    if (imported(module,s)) diagnostic(9,decl,none,"local shadows import");
    Local *prior = find(s);
    Function *fn = lookup(s);
    if (prior || fn) diagnostic(9,decl,prior ? prior->v.at : fn->decl,"duplicate or shadowed name");
}

static Parameter target(void) {
    spaces();
    char *start = cur;
    Parameter t = {.type=VOID};
    if (take("_")) strcpy(t.name,"_");
    else name(t.name);
    t.decl = expression(start);
    if (t.name[0] != '_' && take(":")) t.type = parse_type(false);
    return t;
}

static void bind_results(bool mut, Parameter *targets, int n, Function *f, Value bundle, Span site) {
    Type last = wrapped(f->results[n-1]);
    bool fallible = last >= RECORD && records[last-RECORD].enumeration;
    int base = count;
    for (int i=0; i<n; i++) {
        Parameter t = targets[i];
        bool error = fallible && i == n-1;
        if (t.name[0] == '_') {
            if (managed(f->results[i])) {
                Value unused = {.type=f->results[i],.id=++temp};
                emit("%s v%d = v%d.r%d;\n",ctype_name(unused.type),unused.id,bundle.id,i);
                ownership(unused,false);
            }
            if (error && count != base)
                report_at(NULL,site,20,t.decl,none,
                          "cannot discard the error while retaining results",NULL,NULL,NULL);
            continue;
        }
        check_name(t.name,t.decl);
        Value v = {.type=f->results[i],.id=++temp,.at=t.decl,
                   .local_handle=vetting && !i && f->opens_handle};
        if (t.type != VOID && t.type != v.type) mismatch(10,v,t.type,f->decl,"result type does not match target");
        emit("%s v%d = v%d.r%d;\n",ctype_name(v.type),v.id,bundle.id,i);
        if (error) for (int j=base; j<count; j++) locals[j].guard = count+1;
        push_local(t.name,(Local){.v=v,.mut=mut,.error_origin=error ? save_witness(site,false) : 0});
    }
    if (count == base) emit("(void)v%d;\n",bundle.id);
}

static void check_builtin_use(char *start, bool statement) {
    if (!qualified_builtin(start)) return;
    atom(VOID,NULL);
    single_result(builtin_name(start),statement);
}

static void destructure(bool mut, Parameter first) {
    int capacity = 0, n = 1;
    Parameter *targets = grow(NULL,&capacity,sizeof *targets);
    targets[0] = first;
    do {
        if (n == capacity) targets = grow(targets,&capacity,sizeof *targets);
        targets[n++] = target();
    } while (take(","));
    if (!take("=")) fail(3,"binding needs an initializer");
    spaces();
    char *start = cur;
    Function *f;
    Value bundle;
    if (take("bytes") && take(".") && (f = byte_reader())) {
        if (!take("(")) fail(21,"expected '(' after bytes reader");
        bundle = invoke(f,"bytes",start,false,n,(Value){0});
    } else {
        cur = start;
        check_builtin_use(start,false);
        char s[64];
        reference_name(s);
        if (imported(module,s)) bundle = module_call(s,start,false,n,&f);
        else {
            if (!take("(")) fail(21,"expected a multi-result call");
            f = callable(s);
            bundle = call(s,start,false,n);
        }
    }
    bind_results(mut,targets,n,f,bundle,expression(start));
    resize(targets,capacity,0,sizeof *targets);
}

static void binding(bool mut, FieldWrite *pending_write) {
    Parameter t = target();
    if (take(",")) { destructure(mut,t); return; }
    if (!take("=")) fail(3,"binding needs an initializer");
    if (t.name[0] == '_') {
        if (mut) fail(4,"expected a lowerCamelCase name");
        vet_close = 0;
        Value v = expr(1);
        if (vet_close && v.id == vet_close)
            advise(v.at,"V001: discarded ioClose result, check for close errors");
        if (v.type == ABSENT) read_value(v);
        emit("(void)v%d;\n",v.id);
        return;
    }
    const char *s = t.name;
    Span decl = t.decl;
    check_name(s,decl);
    char *init = cur;
    if ((has_queues || has_deadlines) && task_prefix()) {
        if (take("queue")) {
            if (mut || t.type != VOID) fail(10,"use an untyped STAY HERE for a queue");
            if (!take("(")) fail(5,"expected '(' after task.queue");
            Value xs = read_value(expr(1));
            if (xs.type < LIST || xs.type >= MAP || managed(list_element(xs.type)))
                diagnostic(10,xs.at,none,"expected a list of unmanaged items");
            if (!take(",")) fail(21,"expected queue capacity after list");
            Value capacity = read_value(expr(1));
            expect(capacity,INT);
            if (!capacity.known || capacity.value < 1 || capacity.value > 1024)
                diagnostic(10,capacity.at,none,"expected constant queue capacity from 1 to 1024");
            if (!take(")")) fail(5,"missing closing parenthesis");
            int id = ++temp;
            emit("TaskQueue q%d={0}; queueOpen(&q%d,v%d,v%d);\n",id,id,xs.id,capacity.id);
            push_local(s,(Local){.v={.type=list_element(xs.type),.id=id,.at=decl},.queue=true});
            return;
        }
        bool child = take("child");
        if (child || take("deadline")) {
            if (mut || t.type != VOID) fail(10,"use an untyped STAY HERE for a cancellation handle");
            if (!take("(")) fail(3,"expected '(' before deadline arguments");
            int parent = child ? deadline_handle() : 0;
            if (child && !take(",")) fail(3,"expected a deadline after the parent handle");
            Value at = read_value(expr(1));
            expect(at,INT);
            if (!take(")")) fail(5,"missing closing parenthesis");
            int id = ++temp;
            emit("Deadline d%d = {v%d,",id,at.id);
            if (child) emit("&d%d",parent);
            else emit("NULL");
            emit("};\n");
            push_local(s,(Local){.v={.type=INT,.id=id,.at=decl},.deadline=true});
            return;
        }
    }
    cur = init;
    last_write = (FieldWrite){0};
    Type annotation = t.type;
    Value v = expected_expr(1,annotation);
    if (mut && v.type >= CALLBACK) fail(10,"callbacks require immutable bindings");
    if (annotation != VOID) v = contextual(v,annotation);
    else if (v.type == ABSENT) read_value(v);
    if (annotation != VOID && v.type != annotation) mismatch(10,v,annotation,decl,"initializer does not match type");
    int id = ++temp;
    emit("%s v%d = v%d;\n",ctype_name(v.type),id,v.id);
    if (last_write.result == v.id && v.type == -1-BYTES) {
        *pending_write = last_write;
        pending_write->result = id;
    }
    v.id = id;
    bool borrow = !mut && v.owner == INDEX_OWNER && (buffer_type(v.type) || borrow_record(v.type,true));
    if (!borrow) ownership(v,true);
    if (mut) v.known = false;
    v.at = decl;
    push_local(s,(Local){.v=v,.mut=mut,.scope_borrow=borrow});
}

typedef struct {
    bool mut;
    Function *fn;
    Parameter *targets;
    int capacity, id;
    Span site;
} Child;

static void task_scope(int indent) {
    enum { LIMIT = 32 };
    Child children[LIMIT] = {0};
    int n = 0;
    end();
    if (level != indent) fail(2,"expected task bindings");
    // Stage arguments on the parent in source order. No target is installed yet.
    while (level == indent) {
        if (n == LIMIT) fail(8,"at most 32 tasks per scope");
        Child *c = &children[n++];
        c->mut = take("LIQUID METAL");
        if (!c->mut && !take("STAY HERE")) fail(3,"expected a task binding");
        int size = 0;
        do {
            if (size == c->capacity) c->targets = grow(c->targets,&c->capacity,sizeof(Parameter));
            c->targets[size++] = target();
        } while (take(","));
        if (!take("=")) fail(3,"binding needs an initializer");
        spaces();
        char *start = cur, key[64];
        reference_name(key);
        Function *f = c->fn = lookup(key);
        if (!f || !take("(")) fail(7,"expected a direct local function call");
        binding_site(span(start,strlen(key)),f->decl,true);
        if (f->effect) fail(18,"task function must be pure");
        if (!task_safe(f)) fail(10,"tasks require data arguments and unmanaged results");
        if (size != (f->result_count ? f->result_count : 1)) fail(21,"bind one target per task result");
        if (!f->result_count && c->mut && c->targets[0].name[0] == '_')
            diagnostic(4,c->targets[0].decl,none,"a mutable single-result binding requires a name");
        int *args = call_arguments(f,span(start,strlen(key)),(Value){0});
        c->site = expression(start);
        c->id = ++temp;
        emit("Task t%d; Frame%d frame%d;\n",temp,f->id,temp);
        for (int i=0; i<f->arity; i++) emit("frame%d.a%d=v%d;\n",temp,i,args[i]);
        resize(args,f->arity,0,sizeof(int));
        // Frames borrow arguments, including projections from temporary owners.
        end();
    }
    for (int i=0; i<n; i++) {
        Child *c = &children[i];
        emit("launchTask(&t%d,worker%d,&frame%d,\"call\",%d);\n",c->id,c->fn->id,c->id,n);
    }
    for (int i=0; i<n; i++) emit("joinTask(&t%d);\n",children[i].id);
    if (has_listener) propagate_exit();
    drop_temporaries(0);
    for (int i=0; i<n; i++) {
        Child *c = &children[i];
        Function *f = c->fn;
        Parameter t = c->targets[0];
        Value v = {.id=c->id,.type=f->result,.at=c->site};
        if (f->result_count) {
            emit("Results%d v%d=frame%d.result;\n",f->id,v.id,v.id);
            bind_results(c->mut,c->targets,f->result_count,f,v,c->site);
        } else if (t.name[0] != '_') {
            check_name(t.name,t.decl);
            emit("%s v%d=frame%d.result;\n",ctype_name(v.type),v.id,v.id);
            if (t.type != VOID) v = contextual(v,t.type);
            if (t.type != VOID && t.type != v.type) mismatch(10,v,t.type,t.decl,"initializer does not match type");
            v.at = t.decl;
            push_local(t.name,(Local){.v=v,.mut=c->mut});
        }
        resize(c->targets,c->capacity,0,sizeof(Parameter));
    }
}

static void require_checked(Local *l) {
    if (l->error_origin && unchecked(l->flow))
        report_at(NULL,witnesses[l->error_origin-1].at,20,l->v.at,none,
                  "unchecked error. Test against NO CHANCE or return it",NULL,NULL,NULL);
}

typedef struct { int target, result, item; Type type; } Push;

static void assign(Push *push) {
    char *start = cur;
    if (has_queues && task_prefix() && take("close")) {
        emit("queueClose(&q%d);\n",queue_handle()->v.id);
        return;
    }
    cur = start;
    check_builtin_use(start,true);
    char s[64];
    if (current && current->contract && take("self")) strcpy(s,"self");
    else reference_name(s);
    Local *l = find(s);
    if (imported(module,s)) { module_call(s,start,true,0,NULL); return; }
    if (take("(")) { call(s,start,true,0); return; }
    Constant *c = constant_in(module,s);
    if (c) read_constant(c,span(start,strlen(s)),true);
    if (!l) diagnostic(7,span(start,strlen(s)),none,"unknown assignment target");
    binding_site(span(start,strlen(s)),l->v.at,false);
    if (l->queue) diagnostic(10,span(start,strlen(s)),l->v.at,"use task.receive to read a queue");
    if (take(".")) {
        spaces();
        char *member = cur;
        name(s);
        if (take("(")) {
            check_result(l,expression(start),"unchecked result");
            l->read = true;
            Value v = l->v;
            v.fact = (int)(l-locals)+1;
            method_call(0,read_value(v),member,s,true);
            return;
        }
        fail(13,"record fields are immutable");
    }
    if (!l->mut) diagnostic(13,span(start,strlen(s)),l->v.at,"immutable binding, declare with LIQUID METAL to reassign");
    spaces();
    char op = 0;
    if (*cur && strchr("+-*/",*cur)) op = *cur++;
    if (*cur != '=' || cur[1] == '=') fail(3,"expected assignment");
    cur++;
    spaces();
    assignment_rhs = cur;
    assignment_id = l->v.id;
    assignment_reads = 0;
    if (output && !captures && !has_tasks && l->v.type >= RECORD && l->v.type < LIST)
        field_update = (RecordUpdate){.target=assignment_id};
    Value v = expected_expr(1,l->v.type);
    assignment_rhs = NULL;
    if (field_update.record && field_update.record == v.id && !op && !more())
        enable_reuse(field_update.flag);
    field_update = (RecordUpdate){0};
    if (pending_update.result && pending_update.result == v.id && !op && !more()) enable_reuse(pending_update.flag);
    pending_update = (FieldWrite){0};
    if (op) {
        check_result(l,span(start,strlen(s)),"unchecked result");
        l->read = true;
        Value lhs = l->v;
        if (lhs.type < 0) lhs.fact = (int)(l-locals)+1;
        lhs.at = span(start,strlen(s));
        v = arithmetic(lhs,op,v,start);
    }
    v = contextual(v,l->v.type);
    require_checked(l);
    if (l->error_origin) l->flow = REPLACED;
    else if (l->flow == PRESENT) l->flow = save_witness(span(start,strlen(s)),false);
    if (v.type != l->v.type) mismatch(10,v,l->v.type,l->v.at,"assignment changes type");
    if (v.append_item) {
        *push = (Push){l->v.id,v.id,v.append_item,list_element(v.type)};
        return;
    }
    ownership(v,true);
    ownership(l->v,false);
    l->v.local_handle = v.local_handle;
    emit("v%d = v%d;\n",l->v.id,v.id);
}

static void leave_scope(int start) {
    while (count > start) {
        Local *l = pop_local();
        require_checked(l);
        if (!l->read) diagnostic(14,l->v.at,none,"unused local");
    }
}

static void pattern(Value subject, Field *f, int index) {
    bool args = take("(");
    if (args && !f->arity) fail(24,"unit variant takes no parentheses");
    if (!args && f->arity) fail(24,"wrong binding count");
    for (int i=0; i<f->arity; i++) {
        if ((i && !take(",")) || take(")")) fail(24,"wrong binding count");
        if (take("_")) continue;
        char s[64], *start = cur;
        name(s);
        Value v = {.type=f->payload[i],.id=++temp,.at=expression(start)};
        check_name(s,v.at);
        if (take(":")) {
            Type annotation = parse_type(false);
            if (annotation != v.type) mismatch(10,v,annotation,f->decl,"payload type mismatch");
        }
        emit("%s v%d = v%d.data.a%d.p%d;\n",ctype_name(v.type),v.id,subject.id,index,i);
        // The immutable subject or its snapshot protects every arm payload.
        push_local(s,(Local){.v=v,.scope_borrow=true});
    }
    if (args && !take(")")) fail(24,"wrong binding count or missing ')'");
}

// A handle can escape if any continuing path carries it. Keep these vet-only
// snapshots separate from the optional proofs, which must hold on every path.
typedef struct { bool entry, joined; } HandleFact;
typedef struct { HandleFact *slots; int size; } Handles;

static Handles fork_handles(void) {
    if (!vetting || !has_streams) return (Handles){0};
    Handles h = {resize(NULL,0,count,sizeof(HandleFact)),count};
    for (int i=0; i<count; i++) h.slots[i].entry = locals[i].v.local_handle;
    return h;
}

static void merge_handles(Handles h) {
    for (int i=0; i<h.size; i++) h.slots[i].joined |= locals[i].v.local_handle;
}

static void join_handles(Handles h, bool include_entry) {
    for (int i=0; i<h.size; i++)
        locals[i].v.local_handle = h.slots[i].joined || (include_entry && h.slots[i].entry);
    if (h.slots) resize(h.slots,h.size,0,sizeof *h.slots);
}

typedef struct {
    int base, label;
    Handles handles;
    int first_row, index, snapshot;
    size_t items;
} Loop;

static void check_exit(int base) {
    for (int i=last_optional; i>=base; i=locals[i].previous_optional)
        require_checked(&locals[i]);
}

static bool suite(int indent, Loop *loop_exit);

// Each branch starts from the same entry facts. Intersect only paths
// reaching the join. Store positions, since a nested binding may grow locals.
typedef struct { Flow entry, joined; } Fact;

typedef struct { Fact *optional; Handles handles; } Branch;

static Branch fork_facts(void) {
    Fact *facts = resize(NULL,0,optional_count,sizeof *facts);
    int n = 0;
    for (int i=last_optional; i>=0; i=locals[i].previous_optional)
        facts[n++] = (Fact){locals[i].flow,NO_PATH};
    return (Branch){facts,fork_handles()};
}

static void finish_path(Branch branch, bool stopped) {
    Fact *facts = branch.optional;
    if (!stopped) merge_handles(branch.handles);
    for (int i=0; i<branch.handles.size; i++)
        locals[i].v.local_handle = branch.handles.slots[i].entry;
    int n = 0;
    for (int i=last_optional; i>=0; i=locals[i].previous_optional) {
        // Keep the first continuing witness, preferring a concrete loss over unknown.
        Flow path = locals[i].flow;
        Flow *joined = &facts[n].joined;
        if (!stopped && *joined != path) {
            if (*joined == NO_PATH) *joined = path;
            else if (locals[i].error_origin) {
                // Any unchecked path keeps the obligation. Any replacement
                // breaks the link to the original success values.
                bool pending = unchecked(path) || unchecked(*joined);
                if (replaced(path) || replaced(*joined))
                    *joined = pending ? MAYBE_REPLACED : REPLACED;
                else *joined = pending ? UNKNOWN : CHECKED;
            } else if (path != PRESENT && *joined <= UNKNOWN) *joined = path;
        }
        locals[i].flow = facts[n++].entry;
    }
}

static void join_facts(Branch branch) {
    Fact *facts = branch.optional;
    join_handles(branch.handles,false);
    int n = 0;
    for (int i=last_optional; i>=0; i=locals[i].previous_optional)
        locals[i].flow = facts[n++].joined;
    resize(facts,optional_count,0,sizeof *facts);
}

static void finish_loop(Branch facts, bool may_skip) {
    finish_path(facts,true);
    join_handles(facts.handles,may_skip);
    resize(facts.optional,optional_count,0,sizeof *facts.optional);
}

static void forget_mutable(Span loop) {
    Flow loss = UNKNOWN;
    for (int i=last_optional; i>=0; i=locals[i].previous_optional) {
        if (locals[i].mut && locals[i].error_origin) {
            require_checked(&locals[i]);
            locals[i].flow = REPLACED;
        } else if (locals[i].mut && locals[i].flow == PRESENT) {
            if (!loss) loss = save_witness(loop,true);
            locals[i].flow = loss;
        }
    }
}

#include "coverage.h"

static bool match(int indent, Loop *loop_exit) {
    Value subject = read_value(expr(1));
    if (subject.type < RECORD || subject.type >= LIST || !records[subject.type-RECORD].enumeration)
        diagnostic(10,subject.at,none,"expected an enum");
    Record *r = &records[subject.type-RECORD];
    // Plain programs can match the final Timeout tag without gaining a
    // constructor. Only the actual variants below are required for coverage.
    bool optional_timeout = subject.type == io_error && !timeout_enabled();
    int slots = r->size + optional_timeout;
    Span *seen = resize(NULL,0,slots,sizeof *seen);
    end();
    if (level != indent) fail(2,"expected an indented match arm");
    bool stopped = true;
    Branch facts = fork_facts();
    match_dispatches++;
    // Mutable and temporary subjects need a snapshot through every arm.
    int subject_base = count;
    if (managed(subject.type) && !subject.owner) {
        int id = ++temp;
        emit("%s v%d = v%d;\n",ctype_name(subject.type),id,subject.id);
        subject.id = id;
        ownership(subject,true);
        push_local("_",(Local){.v=subject,.read=true});
    }
    drop_temporaries(0);
    emit("switch (v%d.tag) {\n",subject.id);
    bool named = false;
    while (level == indent) {
        char key[64], *start = cur;
        Span arm;
        int base = count;
        bool fallback = take("I GUESS NOT");
        if (fallback) {
            arm = expression(start);
            if (!named) diagnostic(24,arm,none,"expected a named arm before fallback");
            // Group only real remaining tags. Preserve the abort for impossible tags.
            bool remaining = false;
            for (int i=0; i<r->size; i++) {
                if (seen[i].line) continue;
                remaining = true;
                seen[i] = arm;
                emit("case %d:\n",i);
            }
            if (!remaining) diagnostic(24,arm,none,"redundant fallback");
            emit("{\n");
        } else {
            nominal_name(key,subject.type == io_error);
            arm = expression(start);
            int index = field_index(r,key);
            if (optional_timeout && !strcmp(key,"Timeout")) index = r->size;
            if (index < 0) diagnostic(24,arm,r->decl,"unknown variant in match");
            Field *variant = index == r->size ? &(Field){0} : &r->fields[index];
            if (seen[index].line) diagnostic(9,arm,seen[index],"duplicate match arm");
            binding_site(arm,variant->decl,false);
            seen[index] = arm;
            named = true;
            emit("case %d: {\n",index);
            pattern(subject,variant,index);
        }
        match_branches++;
        cover_point(arm,ARM);
        end();
        bool exits = suite(indent+1,loop_exit);
        if (fallback && level == indent) diagnostic(24,arm,none,"fallback must be last");
        if (!exits) {
            stopped = false;
            drop_locals(base);
            emit("break;\n");
        }
        leave_scope(base);
        finish_path(facts,exits);
        emit("}\n");
    }
    for (int i=0; i<r->size; i++)
        if (!seen[i].line) diagnostic(24,subject.at,r->fields[i].decl,"missing match arm");
    join_facts(facts);
    resize(seen,slots,0,sizeof *seen);
    emit("default: abort();\n}\n");
    if (!stopped) drop_locals(subject_base);
    leave_scope(subject_base);
    return stopped;
}

// Look ahead without consuming the first name of a boolean condition.
static bool iteration_header(void) {
    char *p = cur;
    if (!isalpha((unsigned char)*p) && *p != '_') return false;
    while (word(*p)) p++;
    p += strspn(p," ");
    return *p == ',' || (!strncmp(p,"in",2) && !word(p[2]));
}

static void iteration_binding(Parameter p, Value v, bool owned) {
    check_name(p.name,p.decl);
    v.at = p.decl;
    // The hidden collection snapshot survives source reassignment.
    bool borrow = borrow_record(v.type,true);
    if (!borrow && !owned) ownership(v,true);
    push_local(p.name,(Local){.v=v,.scope_borrow=borrow});
}

static void iteration(int indent, Span at, Handles handles) {
    Parameter first = target(), item = first;
    bool pair = take(",");
    if (pair) item = target();
    if (first.type != VOID || item.type != VOID || !take("in"))
        fail(3,"expected one or two loop targets followed by in");
    IterationSource source = {0};
    Value input = read_value(parse_expr(1,VOID,&source,false));
    SliceBounds range = source.range;
    if (input.type < LIST || input.type >= CALLBACK) diagnostic(10,input.at,none,"iteration requires a list, map or set");
    int base = count;
    Value snapshot = {.type=source.text ? STR : input.type,.id=++temp};
    if (!source.items)
        emit("%s v%d = v%d;\n",ctype_name(snapshot.type),snapshot.id,source.text ? source.text : input.id);
    int offset = 0;
    if (range.lo) {
        // Capture both bounds before the body can reassign either local.
        offset = ++temp;
        emit("int64_t v%d = v%d; v%d.length = v%d - v%d;\n",
             offset,range.lo,snapshot.id,range.hi,offset);
    }
    if (!source.items) ownership(snapshot,true);
    push_local("_",(Local){.v=snapshot,.read=true,.scope_borrow=source.items != 0});
    drop_temporaries(0);
    Loop exits = {.base=count,.handles=handles};
    Value index = {.type=INT,.id=++temp};
    if (source.text || input.type >= MAP) emit("size_t cursor%d=0;\n",snapshot.id);
    bool covered = coverage && output && current;
    bool bounded = !source.text && input.type < MAP;
    if (bounded) emit("int filling%d = 0; (void)filling%d;\n",index.id,index.id);
    emit("for (int64_t v%d=0; ",index.id);
    if (covered) emit("covBranch(%d,",cover_pair(at));
    if (source.text) emit("cursor%d<v%d->length",snapshot.id,snapshot.id);
    else if (source.items) emit("v%d<%zu",index.id,source.items);
    else emit("v%d<v%d.length",index.id,snapshot.id);
    emit("%s; ++v%d) {\n",covered ? ")" : "",index.id);
    int slot = index.id;
    if (input.type >= MAP) {
        slot = ++temp;
        emit("size_t v%d = map_row(v%d.store,&cursor%d);\n",slot,snapshot.id,snapshot.id);
    }
    if (pair && first.name[0] != '_') {
        Value key = index;
        if (input.type >= MAP && input.type < SET) {
            key = (Value){.type=map_key(input.type),.id=++temp};
            emit("%s v%d = v%d.store->keys[v%d].%s;\n",
                 ctype_name(key.type),key.id,snapshot.id,slot,key_field(key.type));
        }
        iteration_binding(first,key,false);
    }
    if (source.text) {
        // Advance before the body, even for discarded items and GO ON.
        int id = snapshot.id;
        bool named = item.name[0] != '_';
        Value ch = {.type=list_element(input.type),.id=++temp};
        if (ch.type == INT) {
            if (named) emit("int64_t v%d = ",ch.id);
            emit("next_scalar((const unsigned char *)v%d->bytes,&cursor%d);\n",id,id);
        } else {
            if (named) emit("size_t start%d = cursor%d;\n",id,id);
            emit("cursor%d = text_next(v%d,cursor%d);\n",id,id,id);
            if (named)
                emit("String *v%d = slice(v%d,start%d,cursor%d,%d,%d,%d,%zu,%zu);\n",
                     ch.id,id,id,id,input.at.line,input.at.line,input.at.column,input.at.start,input.at.end);
        }
        if (named) iteration_binding(item,ch,true);
    } else if (source.items) {
        if (item.name[0] != '_') {
            Value v = {.type=list_element(input.type),.id=++temp};
            emit("%s v%d = items%d[v%d];\n",ctype_name(v.type),v.id,input.id,index.id);
            iteration_binding(item,v,false);
        }
    } else if (item.name[0] != '_') {
        if (offset) {
            slot = ++temp;
            emit("int64_t v%d = v%d + v%d;\n",slot,offset,index.id);
        }
        iteration_binding(item,list_item(snapshot,slot),false);
    }
    end();
    if (bounded) {
        exits.first_row = row;
        exits.index = index.id;
        exits.snapshot = snapshot.id;
        exits.items = source.items;
    }
    repeat_depth++;
    if (!suite(indent+1,&exits)) {
        merge_handles(handles);
        drop_locals(exits.base);
    }
    repeat_depth--;
    leave_scope(exits.base);
    emit("}\n");
    if (exits.label) emit("exit%d: ;\n",exits.label);
    drop_locals(base);
    leave_scope(base);
}

enum { EXPLICIT_TRAP = 6, SHIFT_RANGE = 7, CHARACTER_RANGE = 8 };

// Leave legacy function calls, assignments and qualified names to assign().
static bool trap_statement(void) {
    char *start = cur;
    if (!take("trap") || !take("(") || lookup("trap") || find("trap") || imported(module,"trap")) {
        cur = start;
        return false;
    }
    Span at = span(start,4);
    if (take(")")) fail(21,"trap requires one argument");
    Value message = read_value(expr(1));
    expect(message,STR);
    if (!take(")")) fail(21,"expected ')' after trap message");
    check_exit(0);
    handler_trap();
    emit("flockfile(stderr);\n");
    if (testing || benchmarking) {
        emit("fprintf(stderr,\"%d %d %zu %zu %d\\n\");\n",at.line,at.column,at.start,at.end,EXPLICIT_TRAP);
    } else {
        // Preserve identical generated C when the project moves.
        const char *file = filename(at.line);
        const char *slash = strrchr(file,'/');
        if (module) file += strlen(modules[0].directory)+1;
        else if (slash) file = slash+1;
        emit("fputs(\"%s",module ? "./" : "");
        for (const unsigned char *p=(const unsigned char *)file; *p; p++)
            emit("\\%03o",(unsigned)*p);
        emit(":%d:%d: trap: \",stderr);\n",local_line(at.line),at.column);
    }
    emit("fwrite(v%d->bytes,1,v%d->length,stderr);\n",message.id,message.id);
    if (!testing && !benchmarking) emit("fputc(10,stderr);\n");
    emit("exit(1);\n");
    return true;
}

// Both lines must be complete. Even an extra guard operand could observe
// the original bytes or skip the assignment after a successful write.
static void enable_field_write(FieldWrite w) {
    char *save = cur, name[64];
    size_t n = 0;
    while (word(cur[n])) n++;
    if (!n || n >= sizeof name) return;
    memcpy(name,cur,n);
    name[n] = 0;
    Local *target = find(name);
    if (!target || !target->mut || target->v.id != w.source) return;
    cur += n;
    bool direct = take("=") && take(locals[count-1].name) && !more();
    cur = save;
    if (!direct) return;
    enable_reuse(w.flag);
}

static void emit_push(Push push, int indent, Loop *loop_exit) {
    // The first statement must also be the last. A nested suite
    // cannot start on its enclosing loop's first logical line.
    bool first = loop_exit && loop_exit->index && row == loop_exit->first_row;
    end();
    bool bounded = first && level < indent;
    // With no other read of the destination, fresh output cannot
    // acquire aliases between the first and last writes.
    bool direct = bounded && assignment_reads == 1;
    if (bounded) {
        int i = loop_exit->index, dst = push.target;
        emit("if (!v%d) {\n",i);
        if (direct) emit("filling%d = !v%d.store;\n",i,dst);
        emit("v%d = list_reserve(v%d,",dst,dst);
        if (loop_exit->items) emit("%zu",loop_exit->items);
        else emit("v%d.length",loop_exit->snapshot);
        emit(",sizeof v%d,%d);\n",push.item,push.type);
        if (direct) emit("if (!v%d.store) filling%d = 0;\n",dst,i);
        emit("}\n");
        if (direct) {
            emit("if (filling%d) {\n",i);
            emit("list_write(v%d.store,v%d,&v%d,sizeof v%d,%d);\n",dst,i,push.item,push.item,push.type);
            emit("v%d.store->used = ++v%d.length;\n} else {\n",dst,dst);
        }
    }
    emit("List v%d = list_push(v%d,&v%d,sizeof v%d,%d);\n",
         push.result,push.target,push.item,push.item,push.type);
    emit("v%d = v%d;\n",push.target,push.result);
    if (direct) emit("}\n");
}

static bool suite(int indent, Loop *loop_exit) {
    if (indent > 128) fail(8,"block nesting exceeds bootstrap limit");
    if (level != indent) fail(2,"expected an indented block");
    int start = count, proof_base = proof_count;
    bool stopped = false;
    FieldWrite pending_write = {0};
    while (level >= indent) {
        Push push = {0};
        FieldWrite previous = pending_write;
        pending_write = (FieldWrite){0};
        // Retain enclosing conditions until both arms have been checked.
        proof_count = proof_base;
        if (level != indent) fail(2,"unexpected indentation");
        if (stopped) diagnostic(15,span(cur,strlen(cur)),none,"unreachable statement");
        Span at = none;
        if (coverage && output && current) {
            at = span(cur,strlen(cur));
            cover_point(at,STATEMENT);
        }
        if (take("HE HAD TO SPLIT")) {
            if (current) current->nested = true;
            task_scope(indent+1);
            continue;
        }
        if (take("WHAT IF THIS IS A DREAM")) {
            if (vetting && ++vet_conditions >= 4)
                advise(expression(cur-strlen("WHAT IF THIS IS A DREAM")),
                       "V002: deeply nested conditional, consider a guard or helper");
            char *guard = cur;
            bool direct = previous.result && take(locals[count-1].name) &&
                          take("!=") && take("NO CHANCE") && !more();
            cur = guard;
            Value cond = read_value(expr(1));
            expect(cond,BOOL);
            drop_temporaries(0);
            if (at.line) emit("if (covBranch(%d,v%d)) {\n",cover_pair(at),cond.id);
            else emit("if (v%d) {\n",cond.id);
            end();
            if (direct && cond.fact == count && level == indent+1)
                enable_field_write(previous);
            Branch facts = fork_facts();
            prove_path(cond,true);
            bool left = suite(indent+1,loop_exit);
            finish_path(facts,left);
            prove_path(cond,false);
            bool right = false;
            emit("}\n");
            if (level == indent && take("I GUESS NOT")) {
                emit("else {\n");
                end();
                right = suite(indent+1,loop_exit);
                emit("}\n");
            }
            finish_path(facts,right);
            join_facts(facts);
            if (vetting) vet_conditions--;
            stopped = left && right;
            continue;
        }
        if (take("HOW DO I LOOK")) {
            stopped = match(indent+1,loop_exit);
            continue;
        }
        if (take("REPEAT")) {
            forget_mutable(expression(cur-strlen("REPEAT")));
            Branch facts = fork_facts();
            bool conditional = more();
            if (conditional && iteration_header()) {
                iteration(indent,at,facts.handles);
                finish_loop(facts,true);
                continue;
            }
            emit("for (;;) {\n");
            Loop exits = {.base=count,.handles=facts.handles};
            repeat_depth++;
            char *condition = cur;
            if (take("AFFIRMATIVE") && !more()) {
                conditional = false;
                // Keep both source outcomes, but only the true edge can run.
                if (at.line) emit("covHits[%d]=1;\n",cover_pair(at));
            } else if (conditional) {
                cur = condition;
                Value cond = read_value(expr(1));
                expect(cond,BOOL);
                prove_path(cond,true);
                drop_temporaries(0);
                if (at.line) emit("if (!covBranch(%d,v%d)) break;\n",cover_pair(at),cond.id);
                else emit("if (!v%d) break;\n",cond.id);
            }
            end();
            if (!suite(indent+1,&exits)) merge_handles(facts.handles);
            repeat_depth--;
            finish_loop(facts,conditional);
            stopped = !conditional && !exits.label;
            emit("}\n");
            if (exits.label) emit("exit%d: ;\n",exits.label);
            continue;
        }
        if (take("TAKE IT BACK")) {
            return_statement();
            check_exit(0);
            stopped = true;
        } else if (*cur == 't' && trap_statement()) {
            stopped = true;
        } else if (take(EXIT_KEYWORD)) {
            Span keyword = expression(cur-(sizeof EXIT_KEYWORD-1));
            require_effect(keyword.column);
            if (current) current->uses_io = true;
            if (!more()) fail(3,"expected exit code");
            Value code = read_value(expr(1));
            expect(code,INT);
            check_exit(0);
            emit("if (v%d < 0 || v%d > 255) {\n",code.id,code.id);
            if (!testing) emit("fprintf(stderr,\"line %d: exit code out of range\\n\");\n",local_line(keyword.line));
            emit("programExit = 1;\n} else programExit = (int)v%d;\n",code.id);
            if (testing) emit("exitLine=%d;location(%d,%zu,%zu);\n",
                              keyword.line,keyword.column,keyword.start,keyword.end);
            exit_frame();
            stopped = true;
        } else if (take("STAY HERE")) binding(false,&pending_write);
        else if (take("LIQUID METAL")) binding(true,&pending_write);
        else if (take("YOU'RE FIRED")) {
            emit("d%d.at = INT64_MIN;\n",deadline_handle());
        }
        else if (take("NO FEAR")) {
            if (!in_test) fail(3,"NO FEAR requires a test block");
            asserting = true;
            Value v = read_value(expr(1));
            asserting = false;
            expect(v,BOOL);
            if (v.assertion_guard) {
                Local *error = &locals[v.assertion_guard-1];
                if (error->flow == UNKNOWN) error->flow = CHECKED;
            }
            Span at = v.at;
            emit("if (!v%d) {location(%d,%zu,%zu); failure(%d,0);}\n",
                 v.id,at.column,at.start,at.end,at.line);
        }
        else if (take("TALK TO THE HAND")) {
            require_effect(indent*4+1);
            if (current) current->uses_io = true;
            Value v = read_value(expr(1));
            if (v.type >= SET) fail(10,"cannot print a set");
            if (v.type >= MAP) fail(10,"cannot print a map");
            if (v.type >= LIST) fail(10,"cannot print a list");
            if (v.type >= RECORD && records[v.type-RECORD].enumeration) fail(10,"cannot print an enum");
            if (v.type >= RECORD) fail(10,"cannot print a record. Select a field");
            if (v.type == BYTES) fail(10,"decode bytes before printing");
            if (execution_trace) emit("traceRecord(\"print\",currentTask,0);\n");
            if (has_fragments) emit("fragmentBeforePrint();\n");
            if (v.type == STR) emit("fwrite(v%d->bytes,1,v%d->length,stdout); putchar(10);\n",v.id,v.id);
            else if (v.type == BOOL) emit("puts(v%d ? \"AFFIRMATIVE\" : \"NEGATIVE\");\n",v.id);
            else if (v.type == FLOAT) emit("puts(float_part((char[32]){0},v%d).bytes);\n",v.id);
            else emit("puts(decimal((char[21]){0},v%d).bytes);\n",v.id);
            if (has_fragments) emit("fragmentAfterPrint();\n");
            if (execution_trace) emit("traceRecord(\"return\",currentTask,0);\n");
        } else if (take("ABORT MISSION")) {
            if (!loop_exit) diagnostic(16,expression(cur-strlen("ABORT MISSION")),none,"ABORT MISSION requires REPEAT");
            // A switch can intervene between the statement and REPEAT.
            merge_handles(loop_exit->handles);
            check_exit(loop_exit->base);
            drop_locals(loop_exit->base);
            if (!loop_exit->label) loop_exit->label = ++temp;
            emit("goto exit%d;\n",loop_exit->label);
            stopped = true;
        } else if (take("GO ON")) {
            if (!loop_exit) diagnostic(16,expression(cur-strlen("GO ON")),none,"GO ON requires REPEAT");
            merge_handles(loop_exit->handles);
            check_exit(loop_exit->base);
            drop_locals(loop_exit->base);
            emit("continue;\n");
            stopped = true;
        } else if (has_interfaces && declared_type()) {
            Type t = record_type();
            if (!interface_type(t)) fail(3,"expected interface");
            qualified(t,true);
        }
        else if (isalpha((unsigned char)*cur)) assign(&push);
        else fail(3,"unknown or unsupported statement");
        if (push.item) {
            emit_push(push,indent,loop_exit);
            drop_temporaries(0);
            continue;
        }
        drop_temporaries(0);
        end();
    }
    if (!stopped) drop_locals(start);
    leave_scope(start);
    return stopped;
}
#include "target.h"
#include "cache.h"

// Buffer only candidate loops until the checker has seen every path. A
// nested call could recurse, start tasks or observe cancellation. Never
// hold a lock across such work, even on a path after an early return.
static bool function_suite(void) {
    if (!current->memo_candidate) return suite(current->contract ? 2 : 1,NULL);
    FILE *saved = output;
    char *body = NULL;
    size_t size;
    if (!(output = open_memstream(&body,&size))) { perror("function body"); exit(2); }
    bool stopped = suite(1,NULL);
    if (fclose(output)) { perror("function body"); exit(2); }
    output = saved;

    Type t = current->result;
    const char *type = ctype_name(t);
    if (!current->nested) {
        emit("static %s cached;\n",type);
        if (has_tasks)
            emit("static _Atomic int ready;\n"
                 "static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;\n"
                 "if (!ready) {\n"
                 "if (pthread_mutex_lock(&lock)) abort();\n"
                 "if (ready && pthread_mutex_unlock(&lock)) abort();\n"
                 "}\n");
        else emit("static int ready;\n");
        emit("if (ready) {\n");
        if (managed(t)) emit("arc%s(cached,1);\n",type);
        emit("return cached;\n}\n");
    }
    emit("%s answer;\n",type);
    if (fwrite(body,1,size,output) != size) { perror("function body"); exit(2); }
    free(body);
    emit("complete: ;\n");
    if (!current->nested) {
        // Preserve the caller's owned result and publish a second owner.
        if (managed(t)) emit("arc%s(answer,1);\n",type);
        emit("cached = answer; ready = 1;\n");
        if (has_tasks) emit("if (pthread_mutex_unlock(&lock)) abort();\n");
    }
    emit("return answer;\n");
    return stopped;
}

// Pure bodies (including benchmarks) cannot open handles. In a project
// with streams, buffer one potential owner at a time, as for memoization.
static bool emit_suite(bool named) {
    FILE *saved = output;
    char *body = NULL;
    size_t size;
    if (output && has_streams && (!current || current->effect)) {
        stream_owner = false;
        stream_body = open_memstream(&body,&size);
        if (!stream_body) { perror("stream body"); exit(2); }
        output = stream_body;
    }
    if (named) emit("restart: ;\n");
    bool stopped = named ? function_suite() : suite(1,NULL);
    if (!stream_body) return stopped;
    if (fclose(stream_body)) { perror("stream body"); exit(2); }
    stream_body = NULL;
    output = saved;
    if (stream_owner) emit("int64_t ioMark = ioSerial;\n");
    for (char *p = body; p < body+size; ) {
        size_t n = strlen(p);
        if (fwrite(p,1,n,output) != n) { perror("generated C"); exit(2); }
        p += n;
        if (p == body+size) break;
        if (stream_owner) emit("ioCleanup(ioMark);\n");
        p++;
    }
    if (stream_owner && !named) emit("ioCleanup(ioMark);\n");
    free(body);
    return stopped;
}

static void emit_bodies(void) {
    int index = 0, test_index = 0, active = -1;
    if (worker_module >= 0) {
        int first = 0;
        while (inputs[first].module != worker_module) first++;
        row = inputs[first].base;
        select_input(first);
        while (index < function_count && functions[index].decl.line <= row) index++;
    }
    next_line();
    int previous = -1;
    while (level >= 0) {
        if (module != previous) {
            emit_comparisons(previous);
            temp = 0;
            previous = module;
        }
        if (cache_dir && active != module) {
            if (active >= 0) entries[active].end = ftell(output);
            active = module;
            entries[active].start = ftell(output);
            if (entries[active].start < 0) cache_error();
            if (entries[active].hit) {
                while (index < function_count && inputs[origin(functions[index].decl.line)].module == active) {
                    functions[index].uses_io = functions[index].effect;
                    index++;
                }
                do next_line(); while (level >= 0 && module == active);
                continue;
            }
        }
        if (take(CONSTANT_KEYWORD)) { next_line(); continue; }
        if (take("WHAT'S IN THIS") || take("WHAT THE HELL ARE YOU")) { skip_record(); continue; }
        if (take("TRUST ME")) { skip_record(); continue; }
        if (take("YOU ARE JOHN CONNOR")) { next_line(); continue; }
        witness_count = proof_count = 0;
        iteration_slots = 0;
        bool bench = take("LET'S KICK SOME ICE");
        if (bench || row == entry_line || take("COME OVER AND FIND OUT")) {
            Function workload = {.result=INT,.decl=expression(line)};
            current = bench ? &workload : NULL;
            caller_start = line_start;
            if (bindings) printf("[%zu,\"body\",\"%s\"]\n",caller_start,
                                 bench ? "LET'S KICK SOME ICE" : row == entry_line ? "IT'S SHOWTIME" : "COME OVER AND FIND OUT");
            in_test = !bench && row != entry_line;
            FILE *saved = output;
            if (module || in_test != testing || bench != benchmarking) output = NULL;
            if (bench || in_test) {
                if (output) emit("static %s test%d(void){\n",bench ? "int64_t" : "int",test_index++);
            }
            else {
                emit(io_error ? "int main(int argc,char **argv){\n" : "int main(void){\n");
                emit("if(!runtimeCompatible())return 1;\nstartSmall();\n");
                if (io_error) emit("ioCount=argc-1;ioArgs=argv+1;\n");
            }
            if (execution_trace) emit("traceBegin();\n");
            if (native_profile) emit("profileStart(&profileRows[%d]);\n",function_count);
            next_line();
            if (!emit_suite(false) && bench)
                diagnostic(22,workload.decl,none,"benchmark must return an int checksum");
            if ((has_exit || has_listener) && !bench) emit("finish: ;\n");
            if (has_fragments && !bench) {
                if (in_test) emit("if(fragmentFinish())return 1;\n");
                else if (has_exit) emit("if(fragmentFinish()){if(programExit==0)programExit=1;else if(!ioExit)ioExit=1;}\n");
                else emit("if(fragmentFinish() && !ioExit)ioExit=1;\n");
            }
            if (in_test && has_fixtures) emit("fixtureClear();\n");
            current = NULL;
            if (execution_trace) emit("traceReport();\n");
            if (native_profile) emit("profileEnd(profileRows,%d);\n",function_count+1);
            if (!bench && !in_test) emit("finishSmall();\n");
            if (!bench && !in_test && has_priority)
                emit("#ifdef ARNIE_PRIORITY_STATS\nfprintf(stderr,\"PRIORITY comparisons=%%zu%%c\","
                     "priority_comparisons,10);\n#endif\n");
            if (!bench && !in_test && has_lists)
                emit("#ifdef ARNIE_LIST_STATS\nfprintf(stderr,\"LIST copied_bytes=%%zu capacity_changes=%%zu%%c\","
                     "list_copied_bytes,list_capacity_changes,10);\n#endif\n");
            if (has_exit && in_test) emit("if(programExit>0)failure(exitLine,5);\n");
            if (has_exit && !bench && !in_test)
                emit("#ifdef ARNIE_ARC_STATS\nif(arc_report())return 1;\n#endif\n"
                     "return ARNIE_EXITING ? programExit : %s;\n",io_error ? "ioExit" : "0");
            else if (!bench && !in_test && io_error)
                emit("#ifdef ARNIE_ARC_STATS\nif(arc_report())return 1;\n#endif\nreturn ioExit;\n");
            else if (!bench && !in_test) emit("#ifdef ARNIE_ARC_STATS\nreturn arc_report();\n#endif\n");
            emit("return 0;\n}\n");
            in_test = false;
            output = saved;
        } else {
            if (index >= function_count || functions[index].decl.line != row) fail(3,"unexpected declaration");
            current = &functions[index++];
            caller_start = current->decl.start;
            prototype(current,true);
            emit(" {\n");
            // Callback shapes are complete only after collecting every signature.
            if (!current->small_leaf || callback_count) {
                Span at = current->decl;
                const char *message = has_tasks ? "task stack exhausted" : "stack exhausted";
                emit("if (stackLow((uintptr_t)__builtin_frame_address(0))) { ");
                // No parameters have been retained and there is no frame to unwind.
                if (has_listener) {
                    emit("if(handlerTrap()){");
                    dummy_return();
                    emit("}");
                }
                if (testing || benchmarking)
                    emit("flockfile(stderr); fprintf(stderr,\"%d %d %zu %zu %d\\n%s\"); exit(1);",
                         at.line,at.column,at.start,at.end,EXPLICIT_TRAP,message);
                else if (has_tasks)
                    emit("flockfile(stderr); fprintf(stderr,\"line %d: %s\\n\"); exit(1);",local_line(at.line),message);
                else emit("checkedFailure(%" PRIu64 ",\"%s\");",checked_site(at),message);
                emit(" }\n");
            }
            if (native_profile)
                emit("Profile *callerProfile=activeProfile; activeProfile=&profileRows[%d];\n",current->id);
            // Take the caller's reference only after the stack check. A later
            // exit can unwind both frames normally, including duplicate arguments.
            if (transferable(current)) emit("if (source) *source = (%s){0}; else ",ctype_name(current->result));
            for (int i=0; i<count; i++) {
                Local *p = &locals[i];
                Type t = p->v.type;
                // A transferred first argument may alias another argument.
                bool list = t >= LIST && t < MAP && !transferable(current);
                if (list || ((i || !transferable(current)) && borrow_record(t,false))) {
                    p->borrowed = true;
                    emit("int owns%d = 0;\n",p->v.id);
                } else ownership(p->v,true);
            }
            next_line();
            if (!emit_suite(true))
                diagnostic(22,current->decl,none,"function can reach its end. Add TAKE IT BACK on every path");
            while (count) {
                Local *p = pop_local();
                if (!p->read && p->name[0] != '_') diagnostic(14,p->v.at,none,"unused parameter. Use _ to ignore it explicitly");
            }
            emit("}\n");
        }
        emit_compositions();
        emit_lambdas();
    }
    emit_comparisons(previous);
    if (active >= 0 && (entries[active].end = ftell(output)) < 0) cache_error();
}

#include "jobs.h"

static void bodies(void) {
    if (jobs > 1 && module_count > 1) parallel_bodies();
    else {
        peak_jobs = 1;
        emit_bodies();
    }
    validate_effects();
    if (property) {
        emit("int main(int argc,char **argv){if(argc!=2)return 2;\n"
             "if(!fn%d(strtoll(argv[1],NULL,10))){location(%d,%zu,%zu);failure(%d,0);}return 0;}\n",
             property->id,property->decl.column,property->decl.start,property->decl.end,property->decl.line);
    } else if (testing || benchmarking) {
        emit("int main(int argc,char **argv){if(argc!=2)return 2;");
        if (point_count)
            emit("covHits=mmap(NULL,%d,PROT_READ|PROT_WRITE,MAP_SHARED,3,0);"
                 "if(covHits==MAP_FAILED)return 2;close(3);\n",point_count);
        emit("switch(atoi(argv[1])){\n");
        for (int i=0; i<test_count; i++) emit(benchmarking ? "case %d:return measure(test%d);\n" : "case %d:return test%d();\n",i,i);
        emit("default:return 2;}}\n");
    }
}
#include "driver.h"
