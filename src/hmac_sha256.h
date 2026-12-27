#include <CommonCrypto/CommonDigest.h>
#include <CommonCrypto/CommonHMAC.h>

static String *bytes_hmac_sha256(String *key, String *message,
                                 int line, int column, size_t start, size_t end) {
    unsigned char tag[CC_SHA256_DIGEST_LENGTH];
    CCHmac(kCCHmacAlgSHA256,key->bytes,key->length,message->bytes,message->length,tag);
    Part part = {(const char *)tag,sizeof tag};
    return build_string(&part,1,line,column,start,end);
}
