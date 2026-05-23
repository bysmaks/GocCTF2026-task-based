#!/bin/bash
set -e

FLAG_VALUE="${FLAG:-DUCKERZ{test_flag}}"

echo "$FLAG_VALUE" > /opt/attested/final_dossier.txt
chown keepervault:keepervault /opt/attested/final_dossier.txt
chmod 0400 /opt/attested/final_dossier.txt

chown keepervault:keepervault /opt/attested/attested-runner
chmod 4755 /opt/attested/attested-runner

chown keepervault:keepervault /opt/attested/refresh-proof.sh /opt/attested/refresh-proof.sh.sig
chmod 0755 /opt/attested/refresh-proof.sh
chmod 0644 /opt/attested/refresh-proof.sh.sig
chmod 0755 /opt/attested

# Do not forward the flag into the web process environment; the intended path is
# through the attested helper + TOCTOU, not via env leakage from shell injection.
unset FLAG

exec su -s /bin/bash registry -c "
  export COOKIE_SECRET='${COOKIE_SECRET}'
  export KEEPER_PASSWORD='${KEEPER_PASSWORD}'
  export APP_PORT='${APP_PORT:-3000}'
  export UPLOAD_DIR='${UPLOAD_DIR:-/tmp/mirrorhouse}'
  export DATABASE='${DATABASE:-/tmp/mirrorhouse.db}'
  export BOT_TIMEOUT='${BOT_TIMEOUT:-5000}'
  export HOME='/home/registry'
  python3 /home/registry/app.py
"
