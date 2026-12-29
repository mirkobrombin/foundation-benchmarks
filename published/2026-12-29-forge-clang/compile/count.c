/* count COMMAND...: runs a command and prints how many CPU instructions it had run in user mode, at every line that it writes to stderr
 * and at the end, where the most memory that it had, in KB, comes next. Linux on x86-64, and the processor must give its counters to programs (perf_event_paranoid of 2 or less, or 3 without a patch). */
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/ptrace.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <sys/user.h>
#include <sys/wait.h>
#include <unistd.h>

static int counter;

static unsigned long long counted(void) {
    unsigned long long now = 0;
    return read(counter, &now, sizeof now) == sizeof now ? now : 0;
}

int main(int count, char **words) {
    if (count < 2) return 2;
    struct perf_event_attr what;
    memset(&what, 0, sizeof what);
    what.size = sizeof what;
    what.type = PERF_TYPE_HARDWARE;
    what.config = PERF_COUNT_HW_INSTRUCTIONS;
    what.disabled = what.inherit = what.enable_on_exec = what.exclude_kernel = what.exclude_hv = 1;
    counter = syscall(SYS_perf_event_open, &what, 0, -1, -1, 0);
    if (counter < 0) { perror("perf_event_open"); return 2; }
    pid_t child = fork();
    if (!child) {
        ptrace(PTRACE_TRACEME, 0, 0, 0);
        execvp(words[1], words + 1);
        _exit(127);
    }
    int state, inside = 0, pass = 0;
    waitpid(child, &state, 0);
    ptrace(PTRACE_SETOPTIONS, child, 0, PTRACE_O_TRACESYSGOOD);
    for (;;) {
        ptrace(PTRACE_SYSCALL, child, 0, pass);
        pass = 0;
        if (waitpid(child, &state, 0) < 0 || WIFEXITED(state) || WIFSIGNALED(state)) break;
        if (WSTOPSIG(state) != (SIGTRAP | 0x80)) { pass = WSTOPSIG(state) == SIGTRAP ? 0 : WSTOPSIG(state); continue; }
        inside = !inside;
        struct user_regs_struct at;
        ptrace(PTRACE_GETREGS, child, 0, &at);
        if (!inside || at.orig_rax != SYS_write || at.rdi != 2) continue;
        char line[200];
        size_t size = at.rdx < sizeof line - 1 ? at.rdx : sizeof line - 1;
        struct iovec here = {line, size}, there = {(void *)at.rsi, size};
        ssize_t got = process_vm_readv(child, &here, 1, &there, 1, 0);
        line[got > 0 ? got : 0] = 0;
        line[strcspn(line, "\n")] = 0;
        printf("%llu %s\n", counted(), line);
    }
    struct rusage used;
    getrusage(RUSAGE_CHILDREN, &used);
    printf("%llu end %ld\n", counted(), used.ru_maxrss);
    return WIFEXITED(state) ? WEXITSTATUS(state) : 1;
}
