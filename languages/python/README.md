
# Python Execution Module — MPLab

**Course:** WIF3010 Programming Language Paradigms  
**Project:** MPLab — Multi-Language Programming Lab  
**Group:** Group 4 — Team Fahh  
**Programming Language:** Python (CPython)  
**Academic Session:** Semester 1, 2026/2027  
**Institution:** Universiti Malaya  
**API Specification:** Version 1.1 (30 November 2026)

## 1. Overview

The Python Execution Module is developed by Group 4 as part of the MPLab multi-language programming platform.

MPLab allows users to write, execute and test programs in ten programming languages. Group 4 is responsible for implementing the Python language module and the shared Lecturer Question Management component.

The Python module receives execution requests from the execution controller developed by Group 2. It is responsible for running Python source code in an approved isolated environment, capturing program output and errors, and returning execution results according to the official MPLab API specification maintained by Group 1.

This module covers Python Tasks A–E, including language investigation, interpreter installation, code execution, programming demonstrations, and integration testing.

**Current Status:** Task A investigation and Task B CPython installation have been completed and documented. Task B has been locally verified using CPython 3.13.18 with Docker. Faculty VM deployment confirmation remains pending. Task C implementation and subsequent integration testing are in progress.

## 2. Group Members and Responsibilities

Group 4 consists of six members.

| No. | Member | Assigned Responsibilities |
|---|---|---|
| 1 | Shaif Ahmad Bin Tufail Ahmad | Task E Integration and Testing, Project Coordination, GitHub Management |
| 2 | Keertti A/P Rasanran | Task A Python Language Investigation, Lecturer Question Creation and Editing |
| 3 | Sanchay A/L Ravindran | Task C Output and Error Handling, Lecturer Question Retrieval and Deletion |
| 4 | Yashveena S. Jayaganthan | Task D Five Python Demonstrations, Task E Testing |
| 5 | Maredu Anes | Task B CPython Installation, Task C Interpreter Execution |
| 6 | Liang Bohao | Lecturer Question Validation, Storage and Quality Assurance |

Group 4 has two development responsibilities:

1. **Python Language Module (Tasks A–E)** — `languages/python/`
2. **Lecturer Question Management** — `services/lecturer/`

Lecturer Question Management is developed separately on the `group4/lecturer-questions` branch.

## 3. Repository Folder Structure

The initial folders and files have been created in the `group4/python-executor` branch.

```text
languages/python/
├── README.md
├── execute
├── executor.py
├── result_handler.py
├── docs/
│   ├── investigation.md
│   └── installation.md
├── examples/
│   ├── 01_data_types.py
│   ├── 02_variable_scope.py
│   ├── 03_variable_binding.py
│   ├── 04_parameter_passing.py
│   └── 05_recursion.py
└── tests/
    ├── integration_plan.md
    └── test_python_module.py
```

### File Responsibilities

| File | Purpose | Assigned Member |
|---|---|---|
| `README.md` | Module documentation | Shaif |
| `execute` | Executable launcher for Group 2's controller | Maredu |
| `executor.py` | Python interpreter execution and standard input handling | Maredu |
| `result_handler.py` | Standard output, standard error and execution status handling | Sanchay |
| `docs/investigation.md` | Python language investigation (Task A) | Keertti |
| `docs/installation.md` | CPython installation and verification (Task B) | Maredu |
| `examples/` | Five Python programming demonstrations (Task D) | Yashveena |
| `tests/integration_plan.md` | Integration plan (Task E) | Shaif |
| `tests/test_python_module.py` | Python module testing (Task E) | Yashveena and Shaif |

**Note:** Some files may currently contain placeholder content. File creation does not indicate completed implementation.

## 4. Requirements and Installation

### 4.1 Required Software

The proposed development environment includes:

- CPython interpreter
- Python 3.13 for preliminary local development
- Visual Studio Code or another suitable code editor
- Linux or Windows Subsystem for Linux (WSL) for controller integration
- An approved isolated execution environment
- Additional dependencies required by the selected sandbox

The final Python version and deployment environment must be confirmed with Group 10 and faculty IT.

### 4.2 CPython Installation Verification

To verify the Python interpreter:

```bash
python3 --version
python3 -c "print('Hello from Python')"
```

For Windows installations, the following command may be used:

```powershell
py -3.13 --version
```

The completed installation procedure, verified interpreter version, screenshots and verification evidence are documented in:

`docs/installation.md`

A Python virtual environment is used for dependency management and must not be treated as a security sandbox.

## 5. Python Execution Module

### 5.1 Execution Workflow

The Python execution module performs the following intended operations:

1. Receive an execution request in JSON format.
2. Read and validate the requested Python source code.
3. Check Python syntax before execution.
4. Execute the submitted program inside an approved sandbox.
5. Supply standard input when required.
6. Capture standard output and standard error.
7. Detect execution errors and timeouts.
8. Format the result according to the official API specification.
9. Return a JSON response to the execution controller.
10. Clean up temporary execution resources.

### 5.2 Integration with Group 2's Controller

The official MPLab API Specification v1.1 defines the module contract in Section 7.

Group 2's execution controller expects the following entry point:

`languages/python/execute`

The controller starts this executable and sends one JSON request through standard input (stdin).

The Python module must return one valid JSON response through standard output (stdout) and exit with code 0.

The response must contain the five fields required by Group 1's official API specification.

The module must not print debugging messages or other additional text to stdout.

The `execute` launcher must have executable permissions on the Linux deployment environment.

The executable permission can be set through Git using:

```bash
git add --chmod=+x languages/python/execute
```

### 5.3 Planned Implementation Files

**`execute`**

The executable launcher used by Group 2's controller to start the Python module.

**`executor.py`**

Handles request processing, Python interpreter execution, standard input and approved sandbox integration.

**`result_handler.py`**

Handles captured output, execution status classification and JSON response formatting.

These files will be implemented and integrated by Maredu and Sanchay.

## 6. API Request Format

The official execution endpoint is:

`POST /api/execute`

The HTTP endpoint belongs to Group 2's controller. Group 4's Python module receives the execution request through stdin.

### Example Request

```json
{
  "language": "python",
  "source_code": "print('Hello MPLab')",
  "stdin": ""
}
```

### Request Fields

| Field | Type | Description |
|---|---|---|
| `language` | String | Programming language identifier; must be `python` |
| `source_code` | String | Python source code to execute |
| `stdin` | String | Standard input supplied to the submitted program |

The `language` value is case-sensitive.

Although `stdin` is optional in the public HTTP API, Group 2's controller always supplies `language`, `source_code` and `stdin` as strings to the language module. If no input is provided, `stdin` is an empty string.

## 7. API Response Format

The Python module must return a JSON object containing the five required fields.

### Example Successful Response

```json
{
  "status": "success",
  "stdout": "Hello MPLab\n",
  "stderr": "",
  "exit_code": 0,
  "execution_time_ms": 12
}
```

The execution time shown above is illustrative.

### Response Fields

| Field | Description |
|---|---|
| `status` | Execution result status |
| `stdout` | Normal program output |
| `stderr` | Program error messages |
| `exit_code` | Program exit code or `null` |
| `execution_time_ms` | Program execution duration in milliseconds or `null` |

### Supported Execution Statuses

| Status | Description |
|---|---|
| `success` | Program completed successfully with exit code 0 |
| `compile_error` | Python syntax validation failed before execution |
| `runtime_error` | Program failed during execution or exceeded its memory limit |
| `timeout` | Program exceeded the execution time limit |
| `unsupported_language` | Unsupported programming language |
| `internal_error` | Internal module or platform failure |

For `compile_error`, `unsupported_language` and `internal_error`, both `exit_code` and `execution_time_ms` must be `null`.

For `timeout`, `exit_code` must be `null` and `execution_time_ms` must represent the configured time limit.

For `runtime_error`, the actual program exit code and execution duration must be reported.

The Python module's internal debugging messages must be separated from the submitted program's error output.

## 8. Execution Limits and Security

The Python module must follow the execution limits defined in Group 1's API Specification v1.1.

| Resource | Limit |
|---|---|
| Syntax checking / compilation | 10 seconds |
| Program execution | 5 seconds |
| Memory usage | 256 MB |
| Output size | 64 KB |
| Network access | Blocked |
| Controller module response limit | 30 seconds total |

The 30-second controller limit is an overall module-response limit, not the permitted runtime for submitted Python code.

Submitted programs must execute inside an approved isolated environment.

The implementation must support:

- Execution time restrictions.
- Memory restrictions.
- Output size restrictions.
- Network isolation.
- Concurrent execution requests.
- Unique temporary resources.
- Cleanup of temporary files and containers.
- Valid JSON responses for supported execution outcomes.

The selected sandbox must be approved and tested before handling untrusted student submissions.

**Status:** Sandbox implementation and verification pending.

## 9. Task A — Python Language Investigation

**Assigned Member:** Keertti A/P Rasanran

Task A investigates Python's programming language characteristics and execution behavior.

The investigation covers:

- Python programming paradigms.
- Python language features.
- CPython implementation.
- Python data types.
- Dynamic typing and type checking.
- Variable scope and lifetime.
- Variable binding.
- Parameter passing.
- Exception and error handling.

The investigation should explain how these concepts relate to Python programming and the MPLab execution module.

**Documentation:** `docs/investigation.md`

## 10. Task B — CPython Installation and Configuration

**Assigned Member:** Maredu Anes

Task B focuses on preparing the Python interpreter environment.

Responsibilities include:

1. Installing the agreed CPython version.
2. Verifying the interpreter version.
3. Configuring the development environment.
4. Running a successful Python program.
5. Demonstrating syntax error detection.
6. Demonstrating runtime error handling.
7. Testing standard input and output.
8. Recording installation evidence.
9. Documenting the confirmed deployment requirements.

The final deployment configuration must be documented separately from preliminary Windows development.

**Status:** Completed for local development. CPython 3.13.18 was verified using Docker, with installation and execution evidence recorded. Faculty VM deployment remains pending confirmation from Group 10 and faculty IT.

## 11. Task C — Python Execution and Error Handling

**Assigned Members:** Maredu Anes and Sanchay A/L Ravindran

### Maredu Anes — Interpreter Execution

Responsibilities include:

- Processing Python source code.
- Implementing the executable launcher.
- Invoking the Python interpreter.
- Supporting standard input.
- Integrating the approved sandbox.
- Managing execution time limits.
- Supporting resource cleanup.
- Assisting with execution testing.

### Sanchay A/L Ravindran — Output and Error Handling

Responsibilities include:

- Capturing standard output.
- Capturing standard error.
- Detecting execution failures.
- Mapping errors to official API statuses.
- Handling exit codes and execution timing.
- Formatting JSON responses.
- Supporting integration testing.

The completed module must comply with Group 1's API Specification v1.1.

## 12. Task D — Python Programming Concept Demonstrations

**Assigned Member:** Yashveena S. Jayaganthan

Task D requires five Python programs demonstrating programming language concepts.

### Planned Demonstrations

| Program | Programming Concept |
|---|---|
| `01_data_types.py` | Python data types and dynamic typing |
| `02_variable_scope.py` | Local and global variable scope |
| `03_variable_binding.py` | Variable binding and reassignment |
| `04_parameter_passing.py` | Parameter passing and object references |
| `05_recursion.py` | Recursive function execution |

Each demonstration should contain:

- Python source code.
- Explanatory comments.
- Relevant input, where applicable.
- Expected output.
- Explanation of the programming language concept.
- Execution evidence from MPLab after integration.

**Folder:** `examples/`

## 13. Task E — Integration and Testing

**Assigned Members:**

- Shaif Ahmad Bin Tufail Ahmad — Integration and coordination.
- Yashveena S. Jayaganthan — Testing and verification.
- Sanchay A/L Ravindran — Error-handling support.

Task E ensures that the Python module works correctly with Group 2's execution controller and the integrated MPLab platform.

### Integration Responsibilities

- Verify the `languages/python/execute` launcher.
- Ensure the launcher has executable permissions.
- Test JSON request and response compatibility.
- Confirm standard input handling.
- Verify output and error classification.
- Check resource limits and sandbox behavior.
- Coordinate with Group 2 and Group 7.
- Record integration issues and fixes.
- Prepare pull requests and testing evidence.

### Planned Test Cases

| Test Case | Expected Result |
|---|---|
| Valid Python program | `success` |
| Python syntax error | `compile_error` |
| Python runtime exception | `runtime_error` |
| Program requiring stdin | Input processed correctly |
| Program exceeding runtime limit | `timeout` |
| Unsupported language | `unsupported_language` at controller boundary |
| Program exceeding output limit | Output restricted to 64 KB |
| Program exceeding memory limit | `runtime_error` |
| Attempted network access | Network access blocked |
| Concurrent execution | Requests handled independently |
| Temporary resource cleanup | No unwanted resources remain |
| Controller integration | Standard JSON response returned |

The tests must be executed and recorded before the implementation can be considered verified.

**Files:**

- `tests/integration_plan.md`
- `tests/test_python_module.py`

**Status:** Integration testing pending.

## 14. Lecturer Question Management

In addition to Python Tasks A–E, Group 4 is responsible for Lecturer Question Management.

**Official Folder:** `services/lecturer/`  
**Development Branch:** `group4/lecturer-questions`

### Assigned Members

| Member | Responsibilities |
|---|---|
| Keertti | Question creation and editing |
| Sanchay | Question retrieval and deletion |
| Liang | Question validation, database storage and QA |
| Shaif | Integration coordination |

### Planned Features

- Create programming questions.
- Retrieve existing questions.
- Edit programming questions.
- Delete questions.
- Validate question information.
- Store and manage question records.
- Support question and test-case retrieval for assessment.

The proposed technologies are Python, SQLite and a REST-style API.

The final question schema and API endpoints require agreement with Groups 3 and 5.

## 15. GitHub Development Workflow

**Official Repository:** https://github.com/lollookka/MPLab

**Python Branch:** `group4/python-executor`

**Lecturer Questions Branch:** `group4/lecturer-questions`

### Contribution Rules

1. Work on development branches rather than directly on `main`.
2. Members should work on their assigned components.
3. Commit changes using descriptive messages.
4. Test changes before requesting integration.
5. Pull requests must use titles beginning with `G4:`.
6. Obtain the required approval before merging.
7. Do not modify another group's assigned folder without agreement.
8. Never commit passwords, API keys, faculty VM credentials or sensitive student data.

### Pull Request Approval Rules (API Specification v1.1)

- Changes limited to `languages/python/` can be approved by a member of Group 4.
- Changes to `services/lecturer/` require approval from Group 5.
- Group 5 is Group 4's official partner group for shared-service pull request reviews.

## 16. Development Status

**Current Phase:** Initial Implementation Preparation

| Component | Status |
|---|---|
| Group member responsibilities | Defined |
| Python development branch | Created |
| Initial folder structure | Created |
| Python module README | Documentation prepared |
| API specification v1.1 | Merged into `main` |
| Group 2 execution controller | Merged into `main` |
| Task A investigation | Content/evidence pending verification |
| Task B installation | Content/evidence pending verification |
| Task C Python execution | Implementation pending verification |
| Task D demonstrations | Implementation pending verification |
| Task E integration and testing | Pending verification |
| Approved sandbox | Pending implementation and verification |

This README documents the planned implementation and responsibilities. It does not indicate that unfinished components have been implemented or successfully tested.

## 17. References

- [MPLab Official Repository](https://github.com/lollookka/MPLab)
- [MPLab API Specification v1.1](../../API_SPEC.md)
- [Group 2 Execution Controller README](../../controller/README.md)
- [Group 2 Controller Design](../../controller/DESIGN.md)
- [Lecturer Question Management Branch](https://github.com/lollookka/MPLab/tree/group4/lecturer-questions/services/lecturer)

---

**Group 4 — Team Fahh**  
WIF3010 Programming Language Paradigms  
Universiti Malaya  
Semester 1, 2026/2027
