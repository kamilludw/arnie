// Collect all signatures before checking bodies, including forward and recursive calls.
enum { MAX_ARGS = 64, MAX_FUNCS = 512 };
typedef struct { char name[64]; Type type; int col; } Parameter;
typedef struct {
    char name[64];
    int ln, arity, id;
    bool effect, uses_io, calls[MAX_FUNCS];
    Type result;
    Parameter params[MAX_ARGS];
} Function;

static Function functions[MAX_FUNCS], *current;
static int function_count, entry_line;
static char *tail_start;
static bool tail_jump;

static Function *lookup(const char *s) {
    for (int i=0; i<function_count; ++i)
        if (!strcmp(functions[i].name,s)) return &functions[i];
    return NULL;
}

static Type parse_type(bool result) {
    if (take("int")) return INT;
    if (take("bool")) return BOOL;
    if (take("string")) return STR;
    if (result && take("void")) return VOID;
    fail(17,result ? "declare an explicit result type (int, bool, string or void)"
                   : "expected int, bool or string");
}

static const char *ctype_name(Type t) {
    return t == VOID ? "void" : t == STR ? "const char *" : "int64_t";
}

static void prototype(Function *f, bool definition) {
    emit("static %s fn%d(",ctype_name(f->result),f->id);
    if (!f->arity) emit("void");
    for (int i=0; i<f->arity; i++) {
        Parameter *p = &f->params[i];
        emit("%s%s",i ? "," : "",ctype_name(p->type));
        if (definition) {
            Local *l = &locals[count++];
            *l = (Local){.v={p->type,++temp,false,0},.ln=f->ln,.col=p->col};
            strcpy(l->name,p->name);
            emit(" v%d",temp);
        }
    }
    emit(")");
}

static void signature(void) {
    if (function_count == MAX_FUNCS) fail(8,"too many functions");
    Function *f = &functions[function_count];
    f->ln = row;
    f->effect = take("DO IT");
    if (!take("LEARN IT WELL")) fail(3,"expected LEARN IT WELL or IT'S SHOWTIME");
    name(f->name);
    if (lookup(f->name)) fail(9,"duplicate function name");
    f->id = function_count++;
    if (!take("(")) fail(17,"expected parameter list");
    if (!take(")")) {
        do {
            if (f->arity == MAX_ARGS) fail(8,"too many parameters");
            Parameter *p = &f->params[f->arity];
            spaces();
            p->col = (int)(cur-line)+1;
            if (take("_")) strcpy(p->name,"_");
            else name(p->name);
            for (int j=0; j<f->arity; j++)
                if (p->name[0] != '_' && !strcmp(f->params[j].name,p->name)) fail(9,"duplicate parameter");
            if (!take(":")) fail(17,"parameter requires an explicit type");
            p->type = parse_type(false);
            f->arity++;
        } while (take(","));
        if (!take(")")) fail(5,"expected ')' after parameters");
    }
    f->result = parse_type(true);
    prototype(f,false);
    emit(";\n");
}

static void collect(void) {
    next_line();
    while (level >= 0) {
        if (level) fail(2,"unexpected top-level indentation");
        if (take("IT'S SHOWTIME")) {
            if (entry_line) fail(9,"duplicate entry point");
            entry_line = row;
        } else signature();
        end();
        if (level != 1) fail(2,"expected an indented block");
        while (level > 0) next_line();
    }
    if (!entry_line) fail(3,"expected IT'S SHOWTIME");
    for (int i=0; i<function_count; i++) {
        Function *f = &functions[i];
        for (int j=0; j<f->arity; j++)
            if (lookup(f->params[j].name))
                diagnostic(9,f->ln,f->params[j].col,"parameter shadows a function");
    }
    if (fseek(source,0,SEEK_SET)) { perror(path); exit(2); }
    row = 0;
}

static void require_effect(int col) {
    if (current && !current->effect)
        diagnostic(18,row,col,"pure function cannot perform I/O or call an effectful function. Add DO IT before LEARN IT WELL");
}

// Parentheses around a direct return call do not change its tail position.
static bool closes_return(void) {
    const char *p = cur;
    while (*p == ' ' || *p == ')') ++p;
    return !*p || *p == '#';
}

static Value call(const char *s, char *start, bool statement) {
    Function *f = lookup(s);
    int col = (int)(start-line)+1;
    if (!f) diagnostic(19,row,col,"unknown function");
    if (f->effect) require_effect(col);
    if (current) current->calls[f->id] = true;
    if (statement && f->result != VOID)
        diagnostic(20,row,col,"unused result. Bind it or discard it with STAY HERE _ =");
    if (!statement && f->result == VOID)
        diagnostic(20,row,col,"void call cannot be used as a value");
    int args[MAX_ARGS], n = 0;
    if (!take(")")) {
        do {
            if (n == f->arity) fail(21,"too many arguments");
            Value arg = expr(1);
            if (arg.type != f->params[n].type) fail(10,"argument type does not match parameter");
            args[n++] = arg.id;
        } while (take(","));
        if (!take(")")) fail(5,"expected ')' after arguments");
    }
    if (n != f->arity) fail(21,"too few arguments");
    if (f == current && start == tail_start && closes_return()) {
        // Snapshot every argument before overwriting any parameter, including swaps.
        int first = temp+1;
        for (int i=0; i<n; i++)
            emit("%s v%d = v%d;\n",ctype_name(f->params[i].type),++temp,args[i]);
        for (int i=0; i<n; i++) emit("v%d = v%d;\n",locals[i].v.id,first+i);
        emit("goto restart;\n");
        tail_jump = true;
        return (Value){.type=f->result};
    }
    Value v = {.type=f->result};
    if (!statement) {
        v.id = ++temp;
        emit("%s v%d = ",ctype_name(v.type),v.id);
    }
    emit("fn%d(",f->id);
    for (int i=0; i<n; ++i) emit("%sv%d",i ? "," : "",args[i]);
    emit(");\n");
    return v;
}

static void return_statement(void) {
    if (!current) fail(22,"TAKE IT BACK requires a function");
    if (current->result == VOID) {
        if (more()) fail(22,"void function requires bare TAKE IT BACK");
        emit("return;\n");
        return;
    }
    if (!more()) fail(22,"expected a return value");
    tail_start = cur;
    while (*tail_start == '(' || *tail_start == ' ') tail_start++;
    tail_jump = false;
    Value v = expr(1);
    tail_start = NULL;
    if (v.type != current->result) fail(22,"return type does not match function signature");
    if (!tail_jump) emit("return v%d;\n",v.id);
}

// Propagate actual effects through the call graph, including recursive cycles.
static void validate_effects(void) {
    int queue[MAX_FUNCS], end_index = 0;
    for (int i=0; i<function_count; i++)
        if (functions[i].uses_io) queue[end_index++] = i;
    for (int j=0; j<end_index; j++) {
        for (int i=0; i<function_count; i++) {
            Function *f = &functions[i];
            if (!f->uses_io && f->calls[queue[j]]) {
                f->uses_io = true;
                queue[end_index++] = i;
            }
        }
    }
    for (int i=0; i<function_count; i++)
        if (functions[i].effect && !functions[i].uses_io)
            diagnostic(23,functions[i].ln,1,"unnecessary DO IT. No effect is reachable from this function");
}
