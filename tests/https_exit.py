"""A worker running exit handlers cannot clean up the main thread's handle."""
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    with (root/"client.c").open("wb") as out:
        subprocess.run([sys.argv[1], "emit-c", "examples/network/https.arn"], stdout=out, check=True)
    (root/"probe.c").write_text("""
#define main clientMain
#include "client.c"
#undef main

static void checkOwner(void) {
    if (!httpsIdle.handle) _Exit(42);
}

static void *quit(void *unused) {
    exit(0);
}

int main(void) {
    if (atexit(checkOwner) || atexit(httpsDiscard)) return 2;
    httpsIdle.handle = curl_easy_init();
    if (!httpsIdle.handle) return 2;
    pthread_t thread;
    if (pthread_create(&thread,NULL,quit,NULL)) return 2;
    pthread_join(thread,NULL);
    return 2;
}
""")
    subprocess.run(["cc", "-std=c17", "probe.c", "-lcurl", "-o", "probe"], cwd=root, check=True)
    subprocess.run(["./probe"], cwd=root, timeout=5, check=True)
