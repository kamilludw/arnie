// Audited fixture library. Read-only slices are valid only during the call.
// Every out parameter receives a scalar on success. Nonzero means Argument.
static int fixtureSign(int64_t value, int64_t *out) {
    *out = (value > 0) - (value < 0);
    return 0;
}

static int fixtureCount(const unsigned char *data, size_t size, int64_t byte, int64_t *out) {
    if (byte < 0 || byte > 255 || size > INT64_MAX) return 1;
    int64_t count = 0;
    for (size_t i=0; i<size; ++i) count += data[i] == byte;
    *out = count;
    return 0;
}

static int fixtureAt(const unsigned char *data, size_t size, int64_t index, int64_t *out) {
    if (index < 0 || (uint64_t)index >= size) return 1;
    *out = data[index];
    return 0;
}
