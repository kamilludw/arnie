// One grammar per process. Never guess from an input or retry a rejected file.
#include <stdio.h>
#include <string.h>

int legacy_main(int, char **);
int uppercase_main(int, char **);

static int usage(void) {
#ifdef ARNIE_REHEARSAL
    fputs("usage: arnie --names=legacy COMMAND ...\n"
          "       arnie [--names=uppercase]"
#else
    fputs("usage: arnie [--names=legacy] COMMAND ...\n"
          "       arnie --names=uppercase"
#endif
          " check FILE [--json|--stats] | run FILE [-- ARG...]"
          " | build FILE [-o PATH] [--cache DIR|--rebuild DIR] [--jobs N [--stats]]"
          " [--manifest|--verify-manifest JSON] | explain FILE --cache DIR"
          " | emit-c FILE [--jobs N] | fmt FILE [--stdout|--check]"
          " | parity --reference-names=uppercase|legacy|native COMPILER FILE..."
          " | typecheck FILE | conformance [[--candidate-names=uppercase|legacy] COMPILER]"
#ifdef ARNIE_REHEARSAL
          " | rebuild-c"
#endif
          " | check-driver FILE | driver-c FILE | --build-info\n", stderr);
    return 2;
}

int main(int argc, char **argv) {
    if (argc < 2) return usage();
    if (!strncmp(argv[1], "--names=", 8)) {
        int upper = !strcmp(argv[1], "--names=uppercase");
        if ((!upper && strcmp(argv[1], "--names=legacy")) ||
            argc < 3 || !strncmp(argv[2], "--names=", 8)) return usage();
        argv[1] = argv[0];
        ++argv;
        --argc;
        if (!upper) return legacy_main(argc, argv);
    }
#ifndef ARNIE_REHEARSAL
    else return legacy_main(argc, argv);
#endif

    if (!strcmp(argv[1], "parity") &&
        (argc < 5 || strncmp(argv[2], "--reference-names=", 18))) return usage();
    const char *commands[] = {"check", "run", "emit-c", "fmt", "check-driver",
                              "driver-c", "build", "explain", "parity", "typecheck",
#ifdef ARNIE_REHEARSAL
                              "rebuild-c",
#endif
                              "conformance", "--build-info", NULL};
    for (int i=0; commands[i]; ++i) {
        if (strcmp(argv[1], commands[i])) continue;
        if (argc == 4 && (!strcmp(argv[1], "emit-c") || !strcmp(argv[1], "driver-c"))
            && !strcmp(argv[3], "--profile")) return usage();
        return uppercase_main(argc, argv);
    }
    return usage();
}
