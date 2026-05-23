FROM ubuntu:24.04

RUN apt-get update && \
    apt-get -y install python3 python3-pip libicu-dev python3-icu pkg-config \
                       imagemagick openssl gcc libssl-dev && \
    python3 -m pip config set global.break-system-packages true && \
    pip install --no-cache-dir playwright && \
    playwright install-deps && \
    apt-get clean

ARG APP_USER=registry
ARG APP_UID=10001
ARG APP_GID=10001

ARG FLAG_USER=keepervault
ARG FLAG_UID=10002
ARG FLAG_GID=10002

RUN groupadd --gid ${APP_GID} ${APP_USER} && \
    useradd --uid ${APP_UID} --gid ${APP_GID} -s /bin/bash ${APP_USER} && \
    mkdir -p /home/${APP_USER} && chown ${APP_UID}:${APP_GID} /home/${APP_USER} && \
    groupadd --gid ${FLAG_GID} ${FLAG_USER} && \
    useradd --uid ${FLAG_UID} --gid ${FLAG_GID} -s /bin/bash ${FLAG_USER} && \
    mkdir -p /home/${FLAG_USER} && chown ${FLAG_UID}:${FLAG_GID} /home/${FLAG_USER} && \
    mkdir -p /opt/attested && chmod 0755 /opt/attested

WORKDIR /home/${APP_USER}

COPY requirements.txt /home/${APP_USER}/
USER root
RUN pip install --no-cache-dir -r /home/${APP_USER}/requirements.txt

USER ${APP_UID}:${APP_GID}
RUN playwright install chromium
USER root

COPY attested-runner.c /tmp/build/attested-runner.c
COPY refresh-proof.sh /tmp/build/refresh-proof.sh

RUN cd /tmp/build && \
    openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out private.pem && \
    openssl pkey -in private.pem -pubout -out public.pem && \
    printf 'const char *PUBLIC_KEY_PEM = "' > public.pem.c && \
    sed 's/$/\\n/' public.pem | tr -d '\n' >> public.pem.c && \
    printf '";\n' >> public.pem.c && \
    gcc -Wall -Wextra -Werror -o attested-runner attested-runner.c public.pem.c -lcrypto && \
    openssl dgst -sha256 -sign private.pem -out refresh-proof.sh.sig refresh-proof.sh && \
    cp attested-runner /opt/attested/attested-runner && \
    cp refresh-proof.sh /opt/attested/refresh-proof.sh && \
    cp refresh-proof.sh.sig /opt/attested/refresh-proof.sh.sig && \
    chown ${FLAG_UID}:${FLAG_GID} /opt/attested/attested-runner && \
    chmod 4755 /opt/attested/attested-runner && \
    chown ${FLAG_UID}:${FLAG_GID} /opt/attested/refresh-proof.sh /opt/attested/refresh-proof.sh.sig && \
    chmod 0755 /opt/attested/refresh-proof.sh && \
    chmod 0644 /opt/attested/refresh-proof.sh.sig && \
    rm -rf /tmp/build

COPY app.py /home/${APP_USER}/
COPY templates/ /home/${APP_USER}/templates/
COPY static/ /home/${APP_USER}/static/
COPY entrypoint.sh /home/${APP_USER}/entrypoint.sh
RUN chmod +x /home/${APP_USER}/entrypoint.sh

EXPOSE 3000

CMD ["/home/registry/entrypoint.sh"]
