// Darwin hides this string.h declaration under _POSIX_C_SOURCE.
extern int timingsafe_bcmp(const void *, const void *, size_t);

static int bytes_equal_constant_time(const String *a, const String *b) {
    // Only the lengths are public. Compare all nonempty, equal-length buffers.
    if (a->length != b->length) return 0;
    return !a->length || timingsafe_bcmp(a->bytes,b->bytes,a->length) == 0;
}
