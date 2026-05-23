FROM ubuntu:26.04 AS app

ARG DEBIAN_FRONTEND=noninteractive
ARG MCST_TOOLCHAIN_URL=https://dev.mcst.ru/downloads/2026-03-13/cross-sp-public-osl-1.29.16.e2k-v6.2c3.linux-6.1_64.tgz
ARG QEMU_E2K_URL=https://dev.mcst.ru/downloads/2026-02-24/qemu-e2k
ARG MCST_ROOT=/opt/mcst/lcc-1.29.16.e2k-v6.2c3.linux-6.1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    file \
    python3 \
    tar \
    libglib-2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /
RUN mkdir -p /opt/mcst /tmp/mcst
RUN curl -fsSL "${MCST_TOOLCHAIN_URL}" -o /tmp/mcst/toolchain.tgz \
    && tar -xzf /tmp/mcst/toolchain.tgz -C / \
    && rm -rf /tmp/mcst

RUN mkdir -p /app
RUN curl -fsSL "${QEMU_E2K_URL}" -o /app/qemu
COPY chall /app/chall
COPY filter.so /app/filter.so
COPY run.sh /app/run
COPY flag.txt /app/flag.txt
RUN chmod 0555 /app/chall /app/filter.so /app/run /app/qemu
RUN ln -s "${MCST_ROOT}/fs" /app/fs

FROM pwn.red/jail

COPY --from=app / /srv
