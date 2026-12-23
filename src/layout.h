// Physical layout only. The parser still diagnoses mismatched delimiters.
// Skip strings as whole tokens, including quoted strings in interpolations.
static char *past_string(char *p, int nesting) {
    int braces = 0;
    while (*p) {
        char c = *p++;
        if (c == '\\' && *p) p++;
        else if (c == '{') braces++;
        else if (c == '}' && braces) braces--;
        else if (c == '"') {
            if (!braces) return p;
            if (nesting == 128) return NULL; // Let the parser report the exact position.
            p = past_string(p,nesting+1);
            if (!p) return NULL;
        }
    }
    return NULL;
}

static bool member_line(const char *p) {
    p += strspn(p," ");
    return *p == '.' && p[1] != '.';
}

// Return the start of any trailing comment. Never continue a broken string.
static char *scan_layout(char *p, int *open) {
    while (*p && *p != '#') {
        char c = *p++;
        if (c == '"') {
            p = past_string(p,1);
            if (!p) return NULL;
        } else if (c == '(' || c == '[' || c == '{') (*open)++;
        else if (c == ')' || c == ']' || c == '}') {
            if (*open) (*open)--;
        }
    }
    return p;
}
