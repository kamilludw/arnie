#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#ifdef __APPLE__
// Darwin hides mkdtemp when stdlib.h precedes _DARWIN_C_SOURCE.
extern char *mkdtemp(char *);
#endif

// Consume fd. Descend only through open directories, never through a link.
// Keep trying siblings after a failure and report any incomplete cleanup.
static int tempClear(int fd, int depth) {
    DIR *dir = fdopendir(fd);
    if (!dir) {
        close(fd);
        return 1;
    }
    int failed = 0;
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(dir);
        if (!entry) {
            if (errno) failed = 1;
            break;
        }
        const char *name = entry->d_name;
        if (!strcmp(name,".") || !strcmp(name,"..")) continue;
        struct stat st;
        if (fstatat(dirfd(dir),name,&st,AT_SYMLINK_NOFOLLOW)) failed = 1;
        else if (S_ISDIR(st.st_mode)) {
            int child = depth ? openat(dirfd(dir),name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC) : -1;
            if (child < 0 || tempClear(child,depth-1) ||
                unlinkat(dirfd(dir),name,AT_REMOVEDIR)) failed = 1;
        } else if (unlinkat(dirfd(dir),name,0)) failed = 1;
    }
    if (closedir(dir)) failed = 1;
    return failed;
}
