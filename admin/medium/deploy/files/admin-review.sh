#!/bin/bash
set -euo pipefail

export HOME=/home/admin
export TERM=xterm

reports_host="${REPORTS_HOST:-admin_medium_reports}"
ssh_key="${HOME}/.ssh/id_ed25519"

mapfile -t files < <(
    ssh -i "$ssh_key" \
        -o BatchMode=yes \
        -o StrictHostKeyChecking=no \
        -o UserKnownHostsFile=/dev/null \
        "admin@${reports_host}" \
        "find /opt/reports/incoming -maxdepth 1 -type f -name '*.md' -printf '%T@ %p\n' | sort -rn | cut -d' ' -f2-"
)

if [ "${#files[@]}" -eq 0 ]; then
    exit 0
fi

remote_cmd="/usr/local/bin/vim -u NONE -U NONE -N -i NONE -n --"

for remote_file in "${files[@]}"; do
    printf -v quoted_file ' %q' "$remote_file"
    remote_cmd+="$quoted_file"
done

status=0
timeout 12s ssh -tt -i "$ssh_key" \
    -o BatchMode=yes \
    -o StrictHostKeyChecking=no \
    -o UserKnownHostsFile=/dev/null \
    "admin@${reports_host}" \
    "export TERM=xterm; exec $remote_cmd" || status=$?

if [ "$status" -ne 0 ] && [ "$status" -ne 124 ]; then
    exit "$status"
fi
