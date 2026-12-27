// Only checked names, types, manifest paths and version constraints enter JSON strings.
// Keep filesystem paths and free-form source text out of the report.
typedef struct {
    const char *name, *module;
    size_t budget;
    bool api, compat;
} Query;

static bool query_options(Query *q, int argc, char **argv) {
    if ((argc-3)%2) return false;
    for (int i=3; i<argc; i+=2) {
        const char *s = argv[i+1];
        if (!*s) return false;
        if (!strcmp(argv[i],"--name") && !q->name) q->name = s;
        else if (!strcmp(argv[i],"--module") && !q->module) q->module = s;
        else if (!strcmp(argv[i],"--bytes") && !q->budget) {
            while (*s) {
                unsigned digit = (unsigned)(*s++ - '0');
                if (digit > 9 || q->budget > (SIZE_MAX-digit)/10) return false;
                q->budget = q->budget*10 + digit;
            }
            if (q->budget < 64) return false;
        } else return false;
    }
    if (!q->budget) q->budget = SIZE_MAX;
    return true;
}

static const char *symbol_module(Span decl) {
    int id = inputs[origin(decl.line)].module;
    return id ? modules[id].directory + strlen(modules[0].directory)+1 : ".";
}

static void write_type(FILE *out, Type t) {
    if (t >= CALLBACK) {
        Function *f = &callbacks[t-CALLBACK];
        fputs(f->effect ? "\"DO IT(" : "\"(",out);
        for (int i=0; i<f->arity; i++)
            fprintf(out,"%s%s",i ? ", " : "",type_name(f->params[i].type));
        fprintf(out,") => %s\"",type_name(f->result));
        return;
    }
    bool optional = t < 0;
    if (optional) t = wrapped(t);
    if (t >= SET) {
        fprintf(out,"\"%s\"",type_name(t));
        return;
    }
    bool list = t >= LIST && t < MAP;
    if (list) t = list_element(t);
    bool map = t >= MAP;
    fprintf(out,"\"%s",list ? "[" : "");
    if (map) {
        fprintf(out,"{%s: ",type_name(map_key(t)));
        t = map_value(t);
    }
    if (t >= RECORD && t != io_error) {
        const char *owner = symbol_module(records[t-RECORD].decl);
        if (strcmp(owner,".")) fprintf(out,"%s.",owner);
    }
    fprintf(out,"%s%s%s\"",type_name(t),optional ? "?" : map ? "}" : "",list ? "]" : "");
}

static void write_signature(FILE *out, Function *f) {
    fprintf(out,",\"effect\":%s,\"params\":[",f->effect ? "true" : "false");
    int first = f->contract ? 1 : 0;
    for (int i=first; i<f->arity; i++) {
        fprintf(out,"%s{\"name\":\"%s\",\"type\":",i==first ? "" : ",",f->params[i].name);
        write_type(out,f->params[i].type);
        fputc('}',out);
    }
    fputs("],\"results\":[",out);
    Type last = f->result;
    if (!f->result_count) write_type(out,last);
    for (int i=0; i<f->result_count; i++) {
        if (i) fputc(',',out);
        last = f->results[i];
        write_type(out,last);
    }
    fputs("],\"error\":",out);
    Type error = wrapped(last);
    if (f->result_count && error >= RECORD && records[error-RECORD].enumeration)
        write_type(out,error);
    else fputs("null",out);
}

static void write_members(FILE *out, Record *r) {
    if (r->interface) {
        fputs(",\"methods\":[",out);
        Type t = RECORD + (int)(r-records);
        Implementation *b = implementation(t,t);
        for (int i=0; i<b->size; i++) {
            Function *m = &b->requirements[i];
            fprintf(out,"%s{\"name\":\"%s\"",i ? "," : "",m->method);
            write_signature(out,m);
            fputc('}',out);
        }
    } else {
        fprintf(out,",\"%s\":[",r->enumeration ? "variants" : "fields");
        for (int i=0; i<r->size; i++) {
            Field *f = &r->fields[i];
            fprintf(out,"%s{\"name\":\"%s\",",i ? "," : "",f->name);
            if (r->enumeration) {
                fputs("\"payload\":[",out);
                for (int j=0; j<f->arity; j++) {
                    if (j) fputc(',',out);
                    write_type(out,f->payload[j]);
                }
                fputc(']',out);
            } else {
                fputs("\"type\":",out);
                write_type(out,f->type);
            }
            fputc('}',out);
        }
    }
    fputc(']',out);
}

// Include resolved versions privately, keeping describe and its byte budget stable.
static void write_metadata(void) {
    printf("\"module\":\"%s\",\"requirements\":[",packages[0].name);
    for (int i=0; i<requirement_count; i++) {
        Requirement e = requirements[i];
        printf("%s[\"%s\",\"%s\",\"%s\"]",i ? "," : "",
               e.owner ? packages[e.owner].name : "",packages[e.target].name,e.range);
    }
    fputs("],\"selected\":[",stdout);
    for (int i=1; i<=package_count; i++)
        printf("%s[\"%s\",\"%s\"]",i>1 ? "," : "",packages[i].name,strrchr(packages[i].dir,'/')+1);
    fputs("],\"assets\":[",stdout);
    for (int i=0; i<asset_count; i++)
        printf("%s\"%s\"",i ? "," : "",assets[i].path);
    fputs("],",stdout);
}

static int report_symbols(Query q) {
    static const char head[] = "{\"version\":1,\"symbols\":[";
    static const char tail[] = "],\"truncated\":false}\n";
    size_t left = q.budget - (sizeof head-1) - (sizeof tail-1);
    bool comma = false, truncated = false;
    if (q.compat) {
        fputc('{',stdout);
        write_metadata();
        fputs(head+1,stdout);
    } else fputs(head,stdout);
    int declarations = record_count+function_count;
    for (int i=0; i<declarations+constant_count; i++) {
        Record *r = i < record_count ? &records[i] : NULL;
        Constant *c = i >= declarations ? &constants[i-declarations] : NULL;
        Function *f = r || c ? NULL : &functions[i-record_count];
        if ((r && RECORD+i == io_error) || (f && f->contract)) continue;
        bool visible = c ? c->public : r ? r->public : f->public;
        const char *owner = symbol_module(c ? c->decl : r ? r->decl : f->decl);
        const char *key = c ? c->name : r ? r->name : f->name;
        if ((q.api && !visible) || (q.module && strcmp(q.module,owner)) ||
            (q.name && strcmp(q.name,key))) continue;
        const char *kind = c ? "constant" : f ? "function" : r->interface ? "interface" : r->enumeration ? "enum" : "record";
        char *data = NULL;
        size_t bytes = 0;
        FILE *out = open_memstream(&data,&bytes);
        if (!out) return 2;
        fprintf(out,"%s{\"module\":\"%s\",\"kind\":\"%s\",\"name\":\"%s\",\"public\":%s",
                comma ? "," : "",owner,kind,key,visible ? "true" : "false");
        if (f) write_signature(out,f);
        else if (c) {
            fputs(",\"type\":",out);
            write_type(out,c->value.type);
        } else write_members(out,r);
        fputc('}',out);
        bool failed = ferror(out);
        if (fclose(out) || failed) { free(data); return 2; }
        truncated = bytes > left;
        if (!truncated) {
            fwrite(data,1,bytes,stdout);
            left -= bytes;
            comma = true;
        }
        free(data);
        if (truncated) break;
    }
    fputs(truncated ? "],\"truncated\":true}\n" : tail,stdout);
    return fflush(stdout) || ferror(stdout) ? 2 : 0;
}
