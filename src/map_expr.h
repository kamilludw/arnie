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
    const char *replace = start ? update_mode(m,result,start) : "0";
    emit("Map v%d = map_update(v%d,(MapKey){.%s=v%d},&v%d,sizeof v%d,%d,%d,%s);\n",
         result.id,m.id,key_field(key.type),key.id,item.id,item.id,item.type,key.type == INT,
         last_use && !more() ? "1" : replace);
    return result;
}

static Value build_table(Type context) {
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

// Look ahead without diagnostics. The ordinary parser still checks every
// entry, including escapes, ranges, depth and matching key/value types.
static Type scalar_item(bool write);

static bool table_item(void) {
    if (!take("\"")) return scalar_item(false) != VOID;
    while (*cur && *cur != '"') {
        if (*cur == '{' || *cur == '}') return false;
        if (*cur == '\\' && literal_decode(*++cur) < 0) return false;
        cur++;
    }
    return take("\"");
}

static bool constant_table(void) {
    do {
        if (!table_item() || (take(":") && !table_item())) return false;
    } while (take(","));
    return take("}");
}

static Value map_literal(Type context) {
    if (!output || (!current && !repeat_depth)) return build_table(context);
    char *start = cur;
    bool eligible = constant_table();
    cur = start;
    if (!eligible) return build_table(context);

    // The first owner stays with this site. Each evaluation gets a separate
    // reference so even a last-use replacement must copy the shared table.
    int id = ++temp;
    emit("static Map table%d;\n",id);
    if (has_tasks) {
        // Only literals can run under this lock. No call can reenter it.
        emit("static _Atomic int ready%d;\nif (!ready%d) {\n",id,id);
        emit("static pthread_mutex_t lock%d = PTHREAD_MUTEX_INITIALIZER;\n",id);
        emit("if (pthread_mutex_lock(&lock%d)) abort();\n",id);
    }
    emit("if (!table%d.store) {\n",id);
    Value result = build_table(context);
    emit("table%d = v%d;\n",id,result.id);
    if (has_tasks) emit("ready%d = 1;\n",id);
    emit("}\n");
    if (has_tasks) emit("if (pthread_mutex_unlock(&lock%d)) abort();\n}\n",id);
    // Reuse the temporary owner slot registered by build_table.
    emit("Map v%d = table%d;\n",result.id,id);
    ownership(result,true);
    return result;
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
            if (!take(")")) builtin_arity(start,"expected ')' after map arguments");
            emit("Map v%d = map_remove(v%d,(MapKey){.%s=v%d},%s);\n",
                 result.id,m.id,key_field(key.type),key.id,update_mode(m,result,start));
        } else {
            if (!take(",")) builtin_arity(start,"expected value after map key");
            result = map_insert(m,key,read_value(expr(1)),start);
        }
        update_owner(m,&result);
    } else {
        result = (Value){.type=INT,.id=++temp};
        emit("int64_t v%d = v%d.length;\n",result.id,m.id);
    }
    if (!put && !del && !take(")")) builtin_arity(start,"expected ')' after map arguments");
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
