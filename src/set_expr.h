typedef enum { SET_LENGTH, SET_ADD, SET_DELETE, SET_CONTAINS,
               SET_UNION, SET_INTERSECTION, SET_DIFFERENCE } SetOp;

static Value set_update(Value a, Value item, SetOp op, const char *start) {
    if (item.type != a.type-SET) mismatch(10,item,a.type-SET,none,"wrong set element type");
    Value out = {.type=op == SET_CONTAINS ? BOOL : a.type,.id=++temp};
    bool numeric = !buffer_type(item.type);
    const char *field = numeric ? "number" : "text";
    if (op == SET_CONTAINS)
        emit("int64_t v%d = map_find(v%d,(MapKey){.%s=v%d}) != 0;\n",out.id,a.id,field,item.id);
    else if (op == SET_DELETE)
        emit("Map v%d = map_remove(v%d,(MapKey){.%s=v%d},%s);\n",
             out.id,a.id,field,item.id,update_mode(a,out,start));
    else if (numeric)
        emit("Map v%d = set_add_number(v%d,v%d,%d);\n",out.id,a.id,item.id,item.type);
    else emit("Map v%d = set_add(v%d,v%d,&v%d,sizeof v%d,%d);\n",out.id,a.id,item.id,item.id,item.id,item.type);
    return out;
}

static Value set_literal(Value a, Value item) {
    int slot = -1;
    if (item.type >= FLOAT) fail(10,"expected int, bool, string or bytes set element");
    a.type = SET+item.type;
    for (;;) {
        Value next = set_update(a,item,SET_ADD,NULL);
        ownership(a,false);
        a = next;
        literal_owner(&slot, a);
        if (!take(",")) break;
        item = read_value(expr(1));
    }
    if (!take("}")) fail(5,"expected '}' after set elements");
    if (slot < 0) temporary(a);
    return a;
}

static Value set_builtin(Type context, SetOp op, const char *start) {
    if (take(")")) builtin_arity(start,"missing built-in argument");
    Value a = read_value(expected_expr(1,op == SET_LENGTH || op == SET_CONTAINS ? VOID : context));
    if (a.type < SET || a.type >= CALLBACK) diagnostic(10,a.at,none,"expected a set");
    Value out;
    if (op == SET_LENGTH) {
        out = (Value){.type=INT,.id=++temp};
        emit("int64_t v%d = v%d.length;\n",out.id,a.id);
    } else {
        if (!take(",")) builtin_arity(start,"expected second set argument");
        if (op >= SET_UNION) {
            Value b = read_value(expected_expr(1,a.type));
            if (b.type != a.type) mismatch(10,b,a.type,none,"wrong set type");
            out = (Value){.type=a.type,.id=++temp};
            if (op == SET_UNION) emit("Map v%d = set_union(v%d,v%d);\n",out.id,a.id,b.id);
            else emit("Map v%d = set_filter(v%d,v%d,%d);\n",out.id,a.id,b.id,op == SET_INTERSECTION);
        } else {
            Value item = read_value(expr(1));
            if (op == SET_DELETE && !take(")")) builtin_arity(start,"expected ')' after set arguments");
            out = set_update(a,item,op,start);
        }
        if (op == SET_ADD || op == SET_DELETE || op == SET_UNION) {
            if (op != SET_DELETE) update_mode(a,out,start);
            update_owner(a,&out);
        } else temporary(out);
    }
    if (op != SET_DELETE && !take(")")) builtin_arity(start,"expected ')' after set arguments");
    return out;
}
