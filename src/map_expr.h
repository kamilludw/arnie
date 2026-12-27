static bool map_element(Type t) {
    return t < RECORD || (t < LIST && !interface_type(t) && !records[t-RECORD].enumeration);
}

static Value map_insert(Value m, Value key, Value item, const char *start) {
    if (!map_element(item.type)) fail(10,"expected scalar or record map value");
    if (m.type == VOID) m.type = (key.type == INT ? INT_MAP : MAP)+item.type;
    if (item.type != map_value(m.type)) mismatch(10,item,map_value(m.type),none,"wrong map value type");
    Value result = {.type=m.type,.id=++temp};
    if (start && !take(")")) builtin_arity(start,"expected ')' after map arguments");
    bool last_use = start && start == tail_start && current && transferable(current) &&
                    m.id == locals[0].v.id;
    emit("Map v%d = map_update(v%d,(MapKey){.%s=v%d},&v%d,sizeof v%d,%d,%d,%d);\n",
         result.id,m.id,key_field(key.type),key.id,item.id,item.id,item.type,key.type == INT,
         start && (last_use || (start == assignment_rhs && m.id == assignment_id)) && !more());
    return result;
}

static Value map_literal(Type context) {
    int slot = -1;
    Value m = {.type=VOID,.id=++temp};
    emit("Map v%d = {0};\n",m.id);
    if (take("}")) {
        if (context < MAP || context >= CALLBACK) fail(10,"empty map requires a map type");
        m.type = context;
    } else {
        do {
            Value key = read_value(expr(1));
            if (!take(":")) {
                if (m.type == VOID) return set_literal(m,key);
                fail(5,"expected ':' after map key");
            }
            if (m.type == VOID) {
                if (key.type != STR && key.type != INT) diagnostic(10,key.at,none,"expected string or int map key");
            } else expect(key,map_key(m.type));
            Value next = map_insert(m,key,read_value(expr(1)),NULL);
            ownership(m,false);
            m = next;
            literal_owner(&slot, m);
        } while (take(","));
        if (!take("}")) fail(5,"expected '}' after map entries");
    }
    if (slot < 0) temporary(m);
    return m;
}

static Value map_builtin(Type context, bool put, bool del, const char *start) {
    if (take(")")) builtin_arity(start,"missing built-in argument");
    Value m = read_value(expected_expr(1,put || del ? context : VOID));
    if (m.type < MAP || m.type >= SET) diagnostic(10,m.at,none,"expected a map");
    Value result;
    if (put || del) {
        if (!take(",")) builtin_arity(start,"expected key after map");
        Value key = read_value(expr(1));
        expect(key,map_key(m.type));
        if (del) {
            result = (Value){.type=m.type,.id=++temp};
            emit("Map v%d = map_delete(v%d,(MapKey){.%s=v%d});\n",result.id,m.id,key_field(key.type),key.id);
        } else {
            if (!take(",")) builtin_arity(start,"expected value after map key");
            result = map_insert(m,key,read_value(expr(1)),start);
        }
        temporary(result);
    } else {
        result = (Value){.type=INT,.id=++temp};
        emit("int64_t v%d = v%d.length;\n",result.id,m.id);
    }
    if (!put && !take(")")) builtin_arity(start,"expected ')' after map arguments");
    return result;
}

static Value map_lookup(Value m) {
    Value key = read_value(expr(1));
    expect(key,map_key(m.type));
    if (!take("]")) fail(5,"expected ']' after map key");
    Value v = {.type=wrapped(map_value(m.type)),.id=++temp};
    emit("%s v%d = {0}; v%d.present = map_get(v%d,(MapKey){.%s=v%d},&v%d.value);\n",
         ctype_name(v.type),v.id,v.id,m.id,key_field(key.type),key.id,v.id);
    return v;
}
