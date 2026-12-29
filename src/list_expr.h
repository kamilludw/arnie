// A map literal can use the annotated list or its first item to type {}.
static Type map_context(Type list) {
    return list >= MAP_LIST && list < MAP ? list_element(list) : VOID;
}

// Look ahead without reporting errors. A later expression or a different
// type sends the whole list back through the ordinary left-to-right parser.
static Type scalar_item(bool write) {
    bool yes = take("AFFIRMATIVE");
    if (yes || take("NEGATIVE")) {
        if (write) emit("%d,",yes);
        return BOOL;
    }
    bool minus = take("-");
    spaces();
    if (!isdigit((unsigned char)*cur)) return VOID;
    char *dot = cur + strspn(cur,"0123456789");
    if (*dot == '.') {
        if (!isdigit((unsigned char)dot[1])) return VOID;
        if (write) emit("%a,",float_literal(minus,dot));
        else cur = dot + 1 + strspn(dot+1,"0123456789");
        return FLOAT;
    }
    if (write) {
        int64_t x = integer_literal(minus);
        if (x == INT64_MIN) emit("INT64_MIN,");
        else emit("%" PRId64 ",",x);
    } else cur = dot;
    return INT;
}

static bool scalar_list(Value *a, IterationSource *iteration) {
    char *start = cur;
    Type type = scalar_item(false);
    size_t n = 1;
    while (type != VOID && take(",")) {
        if (scalar_item(false) != type) type = VOID;
        ++n;
    }
    bool complete = type != VOID && take("]");
    bool direct = complete && iteration && !more();
    bool eligible = complete && (direct || current || n >= 64);
    cur = start;
    if (!eligible) return false;

    a->type = list_type(type);
    emit("static const %s items%d[] = {\n",ctype_name(type),a->id);
    for (size_t i=0; i<n; i++) {
        if (i) take(",");
        scalar_item(true);
        if (i%16 == 15) emit("\n");
    }
    take("]");
    emit("};\n");
    if (direct) {
        iteration->items = n;
        return true;
    }
    if (current) {
        // Zero references keep this site's scalar storage immutable across calls.
        emit("static Storage store%d = {0,%zu,%zu,sizeof items%d[0],%d,0,0,(unsigned char *)items%d};\n",
             a->id,n,n,a->id,type,a->id);
        emit("List v%d = {&store%d,%zu};\n",a->id,a->id,n);
    } else {
        emit("List v%d = list_copy((List){0},0,0,%zu,sizeof items%d[0],%d);\n",
             a->id,n,a->id,type);
        emit("memcpy(v%d.store->items,items%d,sizeof items%d);\n",a->id,a->id,a->id);
        emit("v%d.length = v%d.store->used = %zu;\n",a->id,a->id,n);
    }
    temporary(*a);
    return true;
}

static void check_list_element(Type type) {
    if (type >= LIST && (type < MAP || type >= SET)) fail(10,"nested lists are unsupported");
    if (interface_type(type)) fail(10,"expected a concrete element type");
}

// Bound all automatic iteration arrays in one declaration, including
// nested loops. A scalar constant array above uses static storage instead.
enum { ITERATION_ITEMS = 16, ITERATION_SLOTS = 64 };
static int iteration_slots;

static void append_literal(Value *a, int id, int *slot) {
    int next = ++temp;
    emit("List v%d = list_append(v%d,&v%d,sizeof v%d,%d);\n",
         next,a->id,id,id,list_element(a->type));
    ownership(*a,false);
    a->id = next;
    literal_owner(slot,*a);
}

static Value list_literal(Type context, IterationSource *iteration) {
    int slot = -1;
    Value a = {.type=context,.id=++temp};
    if (output && depth < MAX_EXPR_DEPTH && scalar_list(&a,iteration)) return a;
    // Delay only the appends. The normal checker emits each expression
    // once, in order. A postfix or a full buffer needs a real list.
    int ids[ITERATION_ITEMS], n = 0;
    bool direct = output && iteration;
    if (!direct) emit("List v%d = {0};\n",a.id);
    if (take("]")) {
        if (context < LIST || context >= MAP) fail(10,"empty list requires a list type");
    } else {
        bool first = true, again;
        do {
            Value item = read_value(expected_expr(1,map_context(a.type)));
            check_list_element(item.type);
            if (first) a.type = list_type(item.type);
            if (a.type != list_type(item.type)) mismatch(10,item,list_element(a.type),none,"inconsistent list element");
            again = take(",");
            if (!again && !take("]")) fail(5,"expected ']' after elements");
            size_t length;
            bool plain = item.type == INT || item.type == BOOL || item.type == FLOAT ||
                         (direct && item.type == STR && split_literal(item.at,NULL,&length));
            if (direct && plain && n < ITERATION_ITEMS && iteration_slots+n < ITERATION_SLOTS &&
                (again || !more())) {
                ids[n++] = item.id;
            } else {
                if (direct) {
                    emit("List v%d = {0};\n",a.id);
                    for (int i=0; i<n; ++i) append_literal(&a,ids[i],&slot);
                    direct = false;
                }
                append_literal(&a,item.id,&slot);
            }
            first = false;
        } while (again);
        if (direct) {
            iteration->items = n;
            iteration_slots += n;
            emit("%s const items%d[] = {",ctype_name(list_element(a.type)),a.id);
            for (int i=0; i<n; ++i) emit("v%d,",ids[i]);
            emit("};\n");
            return a;
        }
    }
    if (slot < 0) temporary(a);
    return a;
}

// A legacy local or captured receiver named list may already have a method with this name.
static bool list_method(const char *member) {
    Local *l = find("list");
    for (CaptureScope *scope=captures; !l && scope; scope=scope->parent) {
        int i = resolve(&scope->names,scope->outer,sizeof(Local),"list",&name_probes);
        if (i >= 0) l = &scope->outer[i];
    }
    if (!l) return false;
    Type t = l->v.type;
    return method(0,t < 0 ? wrapped(t) : t,member) != NULL;
}

static void list_failure(Span at) {
    handler_trap();
    if (testing || benchmarking)
        emit("location(%d,%zu,%zu); failure(%d,4);",at.column,at.start,at.end,at.line);
    else emit("checkedFailure(%" PRIu64 ",\"list range out of bounds\");",checked_site(at));
    emit("}\n");
}

static void list_bounds(Value a, Value lo, Value hi, bool slice, Span at) {
    emit("if (v%d < 0 || ",lo.id);
    if (slice) emit("v%d < v%d || ",hi.id,lo.id);
    emit("v%d %s v%d.length) {",hi.id,slice ? ">" : ">=",a.id);
    list_failure(at);
}

static Value list_fill_call(Type context, char *start) {
    Value n = read_value(expr(1));
    expect(n,INT);
    if (!take(",") || take(")")) builtin_arity(start,"expected element after length");
    Value item = read_value(expected_expr(1,map_context(context)));
    check_list_element(item.type);
    if (!take(")")) builtin_arity(start,"expected ')' after list arguments");
    Value result = {.type=list_type(item.type),.id=++temp};
    emit("if (!list_fits(v%d,0,sizeof v%d)) {",n.id,item.id);
    list_failure(expression(start));
    emit("List v%d = list_fill(v%d,&v%d,sizeof v%d,%d);\n",
         result.id,n.id,item.id,item.id,item.type);
    temporary(result);
    return result;
}

static Value list_concat_call(Type context, char *start) {
    // Only a bare empty literal can wait for the right operand's type.
    char *save = cur;
    Value left;
    bool empty = take("[") && take("]") && take(",");
    if (empty) {
        left = (Value){.type=context,.id=++temp};
        emit("List v%d = {0};\n",left.id);
    } else {
        cur = save;
        left = read_value(expected_expr(1,context));
        if (left.type < LIST || left.type >= MAP) diagnostic(10,left.at,none,"expected a list");
        if (!take(",")) builtin_arity(start,"expected second list");
    }
    if (take(")")) builtin_arity(start,"expected second list");
    Value right = read_value(expected_expr(1,left.type));
    if (right.type < LIST || right.type >= MAP) diagnostic(10,right.at,none,"expected a list");
    if (!empty && right.type != left.type) mismatch(10,right,left.type,none,"expected matching lists");
    if (!take(")")) builtin_arity(start,"expected ')' after list arguments");
    Type item = list_element(right.type);
    Value result = {.type=right.type,.id=++temp};
    emit("if (!list_fits(v%d.length,v%d.length,sizeof(%s))) {",left.id,right.id,ctype_name(item));
    list_failure(expression(start));
    emit("List v%d = list_concat(v%d,v%d,sizeof(%s),%d);\n",
         result.id,left.id,right.id,ctype_name(item),item);
    temporary(result);
    return result;
}

static Value list_builtin(Type context, char *start) {
    bool fill = take("fill"), concat = take("concat");
    bool put = take("put");
    bool update = put || take("append");
    if ((!fill && !concat && !update && !take("length")) || !take("(")) fail(4,"expected list operation");
    if (take(")")) builtin_arity(start,"missing built-in argument");
    if (fill) return list_fill_call(context,start);
    if (concat) return list_concat_call(context,start);
    Value a = collection_argument(context,!update);
    if (a.type < LIST || a.type >= MAP) diagnostic(10,a.at,none,"expected a list");
    Value v = {.type=update ? a.type : INT,.id=++temp};
    Value index = {0}, item = {0};
    if (put) {
        if (!take(",")) builtin_arity(start,"expected index after list");
        index = read_value(expr(1));
        expect(index,INT);
    }
    if (update) {
        if (!take(",")) builtin_arity(start,put ? "expected element after index" : "expected element after list");
        item = read_value(expected_expr(1,map_context(a.type)));
        if (item.type != list_element(a.type)) mismatch(10,item,list_element(a.type),none,"wrong element type");
    }
    if (!take(")")) builtin_arity(start,"expected ')' after list arguments");
    const char *replace = put ? replacement_mode(a,v,start) : update ? update_mode(a,v,start) : NULL;
    if (put) {
        list_bounds(a,index,index,false,expression(start));
        emit("List v%d = list_put(v%d,v%d,&v%d,%s);\n",v.id,a.id,index.id,item.id,replace);
    } else if (update && start == assignment_rhs && a.id == assignment_id && !more()) {
        // The destination supplies one owner and takes the result directly.
        emit("List v%d = list_push(v%d,&v%d,sizeof v%d,%d);\n",
             v.id,a.id,item.id,item.id,item.type);
        v.consumes_target = true;
        return v;
    } else if (update) {
        // The parent may be the only counted owner even with many readers.
        // Prevent growth from moving its items while the parameter is borrowed.
        if (a.owner == PARAM_OWNER) ownership(a,true);
        emit("List v%d = list_append(v%d,&v%d,sizeof v%d,%d);\n",
             v.id,a.id,item.id,item.id,item.type);
        if (a.owner == PARAM_OWNER) ownership(a,false);
    } else emit("int64_t v%d = v%d.length;\n",v.id,a.id);
    if (update) update_owner(a,&v);
    return v;
}

static Value list_item(Value a, int index) {
    Type item = a.type >= SET ? a.type-SET : a.type >= MAP ? map_value(a.type) : list_element(a.type);
    Value v = {.type=item,.id=++temp};
    emit("%s v%d; memcpy(&v%d,v%d.store->items+v%d*sizeof v%d,sizeof v%d);\n",
         ctype_name(v.type),v.id,v.id,a.id,index,v.id,v.id);
    return v;
}

static Value subscript(Value a, char *start, SliceBounds *range) {
    if (a.type >= CALLBACK) fail(10,"cannot subscript a callback");
    if (a.type >= SET) fail(10,"cannot subscript a set");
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
    list_bounds(a,lo,hi,slice,at);
    if (!slice) {
        Value item = list_item(a,lo.id);
        if (a.owner) item.owner = INDEX_OWNER;
        // A shared list owns each map once, even with many child readers.
        if (has_tasks && item.type >= MAP) {
            ownership(item,true);
            temporary(item);
        }
        return item;
    }
    // Only the final subscript of an iteration header may use the
    // loop's hidden snapshot. Nested expressions still need list values.
    if (range && !more()) {
        *range = (SliceBounds){lo.id,hi.id};
        return a;
    }
    Type item = list_element(a.type);
    Value v = {.type=a.type,.id=++temp};
    if (start == assignment_rhs && a.id == assignment_id && !more())
        emit("List v%d = list_reassign(v%d,v%d,v%d);\n",v.id,a.id,lo.id,hi.id);
    else emit("List v%d = list_copy(v%d,v%d,v%d,v%d-v%d,sizeof(%s),%d);\n",
              v.id,a.id,lo.id,hi.id,hi.id,lo.id,ctype_name(item),item);
    temporary(v);
    return v;
}

// Only a checked inline lambda with a body made of names, integral
// literals, comparisons and boolean operators can precede another stage.
// Excluding calls, indexing, interpolation and arithmetic rules out traps
// and divergence. The last callback still runs in the original item order.
static bool total_lambda(const char *start, const char *end) {
    if (*start != '(') return false;
    const char *arrow = strstr(start,"=>");
    if (!arrow || arrow >= end) return false;
    for (const char *p=arrow+2; p<end; p++)
        if (!word(*p) && !strchr(" !<>=&|",*p)) return false;
    return true;
}

// Never hoist a factory call or computed seed ahead of a loop.
static bool direct_stage(void) {
    if (!take(".")) return false;
    if (take("fold")) {
        if (!take("(")) return false;
        spaces();
        if (!isdigit((unsigned char)*cur)) return false;
        cur += strspn(cur,"0123456789");
        if (!take(",")) return false;
    } else if ((!take("map") && !take("filter")) || !take("(")) return false;
    spaces();
    if (*cur == '(') return true;
    while (word(*cur)) cur++;
    return take(")");
}

typedef struct {
    Value fn, seed, result;
    bool map, fold, total;
} ListStage;

static ListStage list_stage(Type item) {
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
    spaces();
    char *start = cur;
    Value fn = callback_argument(shape,map ? MAP_RESULT : FIXED_RESULT);
    bool total = !fold && total_lambda(start,cur);
    if (!take(")")) fail(21,"expected ')' after list callback");
    if (fn.type < CALLBACK) fail(10,"expected a function");
    Function *f = &callbacks[fn.type-CALLBACK];
    if (f->effect) diagnostic(18,fn.at,f->decl,"callback effect mismatch");
    if (map) shape = unary_shape[item][f->result];
    if (fn.type != shape) diagnostic(10,fn.at,f->decl,"list callback type mismatch");
    return (ListStage){fn,seed,{.type=f->result,.id=++temp},map,fold,total};
}

static Value list_order(Value a, bool search) {
    Type item = list_element(a.type);
    if (item >= VOID) fail(10,"list callbacks require scalar elements");
    if (!take("(")) fail(4,"expected list operation");
    Value target = {0};
    if (search) {
        target = read_value(expr(1));
        if (target.type != STR) expect(target,INT);
        if (!take(",")) fail(21,"expected key callback after target");
    }
    Type shape = unary_shape[item][search ? target.type : INT];
    Value fn = callback_argument(shape,search ? FIXED_RESULT : SORT_RESULT);
    if (!take(")")) fail(21,"expected ')' after list callback");
    if (fn.type < CALLBACK) fail(10,"expected a function");
    Function *f = &callbacks[fn.type-CALLBACK];
    if (f->effect) diagnostic(18,fn.at,f->decl,"callback effect mismatch");
    bool text = f->result == STR;
    if (!search && text) shape = unary_shape[item][STR];
    if (fn.type != shape) diagnostic(10,fn.at,f->decl,"list callback type mismatch");

    Value out = {.type=search ? INT : a.type,.id=++temp};
    int i = ++temp;
    if (search) {
        emit("int64_t v%d = 0; { int64_t hi = v%d.length;\n",out.id,a.id);
        emit("while(v%d < hi){ int64_t v%d = v%d + (hi-v%d)/2;\n",out.id,i,out.id,out.id);
    } else {
        emit("List v%d = {0}; { int64_t n = v%d.length;\n",out.id,a.id);
        emit("OrderEntry *entries = order_entries(n);\n");
        emit("for(int64_t v%d=0;v%d<n;v%d++){\n",i,i,i);
    }
    Value x = list_item(a,i);
    emit("%s key = invoke%s(v%d,v%d);\n",ctype_name(f->result),f->name,fn.id,x.id);
    if (has_listener) {
        if (!search) {
            if (text) emit("if(handlerFailed)order_release(entries,v%d);\n",i);
            emit("if(handlerFailed)free(entries);\n");
        }
        propagate_exit();
    }
    if (search) {
        if (text) emit("int less = string_order(key,v%d) < 0; arc(key,0);\n",target.id);
        else emit("int less = key < v%d;\n",target.id);
        emit("if(less) v%d = v%d+1; else hi = v%d; }}\n",out.id,i,i);
    } else {
        emit("entries[v%d] = (OrderEntry){.%s=key,.index=v%d}; }\n",i,text ? "text" : "key",i);
        emit("int sorted = order_sort(entries,n,%d);\n",text);
        if (text) emit("order_release(entries,n);\n");
        emit("if(sorted){ v%d = v%d;\n",out.id,a.id);
        ownership(out,true);
        emit("} else { v%d = list_copy(v%d,0,0,n,sizeof(%s),%d);\n",out.id,a.id,ctype_name(item),item);
        emit("for(int64_t j=0;j<n;j++){ int64_t v%d = entries[j].index;\n",i);
        Value y = list_item(a,i);
        emit("List next = list_append(v%d,&v%d,sizeof v%d,%d);\n",out.id,y.id,y.id,item);
        ownership(out,false);
        emit("v%d = next; }} free(entries); }\n",out.id);
        temporary(out);
    }
    return out;
}

static Value list_chain(Value a) {
    if (take("sortby")) return list_order(a,false);
    if (take("lowerbound")) return list_order(a,true);
    // Bound planning storage independently of source chain length.
    ListStage stages[8];
    size_t n = 0;
    Type item = list_element(a.type);
    for (;;) {
        ListStage stage = stages[n++] = list_stage(item);
        if (stage.map) item = stage.result.type;
        if (!stage.total || n == sizeof stages/sizeof *stages) break;
        char *save = cur;
        bool direct = direct_stage();
        cur = save;
        if (!direct) break;
        take(".");
    }
    ListStage last = stages[n-1];
    Value out = {.type=last.fold ? last.seed.type : LIST+item,.id=++temp};
    if (last.fold) {
        emit("%s v%d = v%d;\n",ctype_name(out.type),out.id,last.seed.id);
        ownership(out,true);
    } else emit("List v%d = {0};\n",out.id);
    int index = ++temp;
    emit("for(int64_t v%d=0;v%d<v%d.length;v%d++){\n",index,index,a.id,index);
    Value x = list_item(a,index);
    for (size_t i=0; i<n; i++) {
        ListStage stage = stages[i];
        Value y = stage.result;
        Function *f = &callbacks[stage.fn.type-CALLBACK];
        emit("%s v%d = invoke%s(v%d,",ctype_name(y.type),y.id,f->name,stage.fn.id);
        if (stage.fold) emit("v%d,",out.id);
        emit("v%d);\n",x.id);
        if (has_listener) {
            emit("if(handlerFailed){\n");
            for (size_t j=0; j<i; j++)
                if (stages[j].map) ownership(stages[j].result,false);
            ownership(out,false);
            emit("}\n");
            propagate_exit();
        }
        if (stage.fold) {
            ownership(out,false);
            emit("v%d = v%d;\n",out.id,y.id);
        } else if (stage.map) x = y;
        else emit("if(v%d){\n",y.id);
    }
    if (!last.fold) {
        emit("List next = list_append(v%d,&v%d,sizeof v%d,%d);\n",
             out.id,x.id,x.id,x.type);
        ownership(out,false);
        emit("v%d = next;\n",out.id);
    }
    // Unwind in reverse so rejected items release exactly the maps run.
    while (n) {
        ListStage stage = stages[--n];
        if (stage.map) ownership(stage.result,false);
        else if (!stage.fold) emit("}\n");
    }
    emit("}\n");
    temporary(out);
    return out;
}

static Value bounded_workers(void) {
    if (!take("(")) fail(5,"expected '(' after task.workers");
    Value xs = read_value(expr(1));
    if (xs.type < LIST || xs.type >= MAP) diagnostic(10,xs.at,none,"expected a list");
    if (!take(",")) fail(21,"expected worker count after list");
    Value limit = read_value(expr(1));
    expect(limit,INT);
    if (!limit.known || limit.value < 1 || limit.value > 32)
        diagnostic(10,limit.at,none,"expected constant worker count from 1 to 32");
    if (!take(",")) fail(21,"expected worker function");
    spaces();
    char *start = cur, key[64];
    reference_name(key);
    Span at = span(start,strlen(key));
    Function *f = lookup(key);
    if (!f) diagnostic(7,at,none,"expected a local worker function");
    binding_site(at,f->decl,true);
    if (f->effect) diagnostic(18,at,f->decl,"worker must be pure");
    if (!worker_signature(f) || f->params[0].type != list_element(xs.type))
        diagnostic(10,at,f->decl,"expected a worker taking one matching item and returning an unmanaged enum");
    if (!take(")")) fail(21,"expected ')' after worker function");
    Value out = {.id=++temp,.type=LIST+f->result};
    emit("List v%d=runWorkers(v%d,v%d,stripe%d,sizeof(%s),%d);\n",
         out.id,xs.id,limit.id,f->id,ctype_name(f->result),f->result);
    temporary(out);
    if (has_listener) propagate_exit();
    return out;
}
