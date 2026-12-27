#include <CommonCrypto/CommonKeyDerivation.h>
#include <arpa/inet.h>
#include <sys/random.h>

// Darwin hides this string.h declaration under _POSIX_C_SOURCE.
extern int timingsafe_bcmp(const void *, const void *, size_t);

// AP01 | big-endian rounds | 16-byte salt | 32-byte derived key
enum { PASSWORD_SALT = 8, PASSWORD_KEY = 24, PASSWORD_SIZE = 56 };

static int password_valid(const String *password, int64_t rounds) {
    return password->length >= 1 && password->length <= 1024 &&
           rounds >= 600000 && rounds <= 1000000;
}

static int password_derive(const String *password, unsigned rounds,
                           const uint8_t *salt, uint8_t *key) {
    return CCKeyDerivationPBKDF(kCCPBKDF2,password->bytes,password->length,
                                salt,16,kCCPRFHmacAlgSHA256,rounds,key,32);
}

static OptBytes password_hash(const String *password, int64_t rounds,
                              int line, int column, size_t start, size_t end) {
    if (!password_valid(password,rounds)) return (OptBytes){0};
    uint8_t record[PASSWORD_SIZE] = "AP01";
    uint32_t cost = htonl((uint32_t)rounds);
    memcpy(record+4,&cost,sizeof cost);
    if (getentropy(record+PASSWORD_SALT,16) != 0 ||
        password_derive(password,(unsigned)rounds,record+PASSWORD_SALT,record+PASSWORD_KEY))
        return (OptBytes){0};
    Part part = {(const char *)record,sizeof record};
    return (OptBytes){1,build_string(&part,1,line,column,start,end)};
}

static OptBool password_verify(const String *password, const String *record) {
    if (record->length != PASSWORD_SIZE || memcmp(record->bytes,"AP01",4))
        return (OptBool){0};
    uint32_t cost;
    memcpy(&cost,record->bytes+4,sizeof cost);
    unsigned rounds = ntohl(cost);
    uint8_t key[32];
    if (!password_valid(password,rounds) ||
        password_derive(password,rounds,(const uint8_t *)record->bytes+PASSWORD_SALT,key))
        return (OptBool){0};
    return (OptBool){1,timingsafe_bcmp(key,record->bytes+PASSWORD_KEY,sizeof key) == 0};
}
