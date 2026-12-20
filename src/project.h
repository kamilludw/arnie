// A manifest at the operand root opts the reachable graph into project mode.
#include "versions.h"
static char *manifests[MAX_FILES+PACKAGES];
static int manifest_count;

static char *read_identity(int id) {
    char *dir = modules[id].directory;
    if (id && !manifest_count) return dir;
    const char *relative = id ? dir+strlen(modules[0].directory)+1 : "";
    int selected = package_id(relative);
    if (selected) return packages[selected].dir;
    char *file = join(dir,"arnie.mod");
    struct stat st;
    if (lstat(file,&st)) {
        if (errno != ENOENT) { perror(file); exit(2); }
        if (!id) return dir;
        fail(7,"missing module manifest");
    }
    manifests[manifest_count++] = file;
    if (!id) {
        read_manifest(file,0,NULL);
        if (!solve_versions(1)) fail(7,conflict);
        for (int i=1; i<=package_count; i++) manifests[manifest_count++] = packages[i].file;
    } else {
        char expected[256];
        if (snprintf(expected,sizeof expected,"%s.%s",packages[0].name,relative)>255)
            fail(8,"module identity exceeds 255 bytes");
        for (char *p=expected; *p; p++) if (*p=='/') *p='.';
        read_manifest(file,-1,expected);
    }
    return dir;
}
