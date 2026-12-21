#!/bin/sh
# Part 3: check the image is built and behaves. Run from the repository root.
set -eu
IMAGE="${MPLAB_PROLOG_IMAGE:-mplab-prolog:10.1.21}"

echo "1. Image present"
docker image inspect "$IMAGE" > /dev/null

echo "2. Version"
docker run --rm --network none "$IMAGE" swipl --version

echo "3. Hello world, read-only, no network, non-root"
docker run --rm --network none --read-only --memory=256m --user 65534:65534 \
  --tmpfs /tmp "$IMAGE" swipl -q -g "write(hello), nl" -t halt

echo "4. timeout gives 124"
set +e
docker run --rm --network none "$IMAGE" timeout 1 swipl -q -g "repeat, fail" -t halt
code=$?
set -e
[ "$code" -eq 124 ] && echo "   ok (124)" || { echo "   expected 124, got $code"; exit 1; }

echo "All checks passed for $IMAGE"
