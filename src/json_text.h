typedef struct { char *data; size_t used, capacity; } JsonBuffer;

static void jsonAppend(JsonBuffer *b, const char *data, size_t n) {
    if (n > INT64_MAX - b->used) abort();
    size_t total = b->used + n;
    if (total > b->capacity) {
        b->capacity = total > SIZE_MAX / 2 ? total : total * 2;
        b->data = realloc(b->data,b->capacity);
        if (!b->data) abort();
    }
    memcpy(b->data+b->used,data,n);
    b->used = total;
}

static void jsonText(JsonBuffer *b, const char *text) {
    jsonAppend(b,text,strlen(text));
}

static void quoteBasic(JsonBuffer *b, String *s, int escapeDel) {
    static const char hex[] = "0123456789abcdef";
    jsonText(b,"\"");
    size_t from = 0;
    for (size_t i=0; i<s->length; i++) {
        unsigned char c = s->bytes[i];
        int control = c < 32 || (escapeDel && c == 127);
        if (!control && c != 34 && c != 92) continue;
        jsonAppend(b,s->bytes+from,i-from);
        if (control) {
            char escape[] = {92,'u','0','0',hex[c/16],hex[c%16]};
            jsonAppend(b,escape,sizeof escape);
        } else jsonAppend(b,(char[]){92,(char)c},2);
        from = i+1;
    }
    jsonAppend(b,s->bytes+from,s->length-from);
    jsonText(b,"\"");
}

static void jsonQuote(JsonBuffer *b, String *s) {
    quoteBasic(b,s,0);
}
