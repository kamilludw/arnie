// Only a whole keyword phrase has special meaning. Prefixes remain names.
static const char *keyword_at(const char *s) {
    static const char *const words[] = {
#include "keywords.inc"
        NULL
    };
    for (int i = 0; words[i]; ++i) {
        size_t n = strlen(words[i]);
        if (!strncmp(s, words[i], n) && !word(s[n])) return words[i];
    }
    return NULL;
}

static _Noreturn void invalid_name(Span at, bool discard) {
    const char *hint = discard ? "Use _ only to discard a value. Bind a name to read or change it."
                               : "Use uppercase ASCII groups separated by single underscores.";
    report(4,at,none,"expected an uppercase identifier",NULL,NULL,hint);
}

static void name(char *buf) {
    spaces();
    char *start = cur;
    while (word(*cur)) cur++;
    size_t n = (size_t)(cur - start);
    bool valid = n && n <= 63 && *start >= 'A' && *start <= 'Z' && cur[-1] != '_';
    for (size_t i = 1; valid && i < n; i++) {
        char c = start[i];
        valid = (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') ||
                (c == '_' && start[i-1] != '_');
    }
    const char *reserved = keyword_at(start);
    if (reserved) invalid_name(span(start,strlen(reserved)),false);
    if (!valid)
        invalid_name(span(start,n), n == 1 && *start == '_');
    memcpy(buf,start,n);
    buf[n] = 0;
}
