#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
RUNTIME="${ROOT}/vm/runtime"
IMAGE_DIR="${ROOT}/vm/images"
ARCH=${ARCH:-arm64}
MEMORY_MB=${MEMORY_MB:-4096}
CPUS=${CPUS:-4}
SSH_PORT=${SSH_PORT:-2222}

mkdir -p "${RUNTIME}"

case "${ARCH}" in
  arm64|aarch64)
    QEMU_BIN=${QEMU_BIN:-qemu-system-aarch64}
    BASE_IMG="${IMAGE_DIR}/ubuntu-24.04-server-cloudimg-arm64.img"
    DISK_IMG="${RUNTIME}/ghostwatch-arm64.qcow2"
    EDK2_FIRMWARE=${EDK2_FIRMWARE:-/opt/homebrew/Cellar/qemu/10.0.0/share/qemu/edk2-aarch64-code.fd}
    MACHINE_ARGS=(-machine virt,accel=hvf -cpu host -device virtio-net-device,netdev=net0 -device virtio-rng-device)
    BOOT_ARGS=(-bios "${EDK2_FIRMWARE}")
    DISK_ARGS=(
      -drive if=none,file="${DISK_IMG}",format=qcow2,id=osdisk
      -device virtio-blk-device,drive=osdisk
      -drive if=none,file="${RUNTIME}/seed.iso",format=raw,id=seed
      -device virtio-blk-device,drive=seed
    )
    ;;
  amd64|x86_64)
    QEMU_BIN=${QEMU_BIN:-qemu-system-x86_64}
    BASE_IMG="${IMAGE_DIR}/ubuntu-24.04-server-cloudimg-amd64.img"
    DISK_IMG="${RUNTIME}/ghostwatch-amd64.qcow2"
    MACHINE_ARGS=(-machine q35,accel=tcg -cpu max -device virtio-net-pci,netdev=net0 -device virtio-rng-pci)
    BOOT_ARGS=()
    DISK_ARGS=(
      -drive if=virtio,file="${DISK_IMG}",format=qcow2
      -drive if=virtio,file="${RUNTIME}/seed.iso",format=raw
    )
    ;;
  *)
    echo "Unsupported ARCH=${ARCH}" >&2
    exit 1
    ;;
esac

if [[ ! -f "${BASE_IMG}" ]]; then
  echo "Base image missing: ${BASE_IMG}" >&2
  exit 1
fi

if [[ "${ARCH}" == "arm64" || "${ARCH}" == "aarch64" ]]; then
  if [[ ! -f "${EDK2_FIRMWARE}" ]]; then
    echo "Firmware missing: ${EDK2_FIRMWARE}" >&2
    exit 1
  fi
fi

if [[ ! -f "${RUNTIME}/seed.iso" ]]; then
  echo "Seed ISO missing: ${RUNTIME}/seed.iso" >&2
  exit 1
fi

if [[ ! -f "${DISK_IMG}" ]]; then
  qemu-img create -f qcow2 -b "${BASE_IMG}" -F qcow2 "${DISK_IMG}" 20G >/dev/null
fi

"${QEMU_BIN}" \
  "${MACHINE_ARGS[@]}" \
  "${BOOT_ARGS[@]}" \
  -boot order=c \
  -smp "${CPUS}" \
  -m "${MEMORY_MB}" \
  "${DISK_ARGS[@]}" \
  -netdev user,id=net0,hostfwd=tcp::"${SSH_PORT}"-:22 \
  -nographic \
  -monitor unix:"${RUNTIME}/monitor.sock",server,nowait \
  -serial mon:stdio
