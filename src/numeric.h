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
