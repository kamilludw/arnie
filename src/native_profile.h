// Embedded only in profiled native builds. The handler must never take the
// allocation lock, allocate memory or call stdio.
#include <signal.h>
#include <stdatomic.h>
#include <sys/time.h>

typedef struct {
    const char *file, *name;
    int line;
    _Atomic unsigned long long samples;
    size_t allocations, live, peak;
} Profile;
_Static_assert(ATOMIC_POINTER_LOCK_FREE == 2 && ATOMIC_LLONG_LOCK_FREE == 2,
               "profiling needs lock-free samples");
static _Thread_local _Atomic(Profile *) activeProfile;

static void profileTick(int sig) {
    (void)sig;
    Profile *p = atomic_load_explicit(&activeProfile,memory_order_relaxed);
    if (p) atomic_fetch_add_explicit(&p->samples,1,memory_order_relaxed);
}

static void profileStart(Profile *entry) {
    activeProfile = entry;
    struct sigaction action = {.sa_handler=profileTick,.sa_flags=SA_RESTART};
    sigemptyset(&action.sa_mask);
    struct itimerval timer = {{0,1000},{0,1000}};
    if (sigaction(SIGPROF,&action,NULL) || setitimer(ITIMER_PROF,&timer,NULL)) {
        perror("profile timer");
        exit(2);
    }
}

static void profileEnd(Profile *rows, int count) {
    struct itimerval stop = {0};
    setitimer(ITIMER_PROF,&stop,NULL);
    activeProfile = NULL;
    fputs("{\"interval_us\":1000,\"functions\":[",stderr);
    for (int i=0; i<count; i++) {
        Profile *p = rows+i;
        fprintf(stderr,"%s{\"file\":\"",i ? "," : "");
        for (const unsigned char *s=(const unsigned char *)p->file; *s; s++) {
            if (*s < 32) fprintf(stderr,"\\u%04x",(unsigned)*s);
            else {
                if (*s == '"' || *s == '\\') fputc('\\',stderr);
                fputc(*s,stderr);
            }
        }
        fprintf(stderr,"\",\"function\":\"%s\",\"line\":%d,\"cpu_samples\":%llu,"
                "\"allocations\":%zu,\"peak_live_bytes\":%zu}",
                p->name,p->line,atomic_load(&p->samples),p->allocations,p->peak);
    }
    fputs("]}\n",stderr);
}

// A side table keeps layouts and foreign pointers intact. A returned value
// can outlive the call or be released by a different thread.
typedef struct Request Request;
struct Request {
    void *address;
    size_t bytes;
    Profile *owner;
    Request *next;
};
static Request *requests[4096];
static atomic_flag profileLock = ATOMIC_FLAG_INIT;

static Request **profileSlot(void *ptr) {
    Request **slot = &requests[((uintptr_t)ptr >> 4) % 4096];
    while (*slot && (*slot)->address != ptr) slot = &(*slot)->next;
    return slot;
}

static void profileRemove(Request **slot) {
    Request *old = *slot;
    if (!old) return;
    old->owner->live -= old->bytes;
    *slot = old->next;
    free(old);
}

static void profileAdd(void *ptr, size_t bytes) {
    Profile *p = activeProfile;
    if (!ptr || !p) return;
    Request *r = malloc(sizeof *r);
    if (!r) abort();
    Request **head = &requests[((uintptr_t)ptr >> 4) % 4096];
    *r = (Request){ptr,bytes,p,*head};
    *head = r;
    p->allocations++;
    p->live += bytes;
    if (p->live > p->peak) p->peak = p->live;
}

static void *profileNew(void *ptr, size_t bytes) {
    while (atomic_flag_test_and_set(&profileLock)) {}
    profileAdd(ptr,bytes);
    atomic_flag_clear(&profileLock);
    return ptr;
}

static void profileFree(void *ptr) {
    while (atomic_flag_test_and_set(&profileLock)) {}
    profileRemove(profileSlot(ptr));
    atomic_flag_clear(&profileLock);
    free(ptr);
}

static void *profileResize(void *ptr, size_t bytes) {
    while (atomic_flag_test_and_set(&profileLock)) {}
    Request **slot = profileSlot(ptr);
    void *result = realloc(ptr,bytes);
    if (result || !bytes) profileRemove(slot);
    profileAdd(result,bytes);
    atomic_flag_clear(&profileLock);
    return result;
}

static void *profileMalloc(size_t bytes) { return profileNew(malloc(bytes),bytes); }
static void *profileCalloc(size_t count, size_t width) {
    return profileNew(calloc(count,width),count*width);
}
#define malloc profileMalloc
#define calloc profileCalloc
#define realloc profileResize
#define free profileFree
