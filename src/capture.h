// The Darwin spawn extension closes descriptors outside the file actions.
#define _DARWIN_C_SOURCE 1
#include <spawn.h>
#include <poll.h>
#include <signal.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/wait.h>
#include <unistd.h>

typedef struct { int64_t r0; String *r1; int r2; OptIoError r3; } IoCapture;

static int ioSpawn(pid_t *pid, int out, char **args, char **env) {
    posix_spawnattr_t attr;
    posix_spawn_file_actions_t actions;
    if (posix_spawnattr_init(&attr)) return 1;
    int failed = posix_spawn_file_actions_init(&actions);
    if (!failed) {
        failed = posix_spawnattr_setflags(&attr,POSIX_SPAWN_CLOEXEC_DEFAULT) ||
                 posix_spawn_file_actions_addopen(&actions,0,"/dev/null",O_RDONLY,0) ||
                 posix_spawn_file_actions_adddup2(&actions,out,1) ||
                 posix_spawn_file_actions_adddup2(&actions,out,2) ||
                 posix_spawn(pid,args[0],&actions,&attr,args,env);
        posix_spawn_file_actions_destroy(&actions);
    }
    posix_spawnattr_destroy(&attr);
    return failed;
}

static IoCapture ioCapture(char **args, char **env, size_t limit, int64_t ms) {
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
    int fd[2];
    if (pipe(fd)) return error;
    if (ms >= 0 && fcntl(fd[0],F_SETFL,O_NONBLOCK)<0) {
        close(fd[0]);
        close(fd[1]);
        return error;
    }
    pid_t pid;
    int failed = ioSpawn(&pid,fd[1],args,env);
    close(fd[1]);
    if (failed) {
        close(fd[0]);
        return error;
    }

    // Drain even after truncation so a child can finish with its own status.
    char buffer[65536], block[8192];
    size_t used = 0;
    int cut = 0, status = 0, eof = 0, reaped = 0;
    error.r3 = ioReadError;
    for (;;) {
#ifdef ARNIE_TIMED_CAPTURE
        if (ms >= 0) {
            OptInt now = clock_ms(CLOCK_MONOTONIC);
            if (!now.present) break;
            if (now.value >= end) {
                error.r3 = ioTimeoutError;
                break;
            }
            int left = (int)(end-now.value);
            // After EOF no pipe event can wake us for child exit.
            if (eof) {
                pid_t done = waitpid(pid,&status,WNOHANG);
                if (done == pid) { reaped = 1; break; }
                if (done < 0) {
                    if (errno == EINTR) continue;
                    close(fd[0]);
                    return error;
                }
                if (left > 2) left = 2;
            }
            struct pollfd reader = {fd[0],POLLIN,0};
            int ready = poll(&reader,eof ? 0 : 1,left);
            if (ready < 0 && errno != EINTR) break;
            if (ready <= 0) continue;
        }
#endif
        ssize_t n = read(fd[0],block,sizeof block);
        if (n < 0 && (errno == EINTR || (ms >= 0 && errno == EAGAIN))) continue;
        if (n < 0) break;
        if (!n) {
            eof = 1;
            if (ms < 0) break;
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
    if (!reaped) {
        if (ms >= 0) kill(pid,SIGKILL);
        while (waitpid(pid,&status,0)<0) {
            if (errno != EINTR) return (IoCapture){0,&ioEmpty,0,ioReadError};
        }
        if (ms >= 0 || !eof) return error;
    }
    if (!WIFEXITED(status) && !WIFSIGNALED(status))
        return (IoCapture){0,&ioEmpty,0,ioReadError};
    int code = WIFEXITED(status) ? WEXITSTATUS(status) : 128+WTERMSIG(status);
    Part p = {buffer,used};
    return (IoCapture){code,build_string(&p,1,0,0,0,0),cut,{0}};
}

static IoCapture ioRunChecked(List command, List environment, int64_t limit, int64_t ms) {
    IoCapture invalid = {0,&ioEmpty,0,ioArgumentError};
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
    IoCapture result = ioCapture(args,env,(size_t)limit,ms);
    free(args);
    return result;
}

static IoCapture ioRun(List command, List environment, int64_t limit) {
    return ioRunChecked(command,environment,limit,-1);
}

#ifdef ARNIE_TIMED_CAPTURE
static IoCapture ioRunTimed(List command, List environment, int64_t limit, int64_t ms) {
    if (ms < 0 || ms > INT32_MAX) return (IoCapture){0,&ioEmpty,0,ioArgumentError};
    return ioRunChecked(command,environment,limit,ms);
}
#endif
