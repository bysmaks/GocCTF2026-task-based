#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
ARCH=${ARCH:-arm64}
UBUNTU_RELEASE=${UBUNTU_RELEASE:-24.04}
IMAGE_DIR="${ROOT}/vm/images"

mkdir -p "${IMAGE_DIR}"

case "${ARCH}" in
  arm64|aarch64)
    FILE="ubuntu-${UBUNTU_RELEASE}-server-cloudimg-arm64.img"
    URL="https://cloud-images.ubuntu.com/releases/${UBUNTU_RELEASE}/release/${FILE}"
    ;;
  amd64|x86_64)
    FILE="ubuntu-${UBUNTU_RELEASE}-server-cloudimg-amd64.img"
    URL="https://cloud-images.ubuntu.com/releases/${UBUNTU_RELEASE}/release/${FILE}"
    ;;
  *)
    echo "Unsupported ARCH=${ARCH}" >&2
    exit 1
    ;;
esac

if [[ -f "${IMAGE_DIR}/${FILE}" ]]; then
  echo "${IMAGE_DIR}/${FILE}"
  exit 0
fi

curl -fL "${URL}" -o "${IMAGE_DIR}/${FILE}"
echo "${IMAGE_DIR}/${FILE}"
