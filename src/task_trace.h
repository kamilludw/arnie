#include <pthread.h>
#include <time.h>

// One namespace for calls, worker stripes and queue producers. Zero is the root.
typedef struct {
    size_t id, parent;
} TaskTrace;

#ifndef ARNIE_EXEC_TRACE
static _Thread_local size_t currentTask;
#endif
static int tracingTasks;

static void traceConfig(void) {
#ifndef ARNIE_CASE
    // Case runners reserve stderr for the private failure record.
    const char *flag = getenv("ARNIE_TASK_TRACE");
    tracingTasks = flag && !strcmp(flag,"1");
#endif
}

static TaskTrace traceNew(void) {
    static pthread_once_t once = PTHREAD_ONCE_INIT;
    static _Atomic size_t next;
    pthread_once(&once,traceConfig);
#ifndef ARNIE_EXEC_TRACE
    if (!tracingTasks) return (TaskTrace){0};
#endif
    return (TaskTrace){++next,currentTask};
}

static void traceStart(TaskTrace t, const char *kind, const char *mode) {
#ifdef ARNIE_EXEC_TRACE
    traceRecord(kind,t.id,t.parent);
#endif
    if (tracingTasks && t.id) fprintf(stderr,"task start %zu %zu %s %s\\n",t.id,t.parent,kind,mode);
}

static void traceFinish(TaskTrace t) {
#ifdef ARNIE_EXEC_TRACE
    traceRecord("finish",t.id,t.parent);
#endif
    if (tracingTasks && t.id) fprintf(stderr,"task finish %zu\\n",t.id);
}

static uint64_t traceNow(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC,&ts)) return 0;
    return (uint64_t)ts.tv_sec*1000000000 + ts.tv_nsec;
}

static uint64_t traceElapsed(uint64_t start) {
    uint64_t end = traceNow();
    return start && end >= start ? end-start : 0;
}

static void traceJoined(TaskTrace t, uint64_t start) {
#ifdef ARNIE_EXEC_TRACE
    traceRecord("join",t.id,t.parent);
#endif
    if (tracingTasks && t.id) fprintf(stderr,"task join %zu %zu %llu\\n",t.id,t.parent,
                      (unsigned long long)traceElapsed(start));
}

static void traceJoin(TaskTrace t, pthread_t *thread) {
    uint64_t start = t.id && thread ? traceNow() : 0;
    if (thread && pthread_join(*thread,NULL)) abort();
    traceJoined(t,start);
}
