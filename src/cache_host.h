// Each worker emits a verified preamble followed by module markers, with
// bodies only in its assigned range. Keep the first preamble and insert
// validated hits at their original positions.
static int assemble_modules(Emission job, FILE *hits) {
    if (fseek(job.body,0,SEEK_SET)) return 2;
    bool keep = job.first==0;
    int active = -1;
    ssize_t n;
    while ((n=getline(&line,&cap,job.body))>=0) {
        if (strncmp(line,"#module ",8)) {
            if (keep && fwrite(line,1,(size_t)n,output)!=(size_t)n) return 2;
            continue;
        }
        int file;
        if (sscanf(line+8,"%d",&file)!=1 || file<0 || file>=input_count) return 2;
        int id = inputs[file].module;
        if (id>=job.limit) break;
        if (id<job.first) continue;
        if (id<=active) return 2;
        keep = true;
        if (active>=0 && (entries[active].end=ftell(output))<0) return 2;
        active = id;
        if (entries[id].hit) {
            long start = entries[id].start;
            if (fseek(hits,start,SEEK_SET)) return 2;
            transfer(hits,entries[id].end-start,output,NULL,NULL);
        } else if ((entries[id].start=ftell(output))<0) return 2;
    }
    if (active>=0 && (entries[active].end=ftell(output))<0) return 2;
    return ferror(job.body) || (n<0 && !feof(job.body)) || fflush(output) ? 2 : 0;
}

// Partition the ordered graph by miss count. Each worker verifies the whole
// graph, keeping diagnostics and global symbol numbering identical to serial.
static int emit_modules(FILE *hits) {
    int misses = 0;
    for (int id=0; id<module_count; id++) misses += !entries[id].hit;
    int count = misses<jobs ? misses : jobs;
    // Even a fully warm graph needs the shared declarations and verifier.
    if (!count) count = 1;
    Emission batch[MAX_JOBS] = {0};
    int status = 0, next = 0, started = 0;
    for (int i=0; i<count; i++) {
        Emission *job = &batch[i];
        job->first = next;
        int quota = misses/count + (i<misses%count);
        while (next<module_count && (quota || i==count-1))
            if (!entries[next++].hit) quota--;
        job->limit = next;
        status = dispatch("cache-ir",true,job);
        if (status) break;
        started++;
        if (misses || jobs==1 || module_count==1) peak_jobs = started;
    }
    // Always reap all children. Report only the first failure in source order.
    for (int i=0; i<started; i++) {
        int result;
        pid_t pid;
        do pid = waitpid(batch[i].pid,&result,0); while (pid<0 && errno==EINTR);
        if (status) continue;
        status = pid<0 || !WIFEXITED(result) ? 2 : WEXITSTATUS(result);
        if (status) {
            FILE *errors = batch[i].errors;
            transfer(errors,length(errors),stderr,NULL,NULL);
        }
    }
    if (!status && !(output=tmpfile())) status = 2;
    for (int i=0; i<count; i++) {
        if (!status) status = assemble_modules(batch[i],hits);
        if (batch[i].body) fclose(batch[i].body);
        if (batch[i].errors) fclose(batch[i].errors);
    }
    return status;
}

static int cached_translation(void) {
    int status = translate("cache-key",true);
    if (status) return status;
    prepare_cache();
    if (fputs("verified-ir 8\n",shared_key)<0) cache_error();
    long size = length(output);
    transfer(output,size,shared_key,NULL,NULL);
    if (fclose(output)) cache_error();
    output = tmpfile();
    if (!output) cache_error();
    lookup_entries();
    if (explain) {
        fclose(shared_key);
    } else {
        FILE *hits = output;
        output = NULL;
        status = emit_modules(hits);
        fclose(hits);
        if (!status) save_cache();
        else fclose(shared_key);
    }
    for (int i=0; i<input_count; i++) fclose(inputs[i].stream);
    return status;
}
