#!/bin/sh
set -eu
compiler=${1:?}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL RESTART() bool
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE PEER, ACCEPT = ioTcpAccept(SERVER, 2000)
    WHAT IF THIS IS A DREAM ACCEPT != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE SENT, WRITE = ioTcpWrite(PEER, bytes.encode("!"), 2000)
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE DATA, READ = ioTcpRead(CLIENT, 1, 2000)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM SENT != 1 || DATA != bytes.encode("!")
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM ioClose(PEER) != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE END, FIN = ioTcpRead(CLIENT, 1, 2000)
    WHAT IF THIS IS A DREAM FIN != NO CHANCE
        TAKE IT BACK NEGATIVE
    WHAT IF THIS IS A DREAM bytes.length(END) != 0 || ioClose(CLIENT) != NO CHANCE || ioClose(SERVER) != NO CHANCE
        TAKE IT BACK NEGATIVE
    STAY HERE NEXT, BIND = ioTcpListen(PORT)
    WHAT IF THIS IS A DREAM BIND != NO CHANCE
        TALK TO THE HAND BIND == IoError.Open
        TAKE IT BACK NEGATIVE
    STAY HERE _, BUSY = ioTcpListen(PORT)
    WHAT IF THIS IS A DREAM BUSY == NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK BUSY == IoError.Open && ioClose(NEXT) == NO CHANCE

IT'S SHOWTIME
    TALK TO THE HAND RESTART()
ARN
"$compiler" run main.arn >out 2>err || { cat err >&2; exit 2; }
[ ! -s err ] || exit 2
if printf 'AFFIRMATIVE\nNEGATIVE\n' | cmp -s - out; then
    echo 'RED: ioTcpListen returned IoError.Open rebinding after server-first close'
    exit 1
fi
printf 'AFFIRMATIVE\n' | cmp - out || exit 2
