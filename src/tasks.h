// Darwin hides these declarations under _POSIX_C_SOURCE.
extern void *pthread_get_stackaddr_np(pthread_t);
extern size_t pthread_get_stacksize_np(pthread_t);

// Measure below the current frame, including its locals. Leave room to report.
static __attribute__((noinline)) int taskStackLow(void) {
    static _Thread_local uintptr_t limit;
    if (!limit) {
        pthread_t self = pthread_self();
        limit = (uintptr_t)pthread_get_stackaddr_np(self) - pthread_get_stacksize_np(self) + 256 * 1024;
    }
    return (uintptr_t)__builtin_frame_address(0) <= limit;
}

static _Thread_local int insideTask;
typedef struct {
    pthread_t thread;
    int started;
    TaskTrace trace;
    const char *kind;
    void *(*fn)(void *);
    void *data;
} Task;

static void tracedCall(Task *t, const char *mode) {
    traceStart(t->trace,t->kind,mode);
    currentTask = t->trace.id;
    t->fn(t->data);
    currentTask = t->trace.parent;
    traceFinish(t->trace);
}

static void *threadCall(void *data) {
    tracedCall(data,"thread");
    return NULL;
}

static void launchTask(Task *t, void *(*fn)(void *), void *data, const char *kind) {
#ifdef ARNIE_HANDLER
    // A handler runs tasks inline. A failed sibling ends the whole scope.
    if (handlerFailed) { t->started = -1; return; }
#endif
    t->trace = traceNew();
    if (t->trace.id) {
        t->fn = fn;
        t->data = data;
        t->kind = kind;
    }
    // Instrumented builds maintain process-wide counters and leak lists.
#if !defined(ARNIE_ARC_STATS) && !defined(ARNIE_LIST_STATS) && !defined(ARNIE_MAP_STATS) && !defined(main) && !defined(ARNIE_DETERMINISTIC)
    // Match the default Darwin main stack for calls and worker stripes.
    pthread_attr_t attr;
    // Keep handler failure and ordinary frame cleanup on the serving thread.
#ifdef ARNIE_HANDLER
    int inlineHandler = handling;
#else
    int inlineHandler = 0;
#endif
    if (!inlineHandler && !insideTask && !pthread_attr_init(&attr)) {
        int started = !pthread_attr_setstacksize(&attr,8 * 1024 * 1024) &&
                      !pthread_create(&t->thread,&attr,t->trace.id ? threadCall : fn,t->trace.id ? t : data);
        pthread_attr_destroy(&attr);
        if (started) {
            t->started = 1;
            return;
        }
    }
#endif
    t->started = 0;
    if (t->trace.id) tracedCall(t,"inline");
    else fn(data);
}

static void joinTask(Task *t) {
    if (t->started < 0) return;
    traceJoin(t->trace,t->started ? &t->thread : NULL);
}
