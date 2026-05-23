#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
KEY="${ROOT}/vm/runtime/keys/id_ed25519"
SSH_PORT=${SSH_PORT:-2222}
REMOTE_OUT=${REMOTE_OUT:-/tmp/ghostwatch.lime}
LOCAL_OUT=${LOCAL_OUT:-"${ROOT}/artifacts/ghostwatch.lime"}
LEMON_URL=${LEMON_URL:-https://github.com/eurecom-s3/lemon/releases/download/v1.2/lemon.core.aarch64}

mkdir -p "$(dirname "${LOCAL_OUT}")"

ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i "${KEY}" -p "${SSH_PORT}" ctf@127.0.0.1 \
  "curl -fsSL -o /tmp/lemon '${LEMON_URL}' && chmod +x /tmp/lemon && sudo /tmp/lemon -d '${REMOTE_OUT}'"

scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i "${KEY}" -P "${SSH_PORT}" \
  ctf@127.0.0.1:"${REMOTE_OUT}" "${LOCAL_OUT}"
