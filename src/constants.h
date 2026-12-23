// Keep logical lines and physical offsets until all module names are known.
typedef struct {
    char *line, *cur;
    size_t start, *starts;
    int row, breaks, input;
} Initializer;

typedef struct {
    char name[64];
    Span decl;
    bool public, active;
    Initializer source;
    Value value;
} Constant;

static Constant *constants;
static Index constant_names;
static int constant_count, constant_capacity;
static bool evaluating;

static Constant *constant_in(int owner, const char *key) {
    for (int i=resolve(&constant_names,constants,sizeof *constants,key,NULL);
         i>=0; i=constant_names.links[i]-1)
        if (inputs[constants[i].source.input].module == owner && !strcmp(constants[i].name,key))
            return &constants[i];
    return NULL;
}

static void check_constant_name(int owner, const char *key, Span at) {
    Constant *prior = constant_in(owner,key);
    if (prior) diagnostic(9,at,prior->decl,"duplicate or shadowed constant");
}

static Initializer position(void) {
    return (Initializer){line,cur,line_start,starts,row,breaks,input};
}

static void restore_position(Initializer p) {
    line = p.line;
    cur = p.cur;
    line_start = p.start;
    starts = p.starts;
    row = p.row;
    breaks = p.breaks;
    input = p.input;
    module = inputs[input].module;
}

static void collect_constant(void) {
    if (constant_count == constant_capacity)
        constants = grow(constants,&constant_capacity,sizeof *constants);
    Constant *c = &constants[constant_count];
    spaces();
    char *start = cur;
    name(c->name);
    c->decl = expression(start);
    c->public = exported;
    declaration_site("global",module,c->name,c->decl);
    check_constant_name(module,c->name,c->decl);
    int type = type_index(module,c->name);
    if (type >= 0) diagnostic(9,c->decl,records[type].decl,"constant shadows type");
    if (imported(module,c->name)) diagnostic(9,c->decl,none,"constant shadows import");
    Function *prior = lookup(c->name);
    if (prior) diagnostic(9,c->decl,prior->decl,"constant shadows function");
    if (!take("=")) fail(3,"constant needs an initializer");
    c->source = position();
    int n = (int)strlen(line)+1;
    c->source.line = memcpy(resize(NULL,0,n,1),line,n);
    c->source.cur = c->source.line+(cur-line);
    c->source.starts = resize(NULL,0,breaks,sizeof *starts);
    if (breaks) memcpy(c->source.starts,starts,breaks*sizeof *starts);
    insert_name(&constant_names,constants,sizeof *constants,constant_count++);
}

static void evaluate(Constant *c, Span use) {
    if (c->value.known) return;
    if (c->active) diagnostic(9,use,c->decl,"cyclic constant dependency");
    c->active = true;
    Initializer saved = position();
    restore_position(c->source);
    c->value = expr(1);
    if (more()) fail(3,"unexpected text after constant");
    restore_position(saved);
    c->active = false;
}

static void evaluate_constants(void) {
    FILE *saved = output;
    int previous = temp;
    output = NULL;
    evaluating = true;
    for (int i=0; i<constant_count; i++) {
        Constant *c = &constants[i];
        evaluate(c,c->decl);
        Initializer p = c->source;
        resize(p.line,(int)strlen(p.line)+1,0,1);
        resize(p.starts,p.breaks,0,sizeof *starts);
        c->source = (Initializer){.input=p.input};
    }
    evaluating = false;
    output = saved;
    temp = previous;
}

static Value read_constant(Constant *c, Span use, bool assignment) {
    if (inputs[c->source.input].module != module && !c->public)
        diagnostic(7,use,c->decl,"private constant");
    if (assignment) diagnostic(13,use,c->decl,"cannot assign to a constant");
    binding_site(use,c->decl,false);
    evaluate(c,use);
    return number(c->value.value,c->value.type);
}

// The initializer grammar admits no calls, handles or runtime allocations.
static Value constant_reference(void) {
    char key[64], *start = cur;
    if (!word(*cur)) fail(10,"expected an int or bool constant");
    name(key);
    Import *edge = imported(module,key);
    if (edge) {
        if (!take(".")) fail(3,"expected qualified name");
        spaces();
        start = cur;
        name(key);
        edge->used = true;
    }
    Span use = expression(start);
    if (take("(")) diagnostic(10,use,none,"calls are forbidden in constant initializers");
    Constant *c = constant_in(edge ? edge->target : module,key);
    if (!c) diagnostic(7,use,none,"unknown constant");
    return read_constant(c,use,false);
}
