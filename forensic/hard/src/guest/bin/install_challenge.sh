#!/usr/bin/env bash
set -euo pipefail

ROOT=/opt/ghostwatch

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  build-essential \
  clang \
  libbpf-dev \
  "linux-tools-$(uname -r)" \
  llvm \
  make

if [[ ! -x /usr/local/sbin/bpftool && -x "/usr/lib/linux-tools/$(uname -r)/bpftool" ]]; then
  ln -sf "/usr/lib/linux-tools/$(uname -r)/bpftool" /usr/local/sbin/bpftool
fi

mkdir -p "${ROOT}"
cp -a /tmp/ghostwatch/. "${ROOT}/"

cd "${ROOT}"
make all

install -m 0755 build/archive-worker /usr/local/bin/archive-worker
install -m 0755 guest/bin/load_ghostwatch.sh /usr/local/bin/load-ghostwatch
install -m 0644 guest/systemd/ghostwatch.service /etc/systemd/system/ghostwatch.service
install -m 0644 guest/systemd/archive-worker.service /etc/systemd/system/archive-worker.service

mkdir -p /opt/challenge/.cache
printf 'rotation schedule\n' > /opt/challenge/.cache/.trigger

systemctl daemon-reload
systemctl enable ghostwatch.service archive-worker.service
systemctl restart ghostwatch.service
systemctl restart archive-worker.service

sleep 3
rm -f /usr/local/bin/archive-worker
