#!/bin/sh
set -eu

PYTHON_BIN="${TYPE_FLAG_PYTHON:-}"
if [ -z "$PYTHON_BIN" ] && [ -x "./src/.venv/bin/python" ]; then
  PYTHON_BIN="./src/.venv/bin/python"
fi
if [ -z "$PYTHON_BIN" ] && [ -x "./.venv/bin/python" ]; then
  PYTHON_BIN="./.venv/bin/python"
fi
if [ -z "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

TTX_CMD="$PYTHON_BIN -m fontTools.ttx"

sh -c "$TTX_CMD -o /tmp/type-flag-base.ttx public/type-flag.ttf"
KEY=$(sed -n 's/.*<cv index="1" value="\([0-9-]*\)".*/\1/p' /tmp/type-flag-base.ttx | head -n 1)
if [ -z "$KEY" ]; then
  echo "failed to read cvt[1] from /tmp/type-flag-base.ttx" >&2
  exit 1
fi
sed -E "s#(<cv index=\"0\" value=\")[^\"]*(\"[[:space:]]*/>)#\1$KEY\2#" /tmp/type-flag-base.ttx > /tmp/type-flag-patched.ttx
sh -c "$TTX_CMD -o /tmp/type-flag-patched.ttf /tmp/type-flag-patched.ttx"

# открываем via index.html в браузере на винде, я правда старался придумать нормальный способ заставить true-type hinting заработать.
