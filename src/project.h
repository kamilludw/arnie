// A manifest at the operand root opts the reachable graph into project mode.
#include "versions.h"
static char *manifests[MAX_FILES+PACKAGES+1+MAX_ASSETS];
static int manifest_count;
#include "assets.h"

static char *directory_identity(char *dir, bool nested) {
    if (nested && !manifest_count) return dir;
    const char *relative = nested ? dir+strlen(modules[0].directory)+1 : "";
    int selected = package_id(relative);
    if (selected) return packages[selected].dir;
    char *file = join(dir,"arnie.mod");
    struct stat st;
    if (!nested) find_vendor(dir);
    if (lstat(file,&st)) {
        if (errno != ENOENT) { perror(file); exit(2); }
        if (!nested) {
            if (vendored || vendoring) fail(7,"vendor requires arnie.mod");
            char *lock = join(dir,"arnie.lock");
            if (!lstat(lock,&st)) fail(7,"lockfile requires arnie.mod");
            if (errno!=ENOENT) { perror(lock); exit(2); }
            return dir;
        }
        fail(7,"missing module manifest");
    }
    manifests[manifest_count++] = file;
    if (!nested) {
        packages[0].file = file;
        read_manifest(file,0,NULL);
        open_lock();
        if ((vendored || vendoring) && !pinned) fail(7,"vendor requires arnie.lock");
        lock_record(0,NULL);
        if (!solve_versions(1)) fail(7,conflict);
        if (pinned) {
            if (*next_pin) fail(7,"invalid lockfile");
            manifests[manifest_count++] = lock_path;
        }
        for (int i=1; i<=package_count; i++) {
            manifests[manifest_count++] = packages[i].file;
            if (!pinned && locking) lock_record(i,strrchr(packages[i].dir,'/')+1);
        }
    } else {
        char expected[256];
        if (snprintf(expected,sizeof expected,"%s.%s",packages[0].name,relative)>255)
            fail(8,"module identity exceeds 255 bytes");
        for (char *p=expected; *p; p++) if (*p=='/') *p='.';
        read_manifest(file,-1,expected);
    }
    return dir;
}

static char *read_identity(int id) {
    return directory_identity(modules[id].directory,id != 0);
}
