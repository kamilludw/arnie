static _Thread_local int insideTask;
typedef struct TaskSlot TaskSlot;
typedef struct {
    pthread_t thread;
    TaskSlot *slot;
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
    startSmall();
    Task *t = data;
    if (t->trace.id) tracedCall(t,"thread");
    else t->fn(t->data);
    finishSmall();
    return NULL;
}

// Keep a slot reserved until the parent acknowledges completion. Never
// queue work behind a worker that might itself be waiting for a child.
struct TaskSlot {
    pthread_t thread;
    pthread_cond_t changed;
    Task *job;
    int done;
};
static TaskSlot taskSlots[32];
static pthread_mutex_t taskLock = PTHREAD_MUTEX_INITIALIZER;
static int pooled, direct, stopping, warmed;

static void *taskLoop(void *data) {
    TaskSlot *s = data;
    if (pthread_mutex_lock(&taskLock)) abort();
    for (;;) {
        while (!stopping && (!s->job || s->done))
            if (pthread_cond_wait(&s->changed,&taskLock)) abort();
        if (stopping) break;
        Task *t = s->job;
        if (pthread_mutex_unlock(&taskLock)) abort();
        threadCall(t);
        if (pthread_mutex_lock(&taskLock)) abort();
        s->done = 1;
        if (pthread_cond_signal(&s->changed)) abort();
    }
    if (pthread_mutex_unlock(&taskLock)) abort();
    return NULL;
}

static void stopTasks(void) {
    // A trap can call exit from a child. Never wait on that failing graph.
    if (insideTask) return;
    if (pthread_mutex_lock(&taskLock)) abort();
    stopping = 1;
    for (int i=0; i<pooled; i++)
        if (pthread_cond_signal(&taskSlots[i].changed)) abort();
    if (pthread_mutex_unlock(&taskLock)) abort();
    for (int i=0; i<pooled; i++)
        if (pthread_join(taskSlots[i].thread,NULL) || pthread_cond_destroy(&taskSlots[i].changed)) abort();
}

static int startThread(pthread_t *thread, void *(*fn)(void *), void *data) {
    pthread_attr_t attr;
    if (pthread_attr_init(&attr)) return 0;
    int ok = !pthread_attr_setstacksize(&attr,8 * 1024 * 1024) &&
             !pthread_create(thread,&attr,fn,data);
    pthread_attr_destroy(&attr);
    return ok;
}

// Under taskLock. A single outer group pays only for ordinary pthreads.
// Subsequent groups and parallel children share the same remaining budget.
static int dispatchTask(Task *t) {
    if (!insideTask && !warmed) {
        if (direct+pooled == 32 || !startThread(&t->thread,threadCall,t)) return 0;
        direct++;
        return 1;
    }
    int i = 0;
    while (i<pooled && taskSlots[i].job) i++;
    TaskSlot *s = &taskSlots[i];
    if (i == pooled) {
        if (direct+pooled == 32 || pthread_cond_init(&s->changed,NULL)) return 0;
        if (!startThread(&s->thread,taskLoop,s)) {
            if (pthread_cond_destroy(&s->changed)) abort();
            return 0;
        }
        if (!pooled && atexit(stopTasks)) abort();
        pooled++;
    }
    s->done = 0;
    s->job = t;
    t->slot = s;
    if (pthread_cond_signal(&s->changed)) abort();
    return 1;
}

static void launchTask(Task *t, void *(*fn)(void *), void *data, const char *kind, size_t width) {
#ifdef ARNIE_HANDLER
    // A handler runs tasks inline. A failed sibling ends the whole scope.
    if (handlerFailed) { t->started = -1; return; }
#endif
    *t = (Task){.trace=traceNew(),.fn=fn,.data=data,.kind=kind};
    // Instrumented builds maintain process-wide counters and leak lists.
#if !defined(ARNIE_ARC_STATS) && !defined(ARNIE_LIST_STATS) && !defined(ARNIE_MAP_STATS) && !defined(main) && !defined(ARNIE_DETERMINISTIC)
    int inlineOnly = insideTask && width == 1;
#ifdef ARNIE_HANDLER
    inlineOnly |= handling;
#endif
    if (!inlineOnly) {
        if (pthread_mutex_lock(&taskLock)) abort();
        t->started = dispatchTask(t);
        if (pthread_mutex_unlock(&taskLock)) abort();
        if (t->started) return;
    }
#endif
    if (t->trace.id) tracedCall(t,"inline");
    else fn(data);
}

static void joinTask(Task *t) {
    if (t->started < 0) return;
    if (!t->started) { traceJoin(t->trace,NULL); return; }
    uint64_t start = t->trace.id ? traceNow() : 0;
    TaskSlot *s = t->slot;
    if (!s && pthread_join(t->thread,NULL)) abort();
    if (pthread_mutex_lock(&taskLock)) abort();
    if (s) {
        while (!s->done)
            if (pthread_cond_wait(&s->changed,&taskLock)) abort();
        s->job = NULL;
    } else {
        direct--;
        warmed = 1;
    }
    if (pthread_mutex_unlock(&taskLock)) abort();
    traceJoined(t->trace,start);
}
