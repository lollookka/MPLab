# Task B Installation and configuration

**Group 9 Member 1:** DONG MINGKANG (22121729)

## Environment and verification boundary

This package supplies a reproducible GHC/GHCi environment for the Task B command-line demonstration. Local evidence is recorded in `../toolchain/evidence/`. It does not establish deployment on the faculty VM, institutional approval of the runtime, or execution through MPLab. The group must obtain approval for its chosen isolated environment and rerun the procedure on the designated faculty host before claiming that milestone.

The tested toolchain is GHC **9.6.7**, using the Docker Official Image `haskell:9.6.7-slim-bullseye`. This is an explicit reproducibility choice rather than a claim that it is the newest compiler. No Hackage packages are required. GHCi, runghc and the `base` library are included.

## Prerequisites

Use a host with Docker CLI and a running Linux container engine. On a faculty Linux VM, use the Docker access granted by its administrator. On macOS, use a Linux container VM such as Colima. The host CLI version alone does not prove that its daemon is running:

```sh
docker version
docker info
```

For the local experiment, a separate Colima profile was used, without switching the active Docker context. Commands use `DOCKER_CONTEXT=colima-mplab-haskell`. On a faculty VM or an already configured engine, omit that variable. Do not copy local SSH ports or host paths into deployment instructions.

## Build and verify

From the repository root:

```sh
docker pull haskell:9.6.7-slim-bullseye

docker run --rm --network none \
  haskell:9.6.7-slim-bullseye ghc --version

docker run --rm --network none \
  haskell:9.6.7-slim-bullseye ghci --version

languages/haskell/toolchain/check-toolchain.sh > task-b-results.txt 2>&1
```

Read the final `RESULT` line and check that the launcher itself exits zero. An intentionally failing sample is a passed test only when it fails in the expected phase with a diagnostic. A timeout or container failure is not acceptable evidence of a language error.

The official `haskell:9.6.7-slim-bullseye` image pins a compiler-version tag, with no custom build. The evidence (recorded with an earlier custom wrapper image) records the resolved base-image digest and local image ID, because version tags can be republished. For a byte-identical rerun, use the captured digest as the base reference after confirming support for the deployment architecture. The local ARM64 result does not verify the x86-64 build; rerun on that architecture if used by the faculty VM.

## Configuration

The verification launcher runs the official image as unprivileged UID/GID `65534:65534`. Its compiler commands are on PATH. The verification launcher disables network access, mounts the supplied fixtures read-only, drops capabilities and uses a read-only root filesystem. Temporary source copies and build products are stored in a disposable `/tmp` tmpfs. It applies a 256 MiB memory limit, no extra swap, one CPU and a 64-process limit.

Each compilation has a 10-second wall-clock limit. Each compiled program run has a separate 5-second limit. The launcher removes its named container when it finishes or receives an interrupt. It does not write compiler outputs into the repository. These controls are appropriate for these fixed, trusted fixtures; this script is not a public submission executor and does not implement output truncation or the complete sandbox/API service.

## Manual command-line demonstration

Open a shell with the fixtures available read-only:

```sh
docker run --rm -it --network none --read-only \
  --cap-drop ALL --security-opt no-new-privileges \
  --memory 256m --memory-swap 256m --cpus 1 --pids-limit 64 \
  --user 65534:65534 --workdir /tmp --env HOME=/tmp \
  --tmpfs /tmp:rw,exec,nosuid,nodev,size=128m \
  --mount "type=bind,src=$PWD/languages/haskell/toolchain,dst=/src,readonly" \
  haskell:9.6.7-slim-bullseye sh
```

Inside that shell:

```sh
mkdir /tmp/demo
cd /tmp/demo
cp /src/fixtures/*.hs .
ghc -XHaskell2010 -O0 -Wall Hello.hs -o hello
./hello
# Expected: Hello from Group 9 Haskell!

ghc -XHaskell2010 -O0 -Wall Stdin.hs -o stdin-demo
printf 'Mingkang\n' | ./stdin-demo
# Expected: Hello, Mingkang!

ghci -ignore-dot-ghci
```

Within GHCi, enter:

```text
:load Hello.hs
main
:type map
sum [1..5] :: Int
:quit
```

The supplied automated check uses GHCi `-e` for noninteractive evidence; the interactive commands above are a repeatable live-demonstration procedure. It also executes `runghc -ignore-dot-ghci Hello.hs` to verify source execution.

## Syntax and type errors

```sh
ghc -XHaskell2010 -O0 SyntaxError.hs -o syntax-error
# Nonzero compilation exit; diagnostic references SyntaxError.hs.

ghc -XHaskell2010 -O0 TypeError.hs -o type-error
# Nonzero compilation exit; diagnostic references TypeError.hs.
```

Do not execute a binary after either compilation fails. `verify.sh` uses a fresh directory and explicitly verifies that these executables were not created, preventing an old executable from being mistaken for successful compilation.

## Runtime error

```sh
ghc -XHaskell2010 -O0 RuntimeError.hs -o runtime-error
printf '0\n' | ./runtime-error
# Compilation succeeds. Execution fails with divide by zero on stderr.
```

Integer `div` is used intentionally. Floating-point `/` can produce infinity instead of the integer exception. The input is read at runtime, so this case demonstrates a successfully compiled program failing when its result is evaluated.

## Troubleshooting and handoff

- Cannot connect to Docker: start the configured engine or set the correct context; do not report a compiler failure.
- Missing image: build the image before running the launcher. Initial image download needs network access; verification runs offline.
- Architecture mismatch: build for the faculty host and rerun; avoid treating emulation performance as native timing evidence.
- `ghc` missing on the host: this container procedure does not install a host-wide `ghc` command. Run it inside the image.
- Permission denied on the script: run `sh languages/haskell/toolchain/check-toolchain.sh` or restore its executable bit.
- Compile timeout or memory failure: record it as a failed environment check. Do not silently relax production limits to obtain a pass.

Member 2 must add `languages/haskell/execute`, use the common JSON contract, enforce the full API limits and keep compilation separate from execution. The API requires 64 KB output truncation, which this Task B evidence runner intentionally does not implement. Group 9's programming-language comparison feature is also outside Member 1's Task A/B package.

## Optional native installation

For an administrator-approved development machine where a host toolchain is desired, GHCup is the official installer route: https://www.haskell.org/ghcup/ . Follow its operating-system dependency instructions, install GHC 9.6.7, select that version and verify `ghc --version` and `ghci --version`. This alternative was not used for the captured evidence. Cabal, Stack and HLS can remain optional for the base-only fixtures.
