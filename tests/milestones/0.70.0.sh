#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cp tests/service.py "$d" || exit 2
cd "$d" || exit 2
cat >service.arn <<'ARN' || exit 2
WHAT'S IN THIS SETTINGS
    SLOTS: int
    BUDGET: int

DO IT LEARN IT WELL CLOCK() int
    STAY HERE T = time.wall()
    WHAT IF THIS IS A DREAM T != NO CHANCE
        TAKE IT BACK T
    TAKE IT BACK 0

DO IT LEARN IT WELL WRITE(LINE: string) bool
    STAY HERE ERR = ioStdout(bytes.encode(LINE))
    TAKE IT BACK ERR == NO CHANCE

DO IT LEARN IT WELL RECORD() bool
    STAY HERE DB, OPEN = ioSqlOpen("visits.db")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CREATE = ioSqlExec(DB, "create table if not exists visits(id integer primary key)")
    WHAT IF THIS IS A DREAM CREATE != NO CHANCE
        STAY HERE CLOSE = ioClose(DB)
        WHAT IF THIS IS A DREAM CLOSE != NO CHANCE
            ioStatus(1)
        TAKE IT BACK NEGATIVE
    STAY HERE INSERT = ioSqlExec(DB, "insert into visits default values")
    STAY HERE END = ioClose(DB)
    TAKE IT BACK INSERT == NO CHANCE && END == NO CHANCE

DO IT LEARN IT WELL REPLY(PATH: string, ID: int) bytes
    WHAT IF THIS IS A DREAM PATH == "/stop"
        STAY HERE _, STOP = ioHttpStop(ID)
        WHAT IF THIS IS A DREAM STOP == NO CHANCE
            TAKE IT BACK bytes.encode("stopping")
    I GUESS NOT
        WHAT IF THIS IS A DREAM PATH == "/visit" && RECORD()
            TAKE IT BACK bytes.encode("recorded")
    STAY HERE _, ERR = ioHttpUnavailable(ID)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        ioStatus(1)
    STAY HERE LOG = ioLog("info", "error", CLOCK, WRITE, "unavailable", "request", ID)
    WHAT IF THIS IS A DREAM LOG != NO CHANCE
        ioStatus(1)
    TAKE IT BACK bytes.encode("unavailable")

DO IT LEARN IT WELL RUN(SERVER: int, CONFIG: SETTINGS) bool
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE READY = ioLog("info", "info", CLOCK, WRITE, "ready", "port", PORT)
    WHAT IF THIS IS A DREAM READY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE N, ERR = ioHttpServe(SERVER, CONFIG.SLOTS, 10000, CONFIG.BUDGET, REPLY)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE DONE = ioLog("info", "info", CLOCK, WRITE, "stopped", "responses", N)
    TAKE IT BACK DONE == NO CHANCE

DO IT LEARN IT WELL START(FILE: string) bool
    STAY HERE DATA, ERR = ioRead(FILE)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE TEXT = string.decode(DATA)
    WHAT IF THIS IS A DREAM TEXT == NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CONFIG = string.tomlDecode(TEXT, SETTINGS)
    WHAT IF THIS IS A DREAM CONFIG == NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM CONFIG.SLOTS < 1 || CONFIG.SLOTS > 32 || CONFIG.BUDGET < 1 || CONFIG.BUDGET > 2147483647
        TAKE IT BACK NEGATIVE
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE OK = RUN(SERVER, CONFIG)
    STAY HERE CLOSE = ioClose(SERVER)
    TAKE IT BACK OK && CLOSE == NO CHANCE

IT'S SHOWTIME
    STAY HERE FILE, ERR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        WHAT IF THIS IS A DREAM !START(FILE)
            ioStatus(1)
    I GUESS NOT
        TALK TO THE HAND "usage: service settings.toml"
ARN
"$1" emit-c service.arn >service.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'service.arn:37:24: E004: expected SCREAMING_SNAKE_CASE, try IO_HTTP_UNAVAILABLE' err; then
        echo 'RED: ioHttpUnavailable rejected before the service can return 503 on a locked database'
        exit 1
    fi
    exit 2
}
"$1" fmt service.arn --check || exit 2
cc -O2 -std=c17 service.c -lsqlite3 -o service || exit 2
python3 service.py || exit 2
