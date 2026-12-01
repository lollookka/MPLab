#!/usr/bin/env sh
# Compile the MPLab Java module (no Maven/Gradle needed - only a JDK 17+).
set -e
cd "$(dirname "$0")/.."
rm -rf build
mkdir -p build/classes build/test-classes
javac --release 17 -encoding UTF-8 -d build/classes $(find src/main/java -name '*.java')
javac --release 17 -encoding UTF-8 -cp build/classes -d build/test-classes $(find src/test/java -name '*.java')
echo "Build OK -> languages/java/build/"
