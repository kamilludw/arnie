// During the body pass declarations and effects are known. Keep the page
// private until the native runner confirms every displayed example.
static void html_text(const char *s) {
    for (; *s; ++s) {
        if (*s == '<') fputs("&lt;",page);
        else if (*s == '>') fputs("&gt;",page);
        else if (*s == '&') fputs("&amp;",page);
        else fputc(*s,page);
    }
}

static void document_effects(Function *f) {
    fputs("<p>",page);
    if (f->contract) fprintf(page,"%s · ",f->method);
    fprintf(page,"%s",f->effect ? "Effectful" : "Pure");
    if (f->result_count) {
        Type error = wrapped(f->results[f->result_count-1]);
        if (error >= RECORD && records[error-RECORD].enumeration) {
            Record *r = &records[error-RECORD];
            for (int i=0; i<r->size; i++)
                fprintf(page,"%s%s.%s",i ? ", " : " · Errors: ",r->name,r->fields[i].name);
        }
    }
    fputs("</p>\n",page);
}

static bool doc_body;
static void document_line(void) {
    static int next_function;
    if (!level) {
        if (doc_body) fputs("</pre>\n",page);
        doc_body = false;
        if (exported) {
            while (next_function < function_count && functions[next_function].decl.line < row)
                next_function++;
            Function *f = next_function < function_count ? &functions[next_function] : NULL;
            bool function = f && f->decl.line == row;
            Record *r = NULL;
            char key[64] = {0};
            if (!function) {
                char *saved = cur;
                if (take("WHAT'S IN THIS") || take("WHAT THE HELL ARE YOU") || take("TRUST ME")) {
                    spaces();
                    int id = record_index();
                    if (id >= 0) r = &records[id];
                }
                else if (take(CONSTANT_KEYWORD)) name(key);
                cur = saved;
                if (!r && !*key) fail(17,"missing public declaration");
            }
            fputs("<h2>",page);
            if (module) {
                html_text(symbol_module((Span){.line=row}));
                fputc('.',page);
            }
            html_text(function ? f->name : r ? r->name : key);
            fputs("</h2>\n<p>",page);
            html_text(doc_text);
            fputs("</p>\n",page);
            if (function) document_effects(f);
            else if (r && r->interface) {
                Type t = RECORD + (int)(r-records);
                Implementation *b = implementation(t,t);
                for (int i=0; i<b->size; i++) document_effects(&b->requirements[i]);
            }
            doc_body = r != NULL;
        } else {
            char *saved = cur;
            doc_body = !module && take("COME OVER AND FIND OUT");
            cur = saved;
            if (!doc_body) return;
            fputs("<h2>Verified example</h2>\n",page);
        }
        fputs("<pre>",page);
    } else if (!doc_body) return;
    html_text(line);
    fputs(doc_body ? "\n" : "</pre>\n",page);
}

static int publish_page(void) {
    if (fflush(page) || ferror(page) || fseek(page,0,SEEK_SET)) return 2;
    int c;
    while ((c=fgetc(page))!=EOF) putchar(c);
    return ferror(page) || fflush(stdout) || ferror(stdout) ? 2 : 0;
}
