# Task E — Python Module Integration and Testing Plan

**Course:** WIF3010 Programming Language Paradigms  
**Project:** MPLab — Multi-Language Programming Lab  
**Group:** Group 4 — Team Fahh  
**Component:** Python Execution Module  
**Task:** E — Integration and Testing  
**Responsible Members:** Shaif Ahmad Bin Tufail Ahmad and Yashveena S. Jayaganthan  
**Supporting Members:** Sanchay A/L Ravindran and Maredu Anes  
**API Specification:** Version 1.1 (30 November 2026)

---

## 1. Introduction

Task E focuses on integrating Group 4's Python execution module with the shared MPLab platform and verifying that the module operates according to the official execution API Specification v1.1.

The Python module is developed under `languages/python/` and communicates with Group 2's execution controller.

The integration process verifies that the Python module receives execution requests, executes Python source code inside an approved isolated environment, handles standard input and program output, identifies execution errors, and returns responses in the required JSON format.

The Python execution module already contains its main implementation components, including the executable launcher, executor, result handler and Docker sandbox. Task E focuses on validating these components individually and as part of the integrated MPLab platform.

**Current Status:** Integration planning has been prepared. The Python executor and sandbox implementation are present in the repository. Automated Python module testing and final controller integration verification remain pending.

## 2. Objectives

The objectives of Task E are:

1. Verify that the Python module communicates correctly with Group 2's execution controller.
2. Ensure that the module follows Group 1's official API Specification v1.1.
3. Validate JSON request and response compatibility.
4. Test successful Python program execution and standard input handling.
5. Verify syntax error and runtime error classification.
6. Verify execution time, memory and output restrictions.
7. Verify that the sandbox blocks external network access.
8. Verify independent concurrent execution requests.
9. Confirm that temporary execution containers and resources are cleaned up.
10. Identify and resolve integration issues.
11. Record actual test results and supporting evidence.
12. Prepare final integration documentation and verification results.

## 3. Components Involved

| Component | Group | Responsibility |
|---|---|---|
| Execution API Specification | Group 1 | Define request, response, status and resource limits |
| Execution Controller | Group 2 | Receive requests and route them to the correct language module |
| Python Execution Module | Group 4 | Execute Python programs and return standardized results |
| Frontend Interface | Group 3 | Allow users to submit programs and view execution results |
| Integration Testing | Group 7 | Verify integrated platform behavior |
| Deployment Environment | Group 10 and Faculty IT | Confirm the approved deployment environment |

## 4. Python Module Structure

The main files involved in Task E are:

```text
languages/python/
├── Dockerfile
├── execute
├── executor.py
├── result_handler.py
├── sandbox.py
├── sandbox_worker.py
├── docs/
│   └── task_c_handoff.md
└── tests/
    ├── integration_plan.md
    ├── test_python_module.py
    └── verify_cpython.sh
```

### 4.1 File Responsibilities

| File | Responsibility | Assigned Member |
|---|---|---|
| `execute` | Entry point used by Group 2's controller | Maredu |
| `executor.py` | Request processing, Python execution and sandbox coordination | Maredu |
| `result_handler.py` | Output capture, error classification and JSON formatting | Sanchay |
| `sandbox.py` | Docker container management, resource restrictions, execution deadlines and cleanup | Maredu |
| `sandbox_worker.py` | Python syntax checking and submitted program execution inside the container | Maredu |
| `Dockerfile` | Defines the CPython execution image | Maredu |
| `tests/test_python_module.py` | Automated Python module tests | Yashveena |
| `tests/integration_plan.md` | Integration planning, execution records and evidence tracking | Shaif |
| `controller/tests/integration_check.py` | Existing controller-level integration checker | Group 2 |

The presence of implementation files does not mean that all components have passed their final verification tests.

## 5. Integration Workflow

The intended execution workflow is:

1. A user submits Python source code through the MPLab frontend.
2. Group 3's frontend sends an execution request to `POST /api/execute`.
3. Group 2's controller receives the request.
4. The controller identifies the requested language using the `language` field.
5. The controller launches `languages/python/execute`.
6. The controller passes the JSON execution request through standard input (stdin).
7. The Python module validates the request and coordinates execution.
8. The sandbox performs syntax checking and runs valid Python source code inside a disposable Docker container.
9. The Python module captures standard output, standard error, execution status, exit code and execution time.
10. `result_handler.py` formats the result according to the official API specification.
11. The module returns exactly one JSON response through standard output (stdout).
12. Group 2's controller returns the execution result to the frontend.

The Python module must exit with code 0 after producing its valid JSON response.

Internal debugging messages must be written to the module's standard error rather than standard output.

## 6. API Integration Requirements

### 6.1 Request Format

The Python module receives a JSON object containing three string fields.

Example request:

```json
{
  "language": "python",
  "source_code": "print('Hello MPLab')",
  "stdin": ""
}
```

| Field | Type | Description |
|---|---|---|
| `language` | String | Programming language identifier; must be `python` |
| `source_code` | String | Python source code to execute |
| `stdin` | String | Standard input supplied to the submitted program |

The official API allows `stdin` to be omitted from the HTTP request, with an empty string as its default. However, Group 2's controller supplies all three fields to the language module.

### 6.2 Response Format

The Python module must return exactly the five required fields.

Example successful response:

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

| Field | Description |
|---|---|
| `status` | Execution result status |
| `stdout` | Normal program output |
| `stderr` | Compiler, syntax or runtime error messages |
| `exit_code` | Program exit code or `null` |
| `execution_time_ms` | Program execution duration in milliseconds or `null` |

### 6.3 Supported Status Values

The Python module must follow the official status definitions:

- `success`
- `compile_error`
- `runtime_error`
- `timeout`
- `unsupported_language`
- `internal_error`

The expected classifications are:

| Situation | Expected Status |
|---|---|
| Program completes successfully | `success` |
| Python syntax validation fails | `compile_error` |
| Program exits with a non-zero code | `runtime_error` |
| Program exceeds the execution time limit | `timeout` |
| Language is not supported | `unsupported_language` |
| Internal module or platform failure | `internal_error` |

The module response must follow the `exit_code` and `execution_time_ms` requirements in API Specification v1.1.

## 7. Execution Limits and Sandbox Requirements

The Python module must follow the execution limits defined in `API_SPEC.md`, Section 4.

| Resource | Limit | Expected Behaviour |
|---|---|---|
| Syntax checking / compilation | 10 seconds | Return `compile_error` if the compilation limit is exceeded |
| Program execution | 5 seconds | Return `timeout` if the execution limit is exceeded |
| Memory | 256 MB | Return `runtime_error` if the memory limit is exceeded |
| Output size | 64 KB | Truncate excess output |
| Network access | Blocked | Prevent external network access from submitted programs |
| Total module response | 30 seconds | Controller returns `internal_error` if the module does not respond within the overall deadline |

Compile time and program execution time are measured separately. The API's `execution_time_ms` field measures the program execution stage.

The current sandbox implementation includes:

- Disposable Docker containers.
- Linux Docker engine and cgroup v2 requirements.
- A read-only container root filesystem.
- Disabled external network access.
- An unprivileged container user.
- Dropped Linux capabilities.
- CPU, memory, swap and process restrictions.
- Restricted temporary filesystems.
- Bounded output capture.
- Container cleanup after execution.

Testing of resource restrictions must be conducted using controlled tests in the approved sandbox. Submitted programs must not be executed directly on the development host.

**Verification Status:** Sandbox implementation is present. Runtime, resource-limit, network-isolation and cleanup verification remain pending.

## 8. Test Cases and Responsibilities

The following test cases cover the main Python module requirements and controller integration requirements.

All test cases initially remain marked as `NOT RUN`. Each status must be updated only after the test has been executed and its result verified.

### 8.1 Test Case Assignment

| Test ID | Test Scenario | Expected Result | Responsible Member | Status |
|---|---|---|---|---|
| TC01 | Execute a valid Python program | `success` with correct stdout | Yashveena | NOT RUN |
| TC02 | Execute Python source containing a syntax error | `compile_error` | Yashveena | NOT RUN |
| TC03 | Execute Python source that raises a runtime exception | `runtime_error` | Yashveena | NOT RUN |
| TC04 | Execute a program requiring standard input | Correct input is processed and displayed | Yashveena | NOT RUN |
| TC05 | Execute a program with empty standard input | Request handled correctly | Yashveena | NOT RUN |
| TC06 | Execute a program exceeding the runtime limit | `timeout` | Yashveena, with Maredu supporting sandbox issues | NOT RUN |
| TC07 | Execute a controlled program exceeding the memory limit | `runtime_error` | Yashveena, with Maredu supporting sandbox issues | NOT RUN |
| TC08 | Execute a program exceeding the output limit | Output restricted to 64 KB | Yashveena, with Sanchay supporting result handling | NOT RUN |
| TC09 | Submit an unsupported language through the controller | `unsupported_language` | Shaif | NOT RUN |
| TC10 | Verify attempted external network access from the sandbox | External network access blocked | Shaif, with Maredu supporting sandbox issues | NOT RUN |
| TC11 | Verify controller handling of an invalid module response | Controller returns `internal_error` | Shaif, coordinating with Group 2 | NOT RUN |
| TC12 | Verify controller handling of a missing or non-executable launcher | Controller returns `internal_error` | Shaif, coordinating with Group 2 | NOT RUN |
| TC13 | Send multiple execution requests concurrently | Requests handled independently | Shaif | NOT RUN |
| TC14 | Verify temporary container and resource cleanup | No unwanted execution containers remain | Shaif, with Maredu supporting sandbox issues | NOT RUN |
| TC15 | Verify complete controller-to-Python communication | Valid JSON response returned through the controller | Shaif | NOT RUN |
| TC16 | Execute the five Python programming demonstrations | All five demonstrations produce their expected results | Yashveena | NOT RUN |

### 8.2 Test Ownership

**Shaif Ahmad Bin Tufail Ahmad — Integration and Coordination**

Responsible for:

- TC09 — Unsupported language through the controller.
- TC10 — Network isolation verification.
- TC11 — Invalid module response handling.
- TC12 — Missing or non-executable launcher handling.
- TC13 — Concurrent execution.
- TC14 — Temporary resource cleanup.
- TC15 — Controller-to-Python integration.

Shaif also maintains the integration plan, coordinates with Group 2, reviews overall API compatibility and records integration evidence.

**Yashveena S. Jayaganthan — Automated Testing and Verification**

Responsible for:

- TC01 — Successful Python execution.
- TC02 — Syntax error handling.
- TC03 — Runtime error handling.
- TC04 — Standard input handling.
- TC05 — Empty standard input.
- TC06 — Execution timeout.
- TC07 — Memory restriction.
- TC08 — Output restriction.
- TC16 — Five Python demonstrations.

Yashveena is responsible for implementing the Python-specific automated tests in `tests/test_python_module.py` and recording their actual results.

**Supporting Members**

- Sanchay supports output capture, error classification, response formatting and TC08 corrections where necessary.
- Maredu supports executor, launcher, Docker configuration, sandbox resource restrictions and cleanup issues.

### 8.3 Existing Controller Integration Checker

Group 2 provides an existing integration testing script:

`controller/tests/integration_check.py`

This script should be reused for appropriate controller-level checks.

It already includes checks for:

- `GET /api/languages`.
- CORS compatibility.
- Controller error response format.
- Unsupported language handling.
- Successful execution.
- Standard input processing.
- Compilation or syntax errors.
- Runtime errors.
- Output limits.
- Execution timeouts, unless skipped.
- Concurrent execution requests.

The checker also validates the structure and required values of execution responses.

**Important:** The existing controller checker does not independently verify every Python sandbox security requirement. Memory enforcement, network isolation, cleanup and special controller failure scenarios require additional verification.

The Python module automated tests and controller integration tests should complement each other rather than unnecessarily duplicate the same test work.

## 9. Integration Testing Procedure

Testing is divided into five phases.

### Phase 1 — Planning and Preparation

Responsibilities:

- Review Group 1's API Specification v1.1.
- Review Group 2's controller README and module contract.
- Review the existing Python implementation.
- Identify test scenarios and expected results.
- Assign the test cases between Shaif and Yashveena.
- Prepare evidence and test-result documentation.

Relevant documents:

- `API_SPEC.md`
- `controller/README.md`
- `languages/python/README.md`
- `languages/python/docs/task_c_handoff.md`

**Status:** Integration planning prepared.

### Phase 2 — Environment and Module Verification

Prepare the Linux or WSL 2 environment with the required Linux Docker engine and cgroup v2 support.

From the repository root, build the Python Docker image:

```bash
docker build -t mplab-cpython-task-c:3.13 languages/python
```

Run a raw executor smoke check:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=languages/python python3 -c 'from executor import run_request; print(run_request({"language":"python","source_code":"print(input())","stdin":"hello\n"}))'
```

Run the integrated Python module entry point:

```bash
printf '%s' '{"language":"python","source_code":"print(input())","stdin":"hello\n"}' | languages/python/execute
```

Expected behaviour:

- The module accepts one JSON request.
- Python source code executes inside the sandbox.
- Standard input is supplied correctly.
- The result is returned as one JSON object.
- The response contains exactly five required fields.
- The module exits with code 0 after returning its JSON response.
- No debugging messages are printed to stdout.

The final verification must confirm the actual output and status rather than relying only on successful command execution.

**Status:** Pending execution and recorded evidence.

### Phase 3 — Automated Python Module Testing

**Responsible Member:** Yashveena S. Jayaganthan

Tasks:

1. Implement automated Python module tests in `tests/test_python_module.py`.
2. Cover successful program execution.
3. Test syntax and runtime errors.
4. Verify standard input handling.
5. Verify result-handler formatting and status classification.
6. Test applicable execution limits in the controlled Docker sandbox.
7. Run the automated test suite.
8. Record actual test results and evidence.

The tests should use the existing executor and result-handler interfaces.

Tests that require Docker must be clearly separated from unit tests that can run without Docker.

**Status:** Automated test implementation pending.

### Phase 4 — Controller Integration Testing

**Responsible Member:** Shaif Ahmad Bin Tufail Ahmad

After module verification:

1. Confirm that Docker and the required Python execution image are available.
2. Build the Group 2 execution controller.
3. Run the controller integration checker.
4. Confirm that Python appears as an available language.
5. Submit Python execution requests through `POST /api/execute`.
6. Verify successful responses and error classifications.
7. Verify the five response fields.
8. Verify standard input and output.
9. Review any failed or skipped cases.
10. Coordinate fixes with Maredu, Sanchay or Group 2 where required.

From the repository root, run the Python-specific integration checks:

```bash
python3 controller/tests/integration_check.py --lang python --skip-slow
```

The `--skip-slow` option skips the five-second timeout scenario.

After the normal checks have been reviewed, run the Python-specific checks without skipping the timeout test:

```bash
python3 controller/tests/integration_check.py --lang python
```

The controller checker builds the controller automatically when it starts without a supplied URL.

For the full platform integration check, the following command can also be used:

```bash
python3 controller/tests/integration_check.py
```

The full platform check tests all connected languages, so results must be interpreted according to which language modules are available.

**Status:** Pending execution and recorded evidence.

### Phase 5 — Final Verification and Documentation

Responsibilities:

1. Review all test results.
2. Identify failed, skipped or blocked cases.
3. Coordinate corrections with the relevant members.
4. Retest cases affected by corrections.
5. Record the final results in the test matrix.
6. Save relevant command output and screenshots.
7. Review API compatibility.
8. Confirm that the evidence supports the recorded results.
9. Prepare the final Task E verification summary.
10. Coordinate the Python module pull request with Group 4.

**Status:** Pending completion of the preceding phases.

## 10. Test Evidence and Result Recording

All test evidence should be organised under:

`languages/python/tests/evidence/`

The evidence directory should use a consistent naming structure.

Example:

```text
tests/
├── integration_plan.md
├── test_python_module.py
├── verify_cpython.sh
└── evidence/
    ├── TC01_successful_execution.txt
    ├── TC02_syntax_error.txt
    ├── TC03_runtime_error.txt
    ├── TC04_standard_input.txt
    ├── TC05_empty_input.txt
    ├── TC06_timeout.txt
    ├── TC07_memory_limit.txt
    ├── TC08_output_limit.txt
    ├── TC09_unsupported_language.txt
    ├── TC10_network_isolation.txt
    ├── TC11_invalid_response.txt
    ├── TC12_launcher_failure.txt
    ├── TC13_concurrent_execution.txt
    ├── TC14_container_cleanup.txt
    ├── TC15_controller_integration.txt
    └── TC16_python_demonstrations/
```

The evidence directory is a planned structure and should be created when the first test evidence is collected.

### 10.1 Required Test Record Information

Each completed test should include:

| Information | Description |
|---|---|
| Test ID | Original test case identifier, such as TC01 |
| Test Date | Date the test was performed |
| Test Environment | Operating system, Docker and relevant software versions |
| Expected Result | Result defined in this integration plan |
| Actual Result | Output or behaviour observed during testing |
| Test Status | PASS, FAIL, SKIP or BLOCKED |
| Evidence | Relevant output file, screenshot or log |
| Remarks | Issues found or corrective actions required |

### 10.2 Test Status Definitions

| Status | Meaning |
|---|---|
| PASS | Test executed and all expected results were verified |
| FAIL | Test executed but did not meet its expected result |
| NOT RUN | Test has not yet been executed |
| SKIP | Test was deliberately skipped, with a reason recorded |
| BLOCKED | Test cannot proceed because a dependency or environment requirement is unavailable |

A test must not be marked as PASS based solely on code inspection or the existence of an implementation file.

## 11. Member Responsibilities

| Member | Task E Responsibilities |
|---|---|
| Shaif Ahmad Bin Tufail Ahmad | Integration plan, controller-level testing, integration coordination, test-result review, documentation and GitHub management |
| Yashveena S. Jayaganthan | Automated Python module tests, functional verification, test execution and test evidence |
| Sanchay A/L Ravindran | Supporting output/error verification, result-handler corrections and JSON response validation |
| Maredu Anes | Supporting executor integration, launcher verification, Docker configuration and sandbox resource verification |

### 11.1 Work Division

The two main Task E responsibilities are kept separate:

**Integration and Coordination — Shaif**

Focuses on testing the Python module as part of the integrated MPLab platform.

**Automated Testing and Verification — Yashveena**

Focuses on implementing and running the Python-specific automated test suite.

Both members should communicate test failures and coordinate with Maredu and Sanchay when issues involve their Task C components.

## 12. Expected Deliverables

Task E should produce:

1. Completed Python module integration plan.
2. Automated Python module test suite.
3. Verified Python module entry point and JSON response compatibility.
4. Successful integration with Group 2's execution controller.
5. Recorded execution and error-handling test results.
6. Verification of applicable execution limits and sandbox restrictions.
7. Verification of concurrent execution and resource cleanup.
8. Supporting integration testing evidence.
9. Documented integration issues and corrections.
10. Final Task E integration verification summary.

## 13. Current Progress

The following table records the current known progress. It must be updated as implementation and testing continue.

| Activity | Current Status |
|---|---|
| Review official API Specification v1.1 | Completed for planning |
| Identify Python module entry point | Completed |
| Review Group 2 controller integration requirements | Completed for planning |
| Prepare integration and test plan | Prepared; execution records pending |
| Python executor implementation | Main implementation files present |
| Docker sandbox implementation | Present; final verification pending |
| Implement automated Python module tests | Pending |
| Run Python module smoke tests | Pending |
| Run controller integration checks | Pending |
| Verify memory and network restrictions | Pending |
| Verify container cleanup | Pending |
| Test five Python demonstrations | Pending verification |
| Record integration evidence | Pending |
| Complete Task E | Not yet completed |

The implementation and verification statuses must be updated using actual test results.

Task E will only be considered completed after the required tests have been executed, relevant failures have been resolved or documented, and supporting evidence has been reviewed.

## 14. References

- [MPLab Official Repository](https://github.com/lollookka/MPLab)
- [Official API Specification v1.1](../../../API_SPEC.md)
- [Group 2 Controller README](../../../controller/README.md)
- [Group 2 Controller Design](../../../controller/DESIGN.md)
- [Group 2 Controller Integration Checker](../../../controller/tests/integration_check.py)
- [Python Execution Module README](../README.md)
- [Python Task C Handoff](../docs/task_c_handoff.md)
- [Python Installation Documentation](../docs/installation.md)

---

**Group 4 — Team Fahh**  
WIF3010 Programming Language Paradigms  
Universiti Malaya  
Semester 1, 2026/2027
