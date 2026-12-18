#include "exact.h"

static int graph_files(char **args, bool close_files) {
    int n = 2;
    for (int i=0; i<input_count; i++) {
        int id = inputs[i].module;
        args[n++] = id ? modules[id].directory + strlen(modules[0].directory)+1 : ".";
        args[n++] = inputs[i].file;
        if (close_files) fclose(inputs[i].stream);
    }
    return n;
}

// The experimental checker needs a file inventory, not a native pass.
// Read only import prefixes. Syntax, alias and cycle checks belong to Arnie.
static void project_files(bool defer_missing) {
    const char prefix[] = "I HAVE DETAILED FILES ";
    for (int i=0; i<input_count; i++) {
        while (getline(&line,&cap,inputs[i].stream)>=0) {
            if (strncmp(line,prefix,sizeof prefix-1)) continue;
            char *p = line+sizeof prefix-1;
            char *dir = modules[0].directory;
            for (;;) {
                p += strspn(p," ");
                size_t n = strspn(p,"ABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789");
                if (!n || n>63) break;
                char component[64] = {0};
                memcpy(component,p,n);
                if (!exact_directory(dir,component)) break;
                char *next = join(dir,component);
                if (dir != modules[0].directory) free(dir);
                dir = next;
                p += n;
                p += strspn(p," ");
                if (*p=='.') { p++; continue; }
                if (*p && !strchr("#\r\n",*p)) break;
                // The project checker can point a JSON diagnostic at the
                // import token even when the directory cannot be opened.
                struct stat st;
                if (defer_missing && (stat(dir,&st) || !S_ISDIR(st.st_mode))) break;
                int id = 1;
                while (id<module_count && strcmp(modules[id].directory,dir)) id++;
                if (id==module_count) {
                    if (id==MAX_FILES) fail(8,"module graph exceeds 128 modules");
                    modules[module_count++].directory = dir;
                    directory(id,NULL);
                    dir = NULL;
                }
                break;
            }
            if (dir != modules[0].directory) free(dir);
        }
        if (ferror(inputs[i].stream)) { perror(inputs[i].file); exit(2); }
    }
}
