// A physical line holds at most 76 bytes followed by CRLF.
static int quotedDigit(int c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

// Decode in place. Only a literal '=' directly before CRLF joins lines.
static OptIoError quotedLine(char *line, size_t *n, int terminated) {
    size_t end = *n, used = 0;
    int soft = terminated && end && line[end-1] == '=';
    if (soft) --end;
    else while (end && (line[end-1] == ' ' || line[end-1] == 9)) --end;
    for (size_t i=0; i<end; ++i) {
        if (line[i] != '=') {
            line[used++] = line[i];
            continue;
        }
        if (end-i < 3) return ioEncodingError;
        int hi = quotedDigit(line[i+1]), lo = quotedDigit(line[i+2]);
        if (hi < 0 || lo < 0) return ioEncodingError;
        line[used++] = (char)(hi*16 + lo);
        i += 2;
    }
    if (terminated && !soft) {
        line[used++] = 13;
        line[used++] = 10;
    }
    *n = used;
    return (OptIoError){0};
}

static OptIoError quotedFlush(Stream *w, char *line, size_t n, int64_t *left) {
    if ((int64_t)n > *left) return ioArgumentError;
    *left -= (int64_t)n;
    return n ? ioSubmitBytes(w,line,n,0).r1 : (OptIoError){0};
}

static OptIoError quotedTransfer(int64_t reader, int64_t writer, int64_t input,
                                 int64_t output, int encode) {
    Stream *r = ioFile(reader), *w = ioFile(writer);
    if (!r || r->writing || !w || !w->writing || input < 0 || output < 0)
        return ioArgumentError;
    if (r->failed) return ioReadError;
    if (w->failed) return ioWriteError;
    char line[78];
    size_t n = 0;
    int cr = 0;
    for (;;) {
        if (!input) {
            // A byte past the budget belongs to the caller.
            int peek = fgetc(r->file);
            if (peek != EOF && ungetc(peek,r->file) != EOF) return ioArgumentError;
            if (peek != EOF || ferror(r->file) || !feof(r->file)) {
                r->failed = 1;
                return ioReadError;
            }
            break;
        }
        int c = ioReadByte(r);
        if (c == EOF) {
            if (r->failed) return ioReadError;
            break;
        }
        --input;
        if (c == 10) ++r->line;
        if (encode) {
            int literal = c >= 33 && c <= 126 && c != '=';
            if (n + (literal ? 1 : 3) > 75) {
                line[n++] = '=';
                line[n++] = 13;
                line[n++] = 10;
                OptIoError err = quotedFlush(w,line,n,&output);
                if (err.present) return err;
                n = 0;
            }
            if (literal) line[n++] = (char)c;
            else {
                static const char hex[] = "0123456789ABCDEF";
                line[n++] = '=';
                line[n++] = hex[c >> 4];
                line[n++] = hex[c & 15];
            }
        } else if (cr) {
            if (c != 10) return ioEncodingError;
            OptIoError err = quotedLine(line,&n,1);
            if (err.present) return err;
            err = quotedFlush(w,line,n,&output);
            if (err.present) return err;
            n = cr = 0;
        } else if (c == 13) cr = 1;
        else {
            if (n == 76 || (c != 9 && (c < 32 || c > 126))) return ioEncodingError;
            line[n++] = (char)c;
        }
    }
    if (cr) return ioEncodingError;
    if (!encode) {
        OptIoError err = quotedLine(line,&n,0);
        if (err.present) return err;
    }
    return quotedFlush(w,line,n,&output);
}

static OptIoError ioQuotedEncode(int64_t r, int64_t w, int64_t in, int64_t out) {
    return quotedTransfer(r,w,in,out,1);
}
static OptIoError ioQuotedDecode(int64_t r, int64_t w, int64_t in, int64_t out) {
    return quotedTransfer(r,w,in,out,0);
}
