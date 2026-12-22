// Two big-endian 16-bit dimensions followed by packed straight RGBA8.
#define RASTER_SITE int line, int column, size_t start, size_t end

static int raster_dimensions(int64_t w, int64_t h) {
    return w >= 1 && w <= 4096 && h >= 1 && h <= 4096;
}

static int raster_shape(String *s, int64_t *w, int64_t *h) {
    if (s->length < 4) return 0;
    const unsigned char *p = (const unsigned char *)s->bytes;
    *w = p[0]*256+p[1];
    *h = p[2]*256+p[3];
    return raster_dimensions(*w,*h) && s->length == 4+4*(size_t)*w*(size_t)*h;
}

static OptInt raster_width(String *s) {
    int64_t w,h;
    if (!raster_shape(s,&w,&h)) return (OptInt){0};
    return (OptInt){1,w};
}

static OptInt raster_height(String *s) {
    int64_t w,h;
    if (!raster_shape(s,&w,&h)) return (OptInt){0};
    return (OptInt){1,h};
}

// Callers have proved the last row fits. Build the result in one copy.
static OptBytes raster_pack(const char *p, int64_t w, int64_t h, size_t stride, RASTER_SITE) {
    unsigned char header[] = {w/256,w%256,h/256,h%256};
    Part *parts = malloc((h+1)*sizeof *parts);
    if (!parts) abort();
    parts[0] = (Part){(const char *)header,4};
    for (int64_t y=0; y<h; ++y)
        parts[y+1] = (Part){p+y*stride,4*(size_t)w};
    String *result = build_string(parts,h+1,line,column,start,end);
    free(parts);
    return (OptBytes){1,result};
}

static OptBytes raster(String *s, int64_t w, int64_t h, int64_t stride, RASTER_SITE) {
    if (!raster_dimensions(w,h) || stride < 4*w || (size_t)stride > 67108864 ||
        (h-1)*stride+4*w > byte_length(s)) return (OptBytes){0};
    return raster_pack(s->bytes,w,h,stride,line,column,start,end);
}

static OptBytes raster_crop(String *s, int64_t x, int64_t y, int64_t w, int64_t h, RASTER_SITE) {
    int64_t width,height;
    if (!raster_shape(s,&width,&height) || !raster_dimensions(w,h) ||
        x < 0 || y < 0 || x > width-w || y > height-h) return (OptBytes){0};
    if (width == w && height == h) return (OptBytes){1,encode(s)};
    return raster_pack(s->bytes+4+4*(y*width+x),w,h,4*width,line,column,start,end);
}

// Blend straight RGBA with a common denominator. Round only the final channels.
static void raster_blend(unsigned char *d, const unsigned char *s) {
    if (!s[3]) return;
    unsigned source = s[3]*255, behind = d[3]*(255-s[3]);
    unsigned total = source+behind;
    for (int k=0; k<3; ++k)
        d[k] = (s[k]*source + d[k]*behind + total/2)/total;
    d[3] = (total+127)/255;
}

static OptBytes raster_over(String *dst, String *src, int64_t x, int64_t y, RASTER_SITE) {
    int64_t w,h,sw,sh;
    if (!raster_shape(dst,&w,&h) || !raster_shape(src,&sw,&sh)) return (OptBytes){0};
    // Reject disjoint placements before adding or negating arbitrary offsets.
    if (x <= -sw || x >= w || y <= -sh || y >= h) return (OptBytes){1,encode(dst)};
    int64_t left = x>0 ? x : 0, top = y>0 ? y : 0;
    int64_t right = x+sw<w ? x+sw : w, bottom = y+sh<h ? y+sh : h;
    Part base = view(dst);
    String *out = build_string(&base,1,line,column,start,end);
    // Only the freshly allocated result is writable, even when src == dst.
    unsigned char *pixels = (unsigned char *)out->bytes+4;
    const unsigned char *input = (const unsigned char *)src->bytes+4;
    for (int64_t j=top; j<bottom; ++j)
        for (int64_t i=left; i<right; ++i)
            raster_blend(pixels+4*(j*w+i),input+4*((j-y)*sw+i-x));
    return (OptBytes){1,out};
}

static OptBytes raster_row(String *s, int64_t y, RASTER_SITE) {
    int64_t w,h;
    if (!raster_shape(s,&w,&h) || y < 0 || y >= h) return (OptBytes){0};
    Part row = {s->bytes+4+4*y*w,4*(size_t)w};
    return (OptBytes){1,build_string(&row,1,line,column,start,end)};
}
#undef RASTER_SITE
