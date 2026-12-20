#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL ECHO() int
    STAY HERE SERVER, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, QUERY = ioTcpPort(SERVER)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -2
    STAY HERE CLIENT, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK -3
    STAY HERE PEER, ACCEPT = ioTcpAccept(SERVER, 2000)
    WHAT IF THIS IS A DREAM ACCEPT != NO CHANCE
        TAKE IT BACK -4
    STAY HERE _, TIMEOUT = ioTcpAccept(SERVER, 5)
    WHAT IF THIS IS A DREAM TIMEOUT != NO CHANCE
        TALK TO THE HAND TIMEOUT == IoError.Timeout
    STAY HERE _, INVALID = ioTcpRead(PEER, 65537, 50)
    WHAT IF THIS IS A DREAM INVALID != NO CHANCE
        TALK TO THE HAND INVALID == IoError.Argument
    STAY HERE SENT, WRITE = ioTcpWrite(CLIENT, bytes.encode("ab"), 2000)
    WHAT IF THIS IS A DREAM WRITE != NO CHANCE
        TAKE IT BACK -5
    TALK TO THE HAND SENT
    STAY HERE DATA, READ = ioTcpRead(PEER, 65536, 2000)
    WHAT IF THIS IS A DREAM READ != NO CHANCE
        TAKE IT BACK -6
    STAY HERE N, ISSUE = ioTcpWrite(PEER, DATA, 2000)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK -7
    TALK TO THE HAND N
    STAY HERE BACK, RECEIVE = ioTcpRead(CLIENT, 1, 2000)
    WHAT IF THIS IS A DREAM RECEIVE != NO CHANCE
        TAKE IT BACK -8
    TALK TO THE HAND BACK == bytes.encode("a")
    TALK TO THE HAND ioClose(CLIENT) == NO CHANCE
    STAY HERE END, CLOSED = ioTcpRead(PEER, 1, 2000)
    WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
        TAKE IT BACK -9
    TAKE IT BACK bytes.length(END)

IT'S SHOWTIME
    TALK TO THE HAND ECHO()
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:2:30: E004: expected SCREAMING_SNAKE_CASE, try IO_TCP_LISTEN' err; then
        echo 'RED: ioTcpListen rejected before loopback echo'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
cat >probe.c <<'C' || exit 2
#define _POSIX_C_SOURCE 200809L
#include <sys/socket.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdlib.h>
static int closed;
static int checked_close(int fd) {
    if (close(fd) || fcntl(fd,F_GETFD) != -1 || errno != EBADF) abort();
    closed++;
    return 0;
}
static ssize_t partial_send(int fd,const void *buf,size_t n,int flags) {
    return send(fd,buf,n > 1 ? 1 : n,flags);
}
#define send partial_send
#define close checked_close
#define main example
#include "main.c"
#undef main
int main(int argc,char **argv) {
    alarm(10);
    return example(argc,argv) || closed != 3;
}
C
cc -std=c17 probe.c -o run || exit 2
./run >actual || exit 2
printf 'AFFIRMATIVE\nAFFIRMATIVE\n1\n1\nAFFIRMATIVE\nAFFIRMATIVE\n0\n' >want || exit 2
cmp want actual || exit 2
