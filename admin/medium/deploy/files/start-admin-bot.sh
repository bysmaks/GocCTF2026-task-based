#!/bin/bash
set -euo pipefail

mkdir -p /var/log/reviewbot
touch /var/log/reviewbot/reviewbot.log
chown admin:admin /var/log/reviewbot /var/log/reviewbot/reviewbot.log

exec cron -f
