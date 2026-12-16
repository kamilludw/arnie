// Serial translation only. RSS is the process high-water mark at each boundary.
#include <sys/resource.h>
#include <time.h>

static uint64_t profile_clock(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) { perror("clock_gettime"); exit(2); }
    return (uint64_t)t.tv_sec*1000000000 + t.tv_nsec;
}

typedef struct { uint64_t elapsed, calls, bytes, rss; } Phase;

static Phase finish_phase(uint64_t start) {
    Phase p = {profile_clock()-start, allocation_calls, requested_bytes, 0};
    struct rusage usage;
    if (getrusage(RUSAGE_SELF,&usage)) { perror("getrusage"); exit(2); }
    p.rss = usage.ru_maxrss;
#ifndef __APPLE__
    p.rss *= 1024;
#endif
    allocation_calls = requested_bytes = 0;
    return p;
}

static void print_phase(const char *name, Phase p) {
    fprintf(stderr,"\"%s\":{\"elapsed_ns\":%" PRIu64 ",\"allocations\":%" PRIu64
            ",\"requested_bytes\":%" PRIu64 ",\"peak_rss_bytes\":%" PRIu64 "}",
            name,p.elapsed,p.calls,p.bytes,p.rss);
}

static void print_profile(Phase declarations, Phase body) {
    uint64_t bytes = 0;
    for (int i=0; i<input_count; i++) {
        struct stat info;
        if (fstat(fileno(inputs[i].stream),&info)) { perror("fstat"); exit(2); }
        bytes += info.st_size;
    }
    fprintf(stderr,"{\"files\":%d,\"source_bytes\":%" PRIu64 ",\"phases\":{",input_count,bytes);
    print_phase("collect",declarations);
    fputc(',',stderr);
    print_phase("bodies",body);
    fputs("}}\n",stderr);
}
