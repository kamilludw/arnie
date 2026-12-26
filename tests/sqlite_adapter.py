"""Native SQLite statement state, typed bindings, errors and cleanup."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
source = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL STORE() bool
    STAY HERE DB, OPEN = ioSqlOpen("notes.db")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CREATE = ioSqlExec(DB, "create table notes(id integer primary key, body text)")
    STAY HERE BEGIN = ioSqlExec(DB, "begin")
    WHAT IF THIS IS A DREAM CREATE != NO CHANCE || BEGIN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE STMT, PREP = ioSqlPrepare(DB, "insert into notes values(?, ?)")
    WHAT IF THIS IS A DREAM PREP != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE EARLY = ioClose(DB)
    STAY HERE BAD = ioSqlBindInt(STMT, 0, 2)
    STAY HERE FIRST = ioSqlBindInt(MARK(STMT), MARK(1), MARK(7))
    STAY HERE _, MISSING = ioSqlStep(STMT)
    WHAT IF THIS IS A DREAM MISSING == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE SECOND = ioSqlBindText(STMT, 2, string.concat("'; drop table notes", " é"))
    WHAT IF THIS IS A DREAM EARLY == NO CHANCE || BAD == NO CHANCE || FIRST != NO CHANCE || SECOND != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, DONE = ioSqlStep(STMT)
    WHAT IF THIS IS A DREAM DONE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, RETRY = ioSqlStep(STMT)
    WHAT IF THIS IS A DREAM RETRY == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE COMMIT = ioSqlExec(DB, "commit")
    STAY HERE MULTIPLE = ioSqlExec(DB, "delete from notes; select 1")
    STAY HERE DUP = ioSqlExec(DB, "insert into notes values(7,NULL)")
    WHAT IF THIS IS A DREAM COMMIT != NO CHANCE || MULTIPLE == NO CHANCE || DUP == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE QUERY, ERR = ioSqlPrepare(DB, "select body,9223372036854775807,cast(x'ff' as text) from notes union all select '',0,null")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, BEFORE = ioSqlText(QUERY, 0)
    WHAT IF THIS IS A DREAM BEFORE == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE ROW, READ = ioSqlStep(QUERY)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE TEXT, GET = ioSqlText(QUERY, 0)
    WHAT IF THIS IS A DREAM GET != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE N, NUMBER = ioSqlInt(QUERY, 1)
    WHAT IF THIS IS A DREAM NUMBER != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, INVALID = ioSqlText(QUERY, 2)
    WHAT IF THIS IS A DREAM INVALID == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, BOUNDS = ioSqlInt(QUERY, 3)
    WHAT IF THIS IS A DREAM BOUNDS == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE MORE, NEXT = ioSqlStep(QUERY)
    WHAT IF THIS IS A DREAM NEXT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE EMPTY, E = ioSqlText(QUERY, 0)
    WHAT IF THIS IS A DREAM E != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE END, LAST = ioSqlStep(QUERY)
    WHAT IF THIS IS A DREAM LAST != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE AGAIN = ioSqlExec(DB, "begin")
    STAY HERE REMOVE = ioSqlExec(DB, "delete from notes")
    TAKE IT BACK AGAIN == NO CHANCE && REMOVE == NO CHANCE && ROW == 1 && MORE == 1 && END == 0 && TEXT == "'; drop table notes é" && N == 9223372036854775807 && EMPTY == ""

IT'S SHOWTIME
    TALK TO THE HAND STORE()
"""

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    path = root / "main.arn"
    exe = root / "main"
    path.write_text(source)

    def invoke(*args):
        return subprocess.check_output([compiler, args[0], path, *args[1:]], text=True)

    def run_checked():
        code = invoke("emit-c")
        subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                        "-DARNIE_ARC_STATS", "-x", "c", "-", "-lsqlite3", "-o", exe],
                       input=code, text=True, check=True)
        result = subprocess.run([exe], cwd=root, timeout=15, capture_output=True, text=True, check=True)
        assert " live=0 live_bytes=0 " in result.stderr and len(result.stderr.splitlines()) == 1, result
        return result

    path.write_text(invoke("fmt", "--stdout"))
    assert invoke("fmt", "--stdout") == path.read_text()
    result = run_checked()
    assert result.stdout == "2\n1\n7\nAFFIRMATIVE\n", result
    with sqlite3.connect(root / "notes.db") as db:
        assert db.execute("select * from notes").fetchall() == [(7, "'; drop table notes é")]
    if "--manifest" in sys.argv:
        flags = json.loads(invoke("build", "-o", exe, "--manifest"))["toolchain"]["flags"]
        assert flags.count("-lsqlite3") == 1
    # Compare the regular opener to the same host library, even on builds
    # where double-quoted strings are disabled by default.
    probe = r"""
#include <stdio.h>
#include <sqlite3.h>
int main(void) {
    sqlite3 *db = NULL;
    if (sqlite3_open(":memory:", &db) != SQLITE_OK) return 1;
    int rc = sqlite3_exec(db, "SELECT \"legacy\"", NULL, NULL, NULL);
    if (rc != SQLITE_OK && rc != SQLITE_ERROR) return 2;
    puts(rc == SQLITE_OK ? "AFFIRMATIVE" : "NEGATIVE");
    return sqlite3_close(db);
}
"""
    subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-lsqlite3", "-o", exe],
                   input=probe, text=True, check=True)
    expected = subprocess.check_output([exe], text=True)
    path.write_text(r"""IT'S SHOWTIME
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE _, ERR = ioSqlPrepare(DB, "SELECT \"legacy\"")
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TALK TO THE HAND NEGATIVE
        I GUESS NOT
            TALK TO THE HAND AFFIRMATIVE
""")
    assert invoke("run") == expected

    # Configuration belongs to each connection, including a reopened file.
    path.write_text(r"""DO IT LEARN IT WELL READ_NAME() bool
    STAY HERE DB, OPEN = ioSqlOpenStrict(string.concat("strict", ".db"))
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE BAD = ioSqlExec(DB, "CREATE TABLE bad(id INTEGER CHECK(\"di\" > 0))")
    WHAT IF THIS IS A DREAM BAD == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE WRITE = ioSqlExec(DB, "UPDATE people SET \"full name\" = \"naem\"")
    WHAT IF THIS IS A DREAM WRITE == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE QUERY, PREP = ioSqlPrepare(DB, "SELECT \"full name\" FROM people")
    WHAT IF THIS IS A DREAM PREP != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE ROW, STEP = ioSqlStep(QUERY)
    WHAT IF THIS IS A DREAM STEP != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE NAME, READ = ioSqlText(QUERY, 0)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK BAD == IoError.Open && WRITE == IoError.Open && ROW == 1 && NAME == "O'Neil"

IT'S SHOWTIME
    STAY HERE _, INVALID = ioSqlOpenStrict("")
    WHAT IF THIS IS A DREAM INVALID != NO CHANCE
        TALK TO THE HAND INVALID == IoError.Path
    STAY HERE DB, OPEN = ioSqlOpenStrict("strict.db")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        TALK TO THE HAND ioSqlExec(DB, "CREATE TABLE people(\"full name\" TEXT)") == NO CHANCE
        TALK TO THE HAND ioSqlExec(DB, "INSERT INTO people VALUES('O''Neil')") == NO CHANCE
        TALK TO THE HAND ioClose(DB) == NO CHANCE
        TALK TO THE HAND READ_NAME()
""")
    path.write_text(invoke("fmt", "--stdout"))
    assert invoke("fmt", "--stdout") == path.read_text()
    assert run_checked().stdout == "AFFIRMATIVE\n" * 5

    # Two simultaneous opens of the same file must keep independent settings.
    path.write_text(r"""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL SETTING(DB: int, SQL: string, EXPECTED: int) bool
    STAY HERE Q, PREP = ioSqlPrepare(DB, SQL)
    WHAT IF THIS IS A DREAM PREP != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE ROW, STEP = ioSqlStep(Q)
    WHAT IF THIS IS A DREAM STEP != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE N, READ = ioSqlInt(Q, 0)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK ROW == 1 && N == EXPECTED

DO IT LEARN IT WELL CHECK_POLICIES() bool
    STAY HERE A, OPEN = ioSqlOpenWith(string.concat("shared", ".db"), MARK(1) == 1, MARK(80), MARK(3) == 3)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE B, OTHER = ioSqlOpenWith("shared.db", NEGATIVE, 0, NEGATIVE)
    WHAT IF THIS IS A DREAM OTHER != NO CHANCE
        TAKE IT BACK NEGATIVE
    TALK TO THE HAND SETTING(A, "PRAGMA busy_timeout", 80)
    TALK TO THE HAND SETTING(B, "PRAGMA busy_timeout", 0)
    STAY HERE _, TYPO = ioSqlPrepare(A, "SELECT \"missing\"")
    WHAT IF THIS IS A DREAM TYPO == NO CHANCE
        TAKE IT BACK NEGATIVE
    TALK TO THE HAND TYPO == IoError.Open
    TALK TO THE HAND ioSqlExec(A, "CREATE TABLE parent(id INTEGER PRIMARY KEY)") == NO CHANCE
    TALK TO THE HAND ioSqlExec(A, "CREATE TABLE child(id REFERENCES parent)") == NO CHANCE
    TALK TO THE HAND ioSqlExec(B, "INSERT INTO child VALUES(2)") == NO CHANCE
    TALK TO THE HAND ioSqlExec(A, "INSERT INTO parent VALUES(1)") == NO CHANCE
    TALK TO THE HAND ioSqlExec(A, "INSERT INTO child VALUES(1)") == NO CHANCE
    STAY HERE REMOVE = ioSqlExec(A, "DELETE FROM parent")
    WHAT IF THIS IS A DREAM REMOVE == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE FK, DETAIL = ioSqlConstraint(A)
    WHAT IF THIS IS A DREAM DETAIL != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE SECOND, DETAIL_B = ioSqlConstraint(B)
    WHAT IF THIS IS A DREAM DETAIL_B != NO CHANCE
        TAKE IT BACK NEGATIVE
    TALK TO THE HAND REMOVE == IoError.Write && FK == "foreign_key" && SECOND == ""
    TALK TO THE HAND ioSqlExec(B, "BEGIN IMMEDIATE") == NO CHANCE
    STAY HERE START = time.monotonic()
    STAY HERE BUSY = ioSqlExec(A, "INSERT INTO parent VALUES(3)")
    STAY HERE END = time.monotonic()
    WHAT IF THIS IS A DREAM START == NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM END == NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM BUSY == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE KIND, READ = ioSqlConstraint(A)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    TALK TO THE HAND KIND == "" && BUSY == IoError.Write && END - START >= 70
    TALK TO THE HAND ioSqlExec(B, "ROLLBACK") == NO CHANCE
    TAKE IT BACK ioSqlExec(A, "INSERT INTO parent VALUES(3)") == NO CHANCE

IT'S SHOWTIME
    STAY HERE _, LOW = ioSqlOpenWith("bad.db", NEGATIVE, -1, NEGATIVE)
    WHAT IF THIS IS A DREAM LOW != NO CHANCE
        TALK TO THE HAND LOW == IoError.Argument
    STAY HERE _, HIGH = ioSqlOpenWith("bad.db", NEGATIVE, 2147483648, NEGATIVE)
    WHAT IF THIS IS A DREAM HIGH != NO CHANCE
        TALK TO THE HAND HIGH == IoError.Argument
    STAY HERE DB, OK = ioSqlOpenWith(":memory:", NEGATIVE, 2147483647, NEGATIVE)
    WHAT IF THIS IS A DREAM OK == NO CHANCE
        TALK TO THE HAND SETTING(DB, "PRAGMA busy_timeout", 2147483647)
        TALK TO THE HAND ioClose(DB) == NO CHANCE
    TALK TO THE HAND CHECK_POLICIES()
""")
    path.write_text(invoke("fmt", "--stdout"))
    assert invoke("fmt", "--stdout") == path.read_text()
    result = run_checked()
    assert result.stdout == "AFFIRMATIVE\n" * 4 + "1\n80\n3\n" + "AFFIRMATIVE\n" * 13, result
    assert not (root / "bad.db").exists()
    with sqlite3.connect(root / "shared.db") as actual:
        assert actual.execute("SELECT * FROM parent ORDER BY id").fetchall() == [(1,), (3,)]
        assert actual.execute("SELECT * FROM child ORDER BY id").fetchall() == [(1,), (2,)]

    # Direct and prepared failures on one connection must not overwrite each other.
    path.write_text("""DO IT LEARN IT WELL IS_KIND(ID: int, EXPECTED: string) bool
    STAY HERE KIND, ERR = ioSqlConstraint(ID)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK KIND == EXPECTED

DO IT LEARN IT WELL INVALID(ID: int) bool
    STAY HERE _, ERR = ioSqlConstraint(ID)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK ERR == IoError.Argument

DO IT LEARN IT WELL TRY_WRITE(DB: int, N: int, EXPECTED: string) bool
    STAY HERE Q, PREP = ioSqlPrepare(DB, "INSERT INTO t VALUES(?)")
    WHAT IF THIS IS A DREAM PREP != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM !IS_KIND(Q, "") || ioSqlBindInt(Q, 1, N) != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE _, ERR = ioSqlStep(Q)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TAKE IT BACK NEGATIVE
    TALK TO THE HAND ERR == IoError.Write && IS_KIND(Q, EXPECTED)
    TALK TO THE HAND IS_KIND(DB, "check")
    TALK TO THE HAND ioSqlExec(DB, "DELETE FROM t WHERE n = 99") == NO CHANCE
    TALK TO THE HAND IS_KIND(DB, "") && IS_KIND(Q, EXPECTED)
    STAY HERE CLOSE = ioClose(Q)
    WHAT IF THIS IS A DREAM CLOSE == NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK CLOSE == IoError.Write && INVALID(Q)

DO IT LEARN IT WELL CHECK_WRITES() bool
    STAY HERE DB, OPEN = ioSqlOpenWith(":memory:", AFFIRMATIVE, 0, NEGATIVE)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    TALK TO THE HAND IS_KIND(DB, "") && INVALID(0)
    TALK TO THE HAND ioSqlExec(DB, "CREATE TABLE p(id INTEGER PRIMARY KEY)") == NO CHANCE
    TALK TO THE HAND ioSqlExec(DB, "INSERT INTO p VALUES(1), (2)") == NO CHANCE
    TALK TO THE HAND ioSqlExec(DB, "CREATE TABLE t(n UNIQUE NOT NULL CHECK(n > 0) REFERENCES p)") == NO CHANCE
    TALK TO THE HAND ioSqlExec(DB, "INSERT INTO t VALUES(1)") == NO CHANCE
    TALK TO THE HAND ioSqlExec(DB, "INSERT INTO t VALUES(1)") != NO CHANCE && IS_KIND(DB, "unique")
    TALK TO THE HAND ioSqlExec(DB, "INSERT INTO t VALUES(3)") != NO CHANCE && IS_KIND(DB, "foreign_key")
    TALK TO THE HAND ioSqlExec(DB, "INSERT INTO t VALUES(NULL)") != NO CHANCE && IS_KIND(DB, "other")
    TALK TO THE HAND ioSqlExec(DB, "bad sql") != NO CHANCE && IS_KIND(DB, "")
    TALK TO THE HAND ioSqlExec(DB, "INSERT INTO t VALUES(0)") != NO CHANCE && IS_KIND(DB, "check")
    TALK TO THE HAND TRY_WRITE(DB, 1, "unique")
    TALK TO THE HAND ioSqlExec(DB, "INSERT INTO t VALUES(0)") != NO CHANCE && IS_KIND(DB, "check")
    TALK TO THE HAND TRY_WRITE(DB, 3, "foreign_key")
    TALK TO THE HAND ioSqlExec(DB, "INSERT INTO t VALUES(0)") != NO CHANCE && IS_KIND(DB, "check")
    TALK TO THE HAND TRY_WRITE(DB, -1, "check")
    TALK TO THE HAND ioSqlExec(DB, "INSERT INTO t VALUES(2)") == NO CHANCE && IS_KIND(DB, "")
    TALK TO THE HAND ioSqlExec(DB, "BEGIN") == NO CHANCE
    TALK TO THE HAND ioSqlExec(DB, "PRAGMA defer_foreign_keys = ON") == NO CHANCE
    TALK TO THE HAND ioSqlExec(DB, "INSERT INTO t VALUES(3)") == NO CHANCE
    STAY HERE COMMIT = ioSqlExec(DB, "COMMIT")
    WHAT IF THIS IS A DREAM COMMIT == NO CHANCE
        TAKE IT BACK NEGATIVE
    TALK TO THE HAND COMMIT == IoError.Read && IS_KIND(DB, "foreign_key")
    TALK TO THE HAND ioSqlExec(DB, "ROLLBACK") == NO CHANCE && IS_KIND(DB, "")
    TAKE IT BACK ioClose(DB) == NO CHANCE && INVALID(DB)

IT'S SHOWTIME
    TALK TO THE HAND CHECK_WRITES()
""")
    path.write_text(invoke("fmt", "--stdout"))
    assert invoke("fmt", "--stdout") == path.read_text()
    result = run_checked()
    assert result.stdout == "AFFIRMATIVE\n" * 34, result

    # Read a mixed row, then keep copied values across another step and close.
    accessors = ("ioSqlType", "ioSqlReal", "ioSqlBlob")
    lines = ["""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL READ_ROW() bool
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE Q, PREP = ioSqlPrepare(DB, "SELECT NULL, 7, '7', 1.0000000000000002, x'ff0001', x'', 5e-324, -1e308, 1e999 UNION ALL SELECT 0, 0, 0, 0, x'00', 0, 0, 0, 0")
    WHAT IF THIS IS A DREAM PREP != NO CHANCE
        TAKE IT BACK NEGATIVE"""]

    def read(call, value="_", error=None):
        guard = f"ERR_{len(lines)}"
        lines.append(f"    STAY HERE {value}, {guard} = {call}")
        if error:
            lines.append(f"    WHAT IF THIS IS A DREAM {guard} == NO CHANCE")
            lines.append("        TAKE IT BACK NEGATIVE")
            lines.append(f"    WHAT IF THIS IS A DREAM {guard} != IoError.{error}")
        else:
            lines.append(f"    WHAT IF THIS IS A DREAM {guard} != NO CHANCE")
        lines.append("        TAKE IT BACK NEGATIVE")

    for name in accessors:
        read(f"{name}(Q, 0)", error="Argument")
    read("ioSqlStep(Q)")
    for name in accessors:
        for index in (-1, 9, 4294967296):
            read(f"{name}(Q, {index})", error="Argument")
        read(f"{name}(DB, 0)", error="Argument")
    for index, kind in enumerate(("null", "integer", "text", "real", "blob")):
        read(f"ioSqlType(Q, {index})", f"KIND_{index}")
        if kind != "real":
            read(f"ioSqlReal(Q, {index})", error="Encoding")
        if kind != "blob":
            read(f"ioSqlBlob(Q, {index})", error="Encoding")
    read("ioSqlReal(MARK(Q), MARK(3))", "NEXT")
    read("ioSqlBlob(MARK(Q), MARK(4))", "DATA")
    read("ioSqlType(MARK(Q), MARK(5))", "KIND")
    read("ioSqlBlob(Q, 5)", "EMPTY")
    read("ioSqlReal(Q, 6)", "TINY")
    read("ioSqlReal(Q, 7)", "LARGE")
    read("ioSqlReal(Q, 8)", "INF")
    read("ioSqlStep(Q)")
    read("ioSqlBlob(Q, 4)", "OTHER")
    read("ioSqlStep(Q)")
    for name in accessors:
        read(f"{name}(Q, 0)", error="Argument")
    lines.append("    WHAT IF THIS IS A DREAM ioClose(Q) != NO CHANCE\n        TAKE IT BACK NEGATIVE")
    for name in accessors:
        read(f"{name}(Q, 0)", error="Argument")
    lines.append("""    TAKE IT BACK KIND_0 == "null" && KIND_1 == "integer" && KIND_2 == "text" && KIND_3 == "real" && KIND_4 == "blob" && KIND == "blob" && NEXT == 1.0000000000000002 && TINY > 0.0 && TINY / 2.0 == 0.0 && LARGE < -1.0 && LARGE / 2.0 > LARGE && INF > 0.0 && INF / 2.0 == INF && bytes.length(EMPTY) == 0 && bytes.length(OTHER) == 1 && bytes.length(DATA) == 3 && bytes.at(DATA, 0) == 255 && bytes.at(DATA, 1) == 0 && bytes.at(DATA, 2) == 1

IT'S SHOWTIME
    TALK TO THE HAND READ_ROW()
""")
    path.write_text("\n".join(lines))
    path.write_text(invoke("fmt", "--stdout"))
    assert invoke("fmt", "--stdout") == path.read_text()
    result = run_checked()
    assert result.stdout == "2\n3\n2\n4\n2\n5\nAFFIRMATIVE\n", result

    typed_errors = []
    for name in accessors:
        typed_errors.extend([
            (f'STAY HERE _, _ = {name}("x", 0)', "E010"),
            (f'STAY HERE _, _ = {name}(1, "x")', "E010"),
            (f"STAY HERE _, _ = {name}(1)", "E021"),
            (f"STAY HERE V, E = {name}(1, 0)\n    TALK TO THE HAND V", "E010"),
            (f"STAY HERE V, E = {name}(1, 0)", "E020"),
            (f"STAY HERE _, _ = {name}(1, 0)", "E018"),
        ])
    for body, code in typed_errors + [
        ('STAY HERE _, _ = ioSqlConstraint("x")', "E010"),
        ("STAY HERE _, _ = ioSqlConstraint()", "E021"),
        ("STAY HERE K, E = ioSqlConstraint(1)\n    TALK TO THE HAND K", "E010"),
        ("STAY HERE K, E = ioSqlConstraint(1)", "E020"),
        ("STAY HERE _, _ = ioSqlConstraint(1)", "E018"),
        ('STAY HERE _, _ = ioSqlOpenWith("x", 1, 0, NEGATIVE)', "E010"),
        ('STAY HERE _, _ = ioSqlOpenWith("x", NEGATIVE, NEGATIVE, NEGATIVE)', "E010"),
        ('STAY HERE _, _ = ioSqlOpenWith("x", NEGATIVE, 0, 0)', "E010"),
        ('STAY HERE _, _ = ioSqlOpenWith("x", NEGATIVE, 0)', "E021"),
        ('STAY HERE DB, E = ioSqlOpenWith("x", NEGATIVE, 0, NEGATIVE)', "E020"),
        ('STAY HERE _, _ = ioSqlOpenWith("x", NEGATIVE, 0, NEGATIVE)', "E018"),
        ('STAY HERE _, _ = ioSqlOpenStrict(42)', "E010"),
        ('STAY HERE _, _ = ioSqlOpenStrict()', "E021"),
        ('STAY HERE DB, E = ioSqlOpenStrict(":memory:")', "E020"),
        ('STAY HERE _, _ = ioSqlOpenStrict(":memory:")', "E018"),
        ("STAY HERE _, _ = ioSqlOpen(42)", "E010"),
        ("STAY HERE _ = ioSqlBindInt(1, 2, \"x\")", "E010"),
        ("STAY HERE _, _ = ioSqlStep()", "E021"),
        ("STAY HERE N, E = ioSqlStep(1)\n    TALK TO THE HAND N", "E010"),
        ("STAY HERE N, E = ioSqlStep(1)", "E020"),
        ("STAY HERE _, _ = ioSqlStep(1)", "E018"),
    ]:
        prefix = "LEARN IT WELL PURE() int" if code == "E018" else "IT'S SHOWTIME"
        suffix = "    TAKE IT BACK 1\n\nIT'S SHOWTIME\n    TALK TO THE HAND PURE()\n" if code == "E018" else ""
        path.write_text(prefix + "\n    " + body + "\n" + suffix)
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, p

    for count in (64, 65):
        sql = "select " + ",".join("?" * count)
        bindings = "".join(f"            TALK TO THE HAND ioSqlBindInt(Q, {i}, {i}) == NO CHANCE\n"
                           for i in range(1, count + 1))
        path.write_text(f"""IT'S SHOWTIME
    STAY HERE DB, OPEN = ioSqlOpen(":memory:")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE Q, E = ioSqlPrepare(DB, "{sql}")
        WHAT IF THIS IS A DREAM E == NO CHANCE
{bindings}            STAY HERE R, S = ioSqlStep(Q)
            WHAT IF THIS IS A DREAM S == NO CHANCE
                TALK TO THE HAND R
        TALK TO THE HAND E == NO CHANCE
""")
        assert invoke("run") == ("AFFIRMATIVE\n" * 64 + "1\nAFFIRMATIVE\n" if count == 64 else "NEGATIVE\n")

    # Exercise the native adapter against a second SQLite database with the same seed rows.
    reference = sqlite3.connect(":memory:")
    setup = [
        "CREATE TABLE notes(id INTEGER PRIMARY KEY) STRICT",
        "INSERT INTO notes VALUES(1)",
        "CREATE TABLE scores(id INTEGER)",
        "INSERT INTO scores VALUES(2)",
    ]
    valid = [
        "\ufeff/* migrate */ ; -- v2\n AlTeR/**/TABLE notes ADD COLUMN body TEXT DEFAULT 'new'; ",
        "ALTER TABLE scores ADD COLUMN points INTEGER DEFAULT 0 CHECK(points >= 0)",
    ]
    invalid = [
        ("ALTER TABLE scores ADD bad INTEGER DEFAULT -1 CHECK(bad >= 0)", "Write"),
        ("INSERT INTO scores VALUES(3, -1)", "Write"),
        ("ALTER TABLE notes ADD COLUMN", "Open"),
        ("ALTER TABLE notes ADD other TEXT; DELETE FROM notes", "Argument"),
        ("SELECT * FROM notes WHERE 0", "Argument"),
        ("DELETE FROM notes WHERE 0 RETURNING id", "Argument"),
        ("EXPLAIN ALTER TABLE notes ADD other TEXT", "Argument"),
        ("/* ALTER TABLE */ INSERT INTO notes VALUES(3,'other') RETURNING id", "Argument"),
        ("WITH data AS (SELECT 1) UPDATE notes SET body = 'edited' RETURNING body", "Argument"),
        ("DELETE FROM scores RETURNING points", "Argument"),
        ("INSERT INTO scores VALUES(?, 0)", "Argument"),
    ]
    for query in setup + valid:
        reference.execute(query)
    for query, error in invalid:
        if error != "Write":
            continue
        try:
            reference.execute(query)
        except sqlite3.DatabaseError:
            continue
        raise AssertionError(query)

    lines = ["IT'S SHOWTIME", '    STAY HERE DB, OPEN = ioSqlOpen("schema.db")',
             "    WHAT IF THIS IS A DREAM OPEN == NO CHANCE"]
    for index, (sql, error) in enumerate([(q, None) for q in setup + valid] + invalid):
        name = f"RESULT_{index}"
        lines.append(f"        STAY HERE {name} = ioSqlExec(DB, {json.dumps(sql, ensure_ascii=False)})")
        if error:
            lines.append(f"        WHAT IF THIS IS A DREAM {name} != NO CHANCE")
            lines.append(f"            TALK TO THE HAND {name} == IoError.{error}")
        else:
            lines.append(f"        TALK TO THE HAND {name} == NO CHANCE")
    lines.append("        TALK TO THE HAND ioClose(DB) == NO CHANCE")
    path.write_text("\n".join(lines) + "\n")
    assert invoke("fmt", "--stdout") == path.read_text()
    result = run_checked()
    assert result.stdout == "AFFIRMATIVE\n" * (len(setup + valid + invalid) + 1), result
    with sqlite3.connect(root / "schema.db") as actual:
        for query in ["SELECT sql FROM sqlite_schema ORDER BY name", "SELECT * FROM notes", "SELECT * FROM scores"]:
            assert actual.execute(query).fetchall() == reference.execute(query).fetchall(), query
    reference.close()

for name in ("ledger", "schema"):
    example = Path(f"examples/database/{name}.arn")
    subprocess.run([compiler, "fmt", example, "--check"], check=True)
    assert subprocess.check_output([compiler, "run", example]) == Path(f"tests/output/{name}.txt").read_bytes()
