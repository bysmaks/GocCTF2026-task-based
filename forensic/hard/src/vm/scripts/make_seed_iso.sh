#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
RUNTIME="${ROOT}/vm/runtime"
SEED_DIR="${RUNTIME}/seed"
KEY_DIR="${RUNTIME}/keys"
PUBKEY="${KEY_DIR}/id_ed25519.pub"
USER_DATA_TMPL="${ROOT}/vm/cloud-init/user-data.tmpl"

mkdir -p "${SEED_DIR}" "${KEY_DIR}"

if [[ ! -f "${KEY_DIR}/id_ed25519" ]]; then
  ssh-keygen -t ed25519 -N "" -f "${KEY_DIR}/id_ed25519" >/dev/null
fi

PUBKEY_VALUE=$(tr -d '\n' < "${PUBKEY}")
sed "s#__SSH_PUBKEY__#${PUBKEY_VALUE}#g" "${USER_DATA_TMPL}" > "${SEED_DIR}/user-data"
cp "${ROOT}/vm/cloud-init/meta-data" "${SEED_DIR}/meta-data"

rm -f "${RUNTIME}/seed.iso" "${RUNTIME}/seed.iso.cdr"
hdiutil makehybrid -quiet -o "${RUNTIME}/seed.iso" "${SEED_DIR}" -iso -joliet -default-volume-name cidata
if [[ -f "${RUNTIME}/seed.iso.cdr" ]]; then
  mv -f "${RUNTIME}/seed.iso.cdr" "${RUNTIME}/seed.iso"
fi
echo "${RUNTIME}/seed.iso"
