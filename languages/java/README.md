# MPLab Java Module (Group 3)

Compiles and runs Java programs for MPLab through the shared execution API.

```
POST /api/execute   {"language":"java","source_code":"...","stdin":""}
→ {"status":"success","stdout":"30\n","stderr":"","exit_code":0, ...}
```

## Quick start

Requirements: **JDK 17 or newer** (OpenJDK 21 recommended). Nothing else is needed: no Maven, no internet.

| | Windows (PowerShell) | Linux / macOS |
|---|---|---|
| Build | `.\scripts\build.ps1` | `sh scripts/build.sh` |
| Test (27 tests) | `.\scripts\test.ps1` | `sh scripts/test.sh` |
| Run API + UI | `.\scripts\run-server.ps1` | `sh scripts/run-server.sh` |

Then open http://127.0.0.1:8080.

## Layout

```
languages/java/
├── src/main/java/mplab/javarunner/
│   ├── LanguageExecutor.java   interface shared by all language modules
│   ├── JavaExecutor.java       compile → run → classify
│   ├── SourceAnalyzer.java     file name + main class detection
│   ├── ProcessRunner.java      process, stdin, timeout, output cap
│   ├── Sandbox.java            local (dev) / docker (VM)
│   ├── ExecutionRequest.java   ┐
│   ├── ExecutionResult.java    ├ API types
│   ├── ExecutionStatus.java    ┘
│   ├── ExecutorConfig.java     limits from environment variables
│   ├── ApiServer.java          HTTP endpoints + static UI
│   └── Json.java               dependency-free JSON
├── src/test/java/.../ModuleTests.java
├── examples/          Task D concept programs (served at /api/examples/java)
├── cli-experiments/   Task B command-line demo programs
└── scripts/           build / test / run-server (.ps1 and .sh)
```

## Configuration

| Env variable | Default | |
|---|---|---|
| `MPLAB_SANDBOX` | `local` | `docker` on the VM |
| `MPLAB_DOCKER_IMAGE` | `eclipse-temurin:21-jdk` | |
| `MPLAB_JAVA_HOME` | `$JAVA_HOME` | |
| `MPLAB_JAVA_TIME_LIMIT_MS` | `5000` | |
| `MPLAB_JAVA_COMPILE_LIMIT_MS` | `20000` | |
| `MPLAB_JAVA_MEMORY_MB` | `256` | |
| `MPLAB_MAX_OUTPUT_BYTES` | `65536` | |
| `MPLAB_MAX_CONCURRENT` | `4` | |

Server flags: `--host 127.0.0.1 --port 8080 --static ../../frontend --examples examples`.

## Using it from the execution controller (Group 2)

* **Over HTTP:** forward requests with `language == "java"` to `http://127.0.0.1:<port>/api/execute`. The response is already in the shared format.
* **In-process (if the controller is Java):** `new JavaExecutor(ExecutorConfig.fromEnvironment()).execute(new ExecutionRequest("java", code, stdin)).toJson()`. Only the *tooling* runs in-process; the submitted program still runs in a child process or container.

See [`docs/week1/04-api-proposal.md`](../../docs/week1/04-api-proposal.md) for every status value.
