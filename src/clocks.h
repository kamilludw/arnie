#include <time.h>

static OptInt clock_ms(clockid_t id) {
    struct timespec ts;
    int64_t ms;
    if (clock_gettime(id,&ts) ||
        __builtin_mul_overflow(ts.tv_sec,1000,&ms) ||
        __builtin_add_overflow(ms,ts.tv_nsec/1000000,&ms)) return (OptInt){0};
    return (OptInt){1,ms};
}

#ifdef ARNIE_DETERMINISTIC
#ifdef ARNIE_HTTP_THREADS
static _Atomic int64_t testMillis;
#else
static int64_t testMillis;
#endif
static OptInt wall_ms(void) { return (OptInt){1,testMillis}; }
static OptInt monotonic_ms(void) { return wall_ms(); }
#else
static OptInt wall_ms(void) { return clock_ms(CLOCK_REALTIME); }
static OptInt monotonic_ms(void) { return clock_ms(CLOCK_MONOTONIC); }

#endif

static OptInt elapsed_ms(int64_t start, int64_t end) {
    int64_t ms;
    if (end < start || __builtin_sub_overflow(end,start,&ms)) return (OptInt){0};
    return (OptInt){1,ms};
}

// Days since 0001-01-01. Only called for years 1 through 10000.
static int year_start(int year) {
    int n = year-1;
    return 365*n + n/4 - n/100 + n/400;
}

static int month_days(int year, int month) {
    static const int days[] = {31,28,31,30,31,30,31,31,30,31,30,31};
    return days[month-1] + (month == 2 && year%4 == 0 && (year%100 != 0 || year%400 == 0));
}

static int digits_at(const char *p, int n) {
    int v = 0;
    while (n--) {
        if (*p < '0' || *p > '9') return -1;
        v = 10*v + *p++ - '0';
    }
    return v;
}

enum { DAY_MS = 86400000 };
static int valid_stamp(int64_t ms) {
    return ms >= -(int64_t)year_start(1970)*DAY_MS &&
           ms < (int64_t)(year_start(10000)-year_start(1970))*DAY_MS;
}

static OptInt parse_stamp(String *s, int local) {
    const char *p = s->bytes;
    size_t n = s->length;
    if (local ? (n != 19 && n != 23) : (n != 20 && n != 24 && n != 25 && n != 29)) return (OptInt){0};
    if (p[4]!='-' || p[7]!='-' || p[10]!='T' || p[13]!=':' || p[16]!=':') return (OptInt){0};
    int y = digits_at(p,4), m = digits_at(p+5,2), d = digits_at(p+8,2);
    int h = digits_at(p+11,2), min = digits_at(p+14,2), sec = digits_at(p+17,2);
    if (y < 1 || m < 1 || m > 12 || d < 1 || d > month_days(y,m) ||
        h < 0 || h > 23 || min < 0 || min > 59 || sec < 0 || sec > 59) return (OptInt){0};
    int fraction = 0;
    if (n == 23 || n == 24 || n == 29) {
        if (p[19]!='.' || (fraction=digits_at(p+20,3)) < 0) return (OptInt){0};
        p += 4;
        n -= 4;
    }
    if (n == 20) {
        if (p[19]!='Z') return (OptInt){0};
    } else if (!local) {
        int oh = digits_at(p+20,2), om = digits_at(p+23,2);
        if ((p[19]!='+' && p[19]!='-') || p[22]!=':' || oh < 0 || oh > 23 ||
            om < 0 || om > 59) return (OptInt){0};
        min -= (p[19]=='+' ? 1 : -1)*(60*oh+om);
    }
    int days = year_start(y)-year_start(1970)+d-1;
    for (int i=1; i<m; ++i) days += month_days(y,i);
    int64_t ms = (int64_t)days*DAY_MS + ((h*60+min)*60+sec)*1000 + fraction;
    return valid_stamp(ms) ? (OptInt){1,ms} : (OptInt){0};
}

static OptInt parse_time(String *s) { return parse_stamp(s,0); }

static OptString format_time(int64_t ms, int line, int column, size_t start, size_t end) {
    if (!valid_stamp(ms)) return (OptString){0};
    // Shift to a nonnegative epoch before splitting the day and remainder.
    ms += (int64_t)year_start(1970)*DAY_MS;
    int days = (int)(ms/DAY_MS), rest = (int)(ms%DAY_MS);
    int y = 1, hi = 10000;
    while (hi-y > 1) {
        int mid = (hi+y)/2;
        if (year_start(mid) <= days) y = mid;
        else hi = mid;
    }
    days -= year_start(y);
    int m = 1;
    while (days >= month_days(y,m)) {
        days -= month_days(y,m);
        ++m;
    }
    char buf[25];
    if (snprintf(buf,sizeof buf,"%04d-%02d-%02dT%02d:%02d:%02d.%03dZ",
                 y,m,days+1,rest/3600000,rest/60000%60,rest/1000%60,rest%1000) != 24)
        return (OptString){0};
    Part part = {buf,24};
    return (OptString){1,build_string(&part,1,line,column,start,end)};
}

static OptInt parse_duration(String *s) {
    const char *p = s->bytes, *end = p + s->length;
    int negative = p < end && *p == '-';
    if (p < end && (*p == '+' || negative)) ++p;
    if (p == end) return (OptInt){0};
    if (end-p == 1 && *p == '0') return (OptInt){1,0};
    uint64_t limit = (uint64_t)INT64_MAX + negative, total = 0;
    while (p < end) {
        uint64_t whole = 0;
        const char *first = p;
        while (p < end && *p >= '0' && *p <= '9') {
            unsigned digit = *p++ - '0';
            if (whole > (limit-digit)/10) return (OptInt){0};
            whole = whole*10 + digit;
        }
        if (first == p) return (OptInt){0};
        const char *fraction = p;
        if (p < end && *p == '.') {
            fraction = ++p;
            while (p < end && *p >= '0' && *p <= '9') ++p;
            if (fraction == p) return (OptInt){0};
        }
        const char *unit = p;
        if (p == end) return (OptInt){0};
        unsigned scale;
        switch (*p++) {
        case 'h': scale = 3600000; break;
        case 'm':
            if (p < end && *p == 's') { ++p; scale = 1; }
            else scale = 60000;
            break;
        case 's': scale = 1000; break;
        default: return (OptInt){0};
        }
        // Multiply right to left. Every digit below the millisecond must vanish.
        unsigned carry = 0;
        while (unit > fraction) {
            carry += (*--unit - '0') * scale;
            if (carry % 10) return (OptInt){0};
            carry /= 10;
        }
        if (carry > limit-total || whole > (limit-total-carry)/scale) return (OptInt){0};
        total += whole*scale + carry;
    }
    if (total > INT64_MAX) return (OptInt){1,INT64_MIN};
    return (OptInt){1,negative ? -(int64_t)total : (int64_t)total};
}

static String *format_duration(int64_t ms, int line, int column, size_t start, size_t end) {
    uint64_t n = ms < 0 ? 0-(uint64_t)ms : (uint64_t)ms;
    char buf[40];
    int len = 0;
    if (ms < 0) buf[len++] = '-';
    unsigned minutes = n/60000%60, seconds = n/1000%60, fraction = n%1000;
    if (n >= 3600000)
        len += snprintf(buf+len,sizeof buf-len,"%lluh",(unsigned long long)(n/3600000));
    if (minutes) len += snprintf(buf+len,sizeof buf-len,"%um",minutes);
    if (n && n < 1000) len += snprintf(buf+len,sizeof buf-len,"%ums",fraction);
    else if (!n || seconds || fraction) {
        len += snprintf(buf+len,sizeof buf-len,"%u",seconds);
        if (fraction) {
            len += snprintf(buf+len,sizeof buf-len,".%03u",fraction);
            while (buf[len-1] == '0') --len;
        }
        buf[len++] = 's';
    }
    Part part = {buf,len};
    return build_string(&part,1,line,column,start,end);
}
