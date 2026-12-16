// Collect all signatures before checking bodies, including forward and recursive calls.
typedef struct { char name[64]; Type type; Span decl; } Parameter;
typedef struct {
    char name[64];
    Span decl;
    int arity, id;
    bool effect, uses_io;
    int *callers, caller_count, caller_capacity;
    Type result, *results;
    int result_count, result_capacity;
    Parameter *params;
    int capacity;
} Function;

static Function *functions, *current;
static int function_capacity;
static Index function_names;
static int function_count, entry_line;
static char *tail_start;
static bool tail_jump;

static Function *lookup(const char *s) {
    int i = resolve(&function_names,functions,sizeof *functions,s,NULL);
    return i < 0 ? NULL : &functions[i];
}

static Type parse_type(bool result) {
    bool map = take("{");
    if (map && (!take("string") || !take(":"))) fail(17,"expected string map key type");
    bool list = !map && take("[");
    Type t = scalar_type();
    if (t == VOID && capital()) t = record_type();
    if (map) {
        if (t == VOID || (t >= RECORD && records[t-RECORD].enumeration) || !take("}") || take("?"))
            fail(17,"expected {string: T} with scalar or record values");
        return MAP+t;
    }
    if (list) {
        if (t == VOID || !take("]") || take("?")) fail(17,"expected [T] with scalar, record or enum elements");
        return LIST+t;
    }
    if (t != VOID) {
        if (!take("?")) return t;
        if (take("?"))
            fail(17,"nested optionals are unsupported");
        return wrapped(t);
    }
    if (result && take("void")) return VOID;
    fail(17,result ? "declare an explicit result type (int, float, bool, string, bytes or void)"
                   : "expected int, float, bool, string or bytes");
}

static void prototype(Function *f, bool definition) {
    if (f->result_count) emit("static Results%d fn%d(",f->id,f->id);
    else emit("static %s fn%d(",ctype_name(f->result),f->id);
    if (!f->arity) emit("void");
    for (int i=0; i<f->arity; i++) {
        Parameter *p = &f->params[i];
        emit("%s%s",i ? "," : "",ctype_name(p->type));
        if (definition) {
            push_local(p->name,(Local){.v={p->type,++temp,false,0,p->decl,0}});
            emit(" v%d",temp);
        }
    }
    emit(")");
}

static void signature(void) {
    if (function_count == function_capacity) functions = grow(functions,&function_capacity,sizeof *functions);
    Function *f = &functions[function_count];
    f->effect = take("DO IT");
    if (!take("LEARN IT WELL")) fail(3,"expected LEARN IT WELL or IT'S SHOWTIME");
    spaces();
    char *start = cur;
    name(f->name);
    f->decl = expression(start);
    Function *prior = lookup(f->name);
    if (prior) diagnostic(9,f->decl,prior->decl,"duplicate function name");
    insert_name(&function_names,functions,sizeof *functions,function_count);
    f->id = function_count++;
    if (!take("(")) fail(17,"expected parameter list");
    if (!take(")")) {
        Index names = {0};
        do {
            if (f->arity == f->capacity) f->params = grow(f->params,&f->capacity,sizeof *f->params);
            Parameter *p = &f->params[f->arity];
            spaces();
            start = cur;
            if (take("_")) strcpy(p->name,"_");
            else name(p->name);
            p->decl = expression(start);
            int j = resolve(&names,f->params,sizeof *f->params,p->name,NULL);
            if (j >= 0 && p->name[0] != '_')
                diagnostic(9,p->decl,f->params[j].decl,"duplicate parameter");
            insert_name(&names,f->params,sizeof *f->params,f->arity);
            if (!take(":")) fail(17,"parameter requires an explicit type");
            p->type = parse_type(false);
            f->arity++;
        } while (take(","));
        release_index(&names);
        if (!take(")")) fail(5,"expected ')' after parameters");
    }
    if (take("(")) {
        emit("typedef struct {\n");
        do {
            if (f->result_count == f->result_capacity)
                f->results = grow(f->results,&f->result_capacity,sizeof *f->results);
            Type t = parse_type(false);
            emit("%s r%d;\n",ctype_name(t),f->result_count);
            f->results[f->result_count++] = t;
        } while (take(","));
        if (f->result_count < 2 || !take(")")) fail(17,"expected two or more result types and ')'");
        emit("} Results%d;\n",f->id);
        f->result = f->results[0];
    } else f->result = parse_type(true);
    prototype(f,false);
    emit(";\n");
}

static bool has_cases;
static char **test_names;
static int test_count, test_capacity;

static void collect(void) {
    collect_records();
    next_line();
    while (level >= 0) {
        if (level) fail(2,"unexpected top-level indentation");
        if (take("WHAT'S IN THIS") || take("WHAT THE HELL ARE YOU")) { skip_record(); continue; }
        bool bench = take("LET'S KICK SOME ICE");
        if (!bench && take("IT'S SHOWTIME")) {
            if (entry_line) fail(9,"duplicate entry point");
            entry_line = row;
        } else if (bench || take("COME OVER AND FIND OUT")) {
            has_cases = true;
            if (!take("\"")) fail(3,bench ? "expected a quoted benchmark name" : "expected a quoted test name");
            if (test_count == test_capacity)
                test_names = grow(test_names,&test_capacity,sizeof *test_names);
            char *title = resize(NULL,0,(int)strlen(cur)+1,1);
            literal(title);
            if (bench == benchmarking) test_names[test_count++] = title;
        } else signature();
        end();
        if (level != 1) fail(2,"expected an indented block");
        while (level > 0) next_line();
    }
    if (benchmarking && !test_count) fail(3,"expected LET'S KICK SOME ICE");
    if (testing && !test_count) fail(3,"expected COME OVER AND FIND OUT");
    if (!entry_line && !testing && !benchmarking && (!has_cases || output)) fail(3,"expected IT'S SHOWTIME");
    for (int i=0; i<function_count; i++) {
        Function *f = &functions[i];
        for (int j=0; j<f->arity; j++)
            if (lookup(f->params[j].name))
                diagnostic(9,f->params[j].decl,lookup(f->params[j].name)->decl,"parameter shadows a function");
    }
    if (fseek(source,0,SEEK_SET)) { perror(path); exit(2); }
    row = 0;
    next_start = 0;
}

static void require_effect(int col) {
    if (current && !current->effect)
        diagnostic(18,span(line+col-1,(size_t)(cur-(line+col-1))),current->decl,"pure function cannot perform I/O or call an effectful function. Add DO IT before LEARN IT WELL");
}

// Parentheses around a direct return call do not change its tail position.
static bool closes_return(void) {
    const char *p = cur;
    while (*p == ' ' || *p == ')') ++p;
    return !*p || *p == '#';
}

static Value call(const char *s, char *start, bool statement, int targets) {
    Function *f = lookup(s);
    int col = (int)(start-line)+1;
    Span use = span(start,strlen(s));
    if (!f) diagnostic(19,use,none,"unknown function");
    if ((targets != f->result_count || (statement && f->result_count)) &&
        !(f == current && start == tail_start && f->result_count))
        report(statement ? 20 : 21,use,f->decl,"bind exactly one target per result",
               NULL,NULL,"Add a name or _ for each result.");
    if (f->effect) require_effect(col);
    if (current && f->effect) {
        if (f->caller_count == f->caller_capacity)
            f->callers = grow(f->callers,&f->caller_capacity,sizeof *f->callers);
        f->callers[f->caller_count++] = current->id;
    }
    if (statement && f->result != VOID)
        diagnostic(20,use,f->decl,"unused result. Bind it or discard it with STAY HERE _ =");
    if (!statement && f->result == VOID)
        diagnostic(20,use,f->decl,"void call cannot be used as a value");
    int *args = resize(NULL,0,f->arity,sizeof(int)), n = 0;
    if (!take(")")) {
        do {
            if (n == f->arity) diagnostic(21,use,f->decl,"too many arguments");
            Value arg = contextual(expected_expr(1,f->params[n].type),f->params[n].type);
            if (arg.type != f->params[n].type)
                mismatch(10,arg,f->params[n].type,f->params[n].decl,"argument type does not match parameter");
            args[n++] = arg.id;
        } while (take(","));
        if (!take(")")) fail(5,"expected ')' after arguments");
    }
    if (n != f->arity) diagnostic(21,use,f->decl,"too few arguments");
    if (f == current && start == tail_start && closes_return()) {
        // Snapshot every argument before overwriting any parameter, including swaps.
        int first = temp+1;
        for (int i=0; i<n; i++)
            emit("%s v%d = v%d;\n",ctype_name(f->params[i].type),++temp,args[i]);
        for (int i=0; i<n; i++)
            ownership((Value){.type=f->params[i].type,.id=first+i},true);
        unwind();
        for (int i=0; i<n; i++) emit("v%d = v%d;\n",locals[i].v.id,first+i);
        emit("goto restart;\n");
        resize(args,n,0,sizeof(int));
        tail_jump = true;
        return (Value){.type=f->result};
    }
    if (targets != f->result_count) diagnostic(21,use,f->decl,"expected a direct multi-result call");
    Value v = {.type=f->result};
    if (!statement) {
        v.id = ++temp;
        if (targets) emit("Results%d v%d = ",f->id,v.id);
        else emit("%s v%d = ",ctype_name(v.type),v.id);
    }
    emit("fn%d(",f->id);
    for (int i=0; i<n; ++i) emit("%sv%d",i ? "," : "",args[i]);
    emit(");\n");
    resize(args,n,0,sizeof(int));
    if (!targets) temporary(v);
    return v;
}

static void return_statement(void) {
    Span keyword = expression(cur-strlen("TAKE IT BACK"));
    if (!current) report(22,keyword,none,"TAKE IT BACK requires a function",
                         NULL,NULL,"Move TAKE IT BACK inside a function.");
    if (current->result == VOID) {
        if (more()) report(22,keyword,current->decl,"void function requires bare TAKE IT BACK",
                           NULL,NULL,"Remove the return value.");
        unwind();
        emit("return;\n");
        return;
    }
    if (!more()) report(22,keyword,current->decl,"expected a return value",
                        type_name(current->result),"void","Return a value of the declared type.");
    tail_start = cur;
    while (*tail_start == '(' || *tail_start == ' ') tail_start++;
    tail_jump = false;
    if (current->result_count) emit("Results%d result%d;\n",current->id,++temp);
    int result = temp;
    int n = current->result_count ? current->result_count : 1;
    for (int i=0; i<n; i++) {
        if ((i && !take(",")) || !more()) fail(22,"too few return values");
        Type t = current->result_count ? current->results[i] : current->result;
        Value v = expected_expr(1,t);
        tail_start = NULL;
        if (tail_jump) return;
        v = contextual(v,t);
        if (v.type != t) mismatch(22,v,t,current->decl,"return type does not match function signature");
        if (t < 0 && v.fact && locals[v.fact-1].error_origin && i == n-1)
            locals[v.fact-1].flow = CHECKED;
        ownership(v,true);
        if (i == n-1) unwind();
        if (current->result_count) emit("result%d.r%d = v%d;\n",result,i,v.id);
        else emit("return v%d;\n",v.id);
    }
    if (take(",")) fail(22,"too many return values");
    if (current->result_count) emit("return result%d;\n",result);
}

// Propagate actual effects through the call graph, including recursive cycles.
static void validate_effects(void) {
    int *queue = resize(NULL,0,function_count,sizeof(int)), end_index = 0;
    for (int i=0; i<function_count; i++)
        if (functions[i].uses_io) queue[end_index++] = i;
    for (int j=0; j<end_index; j++) {
        Function *callee = &functions[queue[j]];
        for (int k=0; k<callee->caller_count; k++) {
            int i = callee->callers[k];
            Function *f = &functions[i];
            if (!f->uses_io) {
                f->uses_io = true;
                queue[end_index++] = i;
            }
        }
    }
    resize(queue,function_count,0,sizeof(int));
    for (int i=0; i<function_count; i++)
        if (functions[i].effect && !functions[i].uses_io)
            diagnostic(23,functions[i].decl,none,"unnecessary DO IT. No effect is reachable from this function");
}
