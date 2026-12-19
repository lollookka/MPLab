# Python Execution Module — MPLab

**Course:** WIF3010 Programming Language Paradigms  
**Project:** MPLab — Multi-Language Programming Lab  
**Group:** Group 4 — Team Fahh  
**Programming Language:** Python (CPython)  
**Academic Session:** Semester 1, 2026/2027  
**Institution:** Universiti Malaya  
**API Specification:** Version 1.1 (30 November 2026)

---

## 1. Overview

The Python Execution Module is developed by Group 4 as part of the MPLab multi-language programming platform.

MPLab allows users to write, execute and test programs in ten programming languages. Group 4 is responsible for implementing the Python language module and the shared Lecturer Question Management component.

The Python module receives execution requests from the execution controller developed by Group 2. It runs submitted Python source code inside an isolated execution environment, captures program output and errors, and returns execution results according to the official MPLab API Specification maintained by Group 1.

This module covers Python Tasks A–E, including language investigation, interpreter installation, execution implementation, programming demonstrations, integration and testing.

**Current Status:** Task A investigation and Task B CPython installation have been documented. Task B has been locally verified using CPython 3.13.18 with Docker. The Task C execution and sandbox implementation is present in the repository, with selected execution and sandbox checks completed. Five Task D demonstration programs have been prepared, with execution evidence recorded. Task E automated testing and controller integration checks have been completed in the WSL development environment. The Python module test suite recorded 22 passed tests, while the latest controller integration checker recorded 11 passed, 0 skipped and 0 failed. Test cases TC01–TC16 have been recorded as passed based on the available test results and reviewed evidence. Final documentation review, GitHub submission and faculty VM deployment confirmation remain outstanding.

## 2. Group Members and Responsibilities

Group 4 consists of six members.

| No. | Member | Assigned Responsibilities |
|---|---|---|
| 1 | Shaif Ahmad Bin Tufail Ahmad | Task E Integration and Coordination, Project Coordination, GitHub Management |
| 2 | Keertti A/P Rasanran | Task A Python Language Investigation, Lecturer Question Creation and Editing |
| 3 | Sanchay A/L Ravindran | Task C Output and Error Handling, Lecturer Question Retrieval and Deletion |
| 4 | Yashveena S. Jayaganthan | Task D Five Python Demonstrations, Task E Automated Testing and Verification |
| 5 | Maredu Anes | Task B CPython Installation, Task C Interpreter Execution and Sandbox |
| 6 | Liang Bohao | Lecturer Question Validation, Storage and Quality Assurance |

Group 4 has two separate development responsibilities:

1. **Python Execution Module (Tasks A–E)** — `languages/python/`
2. **Lecturer Question Management** — `services/lecturer/`

Lecturer Question Management is developed separately on the `group4/lecturer-questions` branch.

## 3. Repository Folder Structure

The Python module contains the following files and directories:

```text
languages/python/
├── .dockerignore
├── .gitattributes
├── Dockerfile
├── README.md
├── execute
├── executor.py
├── result_handler.py
├── sandbox.py
├── sandbox_worker.py
├── docs/
│   ├── installation.md
│   ├── investigation.md
│   ├── task_a_evidence/
│   ├── task_b_evidence/
│   ├── task_c_handoff.md
│   ├── task_d_documentation.pdf
│   └── task_d_e_documentation.pdf
├── examples/
│   ├── 01_data_types.py
│   ├── 02_variable_scope.py
│   ├── 03_variable_binding.py
│   ├── 04_parameter_passing.py
│   ├── 05_recursion.py
│   └── task_a/
└── tests/
    ├── integration_plan.md
    ├── test_python_module.py
    ├── verify_cpython.sh
    └── evidence/
        ├── controller_python_full.txt
        ├── controller_python_integration.txt
        ├── python_module_tests.txt
        ├── TC10_network_isolation.txt
        ├── TC11_invalid_response.txt
        ├── TC12_launcher_failure.txt
        └── TC14_container_cleanup.txt
```

### File Responsibilities

| File or Directory | Purpose | Assigned Member |
|---|---|---|
| `README.md` | Python module documentation and development status | Shaif |
| `Dockerfile` | Defines the CPython execution image | Maredu |
| `execute` | Executable entry point used by Group 2's controller | Maredu |
| `executor.py` | Request processing and Python execution coordination | Maredu |
| `result_handler.py` | Output capture, error classification and JSON response formatting | Sanchay |
| `sandbox.py` | Docker sandbox management, resource restrictions and container cleanup | Maredu |
| `sandbox_worker.py` | Performs compilation checks and program execution inside the container | Maredu |
| `docs/investigation.md` | Python language investigation (Task A) | Keertti |
| `docs/installation.md` | CPython installation and verification (Task B) | Maredu |
| `docs/task_c_handoff.md` | Task C implementation and integration handoff | Maredu and Sanchay |
| `docs/task_d_documentation.pdf` | Task D documentation | Yashveena |
| `docs/task_d_e_documentation.pdf` | Combined Task D and Task E demonstration and testing evidence | Yashveena |
| `examples/` | Five Python programming demonstrations | Yashveena |
| `tests/integration_plan.md` | Task E integration plan and test records | Shaif |
| `tests/test_python_module.py` | Automated Python module tests | Yashveena (assigned); latest execution recorded by Shaif |
| `tests/verify_cpython.sh` | CPython installation and environment verification script (Task B) | Maredu |
| `tests/evidence/` | Automated test and controller integration evidence | Shaif |

**Note:** The automated Python module tests have been implemented and executed. The latest recorded run completed with 22 passed tests and no failures. The corresponding test evidence is stored under `tests/evidence/`. The presence of implementation files does not mean that every possible verification requirement has been completed.

## 4. Requirements and Installation

### 4.1 Required Software

The Python module development and verification environment requires:

- CPython 3.13.18 execution image.
- Python 3.10 or later on the host for running the module.
- Docker CLI connected to a Linux Docker engine.
- Linux or Windows Subsystem for Linux 2 (WSL 2).
- Bash or a compatible POSIX shell for the verification scripts.
- Docker engine support for cgroup v2 and CPU, memory, swap and PID limits.
- Visual Studio Code or another suitable code editor.

The Python execution image uses the pinned Docker Official Python 3.13 slim image.

The final Python runtime and deployment environment must be confirmed with Group 10 and faculty IT.

### 4.2 CPython Installation Verification

To verify a local Python interpreter:

```bash
python3 --version
python3 -c "print('Hello from Python')"
```

For Windows installations, the following command may be used:

```powershell
py -3.13 --version
```

The Docker-based CPython installation and verification procedure is documented in:

`docs/installation.md`

The Task B verification script is located at:

`tests/verify_cpython.sh`

A Python virtual environment is used for dependency management and must not be treated as a security sandbox.

## 5. Python Execution Module

### 5.1 Execution Workflow

The Python execution module performs the following operations:

1. Receive an execution request in JSON format through standard input.
2. Read and validate the requested Python source code and input.
3. Check Python syntax before execution.
4. Execute valid Python source code inside an isolated Docker container.
5. Supply standard input when required.
6. Capture standard output and standard error.
7. Detect syntax errors, runtime errors, timeouts and memory-limit termination.
8. Format the execution result according to the official API specification.
9. Return one JSON response through standard output.
10. Remove temporary execution containers and resources.

### 5.2 Integration with Group 2's Controller

The official MPLab API Specification v1.1 defines the module contract in Section 7.

Group 2's execution controller expects the following entry point:

`languages/python/execute`

The controller starts this executable and sends one JSON request through standard input (stdin).

The Python module must return one valid JSON response through standard output (stdout) and exit with code 0.

The response must contain exactly the five fields required by the official API specification.

The module must not print debugging messages or other additional text to stdout.

The `execute` launcher must have executable permissions on the Linux deployment environment.

The executable permission can be set through Git using:

```bash
git add --chmod=+x languages/python/execute
```

### 5.3 Implemented Module Components

**`execute`**

The executable launcher used by Group 2's controller to start the Python module.

**`executor.py`**

Handles request processing, input validation, Python execution coordination and communication with the sandbox.

**`result_handler.py`**

Converts raw execution results into the required JSON response, including output, error messages, execution status, exit code and execution time.

**`sandbox.py`**

Manages disposable Docker containers, execution deadlines, resource restrictions, output limits and container cleanup.

**`sandbox_worker.py`**

Performs Python syntax checking and submitted program execution inside the isolated container.

**`Dockerfile`**

Defines the CPython 3.13.18 image used by the Python execution sandbox.

These implementation components are present in the repository. Selected execution, integration and sandbox verification activities have been performed and are recorded under Task E.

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

Although `stdin` may be optional in the public HTTP API, Group 2's controller always supplies `language`, `source_code` and `stdin` as strings to the language module. If no input is provided, `stdin` is an empty string.

## 7. API Response Format

The Python module must return a JSON object containing exactly five required fields.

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
| `runtime_error` | Program failed during execution or was terminated because of its memory limit |
| `timeout` | Program exceeded the execution time limit |
| `unsupported_language` | Unsupported programming language |
| `internal_error` | Internal module or platform failure |

For `compile_error`, `unsupported_language` and `internal_error`, both `exit_code` and `execution_time_ms` must be `null`.

For `timeout`, `exit_code` must be `null` and `execution_time_ms` must represent the configured execution time limit.

For `runtime_error`, the actual program exit code and execution duration must be reported where available and required by the API contract.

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

The current sandbox implementation configures:

- Disposable Docker containers for execution.
- A Linux Docker environment with cgroup v2.
- A read-only container root filesystem.
- No external network access.
- An unprivileged container user.
- Dropped Linux capabilities.
- Restricted CPU, memory, swap and process usage.
- Temporary filesystems with size restrictions.
- Bounded output capture.
- Container cleanup after execution.

Submitted programs must execute inside the approved isolated environment and must never be executed directly on the development host as an alternative to sandbox execution.

The selected sandbox must be verified before the module is considered ready for handling untrusted student submissions.

**Status:** Sandbox implementation is present. The recorded network-isolation and container-cleanup checks passed. The controlled memory-restriction test returned the expected `runtime_error`, although the precise operating-system out-of-memory mechanism was not independently confirmed. The output restriction test verified a returned output size of exactly 65,536 bytes. Faculty deployment verification remains pending.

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

**Evidence:** `docs/task_a_evidence/`

**Status:** Investigation documentation and supporting evidence are present in the repository. Final review should confirm that all assignment requirements are covered.

## 10. Task B — CPython Installation and Configuration

**Assigned Member:** Maredu Anes

Task B focuses on preparing and verifying the Python interpreter environment.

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

**Documentation:** `docs/installation.md`

**Verification Script:** `tests/verify_cpython.sh`

## 11. Task C — Python Execution and Error Handling

**Assigned Members:** Maredu Anes and Sanchay A/L Ravindran

### Maredu Anes — Interpreter Execution and Sandbox

Responsibilities include:

- Processing Python source code.
- Implementing and maintaining the executable launcher.
- Invoking the Python interpreter.
- Supporting standard input.
- Integrating the Docker sandbox.
- Managing execution time limits.
- Applying resource restrictions.
- Managing temporary execution resources and container cleanup.
- Supporting execution testing.

### Sanchay A/L Ravindran — Output and Error Handling

Responsibilities include:

- Capturing standard output.
- Capturing standard error.
- Detecting execution failures.
- Mapping errors to official API statuses.
- Handling exit codes and execution timing.
- Formatting JSON responses.
- Supporting integration testing and correcting result-handling issues.

The completed module must comply with Group 1's API Specification v1.1.

**Main Files:**

- `execute`
- `executor.py`
- `result_handler.py`
- `sandbox.py`
- `sandbox_worker.py`
- `Dockerfile`

**Handoff Documentation:** `docs/task_c_handoff.md`

**Status:** Implementation files are present. Successful execution, error handling and selected sandbox behaviour have been verified through the recorded Task E tests. Final deployment-environment verification remains pending.

## 12. Task D — Python Programming Concept Demonstrations

**Assigned Member:** Yashveena S. Jayaganthan

Task D requires five Python programs demonstrating programming language concepts.

### Programming Demonstrations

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
- Supporting execution evidence where required.

**Folder:** `examples/`

**Original Documentation:** `docs/task_d_documentation.pdf`

**Combined Demonstration and Testing Evidence:** `docs/task_d_e_documentation.pdf`

**Status:** Five demonstration source files and documentation are present. The five demonstration execution records and screenshots in the combined Task D and Task E document have been reviewed and recorded as PASS under TC16 in the Task E integration plan.

## 13. Task E — Integration and Testing

**Responsible Members:**

- Shaif Ahmad Bin Tufail Ahmad — Integration and Coordination.
- Yashveena S. Jayaganthan — Automated Testing and Verification.

**Supporting Members:**

- Sanchay A/L Ravindran — Output and Error Handling Support.
- Maredu Anes — Executor, Launcher and Sandbox Support.

Task E ensures that the Python module works correctly with Group 2's execution controller and the integrated MPLab platform.

The work is divided into two main responsibilities to avoid duplicated effort.

### 13.1 Shaif Ahmad Bin Tufail Ahmad — Integration and Coordination

Responsibilities include:

1. Maintain the Python module integration plan.
2. Review Group 1's official API Specification v1.1.
3. Review Group 2's controller interface and integration requirements.
4. Verify the `languages/python/execute` entry point.
5. Coordinate Python integration testing with Group 2.
6. Run the controller-level Python integration checks.
7. Verify JSON request and response compatibility.
8. Check that Python is correctly recognised by the controller.
9. Identify and coordinate fixes for integration issues.
10. Review test results and ensure the integration plan is updated.
11. Maintain integration documentation and testing evidence.
12. Coordinate final Task E verification and GitHub pull request preparation.

**Main File:** `tests/integration_plan.md`

### 13.2 Yashveena S. Jayaganthan — Automated Testing and Verification

Assigned responsibilities include:

1. Implement automated tests for the Python execution module.
2. Develop tests using the existing executor and result-handler interfaces.
3. Test successful Python program execution.
4. Test Python syntax errors.
5. Test runtime exceptions.
6. Test standard input handling.
7. Test result formatting and supported execution statuses.
8. Verify expected and actual results.
9. Run the automated Python module test suite.
10. Document test results and provide supporting evidence.
11. Coordinate corrections when automated tests identify problems.

**Main File:** `tests/test_python_module.py`

### 13.3 Supporting Members

**Sanchay A/L Ravindran — Output and Error Handling Support**

- Assist with result-handler corrections.
- Resolve output and error classification issues.
- Support verification of JSON response fields.
- Assist with debugging issues involving execution results.

**Maredu Anes — Executor and Sandbox Support**

- Assist with launcher and executor issues.
- Resolve Docker and sandbox configuration problems.
- Support execution-limit verification.
- Assist with temporary resource and container cleanup issues.

### 13.4 Integration Test Results

The Python module integration and testing activities have been performed using the automated Python module test suite, the existing Group 2 controller integration checker and separate integration evidence.

| Test Case | Testing Area | Result |
|---|---|---|
| TC01 | Successful Python execution | PASS |
| TC02 | Syntax error handling | PASS |
| TC03 | Runtime error handling | PASS |
| TC04 | Standard input handling | PASS |
| TC05 | Empty input line handling | PASS |
| TC06 | Execution timeout | PASS |
| TC07 | Memory restriction behaviour | PASS |
| TC08 | Output restriction | PASS |
| TC09 | Unsupported language handling through the controller | PASS |
| TC10 | Network isolation | PASS |
| TC11 | Invalid module response handling | PASS |
| TC12 | Missing or non-executable launcher handling | PASS |
| TC13 | Concurrent execution | PASS |
| TC14 | Temporary container cleanup | PASS |
| TC15 | Controller-to-Python communication | PASS |
| TC16 | Five Python programming demonstrations | PASS |

The Python module automated test suite recorded:

- 22 passed.
- 0 failed.

The latest controller integration checker recorded:

- 11 passed.
- 0 skipped.
- 0 failed.

The output restriction test submits 70,000 ASCII characters and verifies that the returned stdout is exactly 65,536 bytes.

The controlled memory restriction test returned the expected `runtime_error`. The test does not independently prove the exact operating-system out-of-memory mechanism.

TC05 supplies a newline (`"\n"`) as stdin. This represents an empty input line, not an empty input stream. The tested integer conversion produces a `ValueError`, which is classified as a runtime error.

### 13.5 Existing Integration Testing Support

Group 2 provides an existing controller integration checker:

`controller/tests/integration_check.py`

The Python-specific checker was executed using:

```bash
python3 controller/tests/integration_check.py --lang python
```

The latest execution recorded 11 passed, 0 skipped and 0 failed checks.

The checker covers:

- Language availability.
- CORS compatibility and preflight handling.
- Unsupported language handling.
- Successful Python execution.
- Standard input handling.
- Syntax errors.
- Runtime errors.
- Output restrictions.
- Execution timeouts.
- Concurrent execution requests.
- API response compatibility.

The separate Python module automated tests complement the controller checker by testing the module's execution, request validation and result-handler behaviour.

The controller checker does not independently verify every Python sandbox security requirement. Network isolation, invalid response handling, launcher failure and container cleanup have separate evidence records.

### 13.6 Test Evidence

The Task E evidence is stored under:

`tests/evidence/`

| Evidence File | Description | Recorded Result |
|---|---|---|
| `python_module_tests.txt` | Python module automated test results | 22 passed, 0 failed |
| `controller_python_integration.txt` | Latest controller integration results | 11 passed, 0 skipped, 0 failed |
| `controller_python_full.txt` | Earlier controller integration evidence | 11 passed, 0 skipped, 0 failed |
| `TC10_network_isolation.txt` | Network isolation verification | PASS |
| `TC11_invalid_response.txt` | Invalid module response handling | PASS |
| `TC12_launcher_failure.txt` | Missing and non-executable launcher handling | PASS |
| `TC14_container_cleanup.txt` | Temporary container cleanup verification | PASS |

The combined Task D and Task E demonstration document is available at:

`docs/task_d_e_documentation.pdf`

The document contains the five Python programming demonstrations and their execution evidence.

**Status:** The recorded automated Python module tests and controller integration checks have passed. TC01–TC16 are recorded as PASS in the integration plan based on the available test results, separate integration evidence and reviewed demonstration records. Final documentation review, review of the final verification summary, GitHub submission and confirmation of the faculty deployment environment remain outstanding.

## 14. Lecturer Question Management

In addition to Python Tasks A–E, Group 4 is responsible for Lecturer Question Management.

**Official Folder:** `services/lecturer/`  
**Development Branch:** `group4/lecturer-questions`

### Assigned Members

| Member | Responsibilities |
|---|---|
| Keertti | Question creation and editing |
| Sanchay | Question retrieval and deletion |
| Liang | Question validation, database storage and quality assurance |
| Shaif | Integration coordination and GitHub management |

### Planned Features

- Create programming questions.
- Retrieve existing questions.
- Edit programming questions.
- Archive or manage questions according to the agreed API contract.
- Validate question information.
- Store and manage question records.
- Support question and test-case retrieval for assessment.

The proposed technologies are Python and SQLite, with service interfaces following the agreed API contract.

The final question schema, API endpoints and access-control requirements must follow the official API Specification and agreements with Groups 3, 5 and 6.

Lecturer Question Management is maintained separately from the Python execution module.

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
9. Keep documentation and implementation status accurate.
10. Record actual test results instead of marking unexecuted tests as completed.

### Pull Request Approval Rules (API Specification v1.1)

- Changes limited to `languages/python/` can be approved by a member of Group 4.
- Changes to `services/lecturer/` require approval from Group 5.
- Group 5 is Group 4's official partner group for shared-service pull request reviews.

## 16. Development Status

**Current Phase:** Task E Testing Completed — Final Documentation and Submission

| Component | Current Status |
|---|---|
| Group member responsibilities | Defined |
| Python development branch | Created and synchronised with main |
| Python module folder structure | Created |
| Python module README | Updated |
| API Specification v1.1 | Integrated into main |
| Group 2 execution controller | Integrated into main |
| Task A investigation | Documentation and evidence present; final review required |
| Task B CPython installation | Locally verified using CPython 3.13.18 and Docker |
| Task C Python execution | Implementation files present; selected execution and sandbox checks passed |
| Task D demonstrations | Five demonstration programs and execution evidence available |
| Task E integration plan | Updated with TC01–TC16 results |
| Task E automated Python tests | 22 passed, 0 failed |
| Task E controller integration | 11 passed, 0 skipped, 0 failed |
| Python output restriction | Verified at 65,536 bytes |
| Memory restriction | Expected `runtime_error` received; exact OOM mechanism not independently confirmed |
| Docker sandbox | Implementation present; selected security and resource checks passed |
| Faculty VM deployment | Pending Group 10 and faculty IT confirmation |
| Final Task E verification summary | Prepared; final review pending |
| Final GitHub submission | Pending |

The recorded Task E test cases TC01–TC16 have passed based on the available automated test results, controller integration evidence and reviewed demonstration records.

The development-environment results do not establish that the Python module has been deployed or verified on the approved faculty environment. That confirmation remains pending.

Task E's overall submission still requires final documentation review, review of the final verification summary, GitHub submission and confirmation of the deployment requirement.

## 17. References

- [MPLab Official Repository](https://github.com/lollookka/MPLab)
- [MPLab API Specification v1.1](../../API_SPEC.md)
- [Group 2 Execution Controller README](../../controller/README.md)
- [Group 2 Controller Design](../../controller/DESIGN.md)
- [Group 2 Controller Integration Checker](../../controller/tests/integration_check.py)
- [Python Task C Handoff](docs/task_c_handoff.md)
- [Python Installation Documentation](docs/installation.md)
- [Original Task D Documentation](docs/task_d_documentation.pdf)
- [Combined Task D and Task E Evidence](docs/task_d_e_documentation.pdf)
- [Lecturer Question Management Branch](https://github.com/lollookka/MPLab/tree/group4/lecturer-questions)

---

**Group 4 — Team Fahh**  
WIF3010 Programming Language Paradigms  
Universiti Malaya  
Semester 1, 2026/2027