#include "vmlinux.h"

#include <bpf/bpf_core_read.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>

#include "flag_blob.h"

char LICENSE[] SEC("license") = "GPL";

struct ghostwatch_event {
    __u32 pid;
    __u32 tgid;
    __u32 event_type;
    char comm[16];
    char path[64];
};

enum ghostwatch_event_type {
    EVENT_EXEC = 1,
    EVENT_TRIGGER = 2,
};

struct {
    __uint(type, BPF_MAP_TYPE_RINGBUF);
    __uint(max_entries, 1 << 18);
} events SEC(".maps");

struct {
    __uint(type, BPF_MAP_TYPE_ARRAY);
    __uint(max_entries, GHOSTWATCH_CHUNK_COUNT);
    __type(key, __u32);
    __type(value, __u64);
    __uint(pinning, LIBBPF_PIN_BY_NAME);
} flag_chunks SEC(".maps");

struct {
    __uint(type, BPF_MAP_TYPE_ARRAY);
    __uint(max_entries, 1);
    __type(key, __u32);
    __type(value, __u32);
    __uint(pinning, LIBBPF_PIN_BY_NAME);
} armed SEC(".maps");

static __always_inline int has_target_comm(void)
{
    char comm[16];

    if (bpf_get_current_comm(comm, sizeof(comm)) < 0) {
        return 0;
    }

    return __builtin_memcmp(comm, "archive-worker", 15) == 0;
}

static __always_inline int copy_user_string(char *dst, __u32 size, const char *user_ptr)
{
    long copied;

    copied = bpf_probe_read_user_str(dst, size, user_ptr);
    if (copied < 0) {
        return 0;
    }

    return 1;
}

static __always_inline void emit_event(__u32 event_type, const char *path)
{
    struct ghostwatch_event *event;

    event = bpf_ringbuf_reserve(&events, sizeof(*event), 0);
    if (!event) {
        return;
    }

    event->pid = (__u32)bpf_get_current_pid_tgid();
    event->tgid = (__u32)(bpf_get_current_pid_tgid() >> 32);
    event->event_type = event_type;
    bpf_get_current_comm(event->comm, sizeof(event->comm));

    if (path) {
        __builtin_memcpy(event->path, path, sizeof(event->path));
    } else {
        event->path[0] = '\0';
    }

    bpf_ringbuf_submit(event, 0);
}

static __always_inline void reveal_flag(void)
{
    __u32 zero = 0;
    __u32 one = 1;
    __u32 *state = bpf_map_lookup_elem(&armed, &zero);

    if (state && *state == 1) {
        return;
    }

    GHOSTWATCH_UPDATE_FLAG_CHUNKS(flag_chunks);
    bpf_map_update_elem(&armed, &zero, &one, BPF_ANY);
}

SEC("tracepoint/syscalls/sys_enter_execve")
int handle_exec(struct trace_event_raw_sys_enter *ctx)
{
    const char *filename = (const char *)ctx->args[0];
    char path[64] = {};

    if (!has_target_comm()) {
        return 0;
    }

    if (!copy_user_string(path, sizeof(path), filename)) {
        return 0;
    }

    emit_event(EVENT_EXEC, path);
    return 0;
}

SEC("tracepoint/syscalls/sys_enter_openat")
int handle_openat(struct trace_event_raw_sys_enter *ctx)
{
    const char *filename = (const char *)ctx->args[1];
    char path[64] = {};

    if (!has_target_comm()) {
        return 0;
    }

    if (!copy_user_string(path, sizeof(path), filename)) {
        return 0;
    }

    if (__builtin_memcmp(path, GHOSTWATCH_TRIGGER_PATH, sizeof(GHOSTWATCH_TRIGGER_PATH)) == 0) {
        reveal_flag();
        emit_event(EVENT_TRIGGER, path);
    }

    return 0;
}
