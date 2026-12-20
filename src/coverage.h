// Only source function suites contribute points. Test and entry suites have
// no current function, and benchmark emission is disabled in test mode.
static bool coverage;
static FILE *coverage_file;
typedef enum { STATEMENT, TRUE_EDGE, FALSE_EDGE, ARM } PointKind;
typedef struct {
    Span at;
    const char *function;
    PointKind kind;
    bool hit;
} Point;
static Point *points;
static int point_count, point_capacity;

static int add_point(Span at, PointKind kind) {
    if (point_count == point_capacity)
        points = grow(points,&point_capacity,sizeof *points);
    const char *name = current->contract ? current->method : current->name;
    points[point_count] = (Point){at,name,kind,false};
    return point_count++;
}

static void cover_point(Span at, PointKind kind) {
    if (coverage && output && current) emit("covHits[%d]=1;\n",add_point(at,kind));
}

// Keep both outcomes adjacent and evaluate the condition once.
static int cover_pair(Span at) {
    int id = add_point(at,TRUE_EDGE);
    add_point(at,FALSE_EDGE);
    return id;
}

static void report_coverage(void) {
    int statements = 0, hits = 0, branches = 0;
    static const char *names[] = {"statement","true","false","arm"};
    fputs(",\"coverage\":{\"version\":1,\"points\":[",stdout);
    for (int i=0; i<point_count; i++) {
        Point p = points[i];
        if (p.kind == STATEMENT) {
            statements++;
            hits += p.hit;
        } else branches += p.hit;
        if (i) putchar(',');
        fputs("{\"file\":",stdout);
        quoted(stdout,filename(p.at.line));
        fputs(",\"function\":",stdout);
        quoted(stdout,p.function);
        printf(",\"line\":%d,\"column\":%d,\"start\":%zu,\"end\":%zu,"
               "\"kind\":\"%s\",\"hit\":%s}",local_line(p.at.line),p.at.column,
               p.at.start,p.at.end,names[p.kind],p.hit ? "true" : "false");
    }
    printf("],\"statements\":{\"covered\":%d,\"total\":%d},"
           "\"branches\":{\"covered\":%d,\"total\":%d}}",
           hits,statements,branches,point_count-statements);
}
