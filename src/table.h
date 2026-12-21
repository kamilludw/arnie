// Each row length selects a consecutive group of cells, including empty cells.
static OptString text_table(List cells, List rows, int64_t padding, int64_t limit,
                            int line, int column, size_t start, size_t end) {
    if (padding < 0 || limit < 0) return (OptString){0};
    size_t bound = limit < 16777216 ? (size_t)limit : 16777216;
    size_t bytes = rows.length ? (size_t)rows.length-1 : 0;
    if (bytes > bound) return (OptString){0};
    const int64_t *counts = rows.length ? (const int64_t *)rows.store->items : NULL;
    String *const *items = cells.length ? (String *const *)cells.store->items : NULL;
    int64_t left = cells.length, columns = 0;
    for (int64_t r=0; r<rows.length; ++r) {
        if (counts[r] < 0 || counts[r] > left) return (OptString){0};
        left -= counts[r];
        if (columns < counts[r]) columns = counts[r];
    }
    if (left) return (OptString){0};
    size_t *widths = columns ? calloc((size_t)columns,sizeof *widths) : NULL;
    if (columns && !widths) abort();
    String *result = NULL;
    size_t k = 0;
    for (int64_t r=0; r<rows.length; ++r) {
        for (int64_t c=0; c<counts[r]; ++c) {
            String *s = items[k++];
            if (s->length > bound-bytes) goto done;
            bytes += s->length;
            size_t width = 0;
            for (size_t i=0; i<s->length; ++width) {
                uint32_t cp = next_scalar((const unsigned char *)s->bytes,&i);
                if (cp < 32 || (cp >= 127 && cp <= 159) || cp == 0x2028 || cp == 0x2029)
                    goto done;
            }
            if (widths[c] < width) widths[c] = width;
        }
    }

    // Include every gap before allocating the output. Last cells only set widths.
    k = 0;
    for (int64_t r=0; r<rows.length; ++r) {
        for (int64_t c=0; c+1<counts[r]; ++c) {
            size_t gap = widths[c] - (size_t)codepoints(items[k+c]);
            if (gap > bound-bytes || (size_t)padding > bound-bytes-gap) goto done;
            bytes += gap + (size_t)padding;
        }
        k += counts[r];
    }
    char *buf = malloc(bytes+1);
    if (!buf) abort();
    size_t at = 0;
    k = 0;
    for (int64_t r=0; r<rows.length; ++r) {
        if (r) buf[at++] = 10;
        for (int64_t c=0; c<counts[r]; ++c) {
            String *s = items[k++];
            memcpy(buf+at,s->bytes,s->length);
            at += s->length;
            if (c+1 < counts[r]) {
                size_t gap = widths[c] - (size_t)codepoints(s) + (size_t)padding;
                memset(buf+at,' ',gap);
                at += gap;
            }
        }
    }
    Part out = {buf,at};
    result = build_string(&out,1,line,column,start,end);
    free(buf);
done:
    free(widths);
    return (OptString){result != NULL,result};
}
