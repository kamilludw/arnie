// The owner pins the list. Only immutable item bytes cross the thread boundary.
typedef struct {
    size_t count;
    uint64_t ns;
} QueueWait;

typedef struct {
    List source;
    size_t width, capacity, head, count, next;
    unsigned char *ring;
    pthread_t producer;
    pthread_mutex_t lock;
    pthread_cond_t changed;
    int started, stopped;
    TaskTrace trace;
    size_t peak;
    QueueWait full, empty;
} TaskQueue;

static void queueWait(TaskQueue *q, QueueWait *wait) {
    uint64_t start = q->trace.id ? traceNow() : 0;
    if (pthread_cond_wait(&q->changed,&q->lock)) abort();
    if (q->trace.id) {
        ++wait->count;
        wait->ns += traceElapsed(start);
    }
}

// After join, unread slots account for every item discarded at close.
static void queueSummary(TaskQueue *q) {
    if (tracingTasks && q->trace.id)
        fprintf(stderr,"task queue %zu %zu %zu %zu %zu %zu %llu %zu %llu\\n",
                q->trace.id,q->capacity,q->next,q->next-q->count,q->peak,
                q->full.count,(unsigned long long)q->full.ns,
                q->empty.count,(unsigned long long)q->empty.ns);
}

static void *queueProduce(void *data) {
    TaskQueue *q = data;
    traceStart(q->trace,"producer","thread");
    if (pthread_mutex_lock(&q->lock)) abort();
    while (q->next < (size_t)q->source.length) {
        while (!q->stopped && q->count == q->capacity)
            queueWait(q,&q->full);
        if (q->stopped) break;
        size_t tail = (q->head + q->count) % q->capacity;
        memcpy(q->ring + tail*q->width,q->source.store->items + q->next*q->width,q->width);
        ++q->next;
        ++q->count;
        if (q->trace.id && q->count > q->peak) q->peak = q->count;
        if (pthread_cond_signal(&q->changed)) abort();
    }
    if (pthread_mutex_unlock(&q->lock)) abort();
    traceFinish(q->trace);
    return NULL;
}

static void queueOpen(TaskQueue *q, List source, size_t capacity) {
    q->trace = traceNew();
    q->capacity = capacity;
    if (!source.length) {
        traceStart(q->trace,"producer","empty");
        traceFinish(q->trace);
        traceJoin(q->trace,NULL);
        queueSummary(q);
        return;
    }
    arcList(source,1);
    q->source = source;
    q->width = source.store->width;
    q->ring = calloc(capacity,q->width);
    if (!q->ring || pthread_mutex_init(&q->lock,NULL) || pthread_cond_init(&q->changed,NULL)) abort();
#ifdef ARNIE_DETERMINISTIC
    q->started = 0;
#else
    q->started = !pthread_create(&q->producer,NULL,queueProduce,q);
#endif
    if (!q->started) traceStart(q->trace,"producer","pull");
}

static int queueReceive(TaskQueue *q, void *item) {
    if (!q->ring) return 0;
    if (!q->started) {
        // Pull one item on demand, never wait on ourselves.
        if (q->next == (size_t)q->source.length) return 0;
        memcpy(item,q->source.store->items + q->next++*q->width,q->width);
        return 1;
    }
    if (pthread_mutex_lock(&q->lock)) abort();
    while (!q->count && q->next < (size_t)q->source.length)
        queueWait(q,&q->empty);
    int present = q->count != 0;
    if (present) {
        memcpy(item,q->ring + q->head*q->width,q->width);
        q->head = (q->head + 1) % q->capacity;
        --q->count;
        if (pthread_cond_signal(&q->changed)) abort();
    }
    if (pthread_mutex_unlock(&q->lock)) abort();
    return present;
}

static void queueClose(TaskQueue *q) {
    if (!q->ring) return;
    if (q->started) {
        if (pthread_mutex_lock(&q->lock)) abort();
        q->stopped = 1;
        if (pthread_cond_signal(&q->changed) || pthread_mutex_unlock(&q->lock)) abort();
    } else traceFinish(q->trace);
    traceJoin(q->trace,q->started ? &q->producer : NULL);
    queueSummary(q);
    if (pthread_cond_destroy(&q->changed) || pthread_mutex_destroy(&q->lock)) abort();
    arcList(q->source,0);
    free(q->ring);
    q->ring = NULL;
}
