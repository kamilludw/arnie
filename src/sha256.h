#include <CommonCrypto/CommonDigest.h>

static String *bytes_sha256(String *s, int line, int column, size_t start, size_t end) {
    CC_SHA256_CTX context;
    unsigned char digest[CC_SHA256_DIGEST_LENGTH];
    CC_SHA256_Init(&context);
    // CC_LONG is 32 bits even when size_t is wider.
    for (size_t offset=0; offset<s->length;) {
        size_t n = s->length-offset;
        if (n > 65536) n = 65536;
        CC_SHA256_Update(&context,s->bytes+offset,(CC_LONG)n);
        offset += n;
    }
    CC_SHA256_Final(digest,&context);
    Part part = {(const char *)digest,sizeof digest};
    return build_string(&part,1,line,column,start,end);
}
