// Each instruction consumes at most one scalar or marks a boundary.
enum { RX_LIMIT = 128, RX_GROUPS = 8 };
typedef enum { RX_CHAR, RX_ANY, RX_SAVE, RX_BEGIN, RX_END } RxKind;
typedef struct { RxKind kind; uint32_t value, repeat; } RxOp;
typedef struct { int64_t offset[2+2*RX_GROUPS]; } RxMatch;

static int rx_parse(String *pattern, RxOp *ops, int *groups) {
    const unsigned char *bytes = (const unsigned char *)pattern->bytes;
    uint32_t chars[RX_LIMIT];
    int stack[RX_GROUPS], depth = 0, n = 0, count = 0;
    for (size_t i=0; i<pattern->length;) {
        if (n == RX_LIMIT) return -2;
        chars[n++] = next_scalar(bytes,&i);
    }
    for (int i=0; i<n; ++i) {
        uint32_t c = chars[i];
        RxOp op = {RX_CHAR,c,0};
        switch (c) {
        case 92: // Backslash quotes metacharacters only.
            if (++i == n || !chars[i] || chars[i] > 127 ||
                (chars[i] != 92 && !strchr(".^$()*+?[]{}|",(int)chars[i]))) return -1;
            op.value = chars[i];
            break;
        case '[': case ']': case '{': case '}': case '|': return -1;
        case '^':
            if (i) return -1;
            op.kind = RX_BEGIN;
            break;
        case '$':
            if (i+1 != n) return -1;
            op.kind = RX_END;
            break;
        case '.': op.kind = RX_ANY; break;
        case '(':
            if (*groups == RX_GROUPS) return -3;
            stack[depth++] = ++*groups;
            op.kind = RX_SAVE;
            op.value = 2*stack[depth-1];
            break;
        case ')':
            if (!depth) return -1;
            op.kind = RX_SAVE;
            op.value = 2*stack[--depth]+1;
            break;
        case '*': case '+': case '?':
            if (!count || ops[count-1].repeat ||
                (ops[count-1].kind != RX_CHAR && ops[count-1].kind != RX_ANY)) return -1;
            ops[count-1].repeat = c;
            continue;
        }
        ops[count++] = op;
    }
    return depth ? -1 : count;
}

static List text_regex(String *s, String *pattern) {
    RxOp ops[RX_LIMIT];
    int groups = 0, count = rx_parse(pattern,ops,&groups);
    if (count < 0) {
        int64_t error = count;
        return list_append((List){0},&error,sizeof error,SCALAR_INT);
    }
    // At each boundary row[i] holds the longest match of ops[i..].
    // A repeated atom may stay at i only after consuming one scalar.
    RxMatch rows[2][RX_LIMIT+1], *row = rows[0], *next = rows[1];
    const RxMatch miss = {{0,-1}};
    RxMatch first = miss;
    const unsigned char *bytes = (const unsigned char *)s->bytes;
    size_t at = s->length;
    uint32_t cp = 0;
    for (int64_t pos=codepoints(s); ; --pos) {
        row[count] = (RxMatch){{0,pos}};
        for (int i=count-1; i>=0; --i) {
            RxOp op = ops[i];
            RxMatch rest = row[i+1];
            if (op.kind == RX_SAVE) rest.offset[op.value] = pos;
            else if (op.kind == RX_BEGIN) {
                if (pos) rest = miss;
            } else if (op.kind == RX_END) {
                if (at != s->length) rest = miss;
            } else {
                RxMatch take = miss;
                if (at != s->length && (op.kind == RX_ANY || op.value == cp)) {
                    take = next[i+1];
                    if ((op.repeat == '*' || op.repeat == '+') &&
                        next[i].offset[1] >= take.offset[1]) take = next[i];
                }
                // Prefer consuming over skipping on ties.
                if ((op.repeat != '*' && op.repeat != '?') ||
                    take.offset[1] >= rest.offset[1]) rest = take;
            }
            row[i] = rest;
        }
        if (row[0].offset[1] >= 0) {
            first = row[0];
            first.offset[0] = pos;
        }
        if (!at) break;
        RxMatch *swap = row;
        row = next;
        next = swap;
        do { --at; } while ((bytes[at] & 192) == 128);
        size_t start = at;
        cp = next_scalar(bytes,&start);
    }
    List result = {0};
    if (first.offset[1] < 0) return result;
    for (int i=0; i<2*(groups+1); ++i) {
        List appended = list_append(result,&first.offset[i],sizeof(int64_t),SCALAR_INT);
        arcList(result,0);
        result = appended;
    }
    return result;
}
