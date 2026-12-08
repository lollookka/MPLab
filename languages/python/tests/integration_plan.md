
# Task E — Python Module Integration and Testing Plan

**Course:** WIF3010 Programming Language Paradigms  
**Project:** MPLab — Multi-Language Programming Lab  
**Group:** Group 4 — Team Fahh  
**Component:** Python Execution Module  
**Task:** E — Integration and Testing  
**Responsible Members:** Shaif Ahmad Bin Tufail Ahmad and Yashveena S. Jayaganthan  
**Supporting Member:** Sanchay A/L Ravindran  
**API Specification:** Version 1.1 (30 November 2026)

## 1. Introduction

Task E focuses on integrating Group 4's Python execution module with the shared MPLab platform and verifying that the module works according to the official execution API specification.

The Python module is developed under `languages/python/` and must communicate with Group 2's execution controller.

The integration process will verify that the module receives execution requests, runs Python code in an approved isolated environment, handles program output and errors, and returns responses in the required JSON format.

**Current Status:** Integration planning in progress. Actual Python module integration and testing are pending implementation of the required components.

## 2. Objectives

The objectives of Task E are:

1. Verify that the Python module communicates correctly with Group 2's execution controller.
2. Ensure the module follows Group 1's official API Specification v1.1.
3. Validate JSON request and response formats.
4. Test Python program execution and standard input handling.
5. Verify error classification and execution status values.
6. Verify execution limits and approved sandbox restrictions.
7. Identify and resolve integration issues.
8. Record test results and execution evidence.

## 3. Components Involved

| Component | Group | Responsibility |
|---|---|---|
| Execution API specification | Group 1 | Define request, response, status and resource limits |
| Execution controller | Group 2 | Route requests to the correct language module |
| Python execution module | Group 4 | Execute Python code and return standardized results |
| Frontend interface | Group 3 | Allow users to submit programs and view execution results |
| Integration testing | Group 7 | Verify integrated platform behavior |

## 4. Python Module Structure

The relevant implementation files are:

```text id="di14id"
languages/python/
├── execute
├── executor.py
├── result_handler.py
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

| File | Responsibility |
|---|---|
| `execute` | Entry point for the execution controller |
| `executor.py` | Python execution, input handling and sandbox integration |
| `result_handler.py` | Output capture, error handling and JSON response |
| `examples/` | Python programming-language demonstrations |
| `tests/test_python_module.py` | Automated Python module tests |
| `tests/integration_plan.md` | Integration procedure and planned test cases |

## 5. Integration Workflow

The intended execution workflow is:

1. A user submits Python source code using the MPLab frontend.
2. Group 3's frontend sends a request to `POST /api/execute`.
3. Group 2's controller receives the request.
4. The controller selects the Python module based on the `language` field.
5. The controller launches `languages/python/execute`.
6. The controller passes the JSON execution request through stdin.
7. The Python module processes and executes the submitted program inside an approved sandbox.
8. The Python module captures the output, errors, execution status and runtime.
9. The module returns one JSON response through stdout.
10. The controller returns the result to the frontend.

The module must exit with code 0 after producing its valid JSON response.

## 6. API Integration Requirements

### 6.1 Request Format

The Python module must accept a JSON object containing three string fields.

```json id="x0nkbz"
{
  "language": "python",
  "source_code": "print('Hello MPLab')",
  "stdin": ""
}
```

The controller always supplies all three fields to the module.

### 6.2 Response Format

The Python module must return exactly the five required fields.

```json id="weo5x8"
{
  "status": "success",
  "stdout": "Hello MPLab\n",
  "stderr": "",
  "exit_code": 0,
  "execution_time_ms": 12
}
```

This is an illustrative successful response. The actual execution time must be obtained from testing.

### 6.3 Supported Status Values

The module must follow the official status definitions:

- `success`
- `compile_error`
- `runtime_error`
- `timeout`
- `unsupported_language`
- `internal_error`

For syntax errors, the expected status is `compile_error`.

For runtime exceptions, the expected status is `runtime_error`.

For programs exceeding the runtime limit, the expected status is `timeout`.

Unsupported language values are normally rejected by Group 2's controller.

## 7. Execution Limits

The Python module must follow the execution limits defined in `API_SPEC.md`.

| Resource | Limit | Expected Behavior |
|---|---|---|
| Syntax checking / compilation | 10 seconds | Return `compile_error` if exceeded |
| Program execution | 5 seconds | Return `timeout` if exceeded |
| Memory | 256 MB | Return `runtime_error` if exceeded |
| Output size | 64 KB | Truncate excess output |
| Network access | Blocked | Prevent access from submitted programs |
| Total module response | 30 seconds | Controller returns `internal_error` if module does not respond |

The module must execute submitted code in an approved isolated environment.

Testing resource limits must be conducted using controlled tests in the approved sandbox, not by executing untrusted programs directly on the development host.

## 8. Planned Test Cases

| Test ID | Test Scenario | Expected Result | Status |
|---|---|---|---|
| TC01 | Valid Python program | `success` | Not Run |
| TC02 | Python syntax error | `compile_error` | Not Run |
| TC03 | Python runtime exception | `runtime_error` | Not Run |
| TC04 | Program requiring stdin | Correct input processed | Not Run |
| TC05 | Empty standard input | Request handled correctly | Not Run |
| TC06 | Program exceeds runtime limit | `timeout` | Not Run |
| TC07 | Program exceeds memory limit | `runtime_error` | Not Run |
| TC08 | Program exceeds output limit | Output restricted to 64 KB | Not Run |
| TC09 | Unsupported language via controller | `unsupported_language` | Not Run |
| TC10 | Attempted network access | Network access blocked | Not Run |
| TC11 | Malformed module response | Controller returns `internal_error` | Not Run |
| TC12 | Missing/non-executable launcher | Controller returns `internal_error` | Not Run |
| TC13 | Multiple concurrent requests | Independent responses | Not Run |
| TC14 | Temporary resource cleanup | No unwanted resources remain | Not Run |
| TC15 | Controller-to-Python communication | Valid JSON response returned | Not Run |
| TC16 | Python demonstrations | Five examples execute correctly | Not Run |

The actual results will be recorded after the module has been implemented.

## 9. Integration Testing Procedure

### Phase 1 — Planning

1. Review Group 1's API Specification v1.1.
2. Review Group 2's execution controller README and interface.
3. Identify the Python module entry point.
4. Prepare test scenarios and expected results.
5. Prepare integration documentation.

**Status:** Can be performed before Python implementation.

### Phase 2 — Module Verification

After Maredu and Sanchay complete their implementation:

1. Review `execute`, `executor.py` and `result_handler.py`.
2. Verify the executable launcher.
3. Confirm the Python module follows the official JSON contract.
4. Run controlled module tests.
5. Check output and error handling.
6. Verify sandbox resource restrictions and cleanup.

**Status:** Pending implementation.

### Phase 3 — Controller Integration

After the Python module is functional:

1. Prepare the approved Linux/WSL testing environment.
2. Ensure required dependencies and sandbox configuration are available.
3. Start Group 2's execution controller.
4. Submit Python execution requests through `POST /api/execute`.
5. Verify response status and all five JSON fields.
6. Confirm the Python module is correctly connected through `GET /api/languages`.
7. Investigate and resolve integration failures.

**Status:** Pending module implementation and approved environment.

### Phase 4 — Final Verification

1. Run all planned applicable test cases.
2. Record actual results.
3. Identify failed test cases.
4. Coordinate fixes with relevant members.
5. Retest after corrections.
6. Record final results and screenshots.
7. Coordinate final integration with Group 2 and Group 7.

**Status:** Pending.

## 10. Test Evidence

The final testing evidence should include:

- Interpreter and execution environment details.
- Successful Python execution results.
- Syntax error results.
- Runtime error results.
- Standard input results.
- Execution timeout verification.
- Resource limit and sandbox verification.
- JSON request and response compatibility.
- Controller integration evidence.
- Five Python demonstration results.

Each test record should include its test ID, date, expected result, actual result, pass/fail status and evidence.

Planned tests are not considered passed until their actual results have been verified.

## 11. Member Responsibilities

| Member | Task E Responsibilities |
|---|---|
| Shaif Ahmad Bin Tufail Ahmad | Prepare integration plan, coordinate integration, review results and documentation |
| Yashveena S. Jayaganthan | Develop automated test cases, execute tests and document results |
| Sanchay A/L Ravindran | Support output/error verification and correct result handling |
| Maredu Anes | Support executor integration, launcher verification and sandbox configuration |

## 12. Expected Deliverables

Task E should produce:

1. Completed integration plan.
2. Automated Python module test cases.
3. Verified Python module integration with Group 2's controller.
4. Recorded execution and error-handling results.
5. Verification of required resource limits.
6. Integration testing evidence.
7. Documented issues and corrections.
8. Final integration verification results.

## 13. Current Progress

| Activity | Status |
|---|---|
| Review official API contract | Completed for planning |
| Identify module integration entry point | Completed for planning |
| Prepare integration and test plan | In Progress |
| Implement Python execution module | Pending teammate implementation |
| Implement automated module tests | Pending |
| Verify controller integration | Pending |
| Record final test results | Pending |
| Complete Task E | Not Yet Completed |

The plan will be updated as implementation and testing progress.

## 14. References

- [MPLab Repository](https://github.com/lollookka/MPLab)
- [Official API Specification v1.1](../../../API_SPEC.md)
- [Group 2 Controller README](../../../controller/README.md)
- [Python Execution Module README](../README.md)

---

**Group 4 — Team Fahh**  
WIF3010 Programming Language Paradigms  
Universiti Malaya  
Semester 1, 2026/2027
