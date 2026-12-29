"""Exercise the native reset state machine and count actual SQLite calls."""
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = ["""DO IT LEARN IT WELL MARK(S: int) int
    TALK TO THE HAND "reset"
    TAKE IT BACK S

DO IT LEARN IT WELL CHECK_REUSE() bool"""]


def require(condition):
    program.append(f"    WHAT IF THIS IS A DREAM {condition}\n        TAKE IT BACK NEGATIVE")


def call(expr, result=None, error=None):
    name = f"ERR_{len(program)}"
    lhs = f"{result}, {name}" if result else name
    program.append(f"    STAY HERE {lhs} = {expr}")
    if error:
        require(f"{name} == NO CHANCE")
        require(f"{name} != IoError.{error}")
    else:
        require(f"{name} != NO CHANCE")


call('ioSqlOpen("rows.db")', "DB")
call('ioSqlExec(DB, "CREATE TABLE t(n UNIQUE, label)")')
call('ioSqlPrepare(DB, "INSERT INTO t VALUES(?, ?)")', "S")
call("ioClose(DB)", error="Argument")
call("ioSqlReset(DB)", error="Argument")
call("ioSqlReset(-1)", error="Argument")
call("ioSqlBindInt(S, 1, 99)")
call("ioSqlReset(MARK(S))")
call('ioSqlBindText(S, 2, string.concat("猫", "\\0A"))')
call("ioSqlStep(S)", "_", "Argument")
call("ioSqlBindInt(S, 1, 1)")
call("ioSqlStep(S)", "DONE")
require("DONE != 0")
call("ioSqlStep(S)", "_", "Argument")
call("ioSqlBindInt(S, 1, 2)", error="Argument")
call("ioSqlReset(S)")
call("ioSqlBindInt(S, 1, 1)")
call("ioSqlStep(S)", "_", "Argument")
call("ioSqlBindNull(S, 2)")
call("ioSqlStep(S)", "_", "Write")
call("ioSqlReset(S)", error="Write")
call("ioSqlConstraint(S)", "KIND")
require('KIND != "unique"')
call("ioSqlStep(S)", "_", "Argument")
call("ioSqlConstraint(S)", "EMPTY")
require('EMPTY != ""')
call("ioSqlBindInt(S, 1, 2)")
call("ioSqlBindNull(S, 2)")
call("ioSqlStep(S)", "_")
call("ioClose(S)")
call("ioSqlReset(S)", error="Argument")
call('ioSqlPrepare(DB, "SELECT label FROM t ORDER BY n")', "Q")
call("ioSqlStep(Q)", "ROW")
require("ROW != 1")
call("ioSqlText(Q, 0)", "COPY")
call("ioSqlReset(Q)")
call("ioSqlText(Q, 0)", "_", "Argument")
call("ioSqlReset(Q)")
call("ioSqlStep(Q)", "_")
call("ioSqlText(Q, 0)", "AGAIN")
call("ioSqlStep(Q)", "_")
call("ioSqlNull(Q, 0)", "IS_NULL")
call("ioSqlStep(Q)", "END_ROW")
call("ioClose(Q)")
require(r'COPY != "猫\0A" || AGAIN != COPY || IS_NULL != 1 || END_ROW != 0')
call('ioSqlPrepare(DB, "SELECT abs(-9223372036854775808)")', "BAD")
call("ioSqlStep(BAD)", "_", "Read")
call("ioSqlReset(BAD)", error="Read")
call("ioClose(BAD)")
call('ioSqlPrepare(DB, "SELECT ?64")', "WIDE")
for turn in range(2):
    program.append(f"""    LIQUID METAL N_{turn} = 1
    REPEAT N_{turn} < 64
        WHAT IF THIS IS A DREAM ioSqlBindNull(WIDE, N_{turn}) != NO CHANCE
            TAKE IT BACK NEGATIVE
        N_{turn} += 1""")
    call("ioSqlStep(WIDE)", "_", "Argument")
    call("ioSqlBindInt(WIDE, 64, 42)")
    call("ioSqlStep(WIDE)", "_")
    call("ioSqlInt(WIDE, 0)", f"VALUE_{turn}")
    require(f"VALUE_{turn} != 42")
    call("ioSqlReset(WIDE)")
# Let automatic cleanup finalize WIDE and close its parent.
program.append("""    TAKE IT BACK AFFIRMATIVE

IT'S SHOWTIME
    TALK TO THE HAND CHECK_REUSE()
""")

probe = r"""#include <sqlite3.h>
#include <stdio.h>
static int prepares, finishes, clears;
static int countPrepare(sqlite3 *db,const char *sql,int n,sqlite3_stmt **q,const char **tail) {
    prepares++;
    return sqlite3_prepare_v2(db,sql,n,q,tail);
}
static int countFinish(sqlite3_stmt *q) {
    if (q) finishes++;
    return sqlite3_finalize(q);
}
static int countClear(sqlite3_stmt *q) {
    clears++;
    return sqlite3_clear_bindings(q);
}
static int countClose(sqlite3 *db) {
    int rc = sqlite3_close(db);
    if (rc == SQLITE_OK) printf("%d %d %d %d\n",prepares,finishes,clears,rc);
    return rc;
}
#define sqlite3_prepare_v2 countPrepare
#define sqlite3_finalize countFinish
#define sqlite3_clear_bindings countClear
#define sqlite3_close countClose
"""

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    source = root / "main.arn"
    exe = root / "main"
    source.write_text("\n".join(program))
    formatted = subprocess.check_output([compiler, "fmt", source, "--stdout"])
    source.write_bytes(formatted)
    subprocess.run([compiler, "fmt", source, "--check"], check=True)
    code = subprocess.check_output([compiler, "emit-c", source], text=True)
    assert code == subprocess.check_output([compiler, "emit-c", source], text=True)
    code = code.replace("#include <sqlite3.h>", probe, 1)
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-DARNIE_ARC_STATS", "-x", "c", "-", "-lsqlite3", "-o", exe],
                   input=code, text=True, check=True)
    p = subprocess.run([exe], cwd=root, timeout=15, capture_output=True, text=True, check=True)
    assert p.stdout == "reset\n5 5 8 0\nAFFIRMATIVE\n", p
    assert " live=0 live_bytes=0 " in p.stderr and len(p.stderr.splitlines()) == 1, p
    with sqlite3.connect(root / "rows.db") as db:
        assert db.execute("select * from t order by n").fetchall() == [(1, "猫\0A"), (2, None)]

    # A rollback-journal reader lets RETURNING yield a row but blocks commit.
    source.write_text("""DO IT LEARN IT WELL BUSY() bool
    STAY HERE DB, OPEN = ioSqlOpen("busy.db")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE S, PREP = ioSqlPrepare(DB, "INSERT INTO t VALUES(1) RETURNING n")
    WHAT IF THIS IS A DREAM PREP != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE ROW, STEP = ioSqlStep(S)
    WHAT IF THIS IS A DREAM STEP != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM ROW != 1
        TAKE IT BACK NEGATIVE
    STAY HERE BUSY_ERROR = ioSqlReset(S)
    WHAT IF THIS IS A DREAM BUSY_ERROR == NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK BUSY_ERROR == IoError.Write

IT'S SHOWTIME
    TALK TO THE HAND BUSY()
""")
    with sqlite3.connect(root / "busy.db") as lock:
        lock.execute("pragma journal_mode=delete")
        lock.execute("create table t(n)")
        lock.execute("begin")
        assert not lock.execute("select * from t").fetchall()
        p = subprocess.run([compiler, "run", source], cwd=root, capture_output=True,
                           timeout=15, check=True)
        assert p.stdout == b"AFFIRMATIVE\n" and not p.stderr, p
        lock.rollback()
        assert not lock.execute("select * from t").fetchall()

    for body, code in [
        ('STAY HERE E = ioSqlReset("x")', "E010"),
        ("STAY HERE E = ioSqlReset()", "E021"),
        ("STAY HERE E = ioSqlReset(1, 2)", "E021"),
        ("STAY HERE E = ioSqlReset(1)", "E014"),
        ("ioSqlReset(1)", "E020"),
        ("STAY HERE _ = ioSqlReset(1)", "E018"),
    ]:
        pure = code == "E018"
        prefix = "LEARN IT WELL PURE() int" if pure else "IT'S SHOWTIME"
        suffix = "    TAKE IT BACK 1\n\nIT'S SHOWTIME\n    TALK TO THE HAND PURE()\n" if pure else ""
        source.write_text(prefix + "\n    " + body + "\n" + suffix)
        p = subprocess.run([compiler, "check", source], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr and not p.stdout, p
