// The exported host can link a new compiler without embedding itself.
#define main independent_main
#include "independent.c"
#undef main

int uppercase_main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "independent-host")) {
        static const unsigned char host[] = {
#include "../build/host.inc"
        };
        return fwrite(host, 1, sizeof host, stdout) != sizeof host || fflush(stdout) ? 2 : 0;
    }
    return independent_main(argc, argv);
}

#include "offline_selector.h"
