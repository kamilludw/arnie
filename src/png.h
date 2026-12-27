// Noninterlaced PNG input, straight RGBA8 output. All wire integers are unsigned and big endian.
#include <zlib.h>

static const Bytef pngSignature[] = {137,80,78,71,13,10,26,10};

static uint32_t pngNumber(const Bytef *p) {
    return (uint32_t)p[0]<<24 | p[1]<<16 | p[2]<<8 | p[3];
}

static void pngStore(Bytef *p, uint32_t n) {
    p[0]=n>>24;
    p[1]=n>>16;
    p[2]=n>>8;
    p[3]=n;
}

static int pngPaeth(int a, int b, int c) {
    int pa=abs(b-c), pb=abs(a-c), pc=abs(a+b-2*c);
    return pa<=pb && pa<=pc ? a : pb<=pc ? b : c;
}

typedef struct {
    int color, depth, entries, transparent;
    Bytef palette[768], alpha[256], key[3];
} PngFormat;

// The encoded sample width determines both the row length and filter distance.
static int pngBits(const PngFormat *f) {
    if (f->color==0 || f->color==3)
        return f->depth==1 || f->depth==2 || f->depth==4 || f->depth==8 ? f->depth : 0;
    if (f->depth!=8) return 0;
    return f->color==2 ? 24 : f->color==4 ? 16 : f->color==6 ? 32 : 0;
}

static int pngMetadata(PngFormat *f, int palette, Bytef *buf, uint32_t n) {
    if (f->transparent) return 0;
    if (palette) {
        if (f->entries || f->color==0 || f->color==4 || !n || n%3 || n>sizeof f->palette ||
            (f->color==3 && n/3>(1u<<f->depth))) return 0;
        f->entries = n/3;
        memcpy(f->palette,buf,n);
        memset(f->alpha,255,sizeof f->alpha);
    } else {
        f->transparent = 1;
        if (f->color==3) {
            if (!n || n>(unsigned)f->entries) return 0;
            memcpy(f->alpha,buf,n);
        } else {
            if (!((f->color==0 && n==2) || (f->color==2 && n==6))) return 0;
            for (unsigned i=0; i<n; i+=2) {
                if (buf[i] || buf[i+1]>=(1<<f->depth)) return 0;
                f->key[i/2] = buf[i+1];
            }
        }
    }
    return 1;
}

// Expand backwards in the same allocation, after all filter dependencies are
// resolved. Fetch a whole pixel before overwriting any overlapping input.
static int pngExpand(Bytef *data, size_t stride, size_t w, size_t h, const PngFormat *f) {
    if (f->color==6) return 1;
    while (h--) {
        Bytef *row = data+h*stride+1;
        Bytef *out = data+h*(1+4*w)+1;
        for (size_t x=w; x--;) {
            Bytef r,g,b,a=255;
            if (f->color==2) {
                r=row[3*x]; g=row[3*x+1]; b=row[3*x+2];
                if (f->transparent && !memcmp(row+3*x,f->key,3)) a=0;
            } else if (f->color==4) {
                r=g=b=row[2*x];
                a=row[2*x+1];
            } else {
                size_t bit = x*f->depth;
                int mask = (1<<f->depth)-1;
                int sample = (row[bit/8]>>(8-f->depth-bit%8)) & mask;
                if (f->color==3) {
                    if (sample>=f->entries) return 0;
                    r=f->palette[3*sample]; g=f->palette[3*sample+1]; b=f->palette[3*sample+2];
                    a=f->alpha[sample];
                } else {
                    r=g=b=sample*255/mask;
                    if (f->transparent && sample==f->key[0]) a=0;
                }
            }
            out[4*x]=r; out[4*x+1]=g; out[4*x+2]=b; out[4*x+3]=a;
        }
    }
    return 1;
}

static int pngUnfilter(Bytef *data, size_t stride, int64_t h, size_t step) {
    for (int64_t y=0; y<h; ++y, data+=stride) {
        if (!*data) continue;
        if (*data>4) return 0;
        for (size_t x=1; x<stride; ++x) {
            Bytef *p = data+x;
            int a = x>step ? *(p-step) : 0;
            int b = y ? *(p-stride) : 0;
            int c = y && x>step ? *(p-stride-step) : 0;
            *p += *data==1 ? a : *data==2 ? b : *data==3 ? (a+b)/2 : pngPaeth(a,b,c);
        }
    }
    return 1;
}

static OptIoError pngTake(Stream *r, int64_t *left, Bytef *p, size_t n) {
    if (n>(size_t)*left) return ioArgumentError;
    *left -= n;
    size_t got = ioReceiveBytes(r,(char *)p,n,0);
    if (r->failed) return ioReadError;
    return got==n ? (OptIoError){0} : ioEncodingError;
}

// One inflater spans consecutive IDATs. The spare output byte detects expansion
// beyond the declared scanlines even when the zlib trailer arrives separately.
static OptIoError pngChunks(Stream *r, int64_t left, z_stream *z, PngFormat *f) {
    Bytef head[8], buf[32768], check[4];
    int done = 0, started = 0, ended = 0;
    for (;;) {
        OptIoError err = pngTake(r,&left,head,8);
        if (err.present) return err;
        uint32_t n = pngNumber(head);
        Bytef *tag = head+4;
        for (int i=0; i<4; ++i)
            if (!(tag[i]>='A' && tag[i]<='Z') &&
                !(i!=2 && tag[i]>='a' && tag[i]<='z')) return ioEncodingError;
        int last = !memcmp(tag,"IEND",4);
        int payload = !memcmp(tag,"IDAT",4);
        int palette = !memcmp(tag,"PLTE",4);
        int metadata = palette || !memcmp(tag,"tRNS",4);
        if (n>INT32_MAX) return ioEncodingError;
        if (payload) {
            if (ended || (f->color==3 && !f->entries)) return ioEncodingError;
            started = 1;
        } else {
            if (started) ended = 1;
            if (last) {
                if (n || !done) return ioEncodingError;
            } else if (metadata) {
                if (started || n>sizeof f->palette) return ioEncodingError;
            } else if (tag[0]<'a') return ioEncodingError;
        }
        uLong crc = crc32(0,tag,4);
        uint32_t length = n;
        while (n) {
            uInt count = n>sizeof buf ? sizeof buf : n;
            err = pngTake(r,&left,buf,count);
            if (err.present) return err;
            crc = crc32(crc,buf,count);
            n -= count;
            if (!payload) continue;
            z->next_in = buf;
            z->avail_in = count;
            while (z->avail_in) {
                if (done) return ioEncodingError;
                int status = inflate(z,Z_NO_FLUSH);
                done = status==Z_STREAM_END;
                if ((!done && status!=Z_OK) || !z->avail_out) return ioEncodingError;
            }
        }
        err = pngTake(r,&left,check,4);
        if (err.present) return err;
        if (crc!=pngNumber(check)) return ioEncodingError;
        if (metadata && !pngMetadata(f,palette,buf,length)) return ioEncodingError;
        if (last) {
            if (z->avail_out!=1) return ioEncodingError;
            int c = fgetc(r->file);
            if (c!=EOF && ungetc(c,r->file)!=EOF) return ioEncodingError;
            if (c!=EOF || ferror(r->file) || !feof(r->file)) {
                r->failed = 1;
                return ioReadError;
            }
            return (OptIoError){0};
        }
    }
}

static IoResult ioPngRead(int64_t reader, int64_t limit) {
    Stream *r = ioFile(reader);
    if (!r || r->writing || limit<0) return (IoResult){&ioEmpty,ioArgumentError};
    if (r->failed) return (IoResult){&ioEmpty,ioReadError};
    Bytef head[33];
    OptIoError err = pngTake(r,&limit,head,sizeof head);
    if (err.present) return (IoResult){&ioEmpty,err};
    int64_t w=pngNumber(head+16), h=pngNumber(head+20);
    PngFormat format = {.depth=head[24], .color=head[25]};
    int bits = pngBits(&format);
    if (memcmp(head,pngSignature,8) || pngNumber(head+8)!=13 || memcmp(head+12,"IHDR",4) ||
        !raster_dimensions(w,h) || !bits || head[26] || head[27] || head[28] ||
        crc32(0,head+12,17)!=pngNumber(head+29)) return (IoResult){&ioEmpty,ioEncodingError};
    z_stream z = {0};
    if (inflateInit(&z)!=Z_OK) return (IoResult){&ioEmpty,ioOpenError};
    size_t stride = 1+(bits*w+7)/8;
    z.avail_out = stride*h+1;
    Bytef *data = malloc((1+4*w)*h+1);
    if (!data) abort();
    z.next_out = data;
    err = pngChunks(r,limit,&z,&format);
    inflateEnd(&z);
    String *image = &ioEmpty;
    if (!err.present) {
        if (pngUnfilter(data,stride,h,(bits+7)/8) && pngExpand(data,stride,w,h,&format))
            image = raster_pack((const char *)data+1,w,h,1+4*w,0,0,0,0).value;
        else err = ioEncodingError;
    }
    free(data);
    return (IoResult){image,err};
}

static OptIoError pngSend(Stream *w, int64_t *left, const Bytef *data, size_t n) {
    if (n>(size_t)*left) return ioArgumentError;
    *left -= n;
    return ioSubmitBytes(w,(const char *)data,n,0).r1;
}

static OptIoError pngChunk(Stream *w, int64_t *left, const char *tag, Bytef *buf, size_t n) {
    pngStore(buf,n);
    memcpy(buf+4,tag,4);
    pngStore(buf+8+n,crc32(0,buf+4,n+4));
    return pngSend(w,left,buf,n+12);
}

static OptIoError ioPngWrite(int64_t writer, String *image, int64_t limit) {
    Stream *w = ioFile(writer);
    int64_t width,height;
    if (!w || !w->writing || limit<0 || !raster_shape(image,&width,&height)) return ioArgumentError;
    if (w->failed) return ioWriteError;
    z_stream z = {0};
    if (deflateInit(&z,Z_DEFAULT_COMPRESSION)!=Z_OK) return ioOpenError;
    Bytef row[1+4*4096] = {0}, buf[32768+12] = {0};
    pngStore(buf+8,width);
    pngStore(buf+12,height);
    buf[16]=8;
    buf[17]=6;
    OptIoError err = pngSend(w,&limit,pngSignature,8);
    if (!err.present) err = pngChunk(w,&limit,"IHDR",buf,13);
    z.next_out = buf+8;
    z.avail_out = 32768;
    for (int64_t y=0; !err.present && y<height; ++y) {
        memcpy(row+1,image->bytes+4+4*width*y,4*width);
        z.next_in = row;
        z.avail_in = 1+4*width;
        int last = y+1==height;
        do {
            int status = deflate(&z,last ? Z_FINISH : Z_NO_FLUSH);
            if (status!=Z_OK && status!=Z_STREAM_END) {
                err = ioEncodingError;
                break;
            }
            if (!z.avail_out || status==Z_STREAM_END) {
                err = pngChunk(w,&limit,"IDAT",buf,32768-z.avail_out);
                z.next_out = buf+8;
                z.avail_out = 32768;
            }
            if (err.present || status==Z_STREAM_END) break;
        } while (z.avail_in || last);
    }
    deflateEnd(&z);
    return err.present ? err : pngChunk(w,&limit,"IEND",buf,0);
}
