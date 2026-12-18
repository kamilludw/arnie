#ifndef ARNIE_EXACT_DIRECTORY_H
#define ARNIE_EXACT_DIRECTORY_H

// stat alone accepts a different spelling on a case-insensitive volume.
static bool exact_directory(const char *parent, const char *name) {
    DIR *d = opendir(*parent ? parent : "/");
    if (!d) return false;
    bool found = false;
    for (struct dirent *e; (e = readdir(d)); ) {
        if (strcmp(e->d_name, name)) continue;
        struct stat st;
        char *child = join(parent, name);
        found = !lstat(child, &st) && S_ISDIR(st.st_mode);
        free(child);
        break;
    }
    closedir(d);
    return found;
}

#endif
