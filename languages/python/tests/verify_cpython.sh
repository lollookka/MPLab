#!/usr/bin/env bash
# Task B smoke checks. Only the fixed probes below run in these containers.
set -euo pipefail
export LC_ALL=C

image=docker.io/library/python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3
docker_cli=${DOCKER_BIN:-docker}
scratch=$(mktemp -d)
trap 'rm -f "$scratch/stdout" "$scratch/stderr"; rmdir "$scratch"' EXIT

run_container() {
    "$docker_cli" run --rm --interactive --pull=never \
        --network=none --read-only \
        --tmpfs /tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777 \
        --user=65534:65534 --cap-drop=ALL --security-opt=no-new-privileges \
        --cpus=0.5 --memory=256m --memory-swap=256m --pids-limit=16 \
        --cgroupns=private --label "edu.um.mplab.task-b=$$" "$image" "$@"
}

check() {
    local label=$1 expected_exit=$2 expected_stdout=$3 expected_stderr=$4
    shift 4
    local rc=0 out err
    "$@" >"$scratch/stdout" 2>"$scratch/stderr" || rc=$?
    out=$(tr -d '\r' <"$scratch/stdout")
    err=$(tr -d '\r' <"$scratch/stderr")
    printf '\n[%s] exit=%s\n' "$label" "$rc"
    if [[ -n $out ]]; then printf 'stdout:\n%s\n' "$out"; fi
    if [[ -n $err ]]; then printf 'stderr:\n%s\n' "$err"; fi
    if [[ $rc != "$expected_exit" || $out != "$expected_stdout" ]] ||
       [[ -z $expected_stderr && -n $err ]] ||
       [[ -n $expected_stderr && $err != *"$expected_stderr"* ]]; then
        printf 'FAIL %s\n' "$label" >&2
        return 1
    fi
    printf 'PASS %s\n' "$label"
}

printf 'Image: %s\n' "$image"
printf 'Shell host: %s (%s)\n' "$(uname -s)" "$(uname -m)"
"$docker_cli" info --format 'Engine: {{.ServerVersion}} | OS: {{.OSType}} | cgroup: {{.CgroupVersion}} ({{.CgroupDriver}})'
[[ $("$docker_cli" info --format '{{.OSType}}/{{.CgroupVersion}}' | tr -d '\r') == linux/2 ]]
"$docker_cli" image inspect "$image" --format 'Image platform: {{.Os}}/{{.Architecture}}'

check "Interpreter" 0 "CPython 3.13.18" "" \
    run_container python -I -B -u -c 'import platform; print(platform.python_implementation(), platform.python_version())'

check "Standard library and successful execution" 0 "Result: 30" "" \
    run_container python -I -B -u -c 'import json; values = json.loads("[10,20]"); print("Result:", sum(values))'

printf '7\n8\n' | check "Standard input and output" 0 "Sum: 15" "" \
    run_container python -I -B -u -c 'import sys; print("Sum:", sum(map(int, sys.stdin)))'

check "Syntax error before execution" 1 "" "SyntaxError" \
    run_container python -I -B -u -c $'print("this should not run")\nif True print(1)'

check "Unhandled runtime error" 1 "Started" "ZeroDivisionError" \
    run_container python -I -B -u -c $'print("Started")\n1 / 0'

check "Effective container settings" 0 $'uid=65534\ncpu_quota=50000/100000\nmemory_bytes=268435456\nswap_bytes=0\npids=16\ninterfaces=lo\nroot_read_only=true\nscratch=ok' "" \
    run_container python -I -B -u -c '
import os
import socket
from pathlib import Path

cgroup = Path("/sys/fs/cgroup")
quota, period = (cgroup / "cpu.max").read_text().split()
print(f"uid={os.getuid()}")
print(f"cpu_quota={quota}/{period}")
print("memory_bytes=" + (cgroup / "memory.max").read_text().strip())
print("swap_bytes=" + (cgroup / "memory.swap.max").read_text().strip())
print("pids=" + (cgroup / "pids.max").read_text().strip())
print("interfaces=" + ",".join(name for _, name in socket.if_nameindex()))
print("root_read_only=" + str(bool(os.statvfs("/").f_flag & os.ST_RDONLY)).lower())
scratch = Path("/tmp/mplab-task-b.txt")
scratch.write_text("ok")
print("scratch=" + scratch.read_text())
'

check "Five-second timeout tool" 124 "Waiting" "" \
    run_container timeout 5s python -I -B -u -c $'import time\nprint("Waiting")\ntime.sleep(8)\nprint("Finished")'

remaining=$("$docker_cli" ps --all --filter "label=edu.um.mplab.task-b=$$" --format '{{.ID}}' | tr -d '\r')
[[ -z $remaining ]]
printf '\nPASS Container cleanup\nAll Task B smoke checks passed.\n'
