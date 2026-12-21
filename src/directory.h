#include <dirent.h>
#include <errno.h>

static int compareNames(const void *a, const void *b) {
    return strcmp((*(String *const *)a)->bytes,(*(String *const *)b)->bytes);
}

static IoNames directoryNames(DIR *dir) {
    IoNames names = {0};
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(dir);
        if (!entry) {
            if (errno) names.r1 = ioReadError;
            break;
        }
        if (!strcmp(entry->d_name,".") || !strcmp(entry->d_name,"..")) continue;
        Part p = text_part(entry->d_name);
        if (utf8_length((const unsigned char *)p.bytes,p.length) < 0) {
            names.r1 = ioEncodingError;
            break;
        }
        String *name = build_string(&p,1,0,0,0,0);
        List next = list_append(names.r0,&name,sizeof name,IO_STRING);
        arc(name,0);
        arcList(names.r0,0);
        names.r0 = next;
    }
    if (!names.r1.present && names.r0.length > 1)
        qsort(names.r0.store->items,(size_t)names.r0.length,sizeof(String *),compareNames);
    return names;
}

static IoNames ioDirectory(String *path) {
    if (memchr(path->bytes,0,path->length)) return (IoNames){{0},ioPathError};
#ifdef ARNIE_FIXTURES
    if (fixtureActive) {
        Fixture *dir = fixturePath(path,0);
        if (!dir || dir->data) return (IoNames){{0},ioOpenError};
        IoNames names = {0};
        for (Fixture *n=dir->children; n; n=n->next) {
            List next = list_append(names.r0,&n->name,sizeof n->name,IO_STRING);
            arcList(names.r0,0);
            names.r0 = next;
        }
        return names;
    }
#endif
    DIR *dir = opendir(path->bytes);
    if (!dir) return (IoNames){{0},ioOpenError};
    IoNames names = directoryNames(dir);
    if (closedir(dir) && !names.r1.present) names.r1 = ioReadError;
    if (names.r1.present) {
        arcList(names.r0,0);
        names.r0 = (List){0};
    }
    return names;
}
