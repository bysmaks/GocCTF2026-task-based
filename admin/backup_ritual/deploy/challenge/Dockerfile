FROM debian:12-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       openssh-server sudo restic python3 passwd procps iproute2 acl gosu tini vim-tiny nano less \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash user \
    && useradd -r -s /usr/sbin/nologin ledgerd \
    && groupadd -r ops \
    && usermod -aG ops user \
    && echo 'user:user' | chpasswd

COPY rootfs/ /

RUN chmod 0755 /usr/local/bin/ledgerd /usr/local/bin/ledgerctl \
    && chmod 0755 /usr/local/sbin/backupctl /usr/local/sbin/servicectl /usr/local/sbin/check /usr/local/sbin/init-challenge \
    && chmod 0440 /etc/sudoers.d/* \
    && mkdir -p /run/sshd /srv/backups /var/lib/ledgerd /run/ledgerd /var/log/backupctl /etc/ledgerd /etc/ctf /run/ctf-credentials \
    && chown root:ops /etc/backupctl/restore.conf \
    && chmod 0664 /etc/backupctl/restore.conf \
    && chown root:ops /var/log/backupctl \
    && chmod 0775 /var/log/backupctl \
    && chown ledgerd:ledgerd /var/lib/ledgerd /run/ledgerd \
    && chmod 0750 /var/lib/ledgerd /run/ledgerd \
    && touch /var/log/backupctl/backupctl.log \
    && chown root:ops /var/log/backupctl/backupctl.log \
    && chmod 0664 /var/log/backupctl/backupctl.log \
    && mkdir -p /home/user/.ssh \
    && chown -R user:user /home/user

EXPOSE 22
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/sbin/init-challenge"]
