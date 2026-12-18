// Native entry for tests that move the executable without its siblings.
#include <string.h>

int legacy_main(int, char **);

int main(int argc, char **argv) {
    // Recursive comparison calls carry the already-selected grammar.
    if (argc > 1 && !strcmp(argv[1], "--names=legacy")) {
        argv[1] = argv[0];
        ++argv;
        --argc;
    }
    return legacy_main(argc, argv);
}
