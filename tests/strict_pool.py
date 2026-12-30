"""Check strict pool diagnostics, generated C, rollback and partial-open cleanup."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()

# This call alone must select the pool runtime and enable IoError.Timeout.
program = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE POOL, ERR = ioSqlPoolStrict(string.concat("strict", string.fromInt(MARK(1))), MARK(2))
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND ERR == IoError.Timeout
    I GUESS NOT
        TALK TO THE HAND ioClose(POOL) == NO CHANCE
"""

# Interpose only generated calls, keeping SQLite's own implementation intact.
hooks = r"""
#include <sqlite3.h>
#include <assert.h>
static int opened, closed, fail;
static int open_db(const char *name, sqlite3 **db, int flags, const char *vfs) {
    int rc = sqlite3_open_v2(name, db, flags, vfs);
    assert(rc == SQLITE_OK && *db);
    return ++opened == 2 && fail == -1 ? SQLITE_CANTOPEN : rc;
}
static int close_db(sqlite3 *db) {
    assert(db && sqlite3_close(db) == SQLITE_OK);
    ++closed;
    return SQLITE_OK;
}
static int configure(sqlite3 *db, int option, int value, int *result) {
    if (opened == 2 && option == fail) return SQLITE_ERROR;
    return sqlite3_db_config(db, option, value, result);
}
#define sqlite3_open_v2 open_db
#define sqlite3_close close_db
#define sqlite3_db_config configure
#define main sample
"""

probe = r"""
#undef main
static int64_t ok(IoHandle h) {
    assert(!h.r1.present && h.r0);
    return h.r0;
}
static void failed(IoHandle h, OptIoError error) {
    assert(!h.r0 && h.r1.present && h.r1.value.tag == error.value.tag);
    assert(!streams && !ioRoot && opened == closed);
}
#define SQL(s) (&(String){0,s,sizeof(s)-1})
static void check(int64_t db, int round) {
    if (!round) {
        assert(!ioSqlExec(db, SQL("CREATE TABLE t(\"full name\" TEXT UNIQUE)")).present);
        assert(!ioSqlExec(db, SQL("INSERT INTO t VALUES('O''Neil')")).present);
    }
    OptIoError ddl = ioSqlExec(db, SQL("CREATE TABLE bad(n CHECK(\"nn\" > 0))"));
    OptIoError dml = ioSqlExec(db, SQL("UPDATE t SET \"full name\" = \"naem\""));
    assert(ddl.present && ddl.value.tag == ioOpenError.value.tag);
    assert(dml.present && dml.value.tag == ioOpenError.value.tag);
    int64_t q = ok(ioSqlPrepare(db, SQL("SELECT \"full name\" FROM t WHERE \"full name\" = 'O''Neil'")));
    assert(ok(ioSqlStep(q)) == 1);
    assert(!ioClose(q).present);
    assert(!ioSqlExec(db, SQL("BEGIN")).present);
    // Repeating this UNIQUE value on the next checkout requires rollback.
    assert(!ioSqlExec(db, SQL("INSERT INTO t VALUES('temporary')")).present);
}
int main(void) {
    String *path = SQL(":memory:");
    failed(ioSqlPoolStrict(path, 0), ioArgumentError);
    failed(ioSqlPoolStrict(path, 33), ioArgumentError);
    failed(ioSqlPoolStrict(SQL(""), 1), ioPathError);
    int failures[] = {-1, SQLITE_DBCONFIG_DQS_DML, SQLITE_DBCONFIG_DQS_DDL};
    for (int i=0; i<3; ++i) {
        fail = failures[i];
        opened = closed = 0;
        failed(ioSqlPoolStrict(path, 3), ioOpenError);
        assert(opened == 2);
    }
    fail = opened = closed = 0;
    int64_t pool = ok(ioSqlPoolStrict(path, 32)), db[32];
    assert(opened == 32);
    for (int round=0; round<2; ++round) {
        for (int i=0; i<32; ++i) {
            db[i] = ok(ioSqlCheckout(ok(ioSqlRequest(pool, 10000))));
            check(db[i], round);
        }
        for (int i=0; i<32; ++i) assert(!ioClose(db[i]).present);
    }
    assert(!ioClose(pool).present && !streams && !ioRoot && closed == 32);
}
"""

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    path = root / "main.arn"

    def invoke(command, *options):
        return subprocess.check_output([compiler, command, path, *options], text=True, cwd=root)

    path.write_text(program)
    path.write_text(invoke("fmt", "--stdout"))
    assert invoke("fmt", "--stdout") == path.read_text()
    assert invoke("run") == "1\n2\nAFFIRMATIVE\n"
    code = invoke("emit-c")
    exe = root / "probe"
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-lsqlite3", "-o", exe],
                   input=hooks + code + probe, text=True, check=True)
    subprocess.run([exe], check=True, timeout=15, cwd=root)

    path.write_text("""IT'S SHOWTIME
    TALK TO THE HAND "ioSqlPoolStrict("
    # ioSqlPoolStrict(
""")
    assert "#define ARNIE_SQL_POOL" not in invoke("emit-c")

    for body, error in [
        ('STAY HERE _, _ = ioSqlPoolStrict(42, 1)', 'E010'),
        ('STAY HERE _, _ = ioSqlPoolStrict("x", NEGATIVE)', 'E010'),
        ('STAY HERE _, _ = ioSqlPoolStrict("x")', 'E021'),
        ('STAY HERE P, E = ioSqlPoolStrict("x", 1)', 'E020'),
        ('STAY HERE _, _ = ioSqlPoolStrict("x", 1)', 'E018'),
        ('STAY HERE _, _ = ioSqlPoolStric("x", 1)', 'E019'),
    ]:
        prefix = "LEARN IT WELL PURE() int" if error == "E018" else "IT'S SHOWTIME"
        suffix = "    TAKE IT BACK 1\n\nIT'S SHOWTIME\n    TALK TO THE HAND PURE()\n" if error == "E018" else ""
        path.write_text(prefix + "\n    " + body + "\n" + suffix)
        result = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert result.returncode == 1 and error in result.stderr, result
