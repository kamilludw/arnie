// sqlCompile accepts at most 64 slots. Avoid shifting by the word size.
static uint64_t sqlSlots(sqlite3_stmt *stmt) {
    int n = sqlite3_bind_parameter_count(stmt);
    return n == 64 ? UINT64_MAX : (UINT64_C(1)<<n)-1;
}

// Both resource kinds share the stream stack. A statement always has a
// greater serial than its database, so cleanup finalizes children first.
static IoHandle sqlOwn(sqlite3 *db, sqlite3_stmt *stmt) {
    Stream *s = ioSerial == INT64_MAX ? NULL : calloc(1,sizeof *s);
    if (!s || !(s->id = ioNewId())) {
        free(s);
        if (stmt) sqlite3_finalize(stmt);
        if (db) sqlite3_close(db);
        return (IoHandle){0,ioOpenError};
    }
    s->fd = -1;
    s->database = db;
    s->statement = stmt;
    if (stmt) {
        s->writing = !sqlite3_stmt_readonly(stmt);
        s->unbound = sqlSlots(stmt);
    }
    s->next = streams;
    streams = s;
    ioIndex(s);
    return (IoHandle){s->id,{0}};
}

// A negative foreignKeys leaves both connection policies at SQLite defaults.
static IoHandle sqlOpen(String *path, int strict, int foreignKeys, int busyMs) {
#ifdef ARNIE_FIXTURES
    if (fixtureActive) return (IoHandle){0,ioOpenError};
#endif
    if (!path->length || memchr(path->bytes,0,path->length) ||
        (path->length >= 5 && !memcmp(path->bytes,"file:",5)))
        return (IoHandle){0,ioPathError};
    sqlite3 *db = NULL;
    int enabled = 0;
    if (sqlite3_open_v2(path->bytes,&db,SQLITE_OPEN_READWRITE|SQLITE_OPEN_CREATE,NULL) != SQLITE_OK ||
        (strict && (sqlite3_db_config(db,SQLITE_DBCONFIG_DQS_DML,0,(int *)NULL) != SQLITE_OK ||
                    sqlite3_db_config(db,SQLITE_DBCONFIG_DQS_DDL,0,(int *)NULL) != SQLITE_OK)) ||
        (foreignKeys >= 0 &&
         (sqlite3_db_config(db,SQLITE_DBCONFIG_ENABLE_FKEY,foreignKeys,&enabled) != SQLITE_OK ||
          enabled != foreignKeys || sqlite3_busy_timeout(db,busyMs) != SQLITE_OK))) {
        sqlite3_close(db);
        return (IoHandle){0,ioOpenError};
    }
    return sqlOwn(db,NULL);
}

static IoHandle ioSqlOpen(String *path) {
    return sqlOpen(path,0,-1,0);
}

static IoHandle ioSqlOpenStrict(String *path) {
    return sqlOpen(path,1,-1,0);
}

static IoHandle ioSqlOpenWith(String *path, int foreignKeys, int64_t busyMs, int strict) {
    if (busyMs < 0 || busyMs > INT32_MAX) return (IoHandle){0,ioArgumentError};
    return sqlOpen(path,strict,foreignKeys,(int)busyMs);
}

static OptIoError sqlCompile(Stream *s, String *sql, sqlite3_stmt **out) {
    if (!s || !s->database || sql->length > INT32_MAX || memchr(sql->bytes,0,sql->length))
        return ioArgumentError;
    sqlite3_stmt *stmt = NULL;
    const char *tail;
    if (sqlite3_prepare_v2(s->database,sql->bytes,(int)sql->length,&stmt,&tail) != SQLITE_OK)
        return ioOpenError;
    while (*tail == ' ' || (*tail >= 9 && *tail <= 13)) ++tail;
    if (!stmt || *tail || sqlite3_bind_parameter_count(stmt) > 64) {
        sqlite3_finalize(stmt);
        return ioArgumentError;
    }
    *out = stmt;
    return (OptIoError){0};
}

static IoHandle ioSqlPrepare(int64_t id, String *sql) {
    sqlite3_stmt *stmt;
    OptIoError error = sqlCompile(*ioFind(id),sql,&stmt);
    return error.present ? (IoHandle){0,error} : sqlOwn(NULL,stmt);
}

static OptIoError sqlBind(int64_t id, int64_t index, int type, int64_t n, String *text) {
    Stream *s = *ioFind(id);
    if (!s || !s->statement || s->step || index < 1 ||
        index > sqlite3_bind_parameter_count(s->statement) || (text && text->length > INT32_MAX))
        return ioArgumentError;
    int rc = type == SQLITE_NULL ? sqlite3_bind_null(s->statement,(int)index) :
             type == SQLITE_INTEGER ? sqlite3_bind_int64(s->statement,(int)index,n) :
             sqlite3_bind_text(s->statement,(int)index,text->bytes,(int)text->length,SQLITE_TRANSIENT);
    uint64_t bit = UINT64_C(1)<<(index-1);
    if (rc != SQLITE_OK) {
        s->unbound |= bit;
        return ioWriteError;
    }
    s->unbound &= ~bit;
    return (OptIoError){0};
}
static OptIoError ioSqlBindNull(int64_t id, int64_t index) {
    return sqlBind(id,index,SQLITE_NULL,0,NULL);
}
static OptIoError ioSqlBindInt(int64_t id, int64_t index, int64_t n) {
    return sqlBind(id,index,SQLITE_INTEGER,n,NULL);
}
static OptIoError ioSqlBindText(int64_t id, int64_t index, String *text) {
    return sqlBind(id,index,SQLITE_TEXT,0,text);
}

// Snapshot the extended code before finalization or another statement
// changes the connection error. Each public handle owns its own snapshot.
static int sqlConstraintCode(sqlite3_stmt *stmt, int rc) {
    return (rc & 255) == SQLITE_CONSTRAINT ? sqlite3_extended_errcode(sqlite3_db_handle(stmt)) : 0;
}

static IoResult ioSqlConstraint(int64_t id) {
    Stream *s = *ioFind(id);
    if (!s || (!s->database && !s->statement)) return (IoResult){&ioEmpty,ioArgumentError};
    const char *kind;
    switch (s->constraint) {
        case 0: return (IoResult){&ioEmpty,{0}};
        case SQLITE_CONSTRAINT_UNIQUE: kind = "unique"; break;
        case SQLITE_CONSTRAINT_FOREIGNKEY: kind = "foreign_key"; break;
        case SQLITE_CONSTRAINT_CHECK: kind = "check"; break;
        default: kind = "other"; break;
    }
    Part part = {kind,strlen(kind)};
    return (IoResult){build_string(&part,1,0,0,0,0),{0}};
}

static IoHandle ioSqlStep(int64_t id) {
    Stream *s = *ioFind(id);
    if (s && s->statement) s->constraint = 0;
    if (!s || !s->statement || s->unbound || (s->step && s->step != SQLITE_ROW))
        return (IoHandle){0,ioArgumentError};
    s->step = sqlite3_step(s->statement);
    if (s->step == SQLITE_ROW || s->step == SQLITE_DONE)
        return (IoHandle){s->step == SQLITE_ROW,{0}};
    s->constraint = sqlConstraintCode(s->statement,s->step);
    return (IoHandle){0,s->writing ? ioWriteError : ioReadError};
}

static OptIoError ioSqlReset(int64_t id) {
    Stream *s = *ioFind(id);
    if (!s || !s->statement) return ioArgumentError;
    // Reset rewinds even when it reports the previous execution's failure.
    // A RETURNING row may still have a pending commit. Preserve the step snapshot.
    int rc = sqlite3_reset(s->statement);
    int clear = sqlite3_clear_bindings(s->statement);
    s->step = 0;
    s->unbound = sqlSlots(s->statement);
    if (rc != SQLITE_OK) return s->writing ? ioWriteError : ioReadError;
    if (clear != SQLITE_OK) return ioWriteError;
    return (OptIoError){0};
}

// SQLite can expose an internal quick_check column for ALTER TABLE.
// Inspect only the first token of already validated SQL. Never step a
// RETURNING statement to discover whether it produces rows.
static int sqlIsAlter(const char *p) {
    for (;;) {
        while (*p == ' ' || (*p >= 9 && *p <= 13) || *p == ';') ++p;
        if (p[0] == '-' && p[1] == '-') {
            while (*p && *p != 10) ++p;
        } else if (p[0] == '/' && p[1] == '*') {
            p = strstr(p+2,"*/");
            if (!p) return 0;
            p += 2;
        } else if ((unsigned char)p[0] == 0xef && (unsigned char)p[1] == 0xbb &&
                   (unsigned char)p[2] == 0xbf) {
            p += 3;
        } else return sqlite3_strnicmp(p,"ALTER",5) == 0;
    }
}

static OptIoError ioSqlExec(int64_t id, String *sql) {
    sqlite3_stmt *stmt;
    Stream *s = *ioFind(id);
    if (s && s->database) s->constraint = 0;
    OptIoError error = sqlCompile(s,sql,&stmt);
    if (error.present) return error;
    if (sqlite3_bind_parameter_count(stmt) ||
        (sqlite3_column_count(stmt) && !sqlIsAlter(sql->bytes))) error = ioArgumentError;
    else {
        int rc = sqlite3_step(stmt);
        if (rc != SQLITE_DONE) {
            s->constraint = sqlConstraintCode(stmt,rc);
            error = sqlite3_stmt_readonly(stmt) ? ioReadError : ioWriteError;
        }
    }
    if (sqlite3_finalize(stmt) != SQLITE_OK && !error.present) return ioWriteError;
    return error;
}

static sqlite3_stmt *sqlRow(int64_t id, int64_t column) {
    Stream *s = *ioFind(id);
    return s && s->step == SQLITE_ROW && column >= 0 &&
           column < sqlite3_column_count(s->statement) ? s->statement : NULL;
}
static IoHandle ioSqlNull(int64_t id, int64_t column) {
    sqlite3_stmt *q = sqlRow(id,column);
    if (!q) return (IoHandle){0,ioArgumentError};
    return (IoHandle){sqlite3_column_type(q,(int)column) == SQLITE_NULL,{0}};
}
static IoHandle ioSqlInt(int64_t id, int64_t column) {
    sqlite3_stmt *q = sqlRow(id,column);
    if (!q) return (IoHandle){0,ioArgumentError};
    if (sqlite3_column_type(q,(int)column) != SQLITE_INTEGER) return (IoHandle){0,ioEncodingError};
    return (IoHandle){sqlite3_column_int64(q,(int)column),{0}};
}
static IoResult ioSqlText(int64_t id, int64_t column) {
    sqlite3_stmt *q = sqlRow(id,column);
    if (!q) return (IoResult){&ioEmpty,ioArgumentError};
    if (sqlite3_column_type(q,(int)column) != SQLITE_TEXT) return (IoResult){&ioEmpty,ioEncodingError};
    const unsigned char *p = sqlite3_column_text(q,(int)column);
    if (!p) return (IoResult){&ioEmpty,ioReadError};
    Part part = {(const char *)p,(size_t)sqlite3_column_bytes(q,(int)column)};
    if (utf8_length(p,part.length) < 0) return (IoResult){&ioEmpty,ioEncodingError};
    return (IoResult){build_string(&part,1,0,0,0,0),{0}};
}

static IoResult ioSqlType(int64_t id, int64_t column) {
    sqlite3_stmt *q = sqlRow(id,column);
    if (!q) return (IoResult){&ioEmpty,ioArgumentError};
    const char *name;
    switch (sqlite3_column_type(q,(int)column)) {
        case SQLITE_INTEGER: name = "integer"; break;
        case SQLITE_FLOAT: name = "real"; break;
        case SQLITE_TEXT: name = "text"; break;
        case SQLITE_BLOB: name = "blob"; break;
        case SQLITE_NULL: name = "null"; break;
        default: return (IoResult){&ioEmpty,ioReadError};
    }
    Part part = {name,strlen(name)};
    return (IoResult){build_string(&part,1,0,0,0,0),{0}};
}

typedef struct { double r0; OptIoError r1; } IoReal;

static IoReal ioSqlReal(int64_t id, int64_t column) {
    sqlite3_stmt *q = sqlRow(id,column);
    if (!q) return (IoReal){0,ioArgumentError};
    if (sqlite3_column_type(q,(int)column) != SQLITE_FLOAT) return (IoReal){0,ioEncodingError};
    return (IoReal){sqlite3_column_double(q,(int)column),{0}};
}

static IoResult ioSqlBlob(int64_t id, int64_t column) {
    sqlite3_stmt *q = sqlRow(id,column);
    if (!q) return (IoResult){&ioEmpty,ioArgumentError};
    if (sqlite3_column_type(q,(int)column) != SQLITE_BLOB) return (IoResult){&ioEmpty,ioEncodingError};
    const void *data = sqlite3_column_blob(q,(int)column);
    // SQLite also returns a null pointer for a zero-length blob.
    if (!data && sqlite3_errcode(sqlite3_db_handle(q)) == SQLITE_NOMEM)
        return (IoResult){&ioEmpty,ioReadError};
    int length = sqlite3_column_bytes(q,(int)column);
    if (!length) return (IoResult){&ioEmpty,{0}};
    if (!data) return (IoResult){&ioEmpty,ioReadError};
    Part part = {data,(size_t)length};
    return (IoResult){build_string(&part,1,0,0,0,0),{0}};
}
