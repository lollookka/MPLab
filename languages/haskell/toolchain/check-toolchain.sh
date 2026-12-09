#!/bin/sh
# Run from any directory; logs are emitted to stdout, diagnostics to stderr.
set -eu
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
image=${HASKELL_TOOLCHAIN_IMAGE:-haskell:9.6.7-slim-bullseye}
printf 'Toolchain image: %s\n' "$image"
docker image inspect "$image" --format 'Image ID: {{.Id}}; architecture: {{.Architecture}}; OS: {{.Os}}'
container_name="mplab-haskell-task-b-$(date +%s)-$$"
cleanup() { docker rm -f "$container_name" >/dev/null 2>&1 || true; }
trap cleanup EXIT HUP INT TERM
docker run --rm --name "$container_name" \
  --network none --read-only --cap-drop ALL \
  --security-opt no-new-privileges --pids-limit 64 \
  --cpus 1 --memory 256m --memory-swap 256m \
  --user 65534:65534 --workdir /tmp --env HOME=/tmp \
  --tmpfs /tmp:rw,exec,nosuid,nodev,size=128m \
  --mount "type=bind,src=$script_dir,dst=/src,readonly" \
  "$image" sh /src/verify.sh
