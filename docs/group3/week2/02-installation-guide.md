# Task B – OpenJDK Installation and Configuration Guide

**Group 3 · MPLab · Week 2 deliverable**

This guide installs the Java toolchain used by the MPLab Java module on (A) the faculty Ubuntu VM and (B) members' laptops. It also sets up (C) the Docker sandbox image.

| Item | Version |
|---|---|
| Target JDK | **OpenJDK 21 LTS** (any JDK ≥ 17 works) |
| Tools used | `javac`, `java`, `javap` |
| Optional | Docker Engine (for the sandbox) |

---

## A. Faculty VM (Ubuntu 22.04 / 24.04)

> Run with the permissions granted by FSKTM IT. Do not use a root shell for routine work (Brief §9).

```bash
# 1. Install the headless JDK (no GUI libraries needed on a server)
sudo apt update
sudo apt install -y openjdk-21-jdk-headless

# 2. Verify
java -version
javac -version
which java javac

# 3. If several JDKs are installed, choose 21 as the default
sudo update-alternatives --config java
sudo update-alternatives --config javac

# 4. Set JAVA_HOME for the MPLab service user (append to ~/.profile)
echo 'export JAVA_HOME=$(dirname $(dirname $(readlink -f $(which javac))))' >> ~/.profile
source ~/.profile
echo $JAVA_HOME          # e.g. /usr/lib/jvm/java-21-openjdk-amd64
```

Expected verification output (version numbers may differ slightly):

```
openjdk version "21.0.x" 2025-xx-xx
OpenJDK Runtime Environment (build 21.0.x+...-Ubuntu-...)
OpenJDK 64-Bit Server VM (build 21.0.x+..., mixed mode, sharing)
javac 21.0.x
```

If `openjdk-21` is not available in the VM's repositories, use `apt-cache search openjdk` and install the newest `openjdk-XX-jdk-headless` with XX ≥ 17.

## B. Member laptops

### Windows 10/11

1. Install a free OpenJDK build: **Eclipse Temurin 21** (https://adoptium.net) or **Microsoft Build of OpenJDK 21**, or run:
   ```powershell
   winget install EclipseAdoptium.Temurin.21.JDK
   ```
   Tick *"Set JAVA_HOME"* and *"Add to PATH"* in the installer.
2. Open a **new** PowerShell window and verify:
   ```powershell
   java -version
   javac -version
   ```

### macOS

```bash
brew install openjdk@21
sudo ln -sfn "$(brew --prefix)/opt/openjdk@21/libexec/openjdk.jdk" /Library/Java/JavaVirtualMachines/openjdk-21.jdk
java -version
```

> Note: one member's laptop used **Oracle JDK 27** for the Week 2 experiments. The behaviour shown in the experiment log is identical in OpenJDK 21. The module is compiled with `--release 17` so it runs on every JDK from 17 upwards.

## C. Docker sandbox image (VM)

The module can run every compile/run step in a throw-away container (`MPLAB_SANDBOX=docker`).

```bash
# Install Docker Engine following the official guide, then allow the MPLab service user to use it
sudo usermod -aG docker mplab        # 'mplab' = service account agreed with Faculty IT
docker pull eclipse-temurin:21-jdk
docker run --rm eclipse-temurin:21-jdk javac -version     # -> javac 21.0.x
```

Each run uses these restrictions (see `Sandbox.Docker`):

| Flag | Purpose |
|---|---|
| `--network none` | No network access |
| `--memory 512m --memory-swap 512m` | Memory cap (heap 256 MB + JVM overhead) |
| `--cpus 1 --pids-limit 128` | CPU share and fork-bomb protection |
| `--read-only --tmpfs /tmp` | Root filesystem is read-only |
| `--cap-drop ALL --security-opt no-new-privileges --user 65534` | Runs as `nobody` without Linux capabilities |
| `-v <tmpdir>:/code:ro` | Program sees only its own directory (read-only while running) |
| `timeout --kill-after=1 <s>` | Time limit inside the container (exit 124) |

If Faculty IT approves a different sandbox (e.g. nsjail or isolate), only the `Sandbox` class needs a new implementation.

## D. Building and running the MPLab Java module

```bash
cd languages/java
sh scripts/build.sh            # Windows: .\scripts\build.ps1
sh scripts/test.sh             # Windows: .\scripts\test.ps1  (27 tests)
sh scripts/run-server.sh       # Windows: .\scripts\run-server.ps1
# open http://127.0.0.1:8080
```

Configuration (environment variables):

| Variable | Default | Meaning |
|---|---|---|
| `PORT` (run-server.sh) | 8080 | HTTP port |
| `MPLAB_SANDBOX` | `local` | `local` or `docker` |
| `MPLAB_DOCKER_IMAGE` | `eclipse-temurin:21-jdk` | Image for docker sandbox |
| `MPLAB_JAVA_HOME` | `$JAVA_HOME` | JDK used in local mode |
| `MPLAB_JAVA_TIME_LIMIT_MS` | 5000 | Run time limit |
| `MPLAB_JAVA_COMPILE_LIMIT_MS` | 20000 | Compile time limit |
| `MPLAB_JAVA_MEMORY_MB` | 256 | Max heap |
| `MPLAB_MAX_OUTPUT_BYTES` | 65536 | Output cap per stream |
| `MPLAB_MAX_CONCURRENT` | 4 | Parallel executions |

## E. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `javac: command not found` | Only the JRE is installed, or PATH is not updated | Install `openjdk-21-jdk-headless`; open a new terminal |
| `error: class X is public, should be declared in a file named X.java` | File name ≠ public class name | Rename the file (MPLab does this automatically) |
| `Error: Could not find or load main class Main` | Wrong class name or classpath | Run `java -cp . ClassName` from the folder containing the `.class` file |
| `UnsupportedClassVersionError` | Compiled with a newer JDK than the one running | Use the same JDK, or compile with `--release 17` |
| `Picked up JAVA_TOOL_OPTIONS` appears in stderr | Environment variable set on the machine | The module removes it; unset it in your shell |
| Docker: `permission denied` on `/code` | Temp dir not writable by `nobody` | The module sets it to 777 automatically on Linux; if SELinux is enabled, ask IT whether the volume needs the `:z` label |
| Garbled non-ASCII output on Windows | Console code page | MPLab forces UTF-8; in your own terminal run `chcp 65001` |
