# MPLab Java Module (Group 3)

Compiles and runs Java programs for MPLab following [`API_SPEC.md`](../../API_SPEC.md) (v1.1).

## Controller Entry Point (`API_SPEC.md` §7)

The execution controller invokes `languages/java/execute`, which reads one JSON request on stdin, prints one JSON response on stdout, and exits with code `0` without writing anything into the repository:

```bash
printf '%s' '{"language":"java","source_code":"public class Main { public static void main(String[] a) { System.out.println(10 + 20); } }","stdin":""}' | languages/java/execute
```

Response format (`API_SPEC.md` §2 & §3):

```json
{"status":"success","stdout":"30\n","stderr":"","exit_code":0,"execution_time_ms":85}
```

## Host Requirements (`API_SPEC.md` §7.7)

* **JDK 17 or newer** (`javac` and `java` on `PATH`; OpenJDK 21 recommended) — no Maven, no internet needed to build.
* **Docker** (default sandbox: `MPLAB_SANDBOX=docker`) with the OpenJDK image pulled on the host:
  ```bash
  docker pull eclipse-temurin:21-jdk
  ```

## Configuration

Defaults match `API_SPEC.md` §4:

| Env variable | Default | Notes |
|---|---|---|
| `MPLAB_SANDBOX` | `docker` | `docker` (default, VM/production) or `local` (**dev only**) |
| `MPLAB_DOCKER_IMAGE` | `eclipse-temurin:21-jdk` | Container image for compile & run |
| `MPLAB_JAVA_HOME` | `$JAVA_HOME` | JDK path used in `local` dev mode |
| `MPLAB_JAVA_TIME_LIMIT_MS` | `5000` | Run time limit (5 s) |
| `MPLAB_JAVA_COMPILE_LIMIT_MS` | `10000` | Compile time limit (10 s) |
| `MPLAB_JAVA_MEMORY_MB` | `256` | Container / JVM memory limit (256 MB) |
| `MPLAB_MAX_OUTPUT_BYTES` | `65536` | stdout/stderr cap (64 KB) |
| `MPLAB_MAX_CONCURRENT` | `4` | Parallel executions |

## Layout

```
languages/java/
├── execute                     executable module entry point (API_SPEC.md §7)
├── src/main/java/mplab/javarunner/
│   ├── CliMain.java            stdin -> JavaExecutor -> stdout CLI entry point
│   ├── LanguageExecutor.java   module interface
│   ├── JavaExecutor.java       compile -> run -> classify (6 spec statuses)
│   ├── SourceAnalyzer.java     file name + main class detection
│   ├── ProcessRunner.java      process, stdin, timeout, output cap
│   ├── Sandbox.java            docker (default, mplab-* containers) / local (dev)
│   ├── ExecutionRequest.java   ┐
│   ├── ExecutionResult.java    ├ API types (API_SPEC.md §2–§3)
│   ├── ExecutionStatus.java    ┘
│   ├── ExecutorConfig.java     limits from environment variables
│   ├── ApiServer.java          local-development HTTP server (dev only)
│   └── Json.java               dependency-free JSON
├── src/test/java/.../ModuleTests.java
├── examples/          Task D concept programs
├── cli-experiments/   Task B command-line demo programs
└── scripts/           build / test / run-server (.ps1 and .sh)
```

## Local Development & Testing

| | Windows (PowerShell) | Linux / macOS |
|---|---|---|
| Build | `.\scripts\build.ps1` | `sh scripts/build.sh` |
| Test | `.\scripts\test.ps1` | `sh scripts/test.sh` |
| Dev server *(dev only)* | `.\scripts\run-server.ps1` | `sh scripts/run-server.sh` |

> **Warning — `ApiServer` is for local development only.**
> Do **not** run `ApiServer` on the faculty VM, and never bind it to `0.0.0.0` with `MPLAB_SANDBOX=local` (it refuses to start in that configuration). On the VM, all traffic goes through the Group 2 execution controller calling `languages/java/execute`.

## Deploying on the Faculty VM

The VM does not run `ApiServer`. Group 2's controller calls `languages/java/execute` for each request (see [`controller/DEPLOYMENT.md`](../../controller/DEPLOYMENT.md)).

1. Install JDK 17+ and pull the sandbox image: `docker pull eclipse-temurin:21-jdk`
2. Build the module once, as the `mplab` service user, from the repository root:
   `sh languages/java/scripts/build.sh`
3. Rebuild after every `git pull` that changes `languages/java/`.

Without step 2, `execute` still works but recompiles the whole module on every request (about 1.7 s instead of 0.6 s per run, measured with the local sandbox). `build/` is git-ignored, so `git pull --ff-only` keeps working.

## Documentation

* **Task A — Java Language Investigation:** [`docs/language-investigation.md`](docs/language-investigation.md)
* **Task B — OpenJDK Installation Guide:** [`docs/installation.md`](docs/installation.md)

See [`API_SPEC.md`](../../API_SPEC.md) for the authoritative status values, limits, and module contract.
