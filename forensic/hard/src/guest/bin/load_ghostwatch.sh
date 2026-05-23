#!/usr/bin/env bash
set -euo pipefail

PIN_ROOT=/sys/fs/bpf/ghostwatch
BUILD_ROOT=/opt/ghostwatch/build
BPF_OBJ="${BUILD_ROOT}/ghostwatch.bpf.o"

mountpoint -q /sys/fs/bpf || mount -t bpf bpf /sys/fs/bpf
rm -rf "${PIN_ROOT}" || true
rm -f /sys/fs/bpf/flag_chunks /sys/fs/bpf/armed /sys/fs/bpf/events || true
mkdir -p "${PIN_ROOT}"

bpftool prog loadall "${BPF_OBJ}" "${PIN_ROOT}" autoattach
