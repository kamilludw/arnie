// The I/O owner polls requests. Stream order gives FIFO priority without
// a second queue or any pointers to cancelled requests.
#include <time.h>
typedef struct SqlPool {
    Stream *owner;
    int idle, total;
    sqlite3 *db[32];
} SqlPool;

static int64_t sqlNow(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return (int64_t)t.tv_sec*1000000000 + t.tv_nsec;
}

static IoHandle sqlPool(String *path, int64_t limit, int strict) {
    if (limit < 1 || limit > 32) return (IoHandle){0,ioArgumentError};
    SqlPool *pool = calloc(1,sizeof *pool);
    if (!pool) return (IoHandle){0,ioOpenError};
    IoHandle handle = sqlOwn(NULL,NULL);
    if (handle.r1.present) {
        free(pool);
        return handle;
    }
    pool->owner = streams;
    streams->pool = pool;
    while (pool->idle < limit) {
        IoHandle opened = strict ? ioSqlOpenStrict(path) : ioSqlOpen(path);
        if (opened.r1.present) {
            ioClose(handle.r0);
            return opened;
        }
        Stream *connection = streams;
        pool->db[pool->idle++] = connection->database;
        ioDetach(ioFind(connection->id));
        free(connection);
    }
    pool->total = pool->idle;
    return handle;
}

static IoHandle ioSqlPool(String *path, int64_t limit) {
    return sqlPool(path,limit,0);
}

static IoHandle ioSqlPoolStrict(String *path, int64_t limit) {
    return sqlPool(path,limit,1);
}

static IoHandle ioSqlRequest(int64_t id, int64_t ms) {
    Stream *s = *ioFind(id);
    if (!s || !s->pool || s->pool->owner != s || ms < 0 || ms > INT32_MAX)
        return (IoHandle){0,ioArgumentError};
    IoHandle request = sqlOwn(NULL,NULL);
    if (!request.r1.present) {
        streams->pool = s->pool;
        streams->deadline = sqlNow() + ms*1000000;
    }
    return request;
}

static IoHandle ioSqlCheckout(int64_t id) {
    Stream *s = *ioFind(id);
    if (!s || !s->pool || s->pool->owner == s || s->database)
        return (IoHandle){0,ioArgumentError};
    SqlPool *pool = s->pool;
    int64_t now = sqlNow();
    if (now >= s->deadline || !pool->total) {
        ioClose(id);
        return (IoHandle){0,pool->total ? ioTimeoutError : ioOpenError};
    }
    if (!pool->idle) return (IoHandle){0,{0}};
    for (Stream *p=s->next; p!=pool->owner; p=p->next)
        if (p->pool == pool && !p->database && now < p->deadline)
            return (IoHandle){0,{0}};
    IoHandle lease = sqlOwn(NULL,NULL);
    if (!lease.r1.present) {
        streams->pool = pool;
        streams->database = pool->db[--pool->idle];
        streams->deadline = s->deadline;
        ioClose(id);
    }
    return lease;
}

static OptIoError sqlPoolClose(Stream **link) {
    Stream *s = *link;
    SqlPool *pool = s->pool;
    OptIoError result = {0};
    if (s == pool->owner) {
        for (Stream *p=streams; p!=s; p=p->next)
            if (p->pool == pool) return ioArgumentError;
        while (pool->idle) sqlite3_close(pool->db[--pool->idle]);
        free(pool);
    } else if (s->database) {
        sqlite3 *db = s->database;
        // SQLite extensions can cache private statements. Only a live
        // Arnie statement may still hold a reference to this lease.
        for (Stream *p=streams; p!=s; p=p->next)
            if (p->statement && sqlite3_db_handle(p->statement) == db)
                return ioArgumentError;
        if (!sqlite3_get_autocommit(db) && sqlite3_exec(db,"ROLLBACK",NULL,NULL,NULL) != SQLITE_OK) {
            sqlite3_close(db);
            --pool->total;
            result = ioWriteError;
        } else {
            pool->db[pool->idle++] = db;
            if (sqlNow() >= s->deadline) result = ioTimeoutError;
        }
    }
    ioDetach(link);
    free(s);
    return result;
}
