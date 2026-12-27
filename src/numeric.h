// Check the round trip with the existing range guard before any integer cast.
static OptFloat exact_float(int64_t n) {
    double x = to_float(n);
    OptInt back = to_int(x);
    if (back.present && back.value == n) return (OptFloat){1,x};
    return (OptFloat){0};
}

static OptInt exact_int(double x) {
    OptInt n = to_int(x);
    if (n.present && to_float(n.value) == x) return n;
    return (OptInt){0};
}

static OptFloat finite_result(double x) {
    if (isfinite(x)) return (OptFloat){1,x};
    return (OptFloat){0};
}

#include <locale.h>

static OptFloat parse_float(String *s) {
    // Restrict strtod to decimal syntax. Check every byte, including embedded NUL.
    if (!s->length) return (OptFloat){0};
    for (size_t i=0; i<s->length; ++i) {
        char c = s->bytes[i];
        if ((c < '0' || c > '9') && c != '+' && c != '-' && c != '.' && c != 'e' && c != 'E')
            return (OptFloat){0};
    }
    locale_t decimal = newlocale(LC_NUMERIC_MASK,"C",(locale_t)0);
    if (!decimal) return (OptFloat){0};
    locale_t previous = uselocale(decimal);
    if (!previous) {
        freelocale(decimal);
        return (OptFloat){0};
    }
    char *end;
    double x = strtod(s->bytes,&end);
    if (!uselocale(previous)) abort();
    freelocale(decimal);
    // ERANGE can also signal a valid subnormal or signed zero.
    if (end != s->bytes + s->length) return (OptFloat){0};
    return finite_result(x);
}

// Find the fewest significant digits, then choose the point placement.
// Scientific binary64 text fits in 24 bytes plus its terminator.
static Part shortest_part(char *buf, double x) {
    if (!isfinite(x) || x == 0) return float_part(buf,x);
    double magnitude = fabs(x);
    int power;
    int asymmetric = frexp(magnitude,&power) == 0.5 && magnitude > DBL_MIN;
    char text[32], *e;
    for (int digits=1; ; ++digits) {
        if (digits > 17) abort();
        int n = snprintf(text,sizeof text,"%.*e",digits-1,magnitude);
        if (n < 0 || (size_t)n >= sizeof text) abort();
        e = strchr(text,'e');
        if (strtod(text,NULL) == magnitude) break;
        // A power of two has a wider interval above it. Try the next
        // decimal too. A carry would end in zero and use fewer digits.
        if (asymmetric && e[-1] != '9') {
            ++e[-1];
            if (strtod(text,NULL) == magnitude) break;
        }
    }
    char *out = buf;
    if (x < 0) *out++ = '-';
    int exponent = atoi(e+1);
    if (exponent < -4 || exponent >= 16) {
        strcpy(out,text);
        return (Part){buf,strlen(buf)};
    }
    // Copy the chosen digits directly so there is no second rounding.
    if (exponent < 0) {
        *out++ = '0';
        *out++ = '.';
        for (int i=-1; i>exponent; --i) *out++ = '0';
    }
    int place = exponent;
    for (char *p=text; p<e; ++p) {
        if (*p == '.') continue;
        if (exponent >= 0 && place == -1) *out++ = '.';
        *out++ = *p;
        --place;
    }
    while (place-- >= 0) *out++ = '0';
    return (Part){buf,(size_t)(out-buf)};
}

static String *from_float_shortest(double x, int line, int column, size_t start, size_t end) {
    locale_t decimal = newlocale(LC_NUMERIC_MASK,"C",(locale_t)0);
    if (!decimal) abort();
    locale_t previous = uselocale(decimal);
    if (!previous) abort();
    char buf[32];
    Part part = shortest_part(buf,x);
    if (!uselocale(previous)) abort();
    freelocale(decimal);
    return build_string(&part,1,line,column,start,end);
}

static OptFloat checked_sqrt(double x) {
    if (!isfinite(x) || x < 0) return (OptFloat){0};
    return finite_result(sqrt(x));
}

static OptFloat checked_log(double x) {
    if (!isfinite(x) || x <= 0) return (OptFloat){0};
    return finite_result(log(x));
}

static OptFloat checked_exp(double x) {
    if (!isfinite(x)) return (OptFloat){0};
    return finite_result(exp(x));
}

static OptFloat checked_sin(double x) {
    if (!isfinite(x)) return (OptFloat){0};
    return finite_result(sin(x));
}

static OptFloat checked_cos(double x) {
    if (!isfinite(x)) return (OptFloat){0};
    return finite_result(cos(x));
}

static OptFloat checked_hypot(double x, double y) {
    if (!isfinite(x) || !isfinite(y)) return (OptFloat){0};
    return finite_result(hypot(x,y));
}

static OptFloat checked_atan2(double y, double x) {
    if (!isfinite(y) || !isfinite(x)) return (OptFloat){0};
    return finite_result(atan2(y,x));
}

static OptFloat checked_asin(double x) {
    if (!isfinite(x) || fabs(x) > 1) return (OptFloat){0};
    return finite_result(asin(x));
}

static OptFloat checked_acos(double x) {
    if (!isfinite(x) || fabs(x) > 1) return (OptFloat){0};
    return finite_result(acos(x));
}

static OptFloat checked_atan(double x) {
    if (!isfinite(x)) return (OptFloat){0};
    return finite_result(atan(x));
}

static OptFloat checked_tan(double x) {
    if (!isfinite(x)) return (OptFloat){0};
    return finite_result(tan(x));
}

static OptFloat checked_pow(double x, double y) {
    if (!isfinite(x) || !isfinite(y)) return (OptFloat){0};
    if ((x < 0 && y != trunc(y)) || (x == 0 && y < 0)) return (OptFloat){0};
    return finite_result(pow(x,y));
}

static OptFloat checked_cbrt(double x) {
    if (!isfinite(x)) return (OptFloat){0};
    return finite_result(cbrt(x));
}
