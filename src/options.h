// The two parallel result lists follow declaration order. Parse failures
// carry a kind and subject, but never publish partially parsed values.
typedef struct {
    List r0, r1;
    String *r2, *r3, *r4;
    OptIoError r5;
} IoOptions;

typedef struct {
    const char *name, *value;
    size_t length;
    int flag, takes;
} Option;

static String *optionText(const char *s, size_t n) {
    Part part = {s,n};
    return build_string(&part,1,0,0,0,0);
}

static int optionName(const char *s, size_t n) {
    for (size_t i=0; i<n; ++i) {
        char c = s[i];
        if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')) continue;
        if (!i || (c != '-' && c != '_' && !(c >= '0' && c <= '9'))) return 0;
    }
    return n != 0;
}

static int findOption(Option *spec, int n, const char *key, size_t len) {
    for (int i=0; i<n; ++i)
        if (spec[i].length == len && !memcmp(spec[i].name,key,len)) return i;
    return -1;
}

static IoOptions ioOptions(String *program, List declarations) {
    enum { limit = 256 };
    IoOptions result = {.r2=&ioEmpty,.r3=&ioEmpty,.r4=&ioEmpty,.r5=ioArgumentError};
    if (declarations.length > limit || !program->length ||
        memchr(program->bytes,0,program->length)) return result;
    int n = (int)declarations.length;
    Option spec[limit] = {0};
    Part parts[3*limit+3] = {text_part("Usage: "),view(program)};
    size_t count = 2;
    for (int i=0; i<n; ++i) {
        String *label = ((String **)declarations.store->items)[i];
        const char *s = label->bytes;
        int flag = !strncmp(s,"--",2);
        const char *eq = memchr(s,'=',label->length);
        size_t len = eq ? (size_t)(eq-s) : label->length;
        if (!optionName(s+2*flag,len-2*flag) || (len == 6 && !memcmp(s,"--help",6)) ||
            (eq && (!flag ||
                    !optionName(eq+1,label->length-len-1))) ||
            findOption(spec,i,s,len) >= 0) return result;
        spec[i] = (Option){s,NULL,len,flag,eq != NULL};
        parts[count++] = text_part(flag ? " [" : " ");
        parts[count++] = view(label);
        if (flag) parts[count++] = text_part("]");
    }
    parts[count++] = text_part(" [--help]");
    for (int i=0; i<ioCount; ++i) {
        if (utf8_length((const unsigned char *)ioArgs[i],strlen(ioArgs[i])) < 0) {
            result.r5 = ioEncodingError;
            return result;
        }
    }
    result.r5 = (OptIoError){0};
    result.r2 = build_string(parts,count,0,0,0,0);
    const char *kind = "ok";
    int positional = 0, flags = 1;
    for (int i=0; i<ioCount; ++i) {
        const char *arg = ioArgs[i];
        if (flags && !strncmp(arg,"--",2)) {
            if (!arg[2]) { flags = 0; continue; }
            if (!strcmp(arg,"--help")) { kind = "help"; break; }
            const char *eq = strchr(arg,'=');
            size_t len = eq ? (size_t)(eq-arg) : strlen(arg);
            int j = findOption(spec,n,arg,len);
            if (j < 0) {
                kind = "unknown";
                result.r4 = optionText(arg,len);
                break;
            }
            Option *opt = &spec[j];
            if (opt->value) kind = "duplicate";
            else if (!opt->takes && eq) kind = "unexpected";
            else if (!opt->takes) opt->value = "";
            else if (eq) opt->value = eq+1;
            else if (i+1 == ioCount || !strncmp(ioArgs[i+1],"--",2)) kind = "missing";
            else opt->value = ioArgs[++i];
            if (strcmp(kind,"ok")) {
                result.r4 = optionText(arg,len);
                break;
            }
        } else {
            while (positional < n && spec[positional].flag) ++positional;
            if (positional == n) {
                kind = "extra";
                result.r4 = optionText(arg,strlen(arg));
                break;
            }
            spec[positional++].value = arg;
        }
    }
    if (!strcmp(kind,"ok")) {
        while (positional < n && spec[positional].flag) ++positional;
        if (positional < n) {
            kind = "missing";
            result.r4 = optionText(spec[positional].name,spec[positional].length);
        }
    }
    result.r3 = optionText(kind,strlen(kind));
    if (strcmp(kind,"ok")) return result;
    for (int i=0; i<n; ++i) {
        const char *value = spec[i].value;
        int64_t seen = value != NULL;
        String *text = value && *value ? optionText(value,strlen(value)) : &ioEmpty;
        List values = list_append(result.r0,&text,sizeof text,OPTION_STRING);
        List presence = list_append(result.r1,&seen,sizeof seen,OPTION_BOOL);
        arc(text,0);
        arcList(result.r0,0);
        arcList(result.r1,0);
        result.r0 = values;
        result.r1 = presence;
    }
    return result;
}
