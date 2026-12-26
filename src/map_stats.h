// IR: maps
#ifdef ARNIE_MAP_STATS
#ifdef ARNIE_HTTP_THREADS
static _Atomic size_t growths, probes, max_probe;
#else
static size_t growths, probes, max_probe;
#endif
static void map_report(void) {
    fprintf(stderr,"growths=%zu probes=%zu max_probe=%zu\\n",growths,probes,max_probe);
}
static void map_growth(void) {
    if (!growths++ && atexit(map_report)) abort();
}
static void map_probe(size_t n) {
    probes += n;
#ifdef ARNIE_HTTP_THREADS
    size_t old = max_probe;
    while (n > old && !atomic_compare_exchange_weak(&max_probe,&old,n)) {}
#else
    if (n > max_probe) max_probe = n;
#endif
}
#else
#define map_growth() ((void)0)
#define map_probe(n) ((void)0)
#endif
