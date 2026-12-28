// A caller keeps record arguments alive until the call returns. Direct
// tail jumps install owned snapshots in place of the initial parameters.
static bool borrow_record(Type t, bool local) {
    if (t < 0) t = wrapped(t);
    if (t < RECORD || t >= LIST) return false;
    Record *r = &records[t-RECORD];
    // A serial local has a fixed backing container. Appends preserve its
    // visible prefix. Keep the extra store reference for concurrent readers
    // and for parameters that may participate in transfer or tail calls.
    return r->managed && !r->enumeration &&
           (!r->has_collection || (local && !has_tasks));
}

static bool managed(Type t) {
    if (t < 0) t = wrapped(t);
    if (t >= CALLBACK) return true;
    return t >= LIST || buffer_type(t) || (t >= RECORD && records[t-RECORD].managed);
}

static void ownership(Value v, bool retain) {
    if (!output || !managed(v.type)) return;
    Type t = v.type;
    const char *field = "";
    if (t < 0) {
        emit("if (v%d.present) ",v.id);
        t = wrapped(t);
        field = ".value";
    }
    emit("arc%s(v%d%s,%d);\n",buffer_type(t) ? "" : ctype_name(t),v.id,field,retain);
}

static void drop_locals(int base) {
    if (output) for (int i=count; i>base; --i) {
        Local *l = &locals[i-1];
        if (l->scope_borrow) continue;
        if (l->queue) emit("queueClose(&q%d);\n",l->v.id);
        else {
            if (l->borrowed) emit("if (owns%d) ",l->v.id);
            ownership(l->v,false);
        }
    }
}

static Value *owners;
static int owner_count, owner_capacity;

static void temporary(Value v) {
    if (!output || !managed(v.type)) return;
    if (owner_count == owner_capacity)
        owners = grow(owners,&owner_capacity,sizeof *owners);
    owners[owner_count++] = v;
}

// Only an update result used directly as the next input has this one-based
// slot. Leave it live through argument evaluation and the runtime call.
static void update_owner(Value input, Value *result) {
    if (!output) return;
    if (input.id == pending_update.result) pending_update.result = result->id;
    else if (result->id == pending_update.result) {
        // The runtime returned an owner. Clear the old slot for early exits.
        emit("if (move%d) {\n",result->id);
        ownership(input,false);
        emit("v%d = (%s){0}; }\n",input.id,ctype_name(input.type));
    }
    if (input.update_slot) {
        ownership(input,false);
        result->update_slot = input.update_slot;
        owners[input.update_slot-1] = *result;
    } else {
        result->update_slot = owner_count+1;
        temporary(*result);
    }
}

static void drop_temporaries(int base) {
    while (owner_count > base) ownership(owners[--owner_count],false);
}

// A NUL separates generated text at each possible cleanup site. Resolve
// these sites once the complete body is checked, including loop back edges.
static FILE *stream_body;
static bool stream_owner;

static void unwind(void) {
    if (output && output == stream_body && fputc(0,output) == EOF) {
        perror("stream body");
        exit(2);
    }
    drop_temporaries(0);
    drop_locals(0);
}

// An element expression can exit before the literal is complete. Keep one
// owner slot pointing to the most recent version across subsequent elements.
static void literal_owner(int *slot, Value collection) {
    if ((!has_exit && !has_listener) || !output) return;
    if (*slot < 0) {
        *slot = owner_count;
        temporary(collection);
    } else owners[*slot] = collection;
}
