// The Darwin spawn extension closes descriptors outside the file actions.
#define _DARWIN_C_SOURCE 1
#include <spawn.h>
#include <crt_externs.h>
#include <poll.h>
#include <signal.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/wait.h>
#include <unistd.h>

typedef struct { int64_t r0; String *r1; int r2; OptIoError r3; } IoCapture;

static int ioSpawn(pid_t *pid, int in, int out, char **args, char **env) {
    posix_spawnattr_t attr;
    posix_spawn_file_actions_t actions;
    if (posix_spawnattr_init(&attr)) return 1;
    int failed = posix_spawn_file_actions_init(&actions);
    if (!failed) {
        failed = posix_spawnattr_setflags(&attr,POSIX_SPAWN_CLOEXEC_DEFAULT) ||
                 (in < 0 ? posix_spawn_file_actions_addopen(&actions,0,"/dev/null",O_RDONLY,0)
                         : posix_spawn_file_actions_adddup2(&actions,in,0)) ||
                 posix_spawn_file_actions_adddup2(&actions,out,1) ||
                 posix_spawn_file_actions_adddup2(&actions,out,2) ||
                 posix_spawn(pid,args[0],&actions,&attr,args,env);
        posix_spawn_file_actions_destroy(&actions);
    }
    posix_spawnattr_destroy(&attr);
    return failed;
}

// Borrow the parent's strings without changing its environment. Drop every
// overridden occurrence, including when the new value is empty.
static char **ioInheritedEnvironment(char **overrides) {
    size_t count = 0;
    while (overrides[count]) ++count;
    char **parent = *_NSGetEnviron();
    size_t n = 0;
    while (parent[n]) ++n;
    char **merged = calloc(count+n+1,sizeof *merged);
    if (!merged) abort();
    memcpy(merged,overrides,count*sizeof *merged);
    size_t used = count;
    for (size_t i=0; i<n; ++i) {
        const char *eq = strchr(parent[i],'=');
        size_t j = 0;
        if (eq) {
            size_t length = (size_t)(eq-parent[i])+1;
            while (j<count && strncmp(parent[i],overrides[j],length)) ++j;
            if (j<count) continue;
        }
        merged[used++] = parent[i];
    }
    return merged;
}

static IoCapture ioCapture(char **args, char **env, String *input, size_t limit, int64_t ms, int inherit) {
    IoCapture error = {0,&ioEmpty,0,ioOpenError};
#ifdef ARNIE_TIMED_CAPTURE
    int64_t end = 0;
    if (ms >= 0) {
        if (!ms) return (IoCapture){0,&ioEmpty,0,ioTimeoutError};
        OptInt now = clock_ms(CLOCK_MONOTONIC);
        if (!now.present || __builtin_add_overflow(now.value,ms,&end))
            return (IoCapture){0,&ioEmpty,0,ioReadError};
    }
#endif
    char **merged = inherit ? ioInheritedEnvironment(env) : NULL;
#ifdef ARNIE_TIMED_CAPTURE
    if (inherit && ms >= 0) {
        OptInt now = clock_ms(CLOCK_MONOTONIC);
        if (!now.present || now.value >= end) {
            free(merged);
            return (IoCapture){0,&ioEmpty,0,now.present ? ioTimeoutError : ioReadError};
        }
    }
#endif
    int fd[2];
    if (pipe(fd)) {
        free(merged);
        return error;
    }
    int in[2] = {-1,-1};
    pid_t pid;
    // Only the parent's ends are nonblocking. Suppress SIGPIPE on this writer alone.
    int failed = ((input || ms >= 0) && fcntl(fd[0],F_SETFL,O_NONBLOCK)<0) ||
                 (input && (pipe(in) || fcntl(in[1],F_SETFL,O_NONBLOCK)<0 ||
                            fcntl(in[1],F_SETNOSIGPIPE,1)<0)) ||
                 ioSpawn(&pid,in[0],fd[1],args,merged ? merged : env);
    free(merged);
    close(fd[1]);
    if (in[0] >= 0) close(in[0]);
    if (failed) {
        close(fd[0]);
        if (in[1] >= 0) close(in[1]);
        return error;
    }
    int writer = in[1];
    size_t sent = 0;
    // Drain even after truncation so a child can finish with its own status.
    char buffer[65536], block[8192];
    size_t used = 0;
    int cut = 0, status = 0, eof = 0, reaped = 0;
    error.r3 = ioReadError;
    for (;;) {
        if (writer >= 0 && sent == input->length) {
            close(writer);
            writer = -1;
        }
        int left = -1;
#ifdef ARNIE_TIMED_CAPTURE
        if (ms >= 0) {
            OptInt now = clock_ms(CLOCK_MONOTONIC);
            if (!now.present) break;
            if (now.value >= end) {
                error.r3 = ioTimeoutError;
                break;
            }
            left = (int)(end-now.value);
        }
#endif
        if (eof && writer < 0) {
            if (ms < 0) break;
            pid_t done = waitpid(pid,&status,WNOHANG);
            if (done == pid) { reaped = 1; break; }
            if (done < 0) {
                if (errno == EINTR) continue;
                close(fd[0]);
                return error;
            }
            // Neither pipe can wake us for child exit.
            if (left > 2) left = 2;
        }
        if (input || ms >= 0) {
            struct pollfd ends[] = {{eof ? -1 : fd[0],POLLIN,0},{writer,POLLOUT,0}};
            int ready = poll(ends,2,left);
            if (ready < 0 && errno != EINTR) break;
            if (ready <= 0) continue;
            // Give each direction one turn before checking the clock again.
            if (ends[1].revents) {
                size_t count = input->length-sent;
                if (count > sizeof block) count = sizeof block;
                ssize_t n = write(writer,input->bytes+sent,count);
                if (n > 0) sent += (size_t)n;
                else if (n < 0 && errno == EPIPE) {
                    close(writer);
                    writer = -1;
                } else if (!n || (errno != EINTR && errno != EAGAIN)) {
                    error.r3 = ioWriteError;
                    break;
                }
            }
            if (!ends[0].revents) continue;
        }
        ssize_t n = read(fd[0],block,sizeof block);
        if (n < 0 && (errno == EINTR || ((input || ms >= 0) && errno == EAGAIN))) continue;
        if (n < 0) break;
        if (!n) {
            eof = 1;
            continue;
        }
        size_t keep = (size_t)n;
        if (keep > limit-used) {
            cut = 1;
            keep = limit-used;
        }
        memcpy(buffer+used,block,keep);
        used += keep;
    }
    close(fd[0]);
    int failed_io = ms >= 0 || !eof || writer >= 0;
    if (writer >= 0) close(writer);
    if (!reaped) {
        if (failed_io) kill(pid,SIGKILL);
        while (waitpid(pid,&status,0)<0) {
            if (errno != EINTR) return (IoCapture){0,&ioEmpty,0,ioReadError};
        }
        if (failed_io) return error;
    }
    if (!WIFEXITED(status) && !WIFSIGNALED(status))
        return (IoCapture){0,&ioEmpty,0,ioReadError};
    int code = WIFEXITED(status) ? WEXITSTATUS(status) : 128+WTERMSIG(status);
    Part p = {buffer,used};
    return (IoCapture){code,build_string(&p,1,0,0,0,0),cut,{0}};
}

static IoCapture ioRunChecked(List command, List environment, String *input, int64_t limit, int64_t ms, int inherit) {
    IoCapture invalid = {0,&ioEmpty,0,ioArgumentError};
    if (input && input->length > 1048576) return invalid;
    if (!command.length || environment.length > 256 || limit < 0 || limit > 65536)
        return invalid;
    // Borrow each string only for this synchronous call. Respect visible prefixes.
    char *env[257] = {0};
    for (int64_t i=0; i<environment.length; ++i) {
        String *s = ((String **)environment.store->items)[i];
        const char *eq = memchr(s->bytes,'=',s->length);
        if (!eq || eq == s->bytes || memchr(s->bytes,0,s->length)) return invalid;
        for (int64_t j=0; j<i; ++j)
            if (!strncmp(env[j],s->bytes,(size_t)(eq-s->bytes)+1)) return invalid;
        env[i] = (char *)s->bytes;
    }
    char **args = calloc((size_t)command.length+1,sizeof *args);
    if (!args) abort();
    for (int64_t i=0; i<command.length; ++i) {
        String *s = ((String **)command.store->items)[i];
        if ((!i && !s->length) || memchr(s->bytes,0,s->length)) {
            free(args);
            if (!i) invalid.r3 = ioPathError;
            return invalid;
        }
        args[i] = (char *)s->bytes;
    }
    IoCapture result = ioCapture(args,env,input,(size_t)limit,ms,inherit);
    free(args);
    return result;
}

static IoCapture ioRun(List command, List environment, int64_t limit) {
    return ioRunChecked(command,environment,NULL,limit,-1,0);
}

static IoCapture ioRunInherit(List command, List overrides, int64_t limit) {
    return ioRunChecked(command,overrides,NULL,limit,-1,1);
}

static IoCapture ioRunInput(List command, List environment, String *input, int64_t limit) {
    return ioRunChecked(command,environment,input,limit,-1,0);
}

#ifdef ARNIE_TIMED_CAPTURE
static IoCapture ioRunTimedInherit(List command, List overrides, int64_t limit, int64_t ms) {
    if (ms < 0 || ms > INT32_MAX) return (IoCapture){0,&ioEmpty,0,ioArgumentError};
    return ioRunChecked(command,overrides,NULL,limit,ms,1);
}

static IoCapture ioRunTimedInput(List command, List environment, String *input, int64_t limit, int64_t ms) {
    if (ms < 0 || ms > INT32_MAX) return (IoCapture){0,&ioEmpty,0,ioArgumentError};
    return ioRunChecked(command,environment,input,limit,ms,0);
}

static IoCapture ioRunTimed(List command, List environment, int64_t limit, int64_t ms) {
    if (ms < 0 || ms > INT32_MAX) return (IoCapture){0,&ioEmpty,0,ioArgumentError};
    return ioRunChecked(command,environment,NULL,limit,ms,0);
}
#endif
