#!/bin/sh
# Upgrade uses-certifier and its rules, then check a project.
#
# For installs whose certifier is older than the `upgrade` command:
# installs the latest certifier (pip keeps a git install whose version
# did not change, so the package is reinstalled alone, then its
# dependencies are completed) and hands over to `uses-certifier upgrade`.
# It writes no certificate, stamp, source or authorization.
#
# Usage: sh upgrade-certifier.sh [PROJECT] [upgrade options...]
#   PYTHON=python3.12 sh upgrade-certifier.sh .
#   USES_CERTIFIER_SOURCE=git+https://github.com/manvalan/uses-certifier@v0.10.0
set -e
PYTHON="${PYTHON:-python3}"
SOURCE="${USES_CERTIFIER_SOURCE:-git+https://github.com/manvalan/uses-certifier}"
"$PYTHON" -m pip install --upgrade --force-reinstall --no-deps "$SOURCE"
"$PYTHON" -m pip install "$SOURCE"
exec "$PYTHON" -m uses_certifier upgrade --skip-install "$@"
