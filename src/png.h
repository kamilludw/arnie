// Noninterlaced RGBA8. All wire integers are unsigned and big endian.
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

static int pngUnfilter(Bytef *data, size_t stride, int64_t h) {
    for (int64_t y=0; y<h; ++y, data+=stride) {
        if (!*data) continue;
        if (*data>4) return 0;
        for (size_t x=1; x<stride; ++x) {
            Bytef *p = data+x;
            int a = x>4 ? p[-4] : 0;
            int b = y ? *(p-stride) : 0;
            int c = y && x>4 ? *(p-stride-4) : 0;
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
static OptIoError pngChunks(Stream *r, int64_t left, z_stream *z) {
    Bytef head[8], buf[32768], check[4];
    int done = 0;
    for (;;) {
        OptIoError err = pngTake(r,&left,head,8);
        if (err.present) return err;
        uint32_t n = pngNumber(head);
        int last = !memcmp(head+4,"IEND",4);
        if (last ? n || !done : memcmp(head+4,"IDAT",4) || n>INT32_MAX)
            return ioEncodingError;
        uLong crc = crc32(0,head+4,4);
        while (n) {
            uInt count = n>sizeof buf ? sizeof buf : n;
            err = pngTake(r,&left,buf,count);
            if (err.present) return err;
            crc = crc32(crc,buf,count);
            n -= count;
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
    if (memcmp(head,pngSignature,8) || pngNumber(head+8)!=13 || memcmp(head+12,"IHDR",4) ||
        !raster_dimensions(w,h) || head[24]!=8 || head[25]!=6 || head[26] || head[27] || head[28] ||
        crc32(0,head+12,17)!=pngNumber(head+29)) return (IoResult){&ioEmpty,ioEncodingError};
    z_stream z = {0};
    if (inflateInit(&z)!=Z_OK) return (IoResult){&ioEmpty,ioOpenError};
    size_t stride = 1+4*w;
    z.avail_out = stride*h+1;
    Bytef *data = malloc(z.avail_out);
    if (!data) abort();
    z.next_out = data;
    err = pngChunks(r,limit,&z);
    inflateEnd(&z);
    String *image = &ioEmpty;
    if (!err.present) {
        if (pngUnfilter(data,stride,h))
            image = raster_pack((const char *)data+1,w,h,stride,0,0,0,0).value;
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
