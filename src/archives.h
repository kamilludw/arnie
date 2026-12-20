// Shared canonical headers for generation and strict validation.
#include <zlib.h>
typedef struct { List r0, r1, r2; OptIoError r3; } IoEntries;
enum { archiveMax = 256*1024*1024, archiveCount = 65534 };
typedef unsigned char Octet;

static int archiveName(const Octet *p, size_t n) {
    if (!n || n > 100 || (n == 1 && *p == '.') || (n == 2 && !memcmp(p,"..",2))) return 0;
    for (size_t i=0; i<n; ++i)
        if (p[i] < 32 || p[i] > 126 || p[i] == '/' || p[i] == 92 || p[i] == ':') return 0;
    return 1;
}

static void tarHeader(Octet *h, const Octet *name, size_t n, unsigned mode, unsigned size) {
    memset(h,0,512);
    memcpy(h,name,n);
    snprintf((char *)h+100,8,"%07o",mode);
    memcpy(h+108,"0000000",8);
    memcpy(h+116,"0000000",8);
    snprintf((char *)h+124,12,"%011o",size);
    memcpy(h+136,"00000000000",12);
    memset(h+148,' ',8);
    h[156] = '0';
    memcpy(h+257,"ustar",5);
    h[263] = h[264] = '0';
    unsigned sum = 0;
    for (int i=0; i<512; ++i) sum += h[i];
    snprintf((char *)h+148,7,"%06o",sum);
}

static void zipPut(Octet *p, uint32_t v) {
    for (int i=0; i<4; ++i) p[i] = (Octet)(v >> (8*i));
}

static uint32_t zipGet(const Octet *p) {
    return p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}

static void zipHeaders(Octet *h, Octet *c, const Octet *name, size_t n,
                       const Octet *data, unsigned size, unsigned mode, unsigned offset) {
    memset(h,0,30);
    zipPut(h,0x04034b50);
    h[4] = 20;
    h[12] = 33; // 1980-01-01
    zipPut(h+14,(uint32_t)crc32(0,data,size));
    zipPut(h+18,size);
    zipPut(h+22,size);
    h[26] = (Octet)n;
    memcpy(h+30,name,n);
    memset(c,0,46);
    zipPut(c,0x02014b50);
    c[4] = 20;
    c[5] = 3;
    memcpy(c+6,h+4,26);
    zipPut(c+38,(0100000u | mode)<<16);
    zipPut(c+42,offset);
    memcpy(c+46,name,n);
}

static void zipEnd(Octet *p, unsigned count, unsigned start, unsigned end) {
    memset(p,0,22);
    zipPut(p,0x06054b50);
    zipPut(p+8,count | count<<16);
    zipPut(p+12,end-start);
    zipPut(p+16,start);
}

static size_t tarBlocks(size_t size) { return 512 + ((size+511)/512)*512; }

static IoResult archivePack(List names, List contents, List modes, int64_t count, int64_t limit, int zip) {
    IoResult bad = {&ioEmpty,ioArgumentError};
    if (names.length != contents.length || names.length != modes.length ||
        names.length > count || names.length > archiveCount || limit < 0) return bad;
    String **ns = names.length ? (String **)names.store->items : NULL;
    String **ds = names.length ? (String **)contents.store->items : NULL;
    int64_t *ms = names.length ? (int64_t *)modes.store->items : NULL;
    size_t start = 0, extra = zip ? 22 : 1024;
    for (int64_t i=0; i<names.length; ++i) {
        size_t size = ds[i]->length, n = ns[i]->length;
        if (!archiveName((const Octet *)ns[i]->bytes,n) || ms[i] < 0 || ms[i] > 0777 ||
            size > archiveMax || size > (uint64_t)limit) return bad;
        limit -= size;
        start += zip ? 30+n+size : tarBlocks(size);
        if (zip) extra += 46+n;
        if (start+extra > archiveMax) return bad;
    }
    Octet *buf = calloc(start+extra,1);
    if (!buf) abort();
    size_t pos = 0, central = start;
    for (int64_t i=0; i<names.length; ++i) {
        const Octet *name = (const Octet *)ns[i]->bytes, *data = (const Octet *)ds[i]->bytes;
        size_t n = ns[i]->length, size = ds[i]->length;
        if (zip) {
            zipHeaders(buf+pos,buf+central,name,n,data,size,ms[i],pos);
            central += 46+n;
            memcpy(buf+pos+30+n,data,size);
            pos += 30+n+size;
        } else {
            tarHeader(buf+pos,name,n,ms[i],size);
            memcpy(buf+pos+512,data,size);
            pos += tarBlocks(size);
        }
    }
    if (zip) zipEnd(buf+central,names.length,start,central);
    Part part = {(char *)buf,start+extra};
    String *result = build_string(&part,1,0,0,0,0);
    free(buf);
    return (IoResult){result,{0}};
}

static void archiveAdd(List *list, void *item, size_t width, int type) {
    List next = list_append(*list,item,width,type);
    arcList(*list,0);
    *list = next;
}

static void archiveEntry(IoEntries *out, const Octet *name, size_t n,
                         const Octet *data, size_t size, int64_t mode) {
    Part a = {(const char *)name,n}, b = {(const char *)data,size};
    String *key = build_string(&a,1,0,0,0,0), *value = build_string(&b,1,0,0,0,0);
    archiveAdd(&out->r0,&key,sizeof key,ARCH_NAME);
    archiveAdd(&out->r1,&value,sizeof value,ARCH_DATA);
    archiveAdd(&out->r2,&mode,sizeof mode,ARCH_MODE);
    arc(key,0);
    arc(value,0);
}

static int archiveZero(const Octet *p, size_t n) {
    for (size_t i=0; i<n; ++i) if (p[i]) return 0;
    return 1;
}

static size_t tarNumber(const Octet *p, int digits) {
    size_t value = 0;
    for (int i=0; i<digits; ++i) {
        if (p[i] < '0' || p[i] > '7') return SIZE_MAX;
        value = value*8 + p[i]-'0';
    }
    return value;
}

static OptIoError tarRead(IoEntries *out, const Octet *p, size_t left, int64_t count, int64_t limit) {
    while (left >= 512 && p[0]) {
        size_t n = 0;
        while (n<100 && p[n]) ++n;
        size_t mode = tarNumber(p+100,7), size = tarNumber(p+124,11);
        if (!archiveName(p,n) || mode > 0777 || size > left || tarBlocks(size) > left)
            return ioEncodingError;
        if (out->r0.length >= count || out->r0.length >= archiveCount || size > (uint64_t)limit)
            return ioArgumentError;
        Octet header[512];
        tarHeader(header,p,n,mode,size);
        if (memcmp(header,p,512) || !archiveZero(p+512+size,tarBlocks(size)-512-size))
            return ioEncodingError;
        archiveEntry(out,p,n,p+512,size,mode);
        limit -= size;
        p += tarBlocks(size);
        left -= tarBlocks(size);
    }
    return left >= 1024 && !(left%512) && archiveZero(p,left) ? (OptIoError){0} : ioEncodingError;
}

static OptIoError zipRead(IoEntries *out, const Octet *p, size_t length, int64_t count, int64_t limit) {
    if (length < 22) return ioEncodingError;
    size_t end = length-22, start = zipGet(p+end+16);
    if (start > end) return ioEncodingError;
    size_t pos = 0, central = start;
    while (pos < start) {
        if (start-pos < 30 || end-central < 46) return ioEncodingError;
        const Octet *name = p+pos+30;
        size_t n = p[pos+26], size = zipGet(p+pos+18);
        unsigned mode = (zipGet(p+central+38)>>16) & 0777;
        if (30+n+size > start-pos || 46+n > end-central || !archiveName(name,n))
            return ioEncodingError;
        if (out->r0.length >= count || out->r0.length >= archiveCount || size > (uint64_t)limit)
            return ioArgumentError;
        Octet h[130], c[146];
        zipHeaders(h,c,name,n,name+n,size,mode,pos);
        if (memcmp(h,p+pos,30+n) || memcmp(c,p+central,46+n)) return ioEncodingError;
        archiveEntry(out,name,n,name+n,size,mode);
        limit -= size;
        central += 46+n;
        pos += 30+n+size;
    }
    Octet footer[22];
    zipEnd(footer,out->r0.length,start,end);
    return central == end && !memcmp(footer,p+end,22) ? (OptIoError){0} : ioEncodingError;
}

static IoEntries archiveRead(String *raw, int64_t count, int64_t limit, int zip) {
    if (raw->length > archiveMax || count < 0 || limit < 0)
        return (IoEntries){.r3=ioArgumentError};
    IoEntries out = {0};
    OptIoError err = (zip ? zipRead : tarRead)(&out,(const Octet *)raw->bytes,raw->length,count,limit);
    if (!err.present) return out;
    arcList(out.r0,0);
    arcList(out.r1,0);
    arcList(out.r2,0);
    return (IoEntries){.r3=err};
}

static IoEntries ioUntar(String *raw, int64_t count, int64_t limit) {
    return archiveRead(raw,count,limit,0);
}
static IoEntries ioUnzip(String *raw, int64_t count, int64_t limit) {
    return archiveRead(raw,count,limit,1);
}
static IoResult ioTar(List names, List contents, List modes, int64_t count, int64_t limit) {
    return archivePack(names,contents,modes,count,limit,0);
}
static IoResult ioZip(List names, List contents, List modes, int64_t count, int64_t limit) {
    return archivePack(names,contents,modes,count,limit,1);
}
