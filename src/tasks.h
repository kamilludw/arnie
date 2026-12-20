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
    t->trace = traceNew();
    if (t->trace.id) {
        t->fn = fn;
        t->data = data;
        t->kind = kind;
    }
    // Instrumented builds maintain process-wide counters and leak lists.
#if !defined(ARNIE_ARC_STATS) && !defined(ARNIE_LIST_STATS) && !defined(ARNIE_MAP_STATS) && !defined(main) && !defined(ARNIE_DETERMINISTIC)
    if (!insideTask && !pthread_create(&t->thread,NULL,t->trace.id ? threadCall : fn,t->trace.id ? t : data)) {
        t->started = 1;
        return;
    }
#endif
    t->started = 0;
    if (t->trace.id) tracedCall(t,"inline");
    else fn(data);
}

static void joinTask(Task *t) {
    traceJoin(t->trace,t->started ? &t->thread : NULL);
}
