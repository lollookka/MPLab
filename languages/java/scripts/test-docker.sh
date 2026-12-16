#!/usr/bin/env sh
# Same test suite, but every student program runs in a Docker container (MPLAB_SANDBOX=docker),
# like it will on the faculty VM.
set -e
cd "$(dirname "$0")/.."
if ! docker info >/dev/null 2>&1; then
  echo "Docker isn't running (or this user can't use it)."
  exit 1
fi
docker image inspect eclipse-temurin:21-jdk >/dev/null 2>&1 || docker pull eclipse-temurin:21-jdk
MPLAB_SANDBOX=docker sh scripts/test.sh
