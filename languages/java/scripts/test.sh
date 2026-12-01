#!/usr/bin/env sh
# Build, then run the unit + HTTP integration tests.
set -e
cd "$(dirname "$0")/.."
sh scripts/build.sh
java -cp build/classes:build/test-classes mplab.javarunner.ModuleTests
