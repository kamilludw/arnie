// Each exchange owns one easy handle and one bounded binary response.
#include <curl/curl.h>
#include <strings.h>

typedef struct { size_t used, limit, headers; char data[65536]; } HttpsBody;

static size_t httpsWrite(char *data, size_t size, size_t count, void *context) {
    HttpsBody *body = context;
    if (!size || count > (body->limit - body->used)/size) return 0;
    memcpy(body->data + body->used,data,size*count);
    body->used += size*count;
    return size*count;
}

typedef struct { int64_t r0; String *r1; OptIoError r2; } IoResponse;

static size_t httpsHeader(char *data, size_t size, size_t count, void *context) {
    HttpsBody *body = context;
    (void)data;
    if (!size || count > (8192 - body->headers)/size) return 0;
    body->headers += size*count;
    return size*count;
}

static IoResponse httpsTransfer(const char *url, const char *target, const char *method,
                                struct curl_slist *fields, String *upload, String *ca,
                                int64_t ms, size_t limit) {
    CURL *curl = curl_easy_init();
    IoResponse result = {0,&ioEmpty,ioOpenError};
    if (!curl) return result;
    HttpsBody body;
    body.used = body.headers = 0;
    body.limit = limit;
    if (target && curl_easy_setopt(curl,CURLOPT_REQUEST_TARGET,target)) goto done;
    if (ca->length && (curl_easy_setopt(curl,CURLOPT_CAINFO,ca->bytes) ||
                       curl_easy_setopt(curl,CURLOPT_CAPATH,(char *)NULL))) goto done;
    if (method) {
        if (curl_easy_setopt(curl,CURLOPT_CUSTOMREQUEST,method) ||
            curl_easy_setopt(curl,CURLOPT_HTTPHEADER,fields) ||
            curl_easy_setopt(curl,CURLOPT_HEADERFUNCTION,httpsHeader) ||
            curl_easy_setopt(curl,CURLOPT_HEADERDATA,&body)) goto done;
        if (!strcmp(method,"HEAD")) {
            if (curl_easy_setopt(curl,CURLOPT_NOBODY,1L)) goto done;
        } else if (strcmp(method,"GET")) {
            if (curl_easy_setopt(curl,CURLOPT_POSTFIELDSIZE,(long)upload->length) ||
                curl_easy_setopt(curl,CURLOPT_POSTFIELDS,upload->bytes)) goto done;
        }
    }
    if (curl_easy_setopt(curl,CURLOPT_URL,url) ||
        curl_easy_setopt(curl,CURLOPT_HTTP_VERSION,(long)CURL_HTTP_VERSION_1_1) ||
        curl_easy_setopt(curl,CURLOPT_PROXY,"") ||
        curl_easy_setopt(curl,CURLOPT_FOLLOWLOCATION,0L) ||
        curl_easy_setopt(curl,CURLOPT_SSL_VERIFYPEER,1L) ||
        curl_easy_setopt(curl,CURLOPT_SSL_VERIFYHOST,2L) ||
        curl_easy_setopt(curl,CURLOPT_SSLVERSION,(long)CURL_SSLVERSION_TLSv1_2) ||
        curl_easy_setopt(curl,CURLOPT_TIMEOUT_MS,(long)ms) ||
        curl_easy_setopt(curl,CURLOPT_NOSIGNAL,1L) ||
        curl_easy_setopt(curl,CURLOPT_WRITEFUNCTION,httpsWrite) ||
        curl_easy_setopt(curl,CURLOPT_WRITEDATA,&body)) goto done;
    CURLcode code = curl_easy_perform(curl);
    long status;
    if (code == CURLE_OPERATION_TIMEDOUT) result.r2 = ioTimeoutError;
    else if (code == CURLE_WRITE_ERROR || code == CURLE_PARTIAL_FILE || code == CURLE_RECV_ERROR)
        result.r2 = ioReadError;
    else if (method && code == CURLE_URL_MALFORMAT) result.r2 = ioArgumentError;
    else if (code == CURLE_OK) {
        if (curl_easy_getinfo(curl,CURLINFO_RESPONSE_CODE,&status) ||
            status < 200 || status >= (method ? 600 : 300))
            result.r2 = ioReadError;
        else {
            Part p = {body.data,body.used};
            result = (IoResponse){status,build_string(&p,1,0,0,0,0),{0}};
        }
    }
done:
    curl_easy_cleanup(curl);
    return result;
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
    char url[64];
    snprintf(url,sizeof url,"https://127.0.0.1:%d/",(int)port);
    IoResponse r = httpsTransfer(url,path->bytes,NULL,NULL,NULL,ca,ms,65536);
    return (IoResult){r.r1,r.r2};
}

#ifdef ARNIE_HTTPS_REQUEST
static int httpsField(String *field) {
    static const char tokens[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&'*+-.^_`|~";
    static const char *reserved[] = {"Host","Connection","Content-Length","Transfer-Encoding",
                                     "Trailer","Upgrade","Expect"};
    size_t n = strspn(field->bytes,tokens);
    if (!n || n >= field->length || field->bytes[n] != ':') return 0;
    for (size_t i=0; i<sizeof reserved/sizeof *reserved; i++)
        if (strlen(reserved[i]) == n && !strncasecmp(field->bytes,reserved[i],n)) return 0;
    int value = 0;
    for (size_t i=n+1; i<field->length; i++) {
        unsigned char c = field->bytes[i];
        if (c == 9 || c == 32) continue;
        if (c < 32 || c >= 127) return 0;
        value = 1;
    }
    return value;
}

static IoResponse ioHttpsRequest(String *method, String *url, List headers, String *upload,
                                 String *ca, int64_t ms, int64_t limit) {
    IoResponse invalid = {0,&ioEmpty,ioArgumentError};
    if (ms < 0 || ms > INT32_MAX || limit < 0 || limit > 65536 || upload->length > 65536 ||
        memchr(ca->bytes,0,ca->length) || memchr(method->bytes,0,method->length) ||
        url->length <= 8 || url->length > 4096 || strncmp(url->bytes,"https://",8)) return invalid;
    const char *m = method->bytes;
    if (!strcmp(m,"GET") || !strcmp(m,"HEAD")) {
        if (upload->length) return invalid;
    } else if (strcmp(m,"POST") && strcmp(m,"PUT") && strcmp(m,"PATCH") &&
               strcmp(m,"DELETE") && strcmp(m,"OPTIONS")) return invalid;
    size_t authority = strcspn(url->bytes+8,"/?");
    if (!authority || memchr(url->bytes+8,'@',authority)) return invalid;
    for (size_t i=8; i<url->length; i++) {
        unsigned char c = url->bytes[i];
        if (c <= 32 || c >= 127 || c == '#' || c == 92) return invalid;
    }
    size_t left = 8192;
    for (int64_t i=0; i<headers.length; i++) {
        String *s = ((String **)headers.store->items)[i];
        if (s->length+2 > left || !httpsField(s)) return invalid;
        left -= s->length+2;
    }
    if (!ms) return (IoResponse){0,&ioEmpty,ioTimeoutError};
    struct curl_slist *fields = NULL;
    for (int64_t i=0; i<headers.length; i++) {
        String *s = ((String **)headers.store->items)[i];
        struct curl_slist *next = curl_slist_append(fields,s->bytes);
        if (!next) {
            curl_slist_free_all(fields);
            return (IoResponse){0,&ioEmpty,ioOpenError};
        }
        fields = next;
    }
    IoResponse r = httpsTransfer(url->bytes,NULL,m,fields,upload,ca,ms,(size_t)limit);
    curl_slist_free_all(fields);
    return r;
}
#endif
