// Keep the one-operand pass list shared by dispatch and usage.
static const char *const passes[] = {
    "tokens", "parse", "ir", "ir-opt", "emit-ir", "scanner-ir", "driver-project-ir",
    "typecheck", "check-arnie", "check-driver", "resolve", "driver-ir", "driver-c",
    "fmt-driver", "layout", NULL
};

int64_t driverUsage(void) {
    fputs("usage: arnie check FILE [--json|--stats] | bench FILE [--json] | test FILE [--json]"
          " | run FILE [-- ARG...] | build FILE [-o PATH] [--cache DIR|--rebuild DIR] [--jobs N [--stats]]"
          " [--manifest|--verify-manifest JSON] | explain FILE --cache DIR", stderr);
    for (int i=0; passes[i]; i++) fprintf(stderr," | %s FILE",passes[i]);
    fputs(" | emit-c FILE [--jobs N] | emit-c FILE --profile | driver-c FILE --profile | describe FILE | context FILE | parity COMPILER FILE... | conformance [COMPILER] | fmt FILE [--check|--stdout]"
          " | test-ir FILE [--json] | bench-ir FILE [--json] | rebuild-c (independent only) | --build-info\n",stderr);
    return 2;
}
