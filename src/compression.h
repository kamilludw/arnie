// macOS system zlib. Require exactly one complete stream through EOF.
#include <zlib.h>

static OptIoError codecRead(Stream *r, z_stream *z, Bytef *buffer, int64_t *left) {
    size_t count = *left < 32768 ? (size_t)*left : 32768;
    if (!count) {
        // Peek for EOF without consuming a byte beyond the input budget.
        int c = fgetc(r->file);
        if (c != EOF && ungetc(c,r->file) != EOF) return ioArgumentError;
        if (c == EOF && feof(r->file) && !ferror(r->file)) return (OptIoError){0};
        r->failed = 1;
        return ioReadError;
    }
    if (count > (size_t)(INT64_MAX - r->offset)) {
        r->failed = 1;
        return ioReadError;
    }
    size_t n = fread(buffer,1,count,r->file);
    r->offset += (int64_t)n;
    *left -= (int64_t)n;
    for (size_t i=0; i<n; ++i) if (buffer[i] == 10) ++r->line;
    if (ferror(r->file) || (n < count && !feof(r->file))) {
        r->failed = 1;
        return ioReadError;
    }
    z->next_in = buffer;
    z->avail_in = (uInt)n;
    return (OptIoError){0};
}

static OptIoError codecTransfer(int64_t reader, int64_t writer, int64_t input,
                                int64_t output, int encode, int bits) {
    Stream *r = ioFile(reader), *w = ioFile(writer);
    if (!r || r->writing || !w || !w->writing || input < 0 || output < 0)
        return ioArgumentError;
    if (r->failed) return ioReadError;
    if (w->failed) return ioWriteError;
    z_stream z = {0};
    int status = encode ? deflateInit2(&z,Z_DEFAULT_COMPRESSION,Z_DEFLATED,bits,8,Z_DEFAULT_STRATEGY)
                        : inflateInit2(&z,bits);
    if (status != Z_OK) return ioOpenError;
    Bytef in[32768], out[32768];
    OptIoError err = {0};
    int eof = 0;
    for (;;) {
        if (!z.avail_in && !eof) {
            err = codecRead(r,&z,in,&input);
            if (err.present) break;
            eof = !z.avail_in;
        }
        z.next_out = out;
        z.avail_out = sizeof out;
        status = encode ? deflate(&z,eof ? Z_FINISH : Z_NO_FLUSH) : inflate(&z,Z_NO_FLUSH);
        size_t n = sizeof out - z.avail_out;
        if ((int64_t)n > output) {
            err = ioArgumentError;
            break;
        }
        if (n) {
            err = ioSubmitBytes(w,(const char *)out,n,0).r1;
            if (err.present) break;
            output -= (int64_t)n;
        }
        if (status == Z_STREAM_END) {
            if (!encode && !z.avail_in && !eof) err = codecRead(r,&z,in,&input);
            if (z.avail_in) err = ioEncodingError;
            break;
        }
        if (status != Z_OK) {
            err = ioEncodingError;
            break;
        }
    }
    int end = encode ? deflateEnd(&z) : inflateEnd(&z);
    return end == Z_OK || err.present ? err : ioEncodingError;
}

static OptIoError ioGzip(int64_t r, int64_t w, int64_t in, int64_t out) {
    return codecTransfer(r,w,in,out,1,31);
}
static OptIoError ioGunzip(int64_t r, int64_t w, int64_t in, int64_t out) {
    return codecTransfer(r,w,in,out,0,31);
}
static OptIoError ioDeflate(int64_t r, int64_t w, int64_t in, int64_t out) {
    return codecTransfer(r,w,in,out,1,-15);
}
static OptIoError ioInflate(int64_t r, int64_t w, int64_t in, int64_t out) {
    return codecTransfer(r,w,in,out,0,-15);
}
static OptIoError ioZlib(int64_t r, int64_t w, int64_t in, int64_t out) {
    return codecTransfer(r,w,in,out,1,15);
}
static OptIoError ioUnzlib(int64_t r, int64_t w, int64_t in, int64_t out) {
    return codecTransfer(r,w,in,out,0,15);
}
