FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    cron \
    openssh-client \
    procps \
    sudo \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash admin \
    && echo 'admin:2d2m7JgU4qL5aR9f' | chpasswd \
    && mkdir -p /home/admin/.ssh /var/log/reviewbot

COPY files/reviewbot_id_ed25519 /home/admin/.ssh/id_ed25519
COPY files/admin-review.sh /usr/local/bin/admin-review.sh
COPY files/reviewbot.cron /etc/cron.d/reviewbot
COPY files/start-admin-bot.sh /usr/local/bin/start-admin-bot.sh

RUN chown -R admin:admin /home/admin/.ssh /var/log/reviewbot \
    && chmod 700 /home/admin/.ssh \
    && chmod 600 /home/admin/.ssh/id_ed25519 \
    && chmod 755 /usr/local/bin/admin-review.sh /usr/local/bin/start-admin-bot.sh \
    && chmod 0644 /etc/cron.d/reviewbot \
    && touch /var/log/reviewbot/reviewbot.log \
    && chown admin:admin /var/log/reviewbot/reviewbot.log

ENTRYPOINT ["/usr/local/bin/start-admin-bot.sh"]
