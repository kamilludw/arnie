#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE STATUS, DATA, CUT, ERR = ioRun(["./child app", "", "a b", "$(touch sentinel)"], ["ONLY=a=b"], 4)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND STATUS
        TALK TO THE HAND CUT
        TALK TO THE HAND ioStdout(DATA) == NO CHANCE
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -qx 'main.arn:2:40: E004: expected SCREAMING_SNAKE_CASE, try IO_RUN' err; then
        echo 'RED: compiler rejects ioRun with literal arguments and a four-byte capture limit'
        exit 1
    fi
    exit 2
}
cat >child.c <<'C' || exit 2
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int main(int argc, char **argv) {
    char *value = getenv("ONLY");
    if (argc != 4 || *argv[1] || strcmp(argv[2],"a b") ||
        strcmp(argv[3],"$(touch sentinel)") || getenv("SECRET") ||
        !value || strcmp(value,"a=b")) return 1;
    if (write(1,"ok",2)!=2 || write(2,"!!",2)!=2) return 2;
    char block[4096] = {0};
    for (int i=0; i<256; ++i) if (write(1,block,sizeof block)!=sizeof block) return 3;
    return 37;
}
C
cat >probe.c <<'C' || exit 2
#define main program
#include "main.c"
#undef main
#include <errno.h>
#include <sys/wait.h>
int main(int argc, char **argv) {
    if (program(argc,argv)) return 1;
    return waitpid(-1,NULL,WNOHANG)!=-1 || errno!=ECHILD;
}
C
cc -std=c17 child.c -o 'child app' || exit 2
cc -std=c17 probe.c -o probe || exit 2
SECRET=private ./probe >log 2>err || exit 2
[ ! -s err ] && [ ! -e sentinel ] || exit 2
printf '37\nAFFIRMATIVE\nok!!AFFIRMATIVE\n' | cmp - log || exit 2
