// Both hosts publish validated, changed files through this atomic rename.
static int replace_formatted(FILE *candidate, struct stat info) {
    // Write next to the original so rename is atomic on the same filesystem.
    char *tmp = malloc(strlen(path)+16);
    if (!tmp) return 2;
    sprintf(tmp,"%s.fmt.XXXXXX",path);
    int fd = mkstemp(tmp);
    if (fd < 0) { perror(path); free(tmp); return 2; }
    FILE *dst = fdopen(fd,"wb");
    if (!dst) { close(fd); unlink(tmp); free(tmp); return 2; }
    if (fseek(candidate,0,SEEK_SET)) { fclose(dst); unlink(tmp); free(tmp); return 2; }
    int c;
    while ((c=fgetc(candidate))!=EOF) fputc(c,dst);
    bool bad = ferror(candidate) || ferror(dst) || fchmod(fd,info.st_mode & 0777);
    if (fclose(dst)) bad = true;
    struct stat now;
    if (bad || lstat(path,&now) || now.st_dev != info.st_dev || now.st_ino != info.st_ino ||
        now.st_size != info.st_size || now.st_mtime != info.st_mtime || rename(tmp,path)) {
        fprintf(stderr,"%s: write failed or file changed during formatting\n",path);
        unlink(tmp);
        free(tmp);
        return 2;
    }
    free(tmp);
    return 0;
}
