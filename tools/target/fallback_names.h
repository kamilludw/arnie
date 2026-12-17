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
    if (!valid || keyword_at(start))
        diagnostic(4, span(start,n), none, "expected an uppercase identifier");
    memcpy(buf,start,n);
    buf[n] = 0;
}
