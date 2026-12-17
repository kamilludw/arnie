// The verified emitter labels the start of each module's functions. A hit
// has only a label, so insert its validated bytes at the original position.
static int assemble_modules(FILE *generated, FILE *hits) {
    if (fseek(generated,0,SEEK_SET)) return 2;
    int active = -1;
    ssize_t n;
    while ((n=getline(&line,&cap,generated))>=0) {
        if (strncmp(line,"#module ",8)) {
            if (fwrite(line,1,(size_t)n,output)!=(size_t)n) return 2;
            continue;
        }
        if (active>=0 && (entries[active].end=ftell(output))<0) return 2;
        int file;
        if (sscanf(line+8,"%d",&file)!=1 || file<0 || file>=input_count ||
            inputs[file].module<=active) return 2;
        active = inputs[file].module;
        if (entries[active].hit) {
            long start = entries[active].start;
            if (fseek(hits,start,SEEK_SET)) return 2;
            transfer(hits,entries[active].end-start,output,NULL,NULL);
        } else if ((entries[active].start=ftell(output))<0) return 2;
    }
    if (active>=0 && (entries[active].end=ftell(output))<0) return 2;
    return ferror(generated) || !feof(generated) || fflush(output) ? 2 : 0;
}

static int cached_translation(void) {
    int status = translate("cache-key",true);
    if (status) return status;
    prepare_cache();
    if (fputs("verified-ir 1\n",shared_key)<0) cache_error();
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
        status = translate("cache-ir",true);
        if (!status) {
            FILE *generated = output;
            output = tmpfile();
            if (!output) cache_error();
            status = assemble_modules(generated,hits);
            fclose(generated);
        }
        fclose(hits);
        if (!status) save_cache();
        else fclose(shared_key);
    }
    for (int i=0; i<input_count; i++) fclose(inputs[i].stream);
    return status;
}
