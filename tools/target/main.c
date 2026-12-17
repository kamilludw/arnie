// Expose only checking and checked emission. The Arnie compiler reads FILE.
#define main target_scanner
#include "generated.c"
#undef main

int main(int argc, char **argv) {
    if (argc != 3 || (strcmp(argv[1], "check") && strcmp(argv[1], "emit-c"))) {
        fputs("usage: target check FILE | emit-c FILE\n", stderr);
        return 2;
    }
    if (!strcmp(argv[1], "check")) {
        char *check[] = {argv[0], "check-json", ".", argv[2], NULL};
        return target_scanner(4, check);
    }
    char *emit[] = {argv[0], "scanner-ir", ".", argv[2], "",
#include "ir.inc"
        , NULL};
    return target_scanner((int)(sizeof emit / sizeof *emit) - 1, emit);
}
