static bool manifest;
static char *expected_manifest;

static int record_build(void) {
    static const char script[] = {
#include "../build/manifest.inc"
    };
    char *args[9 + MAX_FILES] = {"python3","-I","-c",(char *)script,ARNIE_VERSION,
        *modules[0].directory ? modules[0].directory : "/", (char *)destination,
        expected_manifest ? expected_manifest : ""};
    for (int i=0; i<input_count; i++) args[8+i]=inputs[i].file;
    return launch(args,true);
}

// Consume a final reporting option only at an option boundary. Paths may
// themselves be named --manifest, --verify-manifest or --jobs.
static int manifest_options(int argc, char **argv) {
    // Build options take one operand each, except the trailing job stats flag.
    int next = 3;
    while (next+1 < argc && (!strcmp(argv[next],"-o") || !strcmp(argv[next],"--cache") ||
               !strcmp(argv[next],"--rebuild") || !strcmp(argv[next],"--jobs"))) next+=2;
    if (next < argc && !strcmp(argv[next],"--stats")) next++;
    if (argc==next+2 && !strcmp(argv[next],"--verify-manifest")) {
        expected_manifest=argv[argc-1];
        if (!*expected_manifest) return -1;
        argc-=2;
    } else if (argc==next+1 && !strcmp(argv[next],"--manifest")) {
        manifest=true;
        argc--;
    }
    return argc;
}

int64_t driverLink(void) {
    if (expected_manifest) return record_build();
    if (native_link()) return 2;
    return manifest ? record_build() : 0;
}
