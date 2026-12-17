// IR: maps
#ifdef ARNIE_MAP_STATS
static size_t growths, probes, max_probe;
static void map_report(void) {
    fprintf(stderr,"growths=%zu probes=%zu max_probe=%zu\\n",growths,probes,max_probe);
}
static void map_growth(void) {
    if (!growths && atexit(map_report)) abort();
    ++growths;
}
static void map_probe(size_t n) {
    probes += n;
    if (n > max_probe) max_probe = n;
}
#else
#define map_growth() ((void)0)
#define map_probe(n) ((void)0)
#endif
