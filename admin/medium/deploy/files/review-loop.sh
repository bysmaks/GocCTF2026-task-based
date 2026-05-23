#!/bin/bash
set -euo pipefail

sleep 15

while true; do
  /usr/local/bin/admin-review.sh >>/var/log/reviewbot/reviewbot.log 2>&1 || true
  sleep 45
done
