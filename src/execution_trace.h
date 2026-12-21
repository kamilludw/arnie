#define ARNIE_EXEC_TRACE 1
#include <pthread.h>
#include <time.h>

typedef struct {
    const char *event;
    uint64_t ns;
    size_t id, parent;
} ExecutionEvent;

static ExecutionEvent events[1024];
static size_t eventCount, dropped;
static uint64_t runOrigin, translated;
static _Thread_local size_t currentTask;

static uint64_t eventClock(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) { perror("clock_gettime"); exit(2); }
    return (uint64_t)t.tv_sec*1000000000 + t.tv_nsec;
}

// The emitter defines this after checking the final body.
static void traceBegin(void);

static void traceRecord(const char *name, size_t id, size_t parent) {
    static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
    pthread_mutex_lock(&lock);
    if (eventCount < sizeof events / sizeof *events) {
        uint64_t ns = translated + (eventClock()-runOrigin);
        events[eventCount++] = (ExecutionEvent){name,ns,id,parent};
    } else if (dropped != SIZE_MAX) dropped++;
    pthread_mutex_unlock(&lock);
}

static void traceInit(uint64_t bodies, uint64_t end) {
    events[eventCount++] = (ExecutionEvent){"collect",0,0,0};
    events[eventCount++] = (ExecutionEvent){"bodies",bodies,0,0};
    events[eventCount++] = (ExecutionEvent){"translated",end,0,0};
    events[eventCount++] = (ExecutionEvent){"run",end,0,0};
    translated = end;
    runOrigin = eventClock();
}

// All structured children have joined before the entry point returns.
static void traceReport(void) {
    fprintf(stderr,"{\"dropped\":%zu,\"events\":[",dropped);
    for (size_t i=0; i<eventCount; i++) {
        ExecutionEvent e = events[i];
        fprintf(stderr,"%s{\"event\":\"%s\",\"ns\":%llu,\"id\":%zu,\"parent\":%zu}",
                i ? "," : "",e.event,(unsigned long long)e.ns,e.id,e.parent);
    }
    fputs("]}\n",stderr);
}
