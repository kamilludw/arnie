// Compile a small, balanced HTML fragment before touching the input lists.
enum { HTML_TEXT, HTML_ATTR, HTML_QUERY, HTML_DEPTH=32, HTML_SLOTS=256 };
typedef struct { size_t offset; int context; } HtmlSlot;
typedef struct {
    const char *source;
    size_t pos, count;
    HtmlSlot slots[HTML_SLOTS];
} HtmlPlan;

static int html_take(HtmlPlan *p, const char *token) {
    size_t n = strlen(token);
    if (strncmp(p->source+p->pos,token,n)) return 0;
    p->pos += n;
    return 1;
}

static int html_slot(HtmlPlan *p, int context) {
    char code = p->source[p->pos+1];
    if (p->count == HTML_SLOTS || (code!='s' && code!='d' && code!='%')) return 0;
    p->slots[p->count++] = (HtmlSlot){p->pos,context};
    p->pos += 2;
    return 1;
}

// Require a fixed root-relative path and exactly one query value.
static int html_href(HtmlPlan *p) {
    const char *s = p->source;
    if (!html_take(p,"/") || s[p->pos]=='/') return 0;
    while (url_plain((unsigned char)s[p->pos]) || s[p->pos]=='/') ++p->pos;
    if (!html_take(p,"?") || !url_letter(s[p->pos])) return 0;
    while (url_plain((unsigned char)s[p->pos])) ++p->pos;
    return html_take(p,"=") && s[p->pos]=='%' && s[p->pos+1]!='%' && html_slot(p,HTML_QUERY);
}

static int html_tag(HtmlPlan *p, int *stack, int *depth) {
    static const char *const names[] = {"a","p","span","div","strong","em"};
    int closing = html_take(p,"/");
    size_t tag = 0;
    while (tag < sizeof names/sizeof *names && !html_take(p,names[tag])) ++tag;
    if (tag == sizeof names/sizeof *names) return 0;
    if (closing) return *depth && stack[--*depth]==(int)tag && html_take(p,">");
    if (*depth == HTML_DEPTH) return 0;
    stack[(*depth)++] = (int)tag;
    int seen = 0;
    while (html_take(p," ")) {
        int attr = html_take(p,"title=") ? 1 : !tag && html_take(p,"href=") ? 2 : 0;
        if (!attr || (seen & attr)) return 0;
        seen |= attr;
        char quote = p->source[p->pos];
        if (quote != 34 && quote != 39) return 0;
        ++p->pos;
        if (attr == 2) {
            if (!html_href(p)) return 0;
        } else {
            while (p->source[p->pos] != quote) {
                char c = p->source[p->pos];
                if (!c || c=='<') return 0;
                if (c!='%') ++p->pos;
                else if (!html_slot(p,HTML_ATTR)) return 0;
            }
        }
        if (p->source[p->pos]!=quote) return 0;
        ++p->pos;
    }
    return html_take(p,">");
}

static int html_compile(HtmlPlan *p, String *form) {
    p->source = form->bytes;
    if (memchr(p->source,0,form->length)) return 0;
    int stack[HTML_DEPTH], depth = 0;
    while (p->pos < form->length) {
        if (html_take(p,"<")) {
            if (!html_tag(p,stack,&depth)) return 0;
        } else if (p->source[p->pos]=='%') {
            if (!html_slot(p,HTML_TEXT)) return 0;
        } else ++p->pos;
    }
    return !depth;
}

#define HTML_SITE int line, int column, size_t start, size_t end
#define HTML_AT line,column,start,end
static String *html_escape(String *s, int context, HTML_SITE) {
    if (context==HTML_QUERY) return query_encode(s,HTML_AT);
    if (s->length > SIZE_MAX/6) abort();
    char *buf = malloc(s->length ? s->length*6 : 1);
    if (!buf) abort();
    size_t n = 0;
    for (size_t i=0; i<s->length; ++i) {
        char c = s->bytes[i];
        const char *entity = c=='&' ? "&amp;" : c=='<' ? "&lt;" : c=='>' ? "&gt;" :
            context==HTML_ATTR && c==39 ? "&#39;" : context==HTML_ATTR && c==34 ? "&quot;" : NULL;
        if (!entity) buf[n++] = c;
        else {
            size_t len = strlen(entity);
            memcpy(buf+n,entity,len);
            n += len;
        }
    }
    Part escaped = {buf,n};
    String *result = build_string(&escaped,1,HTML_AT);
    free(buf);
    return result;
}

static OptString html_render(String *form, List words, List numbers, HTML_SITE) {
    HtmlPlan plan = {0};
    if (!html_compile(&plan,form)) return (OptString){0};
    String *owned[HTML_SLOTS];
    Part parts[2*HTML_SLOTS+1];
    size_t pos = 0, count = 0, used = 0;
    int64_t w = 0, n = 0;
    String *result = NULL;
    for (size_t i=0; i<plan.count; ++i) {
        HtmlSlot slot = plan.slots[i];
        parts[count++] = (Part){form->bytes+pos,slot.offset-pos};
        pos = slot.offset+2;
        char code = form->bytes[pos-1];
        if (code=='%') {
            parts[count++] = (Part){"%",1};
            continue;
        }
        if (code=='s') {
            if (w==words.length) goto done;
            owned[used] = html_escape(((String **)words.store->items)[w++],slot.context,HTML_AT);
        } else {
            if (n==numbers.length) goto done;
            owned[used] = from_int(((int64_t *)numbers.store->items)[n++],HTML_AT);
        }
        parts[count++] = view(owned[used++]);
    }
    if (w==words.length && n==numbers.length) {
        parts[count++] = (Part){form->bytes+pos,form->length-pos};
        result = build_string(parts,count,HTML_AT);
    }
done:
    while (used) arc(owned[--used],0);
    return (OptString){result!=NULL,result};
}
#undef HTML_SITE
#undef HTML_AT
