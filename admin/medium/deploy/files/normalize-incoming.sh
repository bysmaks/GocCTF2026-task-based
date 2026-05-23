#!/bin/bash
set -euo pipefail

while true; do
    find /opt/reports/incoming -maxdepth 1 -type f -name '*.md' ! -perm -004 -exec chmod 0644 {} + 2>/dev/null || true
    sleep 1
done
