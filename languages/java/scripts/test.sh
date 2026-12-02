#!/usr/bin/env sh
# Build, then run the unit + spec conformance tests.
set -e
cd "$(dirname "$0")/.."
sh scripts/build.sh
: "${MPLAB_SANDBOX:=local}"
export MPLAB_SANDBOX
java -cp build/classes:build/test-classes mplab.javarunner.ModuleTests
