// gcc -Iqemu-e2k/include/ -I/usr/include/glib-2.0 -I/usr/lib/x86_64-linux-gnu/glib-2.0/include -shared -o filter.so filter.c

#define _GNU_SOURCE

#include <stdio.h>
#include <unistd.h>

#include <qemu/qemu-plugin.h>

QEMU_PLUGIN_EXPORT int qemu_plugin_version = QEMU_PLUGIN_VERSION;

#define E2K_NR_EXECVE 11
#define E2K_NR_EXECVEAT 388

static void filter_syscall_cb(qemu_plugin_id_t id, unsigned int vcpu_index,
                               int64_t num, uint64_t a1, uint64_t a2,
                               uint64_t a3, uint64_t a4, uint64_t a5,
                               uint64_t a6, uint64_t a7, uint64_t a8)
{
    if (num != E2K_NR_EXECVE && num != E2K_NR_EXECVEAT)
        return;
    dprintf(STDOUT_FILENO, "No one will leave without a close encounter with Elbrus.\n");
    _exit(0x69);
}

QEMU_PLUGIN_EXPORT int qemu_plugin_install(qemu_plugin_id_t id,
                                           const qemu_info_t *info,
                                           int argc, char **argv)
{
    qemu_plugin_register_vcpu_syscall_cb(id, filter_syscall_cb);
    return 0;
}
