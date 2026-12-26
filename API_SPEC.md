# MPLab Execution API Specification

Maintained by Group 1 (Shared API specification and integration standards).

**Version:** 1.3 (27 December 2026)

**Changes in v1.3:** added Section 9 (service ports), and WAL mode and the minimum busy timeout to Section 8 rule 5. Sections 1 to 7 are unchanged.

**Changes in v1.2:** added Section 8 (shared database). Sections 1 to 7 are unchanged.

**Changes in v1.1:** added Section 6 (language list endpoint), Section 7 (module contract) and partner groups for pull request approval (Section 5.4). Sections 1 to 4 are unchanged and frozen.

All groups must follow this specification. To suggest a change, open an issue or contact the Group 1 leader.

## 1. Endpoint and Request

**Endpoint:** `POST /api/execute`

**Request body (JSON):**

| Field | Type | Required | Meaning |
|---|---|---|---|
| `language` | text | yes | Which language to run (see Section 4 for allowed names) |
| `source_code` | text | yes | The program code |
| `stdin` | text | no (default `""`) | Input given to the program |

**Example request:**

```json
{
  "language": "c",
  "source_code": "#include <stdio.h>\nint main(){ printf(\"hi\"); return 0; }",
  "stdin": ""
}
```

## 2. Response

**Response body (JSON):**

| Field | Type | Meaning |
|---|---|---|
| `status` | text | Result summary (see Section 3) |
| `stdout` | text | Normal program output |
| `stderr` | text | Error messages (compiler or runtime) |
| `exit_code` | number or `null` | Program's exit code. `null` if the program never ran |
| `execution_time_ms` | number or `null` | How long the program ran, in milliseconds. `null` if it never ran |

**Example response:**

```json
{
  "status": "success",
  "stdout": "hi",
  "stderr": "",
  "exit_code": 0,
  "execution_time_ms": 12
}
```

## 3. Status Values

Every module must use exactly one of these values for `status`:

| Status | Meaning |
|---|---|
| `success` | The program ran and finished with exit code 0 |
| `compile_error` | The code was rejected before it ran (compile error or syntax error, for any language) |
| `runtime_error` | The program started running, then crashed or finished with a non-zero exit code (this includes going over the memory limit) |
| `timeout` | The program ran longer than the time limit and was stopped |
| `unsupported_language` | The `language` value is not in the list in Section 4 |
| `internal_error` | Something went wrong in the system itself, not in the submitted code |

**Field values for each status:**

| Status | `exit_code` | `execution_time_ms` |
|---|---|---|
| `success` | `0` | number |
| `runtime_error` | the real exit code | number |
| `timeout` | `null` | the time limit |
| `compile_error`, `unsupported_language`, `internal_error` | `null` | `null` |

For `compile_error` and `runtime_error`, the error message goes in `stderr`.

## 4. Language Names and Limits

**Allowed `language` values** (lowercase, exactly as written):

| Group | Language | `language` value |
|---|---|---|
| 1 | C | `c` |
| 2 | C++ | `cpp` |
| 3 | Java | `java` |
| 4 | Python | `python` |
| 5 | JavaScript | `javascript` |
| 6 | Go | `go` |
| 7 | Ruby | `ruby` |
| 8 | PHP | `php` |
| 9 | Haskell | `haskell` |
| 10 | Prolog | `prolog` |

Any other value returns `unsupported_language`.

**Execution limits** (same for every language):

| Limit | Value | If exceeded |
|---|---|---|
| Compile time | 10 seconds | `compile_error` with a message in `stderr` |
| Run time | 5 seconds | `timeout` |
| Memory | 256 MB | `runtime_error` |
| Output size | 64 KB | Extra output is cut off |
| Network access | Blocked | — |

Compile time and run time are counted separately. `execution_time_ms` measures the run time only.

## 5. Integration Rules

### 5.1 Folder Structure

```
mplab/
├── README.md          ← how to use the repo
├── API_SPEC.md        ← this document
├── frontend/          ← Group 3 (web interface and code editor)
├── controller/        ← Group 2 (execution controller and language selection)
├── languages/         ← one folder per language, named with the Section 4 values
│   ├── c/             ← Group 1
│   ├── cpp/           ← Group 2
│   ├── java/          ← Group 3
│   ├── python/        ← Group 4
│   ├── javascript/    ← Group 5
│   ├── go/            ← Group 6
│   ├── ruby/          ← Group 7
│   ├── php/           ← Group 8
│   ├── haskell/       ← Group 9
│   └── prolog/        ← Group 10
├── services/          ← shared platform features (lecturer, assessment, submissions, diagnostics, comparison)
├── tests/             ← Group 7 (integration testing)
└── docs/              ← Group 10 (documentation and deployment)
```

Each group only edits its own folders unless agreed with the owning group.

### 5.2 How a Language Module Plugs In

1. The website sends a request (Section 1) to `POST /api/execute`.
2. The execution controller (Group 2) reads the `language` field and passes the request to the matching module in `languages/`.
3. The language module compiles or interprets and runs the code inside the sandbox, using the limits in Section 4.
4. The module returns a response in the Section 2 format, using a status from Section 3.

Every language module must accept the same request and return the same response format. The exact rules for connecting a module are in Section 7.

### 5.3 Branches

- `main` is the official version. Nobody pushes to `main` directly.
- Work on your own branch, named `group<number>/<short-description>`.
  Examples: `group1/c-executor`, `group4/lecturer-page`

### 5.4 Pull Requests

- All changes reach `main` through a pull request (PR).
- A PR that only changes files inside your own `languages/<your-language>/` folder can be approved by a member of your own group.
- A PR that changes a shared folder or file needs approval from a member of the owning group's **partner group** (table below).
- Start PR titles with your group number and a colon, for example `G1: Add GCC compile step`.

Cross-group review is required by Section 7 of the project brief. Each group has a fixed partner group, chosen because their work depends on each other, so nobody has to look for a reviewer.

| Group | Owns | Partner group (reviews its shared PRs) |
|---|---|---|
| G1 | `API_SPEC.md`, `README.md` | G2 |
| G2 | `controller/` | G1 |
| G3 | `frontend/` | G6 |
| G6 | `services/submissions/` | G3 |
| G4 | `services/lecturer/` | G5 |
| G5 | `services/assessment/` | G4 |
| G7 | `tests/` | G10 |
| G10 | `docs/` | G7 |
| G8 | `services/diagnostics/` | G9 |
| G9 | `services/comparison/` | G8 |

## 6. Language List

**Endpoint:** `GET /api/languages`

Returns the ten languages from Section 4, in the same order, and whether each module is connected.

| Field | Type | Meaning |
|---|---|---|
| `value` | text | The `language` value from Section 4 |
| `name` | text | The display name, for example `C++` |
| `available` | true / false | `true` when `languages/<value>/execute` exists and is executable |

**Example response:**

```json
[
  {"value": "c", "name": "C", "available": true},
  {"value": "cpp", "name": "C++", "available": true},
  {"value": "java", "name": "Java", "available": false}
]
```

(The real response always lists all ten languages.) The frontend language picker and the lecturer's required-language field are built from this list. A language with `available: false` can be shown greyed out until its module is merged.

## 7. Module Contract

This section is the official version of the module contract. The controller README (Group 2) links here instead of keeping its own copy.

1. **Entry point:** every module has an executable file at `languages/<language>/execute`, committed with the execute bit set (`git add --chmod=+x languages/<language>/execute`, which works from any OS). It is usually a two-line launcher, for example:
   ```sh
   #!/bin/sh
   exec python3 "$(dirname "$0")/executor.py"
   ```
2. **Input:** the controller sends one JSON object on standard input, then closes it: `{"language", "source_code", "stdin"}`. All three fields are always present and are strings. The working directory is the repository root.
3. **Output:** the module prints one JSON object on standard output in the Section 2 format, using a status from Section 3, then exits with code 0. Nothing else goes on standard output. The controller returns this object to the caller unchanged.
4. **The module's own error output** is for debugging. The controller logs it and never shows it to users. Error output from the submitted program belongs in the response's `stderr` field.
5. **Limits:** the module enforces every Section 4 limit inside its sandbox and answers within **30 seconds in total**. After 30 seconds the controller stops the module and returns `internal_error`.
6. **Running in parallel and cleaning up:** many copies of a module can run at once, so use unique temporary files. Docker container names start with `mplab-`. Leave no files, containers or other state behind, and write nothing into the repository.
7. **Host requirements:** the module README lists what the server needs to run it, such as the compiler or interpreter, plus any Docker image and its build command.

**If a module breaks the contract,** the controller returns `internal_error` with the reason in `stderr`, for example a missing or non-executable `execute` file, a non-zero exit code, invalid JSON, an unknown status or a missing field.

**Check your module before opening a PR:**

```bash
printf '%s' '{"language":"c","source_code":"int main(){return 0;}","stdin":""}' | languages/c/execute
curl -s localhost:8000/api/languages   # your language should show "available": true
```

## 8. Shared Database

Agreed by the group leaders on 25 December 2026. MPLab keeps all stored data in **one shared SQLite database file**, and each group owns its own tables inside it. The controller and the language modules are stateless and do not use the database.

1. **One file:** every service opens the file named by the `MPLAB_DB` environment variable. Group 10 creates the file and sets `MPLAB_DB` when deploying to the VM. For local development a service may fall back to a default path. Database files are never committed (`*.db` is in `.gitignore`).
2. **Own tables only:** each group creates, changes and writes only its own tables. Each group lists its tables and their columns in its own README, so other groups know which names are taken.
3. **Other groups' data:** get it through the owning group's API. Reading another group's tables directly is allowed only if the owning group agrees, and both groups note it in their READMEs. Never write to another group's tables.
4. **Setting up tables:** create tables with `CREATE TABLE IF NOT EXISTS`, or provide an init script, so setup can run again safely on a fresh VM. Group 10 runs each group's setup when deploying.
5. **Sharing the file safely:** SQLite allows one writer at a time, so set a busy timeout of at least 5 seconds (Python's `sqlite3` default) so a service waits for a lock instead of failing, and keep write transactions short. Turn on WAL mode (`PRAGMA journal_mode=WAL`) so other services can keep reading while one service writes.
6. **Changing your tables:** a change that other groups depend on, such as renaming or removing a column they read, needs a PR approved by those groups.

## 9. Service Ports

Every backend service runs on the VM, listens on **127.0.0.1 only**, and is reached from outside only through nginx. Services call each other directly on `http://127.0.0.1:<port>`.

| Service | Group | Port | Port setting | nginx route |
|---|---|---|---|---|
| Execution controller | 2 | 8000 | `MPLAB_PORT` | `/api/` (every path not listed below) |
| Question service | 4 | 8002 | `MPLAB_LECTURER_PORT` | `/api/questions` (`/api/questions/{id}/grading` is blocked from outside) |
| Assessment service | 5 | 8003 | `MPLAB_ASSESSMENT_PORT` | None, called only by Group 6 |
| Submissions service | 6 | 8004 | `MPLAB_SUBMISSIONS_PORT` | `/api/submissions` |

1. **Defaults:** each service uses the port above unless its port setting says otherwise, so a fresh clone works without extra configuration.
2. **Calling another service:** read its base URL from an environment variable with the port above as the default, for example `MPLAB_CONTROLLER_URL` (`http://127.0.0.1:8000`), `MPLAB_LECTURER_URL` (`http://127.0.0.1:8002`) and `MPLAB_ASSESSMENT_URL` (`http://127.0.0.1:8003`).
3. **New services:** a group that adds a service takes the next free port from 8005 upwards and adds a row to this table through a pull request.
