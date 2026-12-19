// RFC 4648. Carry fewer than one output symbol across input chunks.
static int base_option(String *s, const char *name) {
    return s->length == strlen(name) && !memcmp(s->bytes,name,s->length);
}

static String *base_convert(String **chunks, int64_t count, String *option, int decode_input,
                            int line, int column, size_t start, size_t end) {
    int hex = base_option(option,"hex");
    int url = base_option(option,"base64url") || base_option(option,"base64urlraw");
    int raw = base_option(option,"base64raw") || base_option(option,"base64urlraw");
    if (!hex && !url && !raw && !base_option(option,"base64")) return NULL;
    const char *alphabet = hex ? "0123456789abcdef" : url ?
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_" :
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    unsigned width = hex ? 4 : 6;
    unsigned in = decode_input ? width : 8, out = decode_input ? 8 : width;
    unsigned char table[256];
    if (decode_input) {
        memset(table,255,sizeof table);
        for (unsigned i=0; alphabet[i]; ++i) table[(unsigned char)alphabet[i]] = i;
        if (hex)
            for (unsigned i=0; i<6; ++i) table['A'+i] = 10+i;
    }

    size_t length = 0;
    for (int64_t i=0; i<count; ++i) {
        if (chunks[i]->length > SIZE_MAX-length) abort();
        length += chunks[i]->length;
    }
    // One byte per input symbol suffices for decoding. Encoded pairs
    // occupy at most two symbols per byte plus a final padded quartet.
    if (!decode_input && length > (SIZE_MAX-4)/2) abort();
    char *buffer = malloc(decode_input ? (length ? length : 1) : length*2+4);
    if (!buffer) abort();
    size_t n = 0;
    unsigned carry = 0, bits = 0, pad = 0;
    for (int64_t i=0; i<count; ++i) {
        String *s = chunks[i];
        for (size_t j=0; j<s->length; ++j) {
            unsigned value = (unsigned char)s->bytes[j];
            if (decode_input) {
                if (value == '=') {
                    if (hex || raw || ++pad > 2) goto invalid;
                    continue;
                }
                value = table[value];
                if (pad || value == 255) goto invalid;
            }
            carry = (carry << in) | value;
            bits += in;
            while (bits >= out) {
                bits -= out;
                unsigned digit = carry >> bits;
                buffer[n++] = decode_input ? (char)digit : alphabet[digit];
                carry &= (1u << bits)-1;
            }
        }
    }
    if (decode_input) {
        // Odd hex and a lone sextet cannot represent whole octets.
        if (bits >= width || carry || (!hex && !raw && pad != bits/2)) goto invalid;
    } else {
        if (bits) buffer[n++] = alphabet[carry << (width-bits)];
        if (!hex && !raw) while (n%4) buffer[n++] = '=';
    }
    Part part = {buffer,n};
    String *result = build_string(&part,1,line,column,start,end);
    free(buffer);
    return result;
invalid:
    free(buffer);
    return NULL;
}

#define BASE_SITE int line, int column, size_t start, size_t end
static OptString base_encode(String *s, String *option, BASE_SITE) {
    String *v = base_convert(&s,1,option,0,line,column,start,end);
    return (OptString){v != NULL,v};
}

static OptBytes base_decode(String *s, String *option, BASE_SITE) {
    String *v = base_convert(&s,1,option,1,line,column,start,end);
    return (OptBytes){v != NULL,v};
}

static OptString base_encode_chunks(List a, String *option, BASE_SITE) {
    String **items = a.length ? (String **)a.store->items : NULL;
    String *v = base_convert(items,a.length,option,0,line,column,start,end);
    return (OptString){v != NULL,v};
}

static OptBytes base_decode_chunks(List a, String *option, BASE_SITE) {
    String **items = a.length ? (String **)a.store->items : NULL;
    String *v = base_convert(items,a.length,option,1,line,column,start,end);
    return (OptBytes){v != NULL,v};
}
#undef BASE_SITE
