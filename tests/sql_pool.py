"""Check the generated adapter with a saturated queue and real SQLite handles."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
example = Path("examples/database/pool.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
assert subprocess.check_output([compiler, "run", example]) == Path("tests/output/pool.txt").read_bytes()

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    path = root / "main.arn"
    path.write_text("""IT'S SHOWTIME
    STAY HERE _, _ = ioSqlPool(":memory:", 1)
    STAY HERE _, _ = ioSqlRequest(1, 1)
    STAY HERE _, _ = ioSqlCheckout(2)
""")
    code = subprocess.check_output([compiler, "emit-c", path], text=True)
    exe = root / "pool"
    source = "#define main sample\n" + code + r"""
#undef main
#include <assert.h>
#include <time.h>
static int64_t ok(IoHandle h) {
    assert(!h.r1.present);
    return h.r0;
}
#define ERROR(e, kind) do { OptIoError err = (e); assert(err.present && err.value.tag == io##kind##Error.value.tag); } while (0)
int main(void) {
    String path = {0,":memory:",8}, query = {0,"select 1",8};
    ERROR(ioSqlPool(&path,0).r1,Argument);
    ERROR(ioSqlPool(&path,33).r1,Argument);
    int64_t pool = ok(ioSqlPool(&path,32));
    ioCleanup(0);
    ERROR(ioSqlRequest(pool,1).r1,Argument);
    pool = ok(ioSqlPool(&path,2));
    ERROR(ioSqlRequest(pool,-1).r1,Argument);
    ERROR(ioSqlRequest(pool,INT64_MAX).r1,Argument);
    int64_t expired = ok(ioSqlRequest(pool,0));
    int64_t a = ok(ioSqlRequest(pool,INT32_MAX));
    int64_t b = ok(ioSqlRequest(pool,10000));
    ERROR(ioClose(pool),Argument);
    assert(ok(ioSqlCheckout(b)) == 0);
    int64_t x = ok(ioSqlCheckout(a)), y = ok(ioSqlCheckout(b));
    assert(x && y && x != y);
    ERROR(ioSqlCheckout(expired).r1,Timeout);
    ERROR(ioSqlCheckout(a).r1,Argument);
    int64_t q = ok(ioSqlPrepare(x,&query));
    ERROR(ioClose(x),Argument);
    assert(!ioClose(q).present);
    // SQLite can cache private statements for a virtual table.
    if (sqlite3_compileoption_used("ENABLE_FTS5")) {
        const char sql[] = "create virtual table notes using fts5(body)";
        String create = {0,sql,sizeof sql-1};
        assert(!ioSqlExec(x,&create).present);
        assert(!ioClose(x).present);
        x = ok(ioSqlCheckout(ok(ioSqlRequest(pool,10000))));
        assert(x);
    }
    int64_t requests[300];
    for (int i=0; i<300; i++) requests[i] = ok(ioSqlRequest(pool,10000));
    for (int i=0; i<300; i+=3) assert(!ioClose(requests[i]).present);
    assert(!ok(ioSqlCheckout(requests[1])));
    for (int i=0; i<300; i++) {
        if (i%3 == 0) continue;
        assert(!ioClose(x).present);
        if (i<299) assert(!ok(ioSqlCheckout(requests[299])));
        x = ok(ioSqlCheckout(requests[i]));
        assert(x);
    }
    assert(!ioClose(x).present);
    int64_t lease = ok(ioSqlCheckout(ok(ioSqlRequest(pool,10))));
    assert(lease);
    nanosleep(&(struct timespec){0,20000000},NULL);
    ERROR(ioClose(lease),Timeout);
    ERROR(ioClose(lease),Argument);
    assert(ok(ioSqlCheckout(ok(ioSqlRequest(pool,10000)))));
    assert(!ioClose(y).present);
    ioCleanup(0);
    assert(!streams);
}
"""
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-lsqlite3", "-o", exe], input=source, text=True, check=True)
    subprocess.run([exe], check=True, timeout=15)
    for body, error in [
        ('ioSqlPool(1, 2)', 'E010'),
        ('ioSqlCheckout(1, 1)', 'E021'),
        ('ioSqlRequest(1, "x")', 'E010'),
    ]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE _, _ = " + body + "\n")
        result = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert result.returncode == 1 and error in result.stderr, result
