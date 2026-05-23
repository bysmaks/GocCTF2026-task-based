#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="${root_dir}/public/promogen.zip"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

mkdir -p "${tmp}/promogen/src"
rsync -a "${root_dir}/src/promogen/" "${tmp}/promogen/src/promogen/"
rsync -a "${root_dir}/src/common/" "${tmp}/promogen/src/common/"
rsync -a "${root_dir}/deploy/" "${tmp}/promogen/deploy/"

python3 "${root_dir}/../scripts/sanitize_flags.py" "${tmp}/promogen"

mkdir -p "${root_dir}/public"
rm -f "${out}"
(cd "${tmp}" && zip -qr "${out}" "promogen")

echo "${out}"
