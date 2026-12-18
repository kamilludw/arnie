// Only the staged default and mixed entry points include this selector.
int legacy_main(int, char **);

int main(int argc, char **argv) {
    if (argc < 2 || strncmp(argv[1], "--names=", 8))
        return uppercase_main(argc, argv);
    int legacy = !strcmp(argv[1], "--names=legacy");
    if ((!legacy && strcmp(argv[1], "--names=uppercase")) ||
        (argc >= 3 && !strncmp(argv[2], "--names=", 8))) {
        fputs("usage: arnie [--names=uppercase|legacy] COMMAND ...\n", stderr);
        return 2;
    }
    argv[1] = argv[0];
    return legacy ? legacy_main(argc - 1, argv + 1) : uppercase_main(argc - 1, argv + 1);
}
