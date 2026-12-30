// Collect all signatures before checking bodies, including forward and recursive calls.
typedef struct { char name[64]; Type type; Span decl; } Parameter;
typedef struct {
    char name[64];
    Span decl;
    int arity, id;
    Type contract;
    char method[64];
    bool public, effect, uses_io, opens_handle, memo_candidate, nested, small_leaf;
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
static Function *tail_call;

static Function *lookup_in(int owner, const char *s) {
    for (int i=resolve(&function_names,functions,sizeof *functions,s,NULL); i>=0; i=function_names.links[i]-1)
        if (!strcmp(functions[i].name,s) && inputs[origin(functions[i].decl.line)].module == owner)
            return &functions[i];
    return NULL;
}

static Function *lookup(const char *s) { return lookup_in(module,s); }

#include "constants.h"

#include "native.h"
static bool driver_source;

static Function scoped_stream = {.name="ioWithStream",.id=-1,.effect=true,.arity=3,.result=INT,.result_count=3};
static Function temp_file = {.name="ioWithTempFile",.id=-1,.effect=true,.arity=2,.result=INT,.result_count=3};
static Function temp_dir = {.name="ioWithTempDir",.id=-1,.effect=true,.arity=2,.result=INT,.result_count=3};
static Parameter multipart_params[] = {{.type=INT},{.type=STR},{.type=INT},{.type=INT},{.type=INT},{0}};
static Parameter walk_params[] = {{.type=STR},{.type=INT},{.type=INT},{0}};
static Parameter limited_test_params[] = {{.type=BYTES},{.type=BOOL},{.type=INT},{.type=INT},{0}};
static Parameter limited_serve_params[] = {{.type=INT},{.type=INT},{.type=INT},{.type=INT},{.type=INT},{.type=INT},{0}};
static Parameter test_params[] = {{.type=BYTES},{.type=BOOL},{0}};
static Parameter serve_params[] = {{.type=INT},{.type=INT},{.type=INT},{.type=INT},{0}};
static Parameter varint_params[] = {{.type=BYTES},{.type=INT}};
static Type reader_results[] = {-1-INT,INT};
static Parameter scalar_params[] = {{.type=BYTES},{.type=INT},{.type=BOOL}};
static Function scalar_reader = {.name="read_scalar",.id=-1,.arity=3,.params=scalar_params,
                                 .result=-1-INT,.results=reader_results,.result_count=2};
static Function varint_reader = {.name="read_varint",.id=-1,.arity=2,.params=varint_params,
                                 .result=-1-INT,.results=reader_results,.result_count=2};
static Function logger = {.name="ioLog",.id=-1,.effect=true};

// User functions take precedence. Host calls reuse argument and result checks.
static Function *callable(const char *s) {
    Function *user = lookup(s);
    if (user) return user;
    if (driver_source) {
#define HOST(fn) {.name=#fn,.id=-1,.effect=true,.result=INT},
        static Parameter number[] = {{.type=INT}};
#define INDEXED(fn) {.name=#fn,.id=-1,.effect=true,.arity=1,.params=number,.result=INT},
        static Function adapter[] = {DRIVER_CALLS(HOST) DRIVER_INDEXED(INDEXED)};
#undef INDEXED
#undef HOST
        for (size_t i=0; i<sizeof adapter/sizeof *adapter; i++)
            if (!strcmp(s,adapter[i].name)) return &adapter[i];
    }
    if (!io_error) return NULL;
    if (has_temporary && !strcmp(s,temp_file.name)) return &temp_file;
    if (has_temporary && !strcmp(s,temp_dir.name)) return &temp_dir;
    if (has_scope && !strcmp(s,scoped_stream.name)) return &scoped_stream;
    if (has_logging && !strcmp(s,logger.name)) return &logger;
    static Parameter fixture[] = {{.type=STR},{.type=BYTES},{.type=INT},{.type=INT},{.type=BOOL}};
    static Parameter index[] = {{.type=INT}}, file[] = {{.type=STR},{.type=BYTES}};
    static Parameter chunk[] = {{.type=INT},{.type=INT}}, send[] = {{.type=INT},{.type=BYTES}};
    static Parameter paths[] = {{.type=STR},{.type=STR}};
    static Type relative[2] = {STR}, match[2] = {BOOL};
    static Function lexical[] = {
        {.name="ioJoin",.id=-1,.arity=2,.params=paths,.result=STR},
        {.name="ioClean",.id=-1,.arity=1,.params=paths,.result=STR},
        {.name="ioBase",.id=-1,.arity=1,.params=paths,.result=STR},
        {.name="ioExt",.id=-1,.arity=1,.params=paths,.result=STR},
        {.name="ioMatch",.id=-1,.arity=2,.params=paths,.result=BOOL,.results=match,.result_count=2},
        {.name="ioRel",.id=-1,.arity=2,.params=paths,.result=STR,.results=relative,.result_count=2}
    };
    for (size_t i=0; i<sizeof lexical/sizeof *lexical; i++) {
        if (strcmp(s,lexical[i].name)) continue;
        if (lexical[i].results) lexical[i].results[1] = wrapped(io_error);
        return &lexical[i];
    }
    static Parameter glob[] = {{.type=STR},{.type=STR},{.type=INT},{.type=INT}};
    static Type names[2] = {LIST+STR};
    static Type handle[2] = {INT}, real[2] = {FLOAT};
    static Type argument[2] = {STR}, read_file[2] = {BYTES};
    static Parameter input_command[] = {{.type=LIST+STR},{.type=LIST+STR},{.type=BYTES},{.type=INT},{.type=INT}};
    static Parameter command[] = {{.type=LIST+STR},{.type=LIST+STR},{.type=INT},{.type=INT}};
    static Parameter row[] = {{.type=INT},{.type=LIST+STR}};
    static Parameter schema[] = {{.type=STR},{.type=LIST+STR}};
    static Type options[6] = {LIST+STR,LIST+BOOL,STR,STR,STR};
    static Type lookup[3] = {STR,BOOL};
    static Type json_row[3] = {LIST+STR,BOOL};
    static Type line[3] = {BYTES,BOOL};
    static Type capture[4] = {INT,BYTES,BOOL};
    static Parameter codec[] = {{.type=INT},{.type=INT},{.type=INT},{.type=INT}};
    static Parameter pack[] = {{.type=LIST+STR},{.type=LIST+BYTES},{.type=LIST+INT},{.type=INT},{.type=INT}};
    static Parameter unpack[] = {{.type=BYTES},{.type=INT},{.type=INT}};
    static Type entries[4] = {LIST+STR,LIST+BYTES,LIST+INT};
    static Parameter tcp_write[] = {{.type=INT},{.type=BYTES},{.type=INT}};
    static Parameter header[] = {{.type=INT},{.type=STR},{.type=STR}};
    static Parameter http_get[] = {{.type=INT},{.type=STR},{.type=INT}};
    static Type response[3] = {INT,BYTES};
    static Parameter request[] = {{.type=STR},{.type=STR},{.type=LIST+STR},{.type=BYTES},
                                  {.type=STR},{.type=INT},{.type=INT}};
    static Parameter https_get[] = {{.type=INT},{.type=STR},{.type=STR},{.type=INT}};
    static Parameter policy[] = {{.type=STR},{.type=BOOL},{.type=INT},{.type=BOOL}};
    static Parameter pool[] = {{.type=STR},{.type=INT}};
    static Parameter sql[] = {{.type=INT},{.type=STR}};
    static Parameter bind_text[] = {{.type=INT},{.type=INT},{.type=STR}};
    static Parameter native_slice[] = {{.type=BYTES},{.type=INT}};
    static Function host[] = {
#include "../build/native_calls.inc"
        {.name="ioSqlPool",.opens_handle=true,.arity=2,.params=pool,.results=handle,.result_count=2},
        {.name="ioSqlPoolStrict",.opens_handle=true,.arity=2,.params=pool,.results=handle,.result_count=2},
        {.name="ioSqlRequest",.opens_handle=true,.arity=2,.params=chunk,.results=handle,.result_count=2},
        {.name="ioSqlCheckout",.opens_handle=true,.arity=1,.params=index,.results=handle,.result_count=2},
        {.name="ioSqlOpen",.opens_handle=true,.arity=1,.params=file,.results=handle,.result_count=2},
        {.name="ioSqlOpenStrict",.opens_handle=true,.arity=1,.params=file,.results=handle,.result_count=2},
        {.name="ioSqlOpenWith",.opens_handle=true,.arity=4,.params=policy,.results=handle,.result_count=2},
        {.name="ioSqlPrepare",.opens_handle=true,.arity=2,.params=sql,.results=handle,.result_count=2},
        {.name="ioSqlExec",.arity=2,.params=sql},
        {.name="ioSqlBindInt",.arity=3,.params=codec},
        {.name="ioSqlBindText",.arity=3,.params=bind_text},
        {.name="ioSqlBindNull",.arity=2,.params=chunk},
        {.name="ioSqlConstraint",.arity=1,.params=index,.results=argument,.result_count=2},
        {.name="ioSqlReset",.arity=1,.params=index},
        {.name="ioSqlStep",.arity=1,.params=index,.results=handle,.result_count=2},
        {.name="ioSqlType",.arity=2,.params=chunk,.results=argument,.result_count=2},
        {.name="ioSqlReal",.arity=2,.params=chunk,.results=real,.result_count=2},
        {.name="ioSqlBlob",.arity=2,.params=chunk,.results=read_file,.result_count=2},
        {.name="ioSqlInt",.arity=2,.params=chunk,.results=handle,.result_count=2},
        {.name="ioSqlText",.arity=2,.params=chunk,.results=argument,.result_count=2},
        {.name="ioSqlNull",.arity=2,.params=chunk,.results=handle,.result_count=2},
        {.name="ioHttpsRequest",.arity=7,.params=request,.results=response,.result_count=3},
        {.name="ioHttpsGet",.arity=4,.params=https_get,.results=read_file,.result_count=2},
        {.name="ioHttpMethod",.arity=1,.params=index,.results=argument,.result_count=2},
        {.name="ioHttpHeader",.arity=2,.params=header,.results=argument,.result_count=2},
        {.name="ioHttpHeaderValues",.arity=2,.params=header,.results=names,.result_count=2},
        {.name="ioHttpBody",.arity=1,.params=index,.results=read_file,.result_count=2},
        {.name="ioHttpStatus",.arity=2,.params=chunk,.results=handle,.result_count=2},
        {.name="ioHttpAddHeader",.arity=3,.params=header,.results=handle,.result_count=2},
        {.name="ioHttpTestLimited",.arity=5,.params=limited_test_params,.results=read_file,.result_count=2},
        {.name="ioHttpServeLimited",.arity=7,.params=limited_serve_params,.results=handle,.result_count=2},
        {.name="ioHttpTest",.arity=3,.params=test_params,.results=read_file,.result_count=2},
        {.name="ioHttpServeParallel",.arity=5,.params=serve_params,.results=handle,.result_count=2},
        {.name="ioHttpServe",.arity=5,.params=serve_params,.results=handle,.result_count=2},
        {.name="ioHttpCancelled",.arity=1,.params=index,.results=handle,.result_count=2},
        {.name="ioHttpUnavailable",.arity=1,.params=index,.results=handle,.result_count=2},
        {.name="ioHttpStop",.arity=1,.params=index,.results=handle,.result_count=2},
        {.name="ioHttpGet",.arity=3,.params=http_get,.results=handle,.result_count=2},
        {.name="ioHttpLocation",.arity=1,.params=index,.results=argument,.result_count=2},
        {.name="ioHttpRead",.arity=2,.params=chunk,.results=read_file,.result_count=2},
        {.name="ioTcpListen",.opens_handle=true,.arity=1,.params=index,.results=handle,.result_count=2},
        {.name="ioTcpPort",.arity=1,.params=index,.results=handle,.result_count=2},
        {.name="ioTcpConnect",.opens_handle=true,.arity=2,.params=chunk,.results=handle,.result_count=2},
        {.name="ioTcpAccept",.opens_handle=true,.arity=2,.params=chunk,.results=handle,.result_count=2},
        {.name="ioTcpRead",.arity=3,.params=codec,.results=read_file,.result_count=2},
        {.name="ioTcpWrite",.arity=3,.params=tcp_write,.results=handle,.result_count=2},
        {.name="ioTar",.arity=5,.params=pack,.results=read_file,.result_count=2},
        {.name="ioZip",.arity=5,.params=pack,.results=read_file,.result_count=2},
        {.name="ioUntar",.arity=3,.params=unpack,.results=entries,.result_count=4},
        {.name="ioUnzip",.arity=3,.params=unpack,.results=entries,.result_count=4},
        {.name="ioQuotedEncode",.arity=4,.params=codec},
        {.name="ioQuotedDecode",.arity=4,.params=codec},
        {.name="ioGzip",.arity=4,.params=codec},
        {.name="ioGunzip",.arity=4,.params=codec},
        {.name="ioPngRead",.arity=2,.params=chunk,.results=read_file,.result_count=2},
        {.name="ioPngWrite",.arity=3,.params=tcp_write},
        {.name="ioZlib",.arity=4,.params=codec},
        {.name="ioUnzlib",.arity=4,.params=codec},
        {.name="ioDeflate",.arity=4,.params=codec},
        {.name="ioInflate",.arity=4,.params=codec},
        {.name="ioJsonRead",.arity=2,.params=chunk,.results=json_row,.result_count=3},
        {.name="ioJsonIssue",.arity=1,.params=index,.results=argument,.result_count=2},
        {.name="ioXmlRead",.arity=1,.params=index,.results=names,.result_count=2},
        {.name="ioXmlIssue",.arity=1,.params=index,.results=argument,.result_count=2},
        {.name="ioCsvRead",.arity=1,.params=index,.results=names,.result_count=2},
        {.name="ioCsvIssue",.arity=1,.params=index,.results=argument,.result_count=2},
        {.name="ioCsvWrite",.arity=2,.params=row},
        {.name="ioOptions",.arity=2,.params=schema,.results=options,.result_count=6},
        {.name="ioRunInput",.arity=4,.params=input_command,.results=capture,.result_count=4},
        {.name="ioRunTimedInput",.arity=5,.params=input_command,.results=capture,.result_count=4},
        {.name="ioRunInherit",.arity=3,.params=command,.results=capture,.result_count=4},
        {.name="ioRunTimedInherit",.arity=4,.params=command,.results=capture,.result_count=4},
        {.name="ioRunTimed",.arity=4,.params=command,.results=capture,.result_count=4},
        {.name="ioRun",.arity=3,.params=command,.results=capture,.result_count=4},
        {.name="ioArgument",.arity=1,.params=index,.results=argument,.result_count=2},
        {.name="ioLookupEnv",.arity=1,.params=file,.results=lookup,.result_count=3},
        {.name="ioFixture",.arity=5,.params=fixture},
        {.name="ioRead",.arity=1,.params=file,.results=read_file,.result_count=2},
        {.name="ioReader",.opens_handle=true,.arity=1,.params=file,.results=handle,.result_count=2},
        {.name="ioWriter",.opens_handle=true,.arity=1,.params=file,.results=handle,.result_count=2},
        {.name="ioReadExact",.arity=2,.params=chunk,.results=line,.result_count=3},
        {.name="ioCopy",.arity=3,.params=codec,.results=handle,.result_count=2},
        {.name="ioReadLine",.arity=2,.params=chunk,.results=line,.result_count=3},
        {.name="ioReadSome",.arity=2,.params=chunk,.results=read_file,.result_count=2},
        {.name="ioWriteSome",.arity=2,.params=send,.results=handle,.result_count=2},
        {.name="ioOffset",.arity=1,.params=index,.results=handle,.result_count=2},
        {.name="ioReadChunk",.arity=2,.params=chunk,.results=read_file,.result_count=2},
        {.name="ioWriteChunk",.arity=2,.params=send},
        {.name="ioClose",.arity=1,.params=index},
        {.name="ioSize",.arity=1,.params=file,.results=handle,.result_count=2},
        {.name="ioKind",.arity=1,.params=file,.results=argument,.result_count=2},
        {.name="ioMultipart",.arity=6,.params=multipart_params,.results=handle,.result_count=2},
        {.name="ioGlob",.arity=4,.params=glob,.results=names,.result_count=2},
        {.name="ioWalk",.arity=4,.params=walk_params,.results=handle,.result_count=2},
        {.name="ioDirectory",.arity=1,.params=file,.results=names,.result_count=2},
        {.name="ioReplace",.arity=2,.params=file},
        {.name="ioWrite",.arity=2,.params=file},
        {.name="ioStdout",.arity=1,.params=file+1},
        {.name="ioStdoutFragment",.arity=1,.params=file+1},
        {.name="ioStdoutFlush"},
        {.name="ioStderr",.arity=1,.params=file+1},
        {.name="ioStatus",.arity=1,.params=index,.result=VOID}
    };
    for (size_t i=0; i<sizeof host/sizeof *host; i++) {
        Function *f = &host[i];
        if (strcmp(s,f->name)) continue;
        if (!in_test && !strcmp(s,"ioFixture")) fail(3,"ioFixture requires a test block");
        f->id = -1;
        f->effect = true;
        if (f->results) {
            f->results[f->result_count-1] = wrapped(io_error);
            f->result = f->results[0];
        } else if (f->result != VOID) f->result = wrapped(io_error);
        return f;
    }
    return NULL;
}

static _Noreturn void unknown_builtin(Span use) {
    report(19,use,none,"unknown built-in call",NULL,NULL,"Check the built-in name in the library reference.");
}

static _Noreturn void single_result(Span use, bool statement) {
    report(statement ? 20 : 21,use,none,"built-in returns one result",NULL,NULL,"Bind the result to one name or _.");
}

// The opening parenthesis has already been recognized. Keep spaces inside
// qualified names, but exclude any spaces between the name and '('.
static Span builtin_name(const char *start) {
    const char *end = strchr(start,'(');
    while (end > start && end[-1] == ' ') --end;
    return span(start,(size_t)(end-start));
}

// Only exempt a host spelling when the actual call resolves to the host.
static void reference_name(char key[64]) {
    spaces();
    if ((strict_names || name_sites) && !strncmp(cur,"io",2)) {
        const char *p = cur;
        while (word(*p)) p++;
        if (p-cur <= 63 && p[strspn(p," ")] == '(') {
            memcpy(key,cur,(size_t)(p-cur));
            key[p-cur] = 0;
            Function *f = callable(key);
            if (!f && strict_names && isupper((unsigned char)key[2]))
                unknown_builtin(span(cur,(size_t)(p-cur)));
            if (f && f->id == -1) {
                identifier(key,false,true);
                return;
            }
        }
    }
    name(key);
}

static bool interface_type(Type t) {
    return t >= RECORD && t < LIST && records[t-RECORD].interface;
}

static Type parse_type(bool result) {
    bool list = take("[");
    Type key = VOID;
    bool map = take("{");
    if (map) {
        key = scalar_type();
        if (!list && key < FLOAT && take("}")) {
            if (take("?")) fail(17,"optional sets are unsupported");
            return SET+key;
        }
        if ((key != STR && key != INT) || !take(":")) fail(17,"expected set element or string or int map key type");
    }
    Type t = scalar_type();
    if (t == VOID && (capital() || qualified_type())) t = record_type();
    if (interface_type(t) && (list || map || take("?"))) fail(17,"expected a concrete element type");
    if (map) {
        if (t == VOID || (t >= RECORD && records[t-RECORD].enumeration) || !take("}") || take("?"))
            fail(17,"expected {string: T} or {int: T} with scalar or record values");
        t += key == INT ? INT_MAP : MAP;
    }
    if (list) {
        if (t == VOID || !take("]") || take("?")) fail(17,"expected [T] with scalar, record, enum or map elements");
        return list_type(t);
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

// Intern callback shapes so forwarded and returned values use compatible C types.
static Function *callbacks;
static int callback_count, callback_capacity;

static const char *callback_name(Type t) { return callbacks[t-CALLBACK].name; }

static Type intern_callback(Function *f) {
    // Identical shapes must share a C struct type across declarations.
    for (int i=0; i<callback_count; i++) {
        Function *g = &callbacks[i];
        if (g->effect != f->effect || g->result != f->result || g->arity != f->arity) continue;
        int j = 0;
        while (j < f->arity && f->params[j].type == g->params[j].type) j++;
        if (j == f->arity) {
            resize(f->params,f->capacity,0,sizeof *f->params);
            *f = (Function){0};
            return CALLBACK+i;
        }
    }
    emit("typedef struct { %s (*plain)(",ctype_name(f->result));
    if (!f->arity) emit("void");
    for (int i=0; i<f->arity; i++) emit("%s%s",i ? "," : "",ctype_name(f->params[i].type));
    emit("); %s (*call)(String *",ctype_name(f->result));
    for (int i=0; i<f->arity; i++) emit(",%s",ctype_name(f->params[i].type));
    emit("); String *env; void (*drop)(String *); } %s;\n",f->name);
    emit("static void arc%s(%s f,int retain){if(f.env){"
         "if(!retain && f.env->refs==1) f.drop(f.env); arc(f.env,retain);}}\n",f->name,f->name);
    emit("static %s invoke%s(%s f",ctype_name(f->result),f->name,f->name);
    for (int i=0; i<f->arity; i++) emit(",%s a%d",ctype_name(f->params[i].type),i);
    emit("){return f.plain ? f.plain(");
    for (int i=0; i<f->arity; i++) emit("%sa%d",i ? "," : "",i);
    emit(") : f.call(f.env");
    for (int i=0; i<f->arity; i++) emit(",a%d",i);
    emit(");}\n");
    return CALLBACK + callback_count++;
}

static Type callback_type(Span decl, bool effect) {
    if (!take("(")) fail(17,"expected '(' after DO IT");
    if (callback_count == callback_capacity)
        callbacks = grow(callbacks,&callback_capacity,sizeof *callbacks);
    Function *f = &callbacks[callback_count];
    f->decl = decl;
    f->effect = effect;
    snprintf(f->name,sizeof f->name,"Callback%d",callback_count);
    if (!take(")")) {
        do {
            Type t = scalar_type();
            if (t == VOID) fail(17,"expected a scalar callback input");
            if (f->arity == f->capacity) f->params = grow(f->params,&f->capacity,sizeof *f->params);
            f->params[f->arity++] = (Parameter){.type=t,.decl=decl};
        } while (take(","));
        if (!take(")")) fail(17,"expected ')' after callback inputs");
    }
    if (!take("=>")) fail(17,"expected => after callback inputs");
    f->result = scalar_type();
    if (f->result == VOID || take("?")) fail(17,"expected one scalar callback result");
    return intern_callback(f);
}

// Freeze list callback types before module workers begin checking bodies.
static Type unary_shape[VOID][VOID], fold_shape[VOID][VOID];

static void list_callbacks(void) {
    for (Type item=INT; item<VOID; item++)
        for (Type result=INT; result<VOID; result++)
            for (int binary=0; binary<=1; binary++) {
                if (callback_count == callback_capacity)
                    callbacks = grow(callbacks,&callback_capacity,sizeof *callbacks);
                Function *f = &callbacks[callback_count];
                snprintf(f->name,sizeof f->name,"Callback%d",callback_count);
                f->result = result;
                f->arity = f->capacity = 1+binary;
                f->params = resize(NULL,0,f->arity,sizeof *f->params);
                if (binary) f->params[0].type = result;
                f->params[binary].type = item;
                Type shape = intern_callback(f);
                if (binary) fold_shape[item][result] = shape;
                else unary_shape[item][result] = shape;
            }
}

// Intern effectful host callback signatures before module workers start.
static Type scope_body(Type argument) {
    if (callback_count == callback_capacity)
        callbacks = grow(callbacks,&callback_capacity,sizeof *callbacks);
    Function *f = &callbacks[callback_count];
    snprintf(f->name,sizeof f->name,"Callback%d",callback_count);
    f->effect = true;
    f->result = INT;
    f->arity = f->capacity = 1;
    f->params = resize(NULL,0,1,sizeof *f->params);
    f->params[0].type = argument;
    return intern_callback(f);
}

static void temporary_callback(void) {
    static Parameter params[] = {{.type=STR},{0}};
    static Type results[] = {INT,0,0};
    temp_file.params = temp_dir.params = params;
    temp_file.results = temp_dir.results = results;
    results[1] = results[2] = wrapped(io_error);
    Type t = params[1].type = scope_body(STR);
    emit("typedef %s TempBody;\n#define tempBody invoke%s\n",ctype_name(t),ctype_name(t));
    static const char *const chunks[] = {
#include "../build/temporary.inc"
    };
    for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
}

static void stream_callback(void) {
    static Parameter params[] = {{.type=STR},{.type=BOOL},{0}};
    static Type results[] = {INT,0,0};
    scoped_stream.params = params;
    scoped_stream.results = results;
    results[1] = results[2] = wrapped(io_error);
    Type t = params[2].type = scope_body(INT);
    emit("typedef %s StreamBody;\n#define streamBody invoke%s\n",ctype_name(t),ctype_name(t));
    emit("%s",
#include "../build/scope.inc"
    );
}

static void multipart_callback(void) {
    if (callback_count == callback_capacity)
        callbacks = grow(callbacks,&callback_capacity,sizeof *callbacks);
    Function *f = &callbacks[callback_count];
    snprintf(f->name,sizeof f->name,"Callback%d",callback_count);
    f->effect = true;
    f->result = INT;
    f->arity = f->capacity = 4;
    f->params = resize(NULL,0,4,sizeof *f->params);
    f->params[0].type = f->params[1].type = STR;
    f->params[2].type = BYTES;
    f->params[3].type = BOOL;
    Type t = multipart_params[5].type = intern_callback(f);
    emit("typedef %s MultipartVisitor;\n#define multipartVisit invoke%s\n",ctype_name(t),ctype_name(t));
    static const char *const chunks[] = {
#include "../build/multipart.inc"
    };
    for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
}

static void walk_callback(void) {
    if (callback_count == callback_capacity)
        callbacks = grow(callbacks,&callback_capacity,sizeof *callbacks);
    Function *f = &callbacks[callback_count];
    snprintf(f->name,sizeof f->name,"Callback%d",callback_count);
    f->effect = true;
    f->result = INT;
    f->arity = f->capacity = 2;
    f->params = resize(NULL,0,2,sizeof *f->params);
    f->params[0].type = f->params[1].type = STR;
    Type t = walk_params[3].type = intern_callback(f);
    emit("typedef %s WalkVisitor;\n#define walkVisit invoke%s\n",ctype_name(t),ctype_name(t));
    static const char *const chunks[] = {
#include "../build/walk.inc"
    };
    for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
}

static void server_callback(void) {
    if (callback_count == callback_capacity)
        callbacks = grow(callbacks,&callback_capacity,sizeof *callbacks);
    Function *f = &callbacks[callback_count];
    snprintf(f->name,sizeof f->name,"Callback%d",callback_count);
    f->effect = true;
    f->result = BYTES;
    f->arity = f->capacity = 2;
    f->params = resize(NULL,0,2,sizeof *f->params);
    f->params[0].type = STR;
    f->params[1].type = INT;
    Type t = test_params[2].type = serve_params[4].type = intern_callback(f);
    limited_test_params[4].type = limited_serve_params[6].type = t;
    emit("typedef %s HttpHandler;\n#define httpHandle invoke%s\n",ctype_name(t),ctype_name(t));
    if (has_header_values) emit("#define ARNIE_HTTP_HEADER_VALUES 1\n");
    static const char *const chunks[] = {
#include "../build/server.inc"
    };
    for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
}

static void logging_callbacks(void) {
    static Parameter params[] = {{.type=STR},{.type=STR},{0},{0},{.type=STR}};
    logger.params = params;
    logger.arity = 5;
    logger.result = wrapped(io_error);
    for (int sink=0; sink<=1; sink++) {
        if (callback_count == callback_capacity)
            callbacks = grow(callbacks,&callback_capacity,sizeof *callbacks);
        Function *f = &callbacks[callback_count];
        snprintf(f->name,sizeof f->name,"Callback%d",callback_count);
        f->effect = true;
        f->result = sink ? BOOL : INT;
        if (sink) {
            f->arity = f->capacity = 1;
            f->params = resize(NULL,0,1,sizeof *f->params);
            f->params[0].type = STR;
        }
        Type t = params[2+sink].type = intern_callback(f);
        emit("typedef %s Log%s;\n#define log%s invoke%s\n",ctype_name(t),
             sink ? "Sink" : "Clock",sink ? "Sink" : "Clock",ctype_name(t));
    }
    static const char *const chunks[] = {
#include "../build/logging.inc"
    };
    for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
}

// Borrow immutable data from the parent until join. Callback environments
// stay local and no managed result escapes a worker.
static bool task_safe(Function *f) {
    if (f->effect || f->contract || f->result == VOID || managed(f->result)) return false;
    for (int i=0; i<f->arity; i++) if (f->params[i].type >= CALLBACK) return false;
    for (int i=0; i<f->result_count; i++) if (managed(f->results[i])) return false;
    return true;
}

static bool worker_signature(Function *f) {
    return task_safe(f) && f->arity == 1 && !f->result_count &&
           f->result >= RECORD && f->result < LIST && records[f->result-RECORD].enumeration;
}

static void worker_pool(void) {
    emit("typedef struct { unsigned char *src, *dst; size_t first, count, stride; } Stripe;\n"
         "static List runWorkers(List xs, size_t limit, void *(*fn)(void *), size_t width, int type) {\n"
         "if (!xs.length) return (List){0};\n"
         "size_t n=xs.length, k=n<limit ? n : limit;\n"
         "List ys=list_copy(xs,0,0,n,width,type); Task jobs[32]; Stripe parts[32];\n"
         "for (size_t i=0;i<k;i++) {\n"
         "parts[i]=(Stripe){xs.store->items,ys.store->items,i,n,k};\n"
         "launchTask(&jobs[i],fn,&parts[i],\"stripe\",k); }\n"
         "for (size_t i=0;i<k;i++) joinTask(&jobs[i]);\n");
    if (has_listener) emit("if(handlerFailed)return ys;\n");
    emit("ys.length=xs.length; ys.store->used=n; return ys; }\n");
    for (int i=0; i<function_count; i++) {
        Function *f = &functions[i];
        if (!worker_signature(f)) continue;
        emit("static void *stripe%d(void *data) { Stripe *s=data; ++insideTask;\n"
             "for (size_t i=s->first;i<s->count;i+=s->stride) {\n",i);
        if (has_listener) emit("if(handlerFailed)break;\n");
        emit("%s x; memcpy(&x,s->src+i*sizeof x,sizeof x);\n",ctype_name(f->params[0].type));
        emit("%s y=fn%d(x); memcpy(s->dst+i*sizeof y,&y,sizeof y); }\n"
             "--insideTask; return NULL; }\n",ctype_name(f->result),i);
    }
}

static void task_workers(void) {
    static const char *const chunks[] = {
#include "../build/tasks.inc"
    };
    for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    if (has_workers) worker_pool();
    for (int i=0; i<function_count; i++) {
        Function *f = &functions[i];
        if (!task_safe(f)) continue;
        emit("typedef struct {\n");
        for (int j=0; j<f->arity; j++) emit("%s a%d;\n",ctype_name(f->params[j].type),j);
        if (f->result_count) emit("Results%d",i);
        else emit("%s",ctype_name(f->result));
        emit(" result; } Frame%d;\nstatic void *worker%d(void *data) {\n"
             "Frame%d *p=data; ++insideTask; p->result=fn%d(",i,i,i,i);
        for (int j=0; j<f->arity; j++) emit("%sp->a%d",j ? "," : "",j);
        emit("); --insideTask; return NULL; }\n");
    }
}

// Only ordinary named calls can return the same collection or managed
// record as their first parameter. Methods keep their dispatch convention.
static bool transferable(Function *f) {
    Type t = f->result;
    return f->id >= 0 && !f->contract && !f->result_count && f->arity &&
           t == f->params[0].type && t >= RECORD && t < SET && managed(t);
}

static void prototype(Function *f, bool definition) {
    if (f->result_count) emit("static Results%d fn%d(",f->id,f->id);
    else emit("static %s fn%d(",ctype_name(f->result),f->id);
    if (!f->arity) emit("void");
    for (int i=0; i<f->arity; i++) {
        Parameter *p = &f->params[i];
        emit("%s%s",i ? "," : "",ctype_name(p->type));
        if (definition) {
            push_local(p->name,(Local){.read=f->contract && !i,.v={.type=p->type,.id=++temp,.at=p->decl}});
            emit(" v%d",temp);
        }
    }
    if (transferable(f)) emit(",%s *source",ctype_name(f->result));
    emit(")");
}

typedef struct {
    Type contract, receiver;
    Span decl;
    Function *requirements;
    int size, capacity;
    int first;
} Implementation;
static Implementation *blocks;
static int block_count, block_capacity;

static void signature(Implementation *block) {
    bool abstract = block && block->contract == block->receiver;
    Function *f;
    if (abstract) {
        if (block->size == block->capacity)
            block->requirements = grow(block->requirements,&block->capacity,sizeof *f);
        f = &block->requirements[block->size++];
    } else {
        if (function_count == function_capacity) functions = grow(functions,&function_capacity,sizeof *functions);
        f = &functions[function_count];
        f->id = function_count++;
    }
    f->effect = take("DO IT");
    if (!take("LEARN IT WELL")) fail(3,"expected LEARN IT WELL or IT'S SHOWTIME");
    spaces();
    char *start = cur;
    name(block ? f->method : f->name);
    f->decl = expression(start);
    if (block) declaration_site("method",block->decl.line,f->method,f->decl);
    else declaration_site(bindings ? "function" : "global",module,f->name,f->decl);
    if (block) {
        f->contract = block->contract;
        f->params = grow(NULL,&f->capacity,sizeof *f->params);
        f->params[f->arity++] = (Parameter){"self",block->receiver,f->decl};
        for (int i=0; i<block->size-abstract; i++) {
            Function *prior = abstract ? &block->requirements[i] : &functions[block->first+i];
            if (!strcmp(f->method,prior->method)) diagnostic(9,f->decl,prior->decl,"duplicate method");
        }
        if (!abstract) block->size++;
    } else {
        f->public = exported;
        check_constant_name(module,f->name,f->decl);
        int type = type_index(module,f->name);
        if (type >= 0) diagnostic(9,f->decl,records[type].decl,"function shadows type");
        if (imported(module,f->name)) fail(9,"function shadows import");
        Function *prior = lookup(f->name);
        if (prior) diagnostic(9,f->decl,prior->decl,"duplicate function name");
    }
    if (!abstract) insert_name(&function_names,functions,sizeof *functions,f->id);
    if (!take("(")) fail(17,"expected parameter list");
    if (!take(")")) {
        Index names = {0};
        if (block) insert_name(&names,f->params,sizeof *f->params,0);
        do {
            if (f->arity == f->capacity) f->params = grow(f->params,&f->capacity,sizeof *f->params);
            Parameter *p = &f->params[f->arity];
            spaces();
            start = cur;
            if (take("_")) strcpy(p->name,"_");
            else name(p->name);
            p->decl = expression(start);
            if (abstract) declaration_site("abstract",f->decl.line,p->name,p->decl);
            int j = resolve(&names,f->params,sizeof *f->params,p->name,NULL);
            if (j >= 0 && p->name[0] != '_')
                diagnostic(9,p->decl,f->params[j].decl,"duplicate parameter");
            insert_name(&names,f->params,sizeof *f->params,f->arity);
            if (!take(":")) fail(17,"parameter requires an explicit type");
            bool effect = !block && take("DO IT");
            p->type = !block && (effect || *cur == '(') ? callback_type(p->decl,effect) : parse_type(false);
            f->arity++;
        } while (take(","));
        release_index(&names);
        if (!take(")")) fail(5,"expected ')' after parameters");
    }
    spaces();
    bool marked = !block && take("DO IT");
    char *close = *cur == '(' ? strchr(cur,')') : NULL;
    if (marked || (!block && close && !strncmp(close+1+strspn(close+1," "),"=>",2))) {
        f->result = callback_type(f->decl,marked);
    } else if (take("(")) {
        if (block) fail(17,"methods require a single result or void");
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
    if (abstract) { f->uses_io = f->effect; return; }
    prototype(f,false);
    emit(";\n");
}

#include "interfaces.h"

static bool has_cases;
static const char *property_name;
static int64_t property_seed;
static Function *property;
static char **test_names;
static int test_count, test_capacity;

// Only scalar arithmetic and comparisons. Exclude calls (including
// indirect ones), indexing, aggregates, interpolation and member access.
// Limit total expression bytes so even unoptimized temporaries are bounded.
static bool small_expression_line(const char *keyword, size_t *remaining) {
    if (!take(keyword)) return false;
    size_t n = strspn(cur," ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_+-*/%<>=!");
    if (n > *remaining || cur[n]) return false;
    *remaining -= n;
    next_line();
    return true;
}

// This scan can consume a prefix. Collection skips any remaining lines.
// The ordinary body pass always checks the full function from the start.
static bool small_integer_leaf(Function *f) {
    if (f->effect || f->result_count || f->result != INT || !f->arity || f->arity > 8)
        return false;
    for (int i=0; i<f->arity; i++) if (f->params[i].type != INT) return false;
    size_t remaining = 128;
    if (small_expression_line("WHAT IF THIS IS A DREAM",&remaining)) {
        if (level != 2 || !small_expression_line("TAKE IT BACK",&remaining)) return false;
    }
    return level == 1 && small_expression_line("TAKE IT BACK",&remaining) && level <= 0;
}

static void collect(void) {
    collect_records();
    if (has_interfaces) collect_interfaces();
    int block = 0;
    next_line();
    while (level >= 0) {
        if (level) fail(2,"unexpected top-level indentation");
        if (take(CONSTANT_KEYWORD)) { collect_constant(); next_line(); continue; }
        if (take("WHAT'S IN THIS") || take("WHAT THE HELL ARE YOU")) { skip_record(); continue; }
        if (take("TRUST ME") || take("YOU ARE JOHN CONNOR")) {
            if (block >= block_count) fail(17,"unknown interface");
            Implementation *b = &blocks[block++];
            b->first = function_count;
            next_line();
            if (level != 1) fail(2,"expected method signature");
            while (level > 0) {
                if (level != 1) fail(2,"unexpected method indentation");
                signature(b);
                end();
                if (b->receiver != b->contract) {
                    if (level != 2) fail(2,"expected method body");
                    while (level > 1) next_line();
                }
            }
            continue;
        }
        Function *candidate = NULL, *leaf = NULL;
        bool bench = take("LET'S KICK SOME ICE");
        if (!bench && take("IT'S SHOWTIME")) {
            if (module) fail(9,"entry point in imported module");
            if (entry_line || (manifests[0] && root_test(inputs[input].file)))
                fail(9,"duplicate entry point");
            entry_line = row;
        } else if (bench || take("COME OVER AND FIND OUT")) {
            if (!module) has_cases = true;
            if (!take("\"")) fail(3,bench ? "expected a quoted benchmark name" : "expected a quoted test name");
            if (test_count == test_capacity)
                test_names = grow(test_names,&test_capacity,sizeof *test_names);
            char *title = resize(NULL,0,(int)strlen(cur)+1,1);
            literal(title);
            if (!module && bench == benchmarking) test_names[test_count++] = title;
        } else {
            signature(NULL);
            Function *f = &functions[function_count-1];
            Type t = f->result;
            if (has_tasks && !cache_dir && !native_profile && !execution_trace) leaf = f;
            if (output && !has_listener && !native_profile && !execution_trace && !testing && !benchmarking &&
                !f->effect && !f->arity && !f->result_count &&
                (t == INT || t == BOOL || t == LIST+INT || t == INT_MAP+INT))
                candidate = f;
        }
        end();
        if (level != 1) fail(2,"expected an indented block");
        if (leaf) leaf->small_leaf = small_integer_leaf(leaf);
        while (level > 0) {
            if (candidate && take("REPEAT")) candidate->memo_candidate = true;
            next_line();
        }
    }
    evaluate_constants();
    validate_interfaces();
    // Handles stay on the declaring stack. Only the earliest cutoff crosses a join.
    if (has_deadlines)
        emit("typedef struct Deadline { int64_t at; const struct Deadline *parent; } Deadline;\n"
             "static int64_t taskSnapshot(const Deadline *d) {\n"
             "int64_t at=d->at;\n"
             "while ((d=d->parent)) if (d->at<at) at=d->at;\n"
             "return at; }\n");
    if (function_count) emit("%s",
#include "../build/stack.inc"
    );
    if (has_tasks || has_queues) {
        static const char *const chunks[] = {
#include "../build/task_trace.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_queues) {
        static const char *const chunks[] = {
#include "../build/queues.inc"
        };
        for (size_t i=0; i<sizeof chunks/sizeof *chunks; ++i) emit("%s",chunks[i]);
    }
    if (has_tasks) task_workers();
    if (benchmarking && !test_count) fail(3,"expected LET'S KICK SOME ICE");
    if (property_name) {
        property = lookup_in(0,property_name);
        if (!property || property->contract) fail(7,"unknown property");
        if (property->effect || property->arity != 1 || property->params[0].type != INT ||
            property->result_count || property->result != BOOL)
            diagnostic(10,property->decl,none,"property requires pure (int) => bool");
    }
    if (testing && !property && !documenting && !test_count) fail(3,"expected COME OVER AND FIND OUT");
    if (!entry_line && !testing && !benchmarking && ((!library && !has_cases) || output)) fail(3,"expected IT'S SHOWTIME");
    for (int i=0; i<function_count; i++) {
        Function *f = &functions[i];
        int owner = inputs[origin(f->decl.line)].module;
        for (int j=0; j<f->arity; j++) {
            check_constant_name(owner,f->params[j].name,f->params[j].decl);
            Function *prior = lookup_in(owner,f->params[j].name);
            if (prior) diagnostic(9,f->params[j].decl,prior->decl,"parameter shadows a function");
            int type = type_index(owner,f->params[j].name);
            if (type >= 0) diagnostic(9,f->params[j].decl,records[type].decl,"parameter shadows type");
            if (imported(owner,f->params[j].name)) diagnostic(9,f->params[j].decl,none,"parameter shadows import");
        }
    }
    rewind_records();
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

// Queue named stages until the end of the enclosing body. Keep each wrapper
// in its own module's cache fragment, including during parallel emission.
typedef struct { Function *fn; int owner, id; } Stage;
static Stage *stages;
static int stage_count, stage_capacity;

static void stage(Function *fn, int id) {
    if (!output) return;
    if (stage_count == stage_capacity) stages = grow(stages,&stage_capacity,sizeof *stages);
    stages[stage_count++] = (Stage){fn,module,id};
}

static void composition_signature(int owner, int id, Function *first, Type result) {
    emit("%s compose%d_%d(",ctype_name(result),owner,id);
    if (!first->arity) emit("void");
    for (int i=0; i<first->arity; i++)
        emit("%s%s a%d",i ? "," : "",ctype_name(first->params[i].type),i);
    emit(")");
}

static void emit_compositions(void) {
    for (int i=0; i<stage_count;) {
        Stage head = stages[i];
        int end = i+1;
        while (end < stage_count && !stages[end].id) end++;
        composition_signature(head.owner,head.id,head.fn,stages[end-1].fn->result);
        emit("{\n");
        for (int j=i; j<end; j++) {
            Function *fn = stages[j].fn;
            emit("%s v%d = fn%d(",ctype_name(fn->result),j,fn->id);
            if (j == i) {
                for (int k=0; k<fn->arity; k++) emit("%sa%d",k ? "," : "",k);
            } else emit("v%d",j-1);
            emit(");\n");
            if (j > i) ownership((Value){.type=stages[j-1].fn->result,.id=j-1},false);
            if ((has_listener || (has_exit && fn->effect)) && j+1 < end)
                emit("if(ARNIE_EXITING)return 0;\n");
        }
        emit("return v%d;\n}\n",end-1);
        i = end;
    }
    stage_count = 0;
}

// Compile each lambda in a fresh local scope. Buffer its definition until
// the enclosing function ends so the module cache owns both pieces of C.
static char **lambda_bodies;
static int lambda_count, lambda_capacity;
static void check_name(const char *s, Span decl);

static void emit_lambdas(void) {
    for (int i=0; i<lambda_count; i++) {
        if (fputs(lambda_bodies[i],output) == EOF) { perror("generated C"); exit(2); }
        free(lambda_bodies[i]);
    }
    lambda_count = 0;
}

// A nested use also needs a copy in each intervening environment.
typedef struct CaptureScope {
    struct CaptureScope *parent;
    Local *outer;
    Index names;
    Value *values;
    int size, capacity, owner_base;
} CaptureScope;
static CaptureScope *captures;

static Local *capture(CaptureScope *scope, const char *key, Span use) {
    if (!scope) return NULL;
    int i = resolve(&scope->names,scope->outer,sizeof(Local),key,&name_probes);
    Local *l = i < 0 ? capture(scope->parent,key,use) : &scope->outer[i];
    if (!l) return NULL;
    if (l->mut) diagnostic(10,use,l->v.at,"cannot capture a mutable local");
    if (l->v.type >= CALLBACK) diagnostic(10,use,l->v.at,"cannot capture a callback");
    if (l->v.type < 0 || l->guard || interface_type(l->v.type))
        diagnostic(10,use,l->v.at,"bind a checked concrete value before capture");
    for (int j=0; j<scope->size; j++)
        if (scope->values[j].id == l->v.id) return l;
    if (scope->size == scope->capacity)
        scope->values = grow(scope->values,&scope->capacity,sizeof *scope->values);
    scope->values[scope->size++] = l->v;
    return l;
}

// Pack only referenced values in one ARC buffer. Copy through memcpy so
// each borrowed value has its natural alignment, including after a byte.
static void load_captures(CaptureScope *scope, bool drop) {
    if (scope->size) emit("const char *p = env->bytes;\n");
    for (int i=0; i<scope->size; i++) {
        Value v = scope->values[i];
        emit("%s v%d; memcpy(&v%d,p,sizeof v%d); p+=sizeof v%d;\n",
             ctype_name(v.type),v.id,v.id,v.id,v.id);
        if (drop) ownership(v,false);
    }
}

static void check_callback_effect(Span at, bool effect, Function *expected) {
    if (effect != expected->effect)
        report(18,at,expected->decl,"callback effect mismatch",NULL,NULL,
               expected->effect ? "Pass a DO IT callback with a reachable effect. The annotation alone is insufficient."
                                : "Pass a pure callback.");
}

typedef enum { FIXED_RESULT, MAP_RESULT, SORT_RESULT } CallbackResult;

static bool infer_result(CallbackResult mode, Type result) {
    return (mode == MAP_RESULT && result >= INT && result < VOID) ||
           (mode == SORT_RESULT && result == STR);
}

static Value lambda_argument(Type t, char *start, bool effect, CallbackResult mode) {
    Function *expected = &callbacks[t-CALLBACK];
    Function fn = {.decl=expression(start),.effect=effect,.id=-1,.result=expected->result};
    check_callback_effect(fn.decl,effect,expected);
    int id = ++temp;
    CaptureScope scope = {.owner_base=owner_count,.parent=captures,.outer=locals,.names=local_names};
    captures = &scope;
    Local *outer = locals;
    int outer_count = count, outer_capacity = local_capacity, base = owner_count;
    Index outer_names = local_names;
    locals = NULL;
    count = local_capacity = 0;
    local_names = (Index){0};
    Function *parent = current;
    current = &fn;
    FILE *saved = output;
    char *body = NULL;
    size_t size;
    if (saved && !(output = open_memstream(&body,&size))) { perror("lambda"); exit(2); }
    if (!take(")")) {
        do {
            if (count == expected->arity) fail(21,"too many lambda parameters");
            spaces();
            char key[64], *p = cur;
            if (take("_")) strcpy(key,"_");
            else name(key);
            Span decl = expression(p);
            if (*key != '_') check_name(key,decl);
            if (!take(":")) fail(17,"lambda parameter requires an explicit type");
            Type input = scalar_type();
            if (input == VOID || take("?")) fail(17,"expected scalar lambda input");
            if (input != expected->params[count].type)
                diagnostic(10,decl,expected->decl,"callback input mismatch");
            ++temp;
            push_local(key,(Local){.v={.type=input,.id=temp,.at=decl}});
        } while (take(","));
        if (!take(")")) fail(5,"expected ')' after lambda parameters");
    }
    if (count != expected->arity) fail(21,"too few lambda parameters");
    Type result = scalar_type();
    if (result == VOID || take("?")) fail(17,"expected scalar lambda result");
    if (infer_result(mode,result)) {
        t = unary_shape[expected->params[0].type][result];
        fn.result = result;
    }
    if (result != fn.result) diagnostic(10,fn.decl,expected->decl,"callback result mismatch");
    if (!take("=>")) fail(17,"expected => before lambda expression");
    Value v = contextual(expected_expr(1,result),result);
    if (v.type != result) mismatch(22,v,result,fn.decl,"lambda result does not match signature");
    if (effect && !fn.uses_io) diagnostic(23,fn.decl,none,"unnecessary DO IT on lambda");
    ownership(v,true);
    drop_temporaries(base);
    emit("return v%d;\n}\n",v.id);
    if (saved) {
        if (fclose(output)) { perror("lambda"); exit(2); }
        char *expression_body = body;
        body = NULL;
        if (!(output = open_memstream(&body,&size))) { perror("lambda"); exit(2); }
        emit("%s lambda%d_%d(String *env",ctype_name(fn.result),module,id);
        for (int i=0; i<count; i++) emit(",%s v%d",ctype_name(locals[i].v.type),locals[i].v.id);
        emit("){\n");
        load_captures(&scope,false);
        if (fputs(expression_body,output) == EOF) { perror("lambda"); exit(2); }
        free(expression_body);
        if (scope.size) {
            emit("void drop%d_%d(String *env){\n",module,id);
            load_captures(&scope,true);
            emit("}\n");
        }
        if (fclose(output)) { perror("lambda"); exit(2); }
        if (lambda_count == lambda_capacity)
            lambda_bodies = grow(lambda_bodies,&lambda_capacity,sizeof *lambda_bodies);
        lambda_bodies[lambda_count++] = body;
        output = saved;
    }
    while (count) {
        Local *p = pop_local();
        if (!p->read && *p->name != '_') diagnostic(14,p->v.at,none,"unused lambda parameter");
    }
    release_index(&local_names);
    resize(locals,local_capacity,0,sizeof *locals);
    locals = outer;
    count = outer_count;
    local_capacity = outer_capacity;
    local_names = outer_names;
    current = parent;
    captures = scope.parent;
    emit("%s lambda%d_%d(String *",ctype_name(fn.result),module,id);
    for (int i=0; i<expected->arity; i++) emit(",%s",ctype_name(expected->params[i].type));
    emit(");\n%s v%d = {.call=lambda%d_%d};\n",ctype_name(t),id,module,id);

    Value closure = {.type=t,.id=id,.at=expression(start)};
    if (scope.size) {
        emit("void drop%d_%d(String *); v%d.drop=drop%d_%d;\n",module,id,id,module,id);
        for (int i=0; i<scope.size; i++) ownership(scope.values[i],true);
        emit("v%d.env=build_string(((Part[]){",id);
        for (int i=0; i<scope.size; i++)
            emit("{(const char *)&v%d,sizeof v%d},",scope.values[i].id,scope.values[i].id);
        emit("}),%d,%d,%d,%zu,%zu);\n",scope.size,closure.at.line,closure.at.column,closure.at.start,closure.at.end);
        temporary(closure);
    }
    resize(scope.values,scope.capacity,0,sizeof *scope.values);
    return closure;
}

static Value callback_argument(Type t, CallbackResult mode) {
    if (current) current->nested = true;
    spaces();
    char *start = cur, key[64];
    bool marked = take("DO IT");
    if (take("(")) return lambda_argument(t,start,marked,mode);
    if (marked || !isalpha((unsigned char)*cur)) fail(10,"expected a callback name or typed lambda");
    name(key);
    Span use = expression(start);
    Function *expected = &callbacks[t-CALLBACK];
    Local *local = find(key);
    if (!local) local = capture(captures,key,use);
    spaces();
    if (!local && *cur == '(') {
        cur = start;
        return expected_expr(1,t);
    }
    if (local && local->v.type < CALLBACK)
        diagnostic(10,use,local->v.at,"expected a function");
    Function *actual = local ? &callbacks[local->v.type-CALLBACK] : lookup(key);
    if (!actual) diagnostic(19,use,none,"unknown callback");
    binding_site(use,local ? local->v.at : actual->decl,false);
    if (actual->arity != expected->arity)
        diagnostic(21,use,expected->decl,"callback arity mismatch");
    for (int i=0; i<actual->arity; i++)
        if (actual->params[i].type != expected->params[i].type)
            diagnostic(10,use,expected->decl,"callback input mismatch");
    Function *last = actual;
    bool effect = actual->effect;
    bool composed = take("=>");
    if (composed) {
        if (local) diagnostic(10,use,local->v.at,"composition requires named functions");
        stage(actual,temp+1);
        do {
            spaces();
            start = cur;
            if (!isalpha((unsigned char)*cur)) fail(10,"expected a named composition stage");
            name(key);
            use = expression(start);
            if (find(key)) diagnostic(10,use,none,"composition requires named functions");
            Function *next = lookup(key);
            if (!next) diagnostic(19,use,none,"unknown callback");
            binding_site(use,next->decl,false);
            if (next->arity != 1) diagnostic(21,use,next->decl,"expected a unary composition stage");
            if (last->result_count || last->result < INT || last->result >= VOID || last->result != next->params[0].type)
                diagnostic(10,use,last->decl,"composition requires a matching scalar result");
            stage(next,0);
            effect |= next->effect;
            last = next;
        } while (take("=>"));
    }
    check_callback_effect(use,effect,expected);
    if (infer_result(mode,last->result)) {
        t = unary_shape[expected->params[0].type][last->result];
        expected = &callbacks[t-CALLBACK];
    }
    if (last->result_count || last->result != expected->result)
        diagnostic(10,use,expected->decl,"callback result mismatch");
    if (composed) {
        composition_signature(module,++temp,actual,last->result);
        emit(";\n%s v%d = {.plain=compose%d_%d};\n",ctype_name(t),temp,module,temp);
        return (Value){.type=t,.id=temp,.at=use};
    }
    if (local) {
        local->read = true;
        return (Value){.type=t,.id=local->v.id,.at=use};
    }
    emit("%s v%d = {.plain=fn%d};\n",ctype_name(t),++temp,actual->id);
    return (Value){.type=t,.id=temp,.at=use};
}

static void dummy_return(void) {
    if (!current) emit("goto finish;\n");
    else if (current->result_count) emit("return (Results%d){0};\n",current->id);
    else if (current->result == VOID) emit("return;\n");
    else emit("return (%s){0};\n",ctype_name(current->result));
}

// Propagate an explicit exit through ordinary C returns. Only the entry
// consumes its status. The dummy result is never observed by Arnie code.
static void exit_frame(void) {
    if (!output) return;
    if (captures) {
        // Lambda parameters and captures are borrowed from the caller.
        drop_temporaries(captures->owner_base);
    } else unwind();
    if (native_profile && current && !captures) emit("activeProfile=callerProfile;\n");
    dummy_return();
}

static void propagate_exit(void) {
    if ((!has_exit && !has_listener) || !output) return;
    emit("if(ARNIE_EXITING){\n");
    int saved = owner_count;
    exit_frame();
    owner_count = saved; // Keep the normal path intact.
    emit("}\n");
}

// On a live callback path use the same owners as a normal early return.
static void handler_trap(void) {
    if (!has_listener || !output) return;
    emit("if(handlerTrap()){\n");
    int saved = owner_count;
    exit_frame();
    owner_count = saved;
    emit("}\n");
}

static Value logging_call(Span use) {
    int args[5], keys[32], n = 0;
    Value fields[32];
    for (int i=0; i<logger.arity; i++) {
        if ((i && !take(",")) || take(")")) diagnostic(21,use,none,"ioLog needs five arguments before fields");
        Type t = logger.params[i].type;
        Value arg = t >= CALLBACK ? callback_argument(t,FIXED_RESULT) : read_value(expr(1));
        expect(arg,t);
        args[i] = arg.id;
    }
    while (take(",")) {
        if (n == 32) diagnostic(21,use,none,"ioLog supports at most 32 fields");
        Value key = read_value(expr(1));
        expect(key,STR);
        if (!take(",")) diagnostic(21,use,none,"missing log field value");
        Value v = read_value(expr(1));
        if (v.type != INT && v.type != BOOL && v.type != STR && v.type != FLOAT)
            diagnostic(10,v.at,none,"expected int, bool, string or float log field");
        keys[n] = key.id;
        fields[n++] = v;
    }
    if (!take(")")) fail(5,"expected ')' after arguments");
    emit("OptIoError v%d = ioLog(v%d,v%d,v%d,v%d,v%d,%d,",++temp,
         args[0],args[1],args[2],args[3],args[4],n);
    if (!n) emit("NULL");
    else {
        emit("(LogField[]){");
        for (int i=0; i<n; i++) {
            Type t = fields[i].type;
            emit("{v%d,'%c',.%s=v%d},",keys[i],t == STR ? 's' : t == BOOL ? 'b' : t == INT ? 'i' : 'f',
                 t == STR ? "text" : t == FLOAT ? "real" : "integer",fields[i].id);
        }
        emit("}");
    }
    emit(");\n");
    propagate_exit();
    return (Value){.type=logger.result,.id=temp,.at=use};
}

static int *call_arguments(Function *f, Span use, Value receiver) {
    int *args = resize(NULL,0,f->arity,sizeof(int)), n = 0;
    if (f->contract) args[n++] = receiver.id;
    if (!take(")")) {
        do {
            if (n == f->arity) diagnostic(21,use,f->decl,"too many arguments");
            // A final bare handler can occupy a missing scalar slot. Diagnose
            // the short call before resolving that name as a scalar local.
            if (f->id == -1 && n+1 < f->arity && f->params[f->arity-1].type >= CALLBACK) {
                spaces();
                const char *end = cur;
                while (word(*end)) ++end;
                if (end > cur && end[strspn(end," ")] == ')')
                    diagnostic(21,use,f->decl,"too few arguments");
            }
            Type t = f->params[n].type;
            Value arg = t >= CALLBACK ? callback_argument(t,FIXED_RESULT) : contextual(expected_expr(1,t),t);
            if (arg.type != f->params[n].type)
                mismatch(10,arg,f->params[n].type,f->params[n].decl,"argument type does not match parameter");
            args[n++] = arg.id;
        } while (take(","));
        if (!take(")")) fail(5,"expected ')' after arguments");
    }
    if (n != f->arity) diagnostic(21,use,f->decl,"too few arguments");
    return args;
}

static Value invoke(Function *f, const char *s, char *start, bool statement, int targets, Value receiver) {
    if (current) current->nested = true;
    int col = (int)(start-line)+1;
    Span use = span(start,strlen(s));
    if (!f) diagnostic(19,use,none,"unknown function");
    if (f == &scalar_reader || f == &varint_reader) use = builtin_name(start);
    if (targets && f->id == -1 && !f->result_count && f->result != VOID)
        single_result(use,false);
    if (receiver.type < CALLBACK) binding_site(use,f->decl,true);
    bool forwarding = start == tail_start && f->result_count && current->result_count;
    if (forwarding) {
        targets = current->result_count;
        if (targets != f->result_count)
            diagnostic(21,use,f->decl,"forwarded result count does not match function signature");
    }
    if (targets != f->result_count || (statement && f->result_count))
        report(statement ? 20 : 21,use,f->decl,"bind exactly one target per result",
               NULL,NULL,"Add a name or _ for each result.");
    if (f->effect) require_effect(col);
    // Only direct host opens create handles in this frame. Multi-result
    // calls can be bound or forwarded, never used as a scalar lambda body.
    if (f->opens_handle && output && output == stream_body) stream_owner = true;
    // Every declared effectful callee is independently checked for E023.
    // Lambdas have no call graph slot and never contribute edges to their parent.
    if (current && f->effect && (current->id < 0 || f->id < 0 || receiver.type >= CALLBACK || interface_type(receiver.type))) current->uses_io = true;
    else if (current && f->effect) {
        if (f->caller_count == f->caller_capacity)
            f->callers = grow(f->callers,&f->caller_capacity,sizeof *f->callers);
        f->callers[f->caller_count++] = current->id;
    }
    if (statement && f->result != VOID)
        diagnostic(20,use,f->decl,"unused result. Bind it or discard it with STAY HERE _ =");
    if (!statement && f->result == VOID)
        diagnostic(20,use,f->decl,"void call cannot be used as a value");
    if (f == &logger) return logging_call(use);
    int *args = call_arguments(f,use,receiver), n = f->arity;
    if (f == current && start == tail_start && closes_return()) {
        // Snapshot every argument before overwriting any parameter, including swaps.
        int first = temp+1;
        for (int i=0; i<n; i++)
            emit("%s v%d = v%d;\n",ctype_name(f->params[i].type),++temp,args[i]);
        for (int i=0; i<n; i++) {
            Local *p = &locals[i];
            // Only borrowed lists exclude transfers. A record may alias the
            // transferred first argument and needs a snapshot even if unchanged.
            if (p->borrowed && p->v.type >= LIST && args[i] == p->v.id)
                p->scope_borrow = true;
            else ownership((Value){.type=f->params[i].type,.id=first+i},true);
        }
        unwind();
        for (int i=0; i<n; i++) {
            Local *p = &locals[i];
            if (p->borrowed && !p->scope_borrow) emit("owns%d = 1;\n",p->v.id);
            p->scope_borrow = false;
            emit("v%d = v%d;\n",p->v.id,first+i);
        }
        emit("goto restart;\n");
        resize(args,n,0,sizeof(int));
        tail_call = f;
        return (Value){.type=f->result};
    }
    if (forwarding) {
        if (!closes_return()) diagnostic(21,use,f->decl,"expected a direct multi-result call");
        for (int i=0; i<targets; i++)
            if (f->results[i] != current->results[i])
                mismatch(22,(Value){.type=f->results[i],.at=use},current->results[i],current->decl,
                         "forwarded result type does not match function signature");
        tail_call = f;
    }
    Value v = {.type=f->result,.local_handle=vetting && forwarding && f->opens_handle};
    // Stream writers suppress SIGPIPE at open. Fragment drains guard themselves.
    bool writes = f->id < 0 && (!strcmp(f->name,"ioWrite") ||
        !strcmp(f->name,"ioStdout") || !strcmp(f->name,"ioStderr"));
    bool trace_io = execution_trace && f->effect && f->id < 0 && !strncmp(f->name,"io",2);
    if (trace_io) emit("traceRecord(\"%s\",currentTask,0);\n",f->name);
    if (writes) emit("#ifdef SIGPIPE\nvoid (*handler%d)(int) = signal(SIGPIPE,SIG_IGN);\n#endif\n",temp+1);
    if (!statement) {
        v.id = ++temp;
        if (vetting && f->id == -1 && !strcmp(f->name,"ioClose")) vet_close = v.id;
        if (targets && f->id < 0) {
            const char *result = f == &scalar_reader ? "ScalarRead" :
                                 f == &varint_reader ? "Varint" :
                                 (f == &scoped_stream || f == &temp_file || f == &temp_dir) ? "IoScope" :
                                 !strncmp(s,"ioNative",8) ? "IoNative" :
                                 !strcmp(s,"ioHttpsRequest") ? "IoResponse" :
                                 !strcmp(s,"ioJsonRead") ? "IoJson" :
                                 !strcmp(s,"ioMatch") ? "IoMatch" :
                                 !strcmp(s,"ioLookupEnv") ? "IoLookup" :
                                 !strcmp(s,"ioOptions") ? "IoOptions" :
                                 (!strcmp(s,"ioReadLine") || !strcmp(s,"ioReadExact")) ? "IoLine" :
                                 !strncmp(s,"ioRun",5) ? "IoCapture" :
                                 targets == 4 && v.type == LIST+STR ? "IoEntries" :
                                 v.type == LIST+STR ? "IoNames" : (!strcmp(s,"ioSize") || !strcmp(s,"ioWalk")) ?
                                 "IoMetadata" : v.type == INT ? "IoHandle" :
                                 v.type == FLOAT ? "IoReal" : "IoResult";
            emit("%s v%d = ",result,v.id);
        }
        else if (targets) emit("Results%d v%d = ",f->id,v.id);
        else emit("%s v%d = ",ctype_name(v.type),v.id);
    }
    if (!f->contract && receiver.id) emit("invoke%s(v%d",ctype_name(receiver.type),receiver.id);
    else if (has_fragments && f->id < 0 && !strcmp(f->name,"ioStdout")) emit("ioOrderedStdout(");
    else if (f->id < 0) emit("%s(",f->name);
    else emit("fn%d(",f->id);
    for (int i=0; i<n; ++i) emit("%sv%d",i || receiver.type >= CALLBACK ? "," : "",args[i]);
    if (transferable(f)) {
        // Argument expressions have finished. Only a complete assignment
        // makes the destination dead until the result is installed.
        if (start == assignment_rhs && args[0] == assignment_id && !more())
            emit(",&v%d",assignment_id);
        else emit(",NULL");
    }
    emit(");\n");
    if (writes) emit("#ifdef SIGPIPE\nif(!v%d.present && handler%d!=SIG_ERR) signal(SIGPIPE,handler%d);\n#endif\n",v.id,v.id,v.id);
    if (trace_io) emit("traceRecord(\"return\",currentTask,0);\n");
    resize(args,n,0,sizeof(int));
    if (has_listener || (has_exit && f->effect)) {
        bool callback = f->id >= 0 || receiver.type >= CALLBACK;
        for (int i=0; !callback && i<f->arity; i++) callback = f->params[i].type >= CALLBACK;
        if (callback) propagate_exit();
    }
    if (!targets) temporary(v);
    return v;
}

static Value module_call(char *alias, char *start, bool statement, int targets, Function **resolved) {
    Import *edge = imported(module,alias);
    if (!take(".")) fail(3,"expected qualified name");
    char key[64];
    spaces();
    char *member = cur;
    name(key);
    Constant *c = constant_in(edge->target,key);
    if (c && !targets) {
        edge->used = true;
        return read_constant(c,expression(member),statement);
    }
    Function *f = lookup_in(edge->target,key);
    if (!f) fail(19,"unknown module function");
    if (!f->public) fail(7,"private function");
    if (!take("(")) fail(5,"expected call");
    if (resolved) *resolved = f;
    edge->used = true;
    return invoke(f,alias,start,statement,targets,(Value){0});
}

static Value call(const char *s, char *start, bool statement, int targets) {
    Local *l = callback_count ? find(s) : NULL;
    if (!l) l = capture(captures,s,span(start,strlen(s)));
    if (l && l->v.type >= CALLBACK) {
        l->read = true;
        binding_site(span(start,strlen(s)),l->v.at,false);
        return invoke(&callbacks[l->v.type-CALLBACK],s,start,statement,targets,l->v);
    }
    return invoke(callable(s),s,start,statement,targets,(Value){0});
}

static Value method_call(Type contract, Value receiver, char *start, char *s, bool statement) {
    Function *f = method(contract,receiver.type,s);
    if (!f) fail(24,"methods require an explicit implementation");
    return invoke(f,s,start,statement,0,receiver);
}

static Value qualified(Type contract, bool statement) {
    if (!take(".")) fail(24,"expected interface method");
    spaces();
    char *start = cur, s[64];
    name(s);
    if (!take("(")) fail(5,"expected receiver");
    Value receiver = read_value(expr(1));
    if (!take(",")) {
        if (*cur != ')') fail(5,"expected comma or ')'");
    } else if (!more() || *cur == ')') fail(5,"expected argument");
    return method_call(contract,receiver,start,s,statement);
}

static void finish_return(void) {
    unwind();
    if (native_profile) emit("activeProfile=callerProfile;\n");
}

static void return_statement(void) {
    Span keyword = expression(cur-strlen("TAKE IT BACK"));
    if (!current) report(22,keyword,none,"TAKE IT BACK requires a function",
                         NULL,NULL,"Move TAKE IT BACK inside a function.");
    if (current->result == VOID) {
        if (more()) report(22,keyword,current->decl,"void function requires bare TAKE IT BACK",
                           NULL,NULL,"Remove the return value.");
        finish_return();
        emit("return;\n");
        return;
    }
    if (!more()) report(22,keyword,current->decl,"expected a return value",
                        type_name(current->result),"void","Return a value of the declared type.");
    tail_start = cur;
    while (*tail_start == '(' || *tail_start == ' ') tail_start++;
    tail_call = NULL;
    if (current->result_count) emit("Results%d result%d;\n",current->id,++temp);
    int result = temp;
    int n = current->result_count ? current->result_count : 1;
    // A later result expression can exit before the tuple is returned.
    Value *pending = NULL;
    for (int i=0; i<n; i++) {
        if ((i && !take(",")) || !more()) fail(22,"too few return values");
        Type t = current->result_count ? current->results[i] : current->result;
        Value v = t >= CALLBACK ? callback_argument(t,FIXED_RESULT) : expected_expr(1,t);
        tail_start = NULL;
        if (tail_call == current) return;
        if (!tail_call) v = contextual(v,t);
        if (v.type != t) mismatch(22,v,t,current->decl,"return type does not match function signature");
        if (v.local_handle)
            advise(v.at,"V004: locally opened handle may be closed on return, keep it in the opening function");
        if (tail_call) {
            // The callee already owns one reference per field. Transfer each
            // into our distinct result struct without retaining it again.
            for (int j=0; j<n; j++) emit("result%d.r%d = v%d.r%d;\n",result,j,v.id,j);
            finish_return();
            break;
        }
        if (t < 0 && v.fact && locals[v.fact-1].error_origin && i == n-1)
            locals[v.fact-1].flow = CHECKED;
        if (!i && (has_exit || has_listener) && output && n>1) pending = resize(NULL,0,n,sizeof *pending);
        if (pending) pending[i] = v;
        else ownership(v,true);
        if (i == n-1) {
            if (pending) {
                for (int j=0; j<n; j++) ownership(pending[j],true);
                resize(pending,n,0,sizeof *pending);
            }
            finish_return();
        }
        if (current->result_count) emit("result%d.r%d = v%d;\n",result,i,v.id);
        else if (current->memo_candidate) emit("answer = v%d; goto complete;\n",v.id);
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
