// The owner pins the list. Only immutable item bytes cross the thread boundary.
typedef struct {
    List source;
    size_t width, capacity, head, count, next;
    unsigned char *ring;
    pthread_t producer;
    pthread_mutex_t lock;
    pthread_cond_t changed;
    int started, stopped;
} TaskQueue;

static void *queueProduce(void *data) {
    TaskQueue *q = data;
    if (pthread_mutex_lock(&q->lock)) abort();
    while (q->next < (size_t)q->source.length) {
        while (!q->stopped && q->count == q->capacity)
            if (pthread_cond_wait(&q->changed,&q->lock)) abort();
        if (q->stopped) break;
        size_t tail = (q->head + q->count) % q->capacity;
        memcpy(q->ring + tail*q->width,q->source.store->items + q->next*q->width,q->width);
        ++q->next;
        ++q->count;
        if (pthread_cond_signal(&q->changed)) abort();
    }
    if (pthread_mutex_unlock(&q->lock)) abort();
    return NULL;
}

static void queueOpen(TaskQueue *q, List source, size_t capacity) {
    if (!source.length) return;
    arcList(source,1);
    q->source = source;
    q->width = source.store->width;
    q->capacity = capacity;
    q->ring = calloc(capacity,q->width);
    if (!q->ring || pthread_mutex_init(&q->lock,NULL) || pthread_cond_init(&q->changed,NULL)) abort();
    q->started = !pthread_create(&q->producer,NULL,queueProduce,q);
}

static int queueReceive(TaskQueue *q, void *item) {
    if (!q->ring) return 0;
    if (!q->started) {
        // Thread creation failed. Pull one item on demand, never wait on ourselves.
        if (q->next == (size_t)q->source.length) return 0;
        memcpy(item,q->source.store->items + q->next++*q->width,q->width);
        return 1;
    }
    if (pthread_mutex_lock(&q->lock)) abort();
    while (!q->count && q->next < (size_t)q->source.length)
        if (pthread_cond_wait(&q->changed,&q->lock)) abort();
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
        if (pthread_join(q->producer,NULL)) abort();
    }
    if (pthread_cond_destroy(&q->changed) || pthread_mutex_destroy(&q->lock)) abort();
    arcList(q->source,0);
    free(q->ring);
    q->ring = NULL;
}
