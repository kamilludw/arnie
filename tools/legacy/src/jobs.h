// Signatures are complete. Body checks share that immutable snapshot by fork.
// Return C followed by the facts needed for whole-program validation.
#include <sys/wait.h>

enum { MAX_JOBS = 32 };
static int jobs = 1, peak_jobs;

typedef struct {
    int id;
    pid_t pid;
    FILE *body, *errors;
} Job;

static void worker(Job job) {
    if (dup2(fileno(job.errors),STDERR_FILENO)<0) _exit(2);
    worker_module = job.id;
    // Earlier batches have already returned their edges to the parent.
    for (int i=0; i<function_count; i++) functions[i].caller_count = 0;
    output = job.body;
    emit_bodies();
    long bytes = ftell(output);
    if (bytes < 0) _exit(2);
    Module *m = &modules[job.id];
    for (int i=0; i<m->size; i++) fputc(m->imports[i].used,output);
    for (int i=0; i<function_count; i++) {
        Function *f = &functions[i];
        if (f->uses_io) fprintf(output,"%d -1\n",i);
        for (int k=0; k<f->caller_count; k++)
            fprintf(output,"%d %d\n",i,f->callers[k]);
    }
    fprintf(output,"-1 -1\n");
    if (!fwrite(&bytes,sizeof bytes,1,output) || fflush(output) || ferror(output)) _exit(2);
    _exit(0);
}

static void merge_job(Job job) {
    FILE *f = job.body;
    long bytes;
    if (fseek(f,-(long)sizeof bytes,SEEK_END) || !fread(&bytes,sizeof bytes,1,f) ||
        fseek(f,0,SEEK_SET)) exit(2);
    entries[job.id].start = ftell(output);
    transfer(f,bytes,output,NULL,NULL);
    entries[job.id].end = ftell(output);
    if (entries[job.id].start < 0 || entries[job.id].end < 0) exit(2);
    Module *m = &modules[job.id];
    for (int i=0; i<m->size; i++) m->imports[i].used = fgetc(f) == 1;
    for (;;) {
        int id, caller;
        if (fscanf(f,"%d %d",&id,&caller)!=2) exit(2);
        if (id < 0) break;
        Function *fn = &functions[id];
        if (caller < 0) fn->uses_io = true;
        else {
            if (fn->caller_count == fn->caller_capacity)
                fn->callers = grow(fn->callers,&fn->caller_capacity,sizeof *fn->callers);
            fn->callers[fn->caller_count++] = caller;
        }
    }
}

static void parallel_bodies(void) {
    for (int i=0; i<function_count; i++) {
        Function *f = &functions[i];
        if (entries[inputs[origin(f->decl.line)].module].hit) f->uses_io = f->effect;
    }
    for (int id=0; id<module_count;) {
        Job batch[MAX_JOBS];
        int n = 0, rc = 0;
        if (fflush(output)) exit(2);
        while (n < jobs && id < module_count) {
            int next = id++;
            if (entries[next].hit) continue;
            Job j = {.id=next,.body=tmpfile(),.errors=tmpfile()};
            if (!j.body || !j.errors || (j.pid=fork())<0) {
                perror("module worker");
                rc = 2;
                break;
            }
            if (!j.pid) worker(j);
            batch[n++] = j;
            if (n > peak_jobs) peak_jobs = n;
        }
        // Reap the entire batch even when an earlier module failed.
        for (int i=0; i<n; i++) {
            int status;
            pid_t pid;
            do pid = waitpid(batch[i].pid,&status,0); while (pid<0 && errno==EINTR);
            if (rc) continue;
            if (pid<0 || !WIFEXITED(status)) rc = 2;
            else rc = WEXITSTATUS(status);
            FILE *errors = batch[i].errors;
            transfer(errors,length(errors),stderr,NULL,NULL);
        }
        if (rc) exit(rc);
        for (int i=0; i<n; i++) {
            merge_job(batch[i]);
            fclose(batch[i].body);
            fclose(batch[i].errors);
        }
    }
}
