#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
KEY="${ROOT}/vm/runtime/keys/id_ed25519"
SSH_PORT=${SSH_PORT:-2222}

ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i "${KEY}" -p "${SSH_PORT}" ctf@127.0.0.1 'rm -rf /tmp/ghostwatch && mkdir -p /tmp/ghostwatch'
scp -r -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i "${KEY}" -P "${SSH_PORT}" \
  "${ROOT}/Makefile" \
  "${ROOT}/challenge" \
  "${ROOT}/guest" \
  "${ROOT}/scripts" \
  ctf@127.0.0.1:/tmp/ghostwatch
ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i "${KEY}" -p "${SSH_PORT}" ctf@127.0.0.1 sudo /tmp/ghostwatch/guest/bin/install_challenge.sh
