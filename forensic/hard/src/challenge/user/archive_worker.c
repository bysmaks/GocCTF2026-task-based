#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>

#include "flag_blob.h"

static volatile sig_atomic_t keep_running = 1;

static void handle_signal(int signo)
{
    (void)signo;
    keep_running = 0;
}

static void install_signal_handlers(void)
{
    struct sigaction sa;

    memset(&sa, 0, sizeof(sa));
    sa.sa_handler = handle_signal;
    sigaction(SIGINT, &sa, NULL);
    sigaction(SIGTERM, &sa, NULL);
}

static void sleep_for(unsigned int seconds)
{
    struct timespec req = {
        .tv_sec = seconds,
        .tv_nsec = 0,
    };

    while (nanosleep(&req, &req) == -1 && errno == EINTR) {
    }
}

int main(void)
{
    char *heap_key;

    install_signal_handlers();
    prctl(PR_SET_NAME, "archive-worker", 0, 0, 0);

    heap_key = strdup(GHOSTWATCH_KEY);
    if (!heap_key) {
        perror("strdup");
        return 1;
    }

    while (keep_running) {
        int fd = open(GHOSTWATCH_TRIGGER_PATH, O_RDONLY);

        if (fd >= 0) {
            char sink[32];
            (void)read(fd, sink, sizeof(sink));
            close(fd);
        }

        sleep_for(20);
    }

    explicit_bzero(heap_key, strlen(heap_key));
    free(heap_key);
    return 0;
}
