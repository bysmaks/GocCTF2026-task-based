#!/bin/bash
set -euo pipefail
chown admin:admin /flag.txt
chmod 400 /flag.txt

mkdir -p /run/sshd

/usr/local/bin/normalize-incoming.sh &

exec /usr/sbin/sshd -D -e
