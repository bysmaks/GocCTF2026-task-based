#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
KEY="${ROOT}/vm/runtime/keys/id_ed25519"
SSH_PORT=${SSH_PORT:-2222}

for _ in $(seq 1 120); do
  if ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=2 -i "${KEY}" -p "${SSH_PORT}" ctf@127.0.0.1 true 2>/dev/null; then
    exit 0
  fi
  sleep 5
done

echo "Timed out waiting for SSH" >&2
exit 1
