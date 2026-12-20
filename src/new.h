// Initialize only an empty directory. Exclusive creation protects each file
// even if another writer arrives after the directory scan.
static int new_project(const char *dir, const char *identity) {
    if (!screaming(identity) || strlen(identity)>63) {
        fputs("expected uppercase module name of at most 63 bytes\n",stderr);
        return 2;
    }
    if (mkdir(dir,0777) && errno!=EEXIST) { perror(dir); return 2; }
    DIR *d = opendir(dir);
    if (!d) { perror(dir); return 2; }
    struct dirent *e;
    errno = 0;
    while ((e=readdir(d))) {
        if (!strcmp(e->d_name,".") || !strcmp(e->d_name,"..")) continue;
        closedir(d);
        fputs("new requires an empty directory\n",stderr);
        return 2;
    }
    int error = errno;
    if (closedir(d) || error) {
        if (error) errno = error;
        perror(dir);
        return 2;
    }
    char declaration[72];
    snprintf(declaration,sizeof declaration,"module %s\n",identity);
    const char *files[] = {"arnie.mod","main.arn"};
    const char *contents[] = {declaration,"IT'S SHOWTIME\n    TALK TO THE HAND \"Hello, world!\"\n"};
    for (int i=0; i<2; i++) {
        char *file = join(dir,files[i]);
        FILE *out = fopen(file,"wx");
        if (!out) { perror(file); return 2; }
        int result = fputs(contents[i],out);
        if (fclose(out) || result==EOF) { perror(file); return 2; }
    }
    return 0;
}
