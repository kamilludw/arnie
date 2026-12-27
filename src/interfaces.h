// Each interface value owns a tagged copy of one explicitly admitted receiver.
static Implementation *implementation(Type contract, Type receiver) {
    for (int i=0; i<block_count; i++)
        if (blocks[i].contract == contract && blocks[i].receiver == receiver) return &blocks[i];
    return NULL;
}

static void collect_interfaces(void) {
    next_line();
    while (level >= 0) {
        if (level || !take("TRUST ME")) { next_line(); continue; }
        spaces();
        char *start = cur;
        if (take("AFFIRMATIVE") || take("NEGATIVE")) fail(4,"reserved name");
        int previous = record_index();
        if (previous >= 0) diagnostic(9,expression(start),records[previous].decl,"duplicate type");
        if (record_count == record_capacity) records = grow(records,&record_capacity,sizeof *records);
        Record *r = &records[record_count];
        r->public = exported;
        r->interface = true;
        r->decl = expression(start);
        memcpy(r->name,start,(size_t)(cur-start));
        declaration_site("global",module,r->name,r->decl);
        if (imported(module,r->name)) fail(9,"type shadows import");
        snprintf(r->ctype,sizeof r->ctype,"Interface%d",record_count);
        insert_name(&record_names,records,sizeof *records,record_count++);
        end();
    }
    rewind_records();
    next_line();
    while (level >= 0) {
        bool abstract = !level && take("TRUST ME");
        if (level || (!abstract && !take("YOU ARE JOHN CONNOR"))) { next_line(); continue; }
        char *start = cur;
        Type contract = record_type(), receiver = contract;
        if (!interface_type(contract)) fail(17,"expected interface");
        if (!abstract) {
            if (!take("for")) fail(3,"expected for");
            receiver = record_type();
            if (interface_type(receiver)) fail(17,"expected concrete receiver");
        }
        Implementation *prior = implementation(contract,receiver);
        if (prior) diagnostic(9,expression(start),prior->decl,"duplicate implementation");
        if (block_count == block_capacity) blocks = grow(blocks,&block_capacity,sizeof *blocks);
        blocks[block_count++] = (Implementation){.contract=contract,.receiver=receiver,.decl=expression(start)};
        end();
    }
    rewind_records();
    for (int i=0; i<block_count; i++) {
        Type t = blocks[i].contract;
        if (blocks[i].receiver != t) continue;
        emit("typedef struct {int tag; union {char empty;\n");
        for (int j=0; j<block_count; j++) {
            Type r = blocks[j].receiver;
            if (blocks[j].contract != t || r == t) continue;
            emit("%s a%d;\n",ctype_name(r),r);
            if (managed(r)) records[t-RECORD].managed = true;
        }
        emit("} data;} %s;\n",ctype_name(t));
        if (!managed(t)) continue;
        emit("static void arc%s(%s v,int retain){switch(v.tag){\n",ctype_name(t),ctype_name(t));
        for (int j=0; j<block_count; j++) {
            Type r = blocks[j].receiver;
            if (blocks[j].contract == t && r != t && managed(r))
                emit("case %d:arc%s(v.data.a%d,retain);break;\n",r,ctype_name(r),r);
        }
        emit("}}\n");
    }
}

static Function *method(Type contract, Type receiver, const char *s) {
    Function *found = NULL;
    for (int i=0; i<block_count; i++) {
        Implementation *b = &blocks[i];
        if (b->receiver != receiver || (contract && b->contract != contract)) continue;
        for (int j=0; j<b->size; j++) {
            Function *f = b->requirements ? &b->requirements[j] : &functions[b->first+j];
            if (strcmp(f->method,s)) continue;
            if (found) fail(24,"ambiguous method. Qualify with the interface name");
            found = f;
        }
    }
    return found;
}

static void validate_interfaces(void) {
    for (int i=0; i<block_count; i++) {
        Implementation *b = &blocks[i];
        if (b->requirements) continue;
        Implementation *spec = implementation(b->contract,b->contract);
        for (int j=0; j<b->size; j++) {
            Function *f = &functions[b->first+j];
            Function *req = method(b->contract,b->contract,f->method);
            if (!req) diagnostic(24,f->decl,spec->decl,"undeclared method");
            bool match = (!f->effect || req->effect) && req->arity == f->arity &&
                         req->result == f->result && req->result_count == f->result_count;
            for (int k=1; match && k<f->arity; k++) match = req->params[k].type == f->params[k].type;
            if (!match) diagnostic(17,f->decl,req->decl,"method signature mismatch");
        }
        for (int j=0; j<spec->size; j++) {
            Function *req = &spec->requirements[j];
            if (!method(b->contract,b->receiver,req->method))
                diagnostic(24,b->decl,req->decl,"missing method");
        }
    }
    // Only calls with an interface-typed receiver need the tag switch.
    int id = function_count;
    for (int i=0; i<block_count; i++) {
        Implementation *b = &blocks[i];
        if (!b->requirements) continue;
        for (int j=0; j<b->size; j++) {
            Function *req = &b->requirements[j];
            req->id = id++;
            prototype(req,true);
            emit("{switch(v%d.tag){\n",locals[0].v.id);
            for (int k=0; k<block_count; k++) {
                Type r = blocks[k].receiver;
                if (blocks[k].contract != b->contract || r == b->contract) continue;
                Function *f = method(b->contract,r,req->method);
                emit("case %d: %sfn%d(v%d.data.a%d",r,f->result == VOID ? "" : "return ",f->id,locals[0].v.id,r);
                for (int n=1; n<f->arity; n++) emit(",v%d",locals[n].v.id);
                emit(");%s\n",f->result == VOID ? "return;" : "");
            }
            emit("}abort();}\n");
            while (count) pop_local();
        }
    }
}

static Value convert_interface(Value v, Type t) {
    if (!interface_type(t) || v.type == t || !implementation(t,v.type)) return v;
    Value out = {.type=t,.id=++temp,.at=v.at};
    emit("%s v%d = {.tag=%d,.data.a%d=v%d};\n",ctype_name(t),out.id,v.type,v.type,v.id);
    return out;
}
