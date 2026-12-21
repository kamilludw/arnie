// Equal positions map one source escape to one decoded byte, including NUL.
static const char literal_codes[] = "0nrt\"\\{}";
static const char literal_bytes[] = "\0\n\r\t\"\\{}";

static int literal_decode(unsigned char code) {
    const char *p = memchr(literal_codes,code,sizeof literal_codes-1);
    return p ? literal_bytes[p-literal_codes] : -1;
}
