// Link only the generated scanner object. No bootstrap checker or emitter.
#include <stdlib.h>

int arnie_tokens(int argc, char **argv);

int main(int argc, char **argv) {
    char *runtime[] = {
#include "../build/ir.inc"
    };
    size_t count = sizeof runtime / sizeof *runtime;
    char **args = calloc(argc + count + 2, sizeof *args);
    if (!args) return 2;
    for (int i = 0; i < argc; i++) args[i] = argv[i];
    args[argc++] = "";
    for (size_t i = 0; i < count; i++) args[argc++] = runtime[i];
    int status = arnie_tokens(argc, args);
    free(args);
    return status;
}
