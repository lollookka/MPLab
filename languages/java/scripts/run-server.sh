#!/usr/bin/env sh
# Start the Java module API + shared web interface on http://127.0.0.1:8080
#   PORT=9000 sh scripts/run-server.sh              change port
#   MPLAB_SANDBOX=docker sh scripts/run-server.sh   run programs in containers (faculty VM)
set -e
cd "$(dirname "$0")/.."
[ -d build/classes ] || sh scripts/build.sh
exec java -cp build/classes mplab.javarunner.ApiServer --port "${PORT:-8080}" \
  --static ../../frontend --examples examples "$@"
