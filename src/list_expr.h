// A list type is LIST plus a non-optional scalar or nominal type index.
static Value list_literal(Type context) {
    Value a = {.type=context,.id=++temp};
    emit("List v%d = {0};\n",a.id);
    if (take("]")) {
        if (context < LIST || context >= MAP) fail(10,"empty list requires a list type");
    } else {
        bool first = true;
        do {
            Value item = read_value(expr(1));
            if (item.type >= LIST) fail(10,"nested lists are unsupported");
            if (interface_type(item.type)) fail(10,"expected a concrete element type");
            if (first) a.type = LIST+item.type;
            if (a.type != LIST+item.type) mismatch(10,item,a.type-LIST,none,"inconsistent list element");
            int next = ++temp;
            emit("List v%d = list_append(v%d,&v%d,sizeof v%d,%d);\n",
                 next,a.id,item.id,item.id,item.type);
            ownership(a,false);
            a.id = next;
            first = false;
        } while (take(","));
        if (!take("]")) fail(5,"expected ']' after elements");
    }
    temporary(a);
    return a;
}

static Value list_builtin(Type context) {
    bool append = take("append");
    if ((!append && !take("length")) || !take("(")) fail(4,"expected list operation");
    Value a = read_value(expected_expr(1,append ? context : VOID));
    if (a.type < LIST || a.type >= MAP) diagnostic(10,a.at,none,"expected a list");
    Value v = {.type=append ? a.type : INT,.id=++temp};
    if (append) {
        if (!take(",")) fail(21,"expected element after list");
        Value item = read_value(expr(1));
        if (item.type != a.type-LIST) mismatch(10,item,a.type-LIST,none,"wrong element type");
        emit("List v%d = list_append(v%d,&v%d,sizeof v%d,%d);\n",
             v.id,a.id,item.id,item.id,item.type);
        temporary(v);
    } else emit("int64_t v%d = v%d.length;\n",v.id,a.id);
    if (!take(")")) fail(21,"expected ')' after list arguments");
    return v;
}

static Value list_item(Value a, int index) {
    Value v = {.type=a.type-(a.type >= MAP ? MAP : LIST),.id=++temp};
    emit("%s v%d; memcpy(&v%d,v%d.store->items+v%d*sizeof v%d,sizeof v%d);\n",
         ctype_name(v.type),v.id,v.id,a.id,index,v.id,v.id);
    return v;
}

static Value subscript(Value a, char *start) {
    if (a.type >= CALLBACK) fail(10,"cannot subscript a callback");
    if (a.type >= MAP) return map_lookup(a);
    if (a.type < LIST) fail(10,"subscript requires a list");
    Value lo = read_value(expr(1)), hi = lo;
    expect(lo,INT);
    bool slice = take("..");
    if (slice) {
        hi = read_value(expr(1));
        expect(hi,INT);
    }
    if (!take("]")) fail(5,"expected ']' after subscript");
    Span at = expression(start);
    emit("if (v%d < 0 || ",lo.id);
    if (slice) emit("v%d < v%d || ",hi.id,lo.id);
    emit("v%d %s v%d.length) {",hi.id,slice ? ">" : ">=",a.id);
    if (testing || benchmarking)
        emit("location(%d,%zu,%zu); failure(%d,4);",at.column,at.start,at.end,at.line);
    else emit("fprintf(stderr,\"line %d: list range out of bounds%%c\",10); exit(1);",at.line);
    emit("}\n");
    if (!slice) return list_item(a,lo.id);
    Value v = {.type=a.type,.id=++temp};
    emit("List v%d = list_copy(v%d,v%d,v%d,v%d-v%d,sizeof(%s),%d);\n",
         v.id,a.id,lo.id,hi.id,hi.id,lo.id,ctype_name(a.type-LIST),a.type-LIST);
    temporary(v);
    return v;
}

// Each stage borrows the receiver for one complete left-to-right pass.
static Value list_chain(Value a) {
    Type item = a.type-LIST;
    if (item >= VOID) fail(10,"list callbacks require scalar elements");
    bool fold = take("fold"), map = !fold && take("map");
    if ((!fold && !map && !take("filter")) || !take("(")) fail(4,"expected list operation");
    Value seed = {0};
    Type shape = unary_shape[item][BOOL];
    if (fold) {
        seed = read_value(expr(1));
        if (seed.type >= VOID) fail(10,"fold requires a scalar seed");
        if (!take(",")) fail(21,"expected fold callback after seed");
        shape = fold_shape[item][seed.type];
    }
    Value fn = callback_argument(shape,map);
    if (!take(")")) fail(21,"expected ')' after list callback");
    if (fn.type < CALLBACK) fail(10,"expected a function");
    Function *f = &callbacks[fn.type-CALLBACK];
    if (f->effect) diagnostic(18,fn.at,f->decl,"callback effect mismatch");
    if (map) shape = unary_shape[item][f->result];
    if (fn.type != shape) diagnostic(10,fn.at,f->decl,"list callback type mismatch");
    Value out = {.type=fold ? seed.type : LIST+(map ? f->result : item),.id=++temp};
    if (fold) {
        emit("%s v%d = v%d;\n",ctype_name(seed.type),out.id,seed.id);
        ownership(out,true);
    } else emit("List v%d = {0};\n",out.id);
    int index = ++temp;
    emit("for(int64_t v%d=0;v%d<v%d.length;v%d++){\n",index,index,a.id,index);
    Value x = list_item(a,index);
    Value y = {.type=f->result,.id=++temp};
    emit("%s v%d = invoke%s(v%d,",ctype_name(y.type),y.id,f->name,fn.id);
    if (fold) emit("v%d,",out.id);
    emit("v%d);\n",x.id);
    if (fold) {
        ownership(out,false);
        emit("v%d = v%d;\n",out.id,y.id);
    } else {
        if (!map) emit("if(v%d){\n",y.id);
        Value value = map ? y : x;
        emit("List next = list_append(v%d,&v%d,sizeof v%d,%d);\n",
             out.id,value.id,value.id,value.type);
        ownership(out,false);
        emit("v%d = next;\n",out.id);
        if (map) ownership(y,false);
        else emit("}\n");
    }
    emit("}\n");
    temporary(out);
    return out;
}
