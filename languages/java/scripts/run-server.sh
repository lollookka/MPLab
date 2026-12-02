#!/usr/bin/env sh
# Local development server only (do NOT run on the faculty VM).
#   PORT=9000 sh scripts/run-server.sh
set -e
cd "$(dirname "$0")/.."
: "${MPLAB_SANDBOX:=local}"
export MPLAB_SANDBOX
[ -d build/classes ] || sh scripts/build.sh
exec java -cp build/classes mplab.javarunner.ApiServer --host 127.0.0.1 --port "${PORT:-8080}" \
  --static ../../frontend --examples examples "$@"
