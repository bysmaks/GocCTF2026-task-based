FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    build-essential \
    ca-certificates \
    git \
    libacl1-dev \
    libgpm-dev \
    libncurses-dev \
    libselinux1-dev \
    openssh-server \
    procps \
    sudo \
    util-linux \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth 1 --branch v9.2.0271 https://github.com/vim/vim.git /tmp/vim \
    && cd /tmp/vim \
    && ./configure \
        --with-features=huge \
        --enable-terminal \
        --disable-gui \
        --without-x \
    && make -j"$(nproc)" \
    && make install \
    && rm -rf /tmp/vim

RUN useradd -m -s /bin/bash admin \
    && useradd -m -s /bin/bash player \
    && echo 'admin:2d2m7JgU4qL5aR9f' | chpasswd \
    && echo 'player:player' | chpasswd \
    && mkdir -p /run/sshd /home/admin/.ssh /opt/reports/incoming \
    && chown admin:admin /home/admin/.ssh \
    && chmod 700 /home/admin/.ssh \
    && chown admin:admin /opt/reports/incoming \
    && chmod 1733 /opt/reports/incoming

COPY files/reviewbot_id_ed25519.pub /home/admin/.ssh/authorized_keys
COPY files/challenge-sshd.conf /etc/ssh/sshd_config.d/challenge.conf
COPY files/normalize-incoming.sh /usr/local/bin/normalize-incoming.sh
COPY files/start-challenge.sh /usr/local/bin/start-challenge.sh
COPY files/player-welcome.txt /home/player/README.txt
COPY files/reports/ /opt/reports/incoming/

RUN chown admin:admin /home/admin/.ssh/authorized_keys \
    && chmod 600 /home/admin/.ssh/authorized_keys \
    && chmod 755 /usr/local/bin/normalize-incoming.sh /usr/local/bin/start-challenge.sh \
    && chown player:player /home/player/README.txt \
    && chmod 644 /home/player/README.txt \
    && chown admin:admin /opt/reports/incoming/*.md \
    && chmod 644 /opt/reports/incoming/*.md

EXPOSE 22

ENTRYPOINT ["/usr/local/bin/start-challenge.sh"]
