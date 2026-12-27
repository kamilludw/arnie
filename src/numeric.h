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
