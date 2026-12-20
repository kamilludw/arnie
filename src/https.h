// Each GET owns one easy handle and one bounded binary response.
#include <curl/curl.h>

typedef struct { size_t used; char data[65536]; } HttpsBody;

static size_t httpsWrite(char *data, size_t size, size_t count, void *context) {
    HttpsBody *body = context;
    if (!size || count > (sizeof body->data - body->used)/size) return 0;
    memcpy(body->data + body->used,data,size*count);
    body->used += size*count;
    return size*count;
}

static IoResult ioHttpsGet(int64_t port, String *path, String *ca, int64_t ms) {
    if (port < 1 || port > 65535 || ms < 0 || ms > INT32_MAX ||
        !ca->length || memchr(ca->bytes,0,ca->length) ||
        !path->length || path->length > 4096 || path->bytes[0] != '/' ||
        (path->length > 1 && path->bytes[1] == '/'))
        return (IoResult){&ioEmpty,ioArgumentError};
    for (size_t i=0; i<path->length; i++) {
        unsigned char c = path->bytes[i];
        if (c <= 32 || c >= 127 || c == '#' || c == 92)
            return (IoResult){&ioEmpty,ioArgumentError};
    }
    if (!ms) return (IoResult){&ioEmpty,ioTimeoutError};
    CURL *curl = curl_easy_init();
    IoResult result = {&ioEmpty,ioOpenError};
    if (!curl) return result;
    HttpsBody body;
    body.used = 0;
    char url[64];
    snprintf(url,sizeof url,"https://127.0.0.1:%d/",(int)port);
    // Keep the authority fixed and pass the validated target separately.
    if (curl_easy_setopt(curl,CURLOPT_URL,url) ||
        curl_easy_setopt(curl,CURLOPT_REQUEST_TARGET,path->bytes) ||
        curl_easy_setopt(curl,CURLOPT_HTTP_VERSION,(long)CURL_HTTP_VERSION_1_1) ||
        curl_easy_setopt(curl,CURLOPT_PROXY,"") ||
        curl_easy_setopt(curl,CURLOPT_FOLLOWLOCATION,0L) ||
        curl_easy_setopt(curl,CURLOPT_CAINFO,ca->bytes) ||
        curl_easy_setopt(curl,CURLOPT_CAPATH,(char *)NULL) ||
        curl_easy_setopt(curl,CURLOPT_SSL_VERIFYPEER,1L) ||
        curl_easy_setopt(curl,CURLOPT_SSL_VERIFYHOST,2L) ||
        curl_easy_setopt(curl,CURLOPT_SSLVERSION,(long)CURL_SSLVERSION_TLSv1_2) ||
        curl_easy_setopt(curl,CURLOPT_TIMEOUT_MS,(long)ms) ||
        curl_easy_setopt(curl,CURLOPT_NOSIGNAL,1L) ||
        curl_easy_setopt(curl,CURLOPT_WRITEFUNCTION,httpsWrite) ||
        curl_easy_setopt(curl,CURLOPT_WRITEDATA,&body)) goto done;
    CURLcode code = curl_easy_perform(curl);
    long status;
    if (code == CURLE_OPERATION_TIMEDOUT) result.r1 = ioTimeoutError;
    else if (code == CURLE_WRITE_ERROR || code == CURLE_PARTIAL_FILE || code == CURLE_RECV_ERROR)
        result.r1 = ioReadError;
    else if (code == CURLE_OK) {
        if (curl_easy_getinfo(curl,CURLINFO_RESPONSE_CODE,&status) || status < 200 || status >= 300)
            result.r1 = ioReadError;
        else {
            Part p = {body.data,body.used};
            result = (IoResult){build_string(&p,1,0,0,0,0),{0}};
        }
    }
done:
    curl_easy_cleanup(curl);
    return result;
}
