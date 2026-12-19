# Task E — Final Verification Summary

**Course:** WIF3010 Programming Language Paradigms
**Project:** MPLab — Multi-Language Programming Lab
**Group:** Group 4 — Team Fahh
**Component:** Python Execution Module
**Task:** E — Integration and Testing
**Responsible Members:** Shaif Ahmad Bin Tufail Ahmad and Yashveena S. Jayaganthan
**API Specification:** Version 1.1 (30 November 2026)

---

## 1. Overview

This document summarises the Python execution module integration and testing activities completed under Task E.

The verification covers automated Python module testing, controller integration, request and response validation, execution restrictions, sandbox behaviour and the five Python programming demonstrations.

Testing was performed in the WSL development environment using Docker's Linux engine.

## 2. Test Environment

| Component | Environment |
|---|---|
| Operating System | Ubuntu through WSL 2 |
| Container Platform | Docker Desktop Linux engine |
| Docker Cgroup | Version 2 |
| Python Execution Image | `mplab-cpython-task-c:3.13` |
| Python Runtime | CPython 3.13.18 |
| Repository Branch | `group4/python-executor` |

The Python execution image was built successfully using:

```bash
docker build -t mplab-cpython-task-c:3.13 languages/python
```

## 3. Automated Python Module Tests

The Python module automated test suite was executed using:

```bash
python3 -m unittest discover -s languages/python/tests -p "test_python_module.py" -v
```

### Test Results

| Result | Count |
|---|---:|
| Passed | 22 |
| Failed | 0 |
| Total | 22 |

The suite covers:

- Successful Python execution.
- Syntax error handling.
- Runtime error handling.
- Standard input processing.
- Empty input line handling.
- Execution timeout.
- Memory restriction behaviour.
- Output restriction.
- Unsupported language handling.
- Invalid JSON requests.
- Request validation.
- Result-handler response formatting.

The output restriction test submitted 70,000 ASCII characters and verified that the returned output was exactly 65,536 bytes.

The memory restriction test returned the expected `runtime_error`. The test does not independently confirm the precise operating-system out-of-memory mechanism.

**Evidence:** `evidence/python_module_tests.txt`

## 4. Controller Integration Testing

The Group 2 controller integration checker was executed using:

```bash
python3 controller/tests/integration_check.py --lang python
```

### Test Results

| Result | Count |
|---|---:|
| Passed | 11 |
| Skipped | 0 |
| Failed | 0 |
| Total | 11 |

The integration checker covered:

- Language availability.
- CORS preflight handling.
- Controller 404 fallback.
- Unsupported language handling.
- Successful Python execution.
- Standard input processing.
- Compilation errors.
- Runtime errors.
- Output restrictions.
- Execution timeouts.
- Concurrent execution requests.

**Evidence:** `evidence/controller_python_integration.txt`

## 5. Test Case Summary

| Test ID | Test Scenario | Result |
|---|---|---|
| TC01 | Successful Python execution | PASS |
| TC02 | Syntax error handling | PASS |
| TC03 | Runtime error handling | PASS |
| TC04 | Standard input handling | PASS |
| TC05 | Empty input line handling | PASS |
| TC06 | Execution timeout | PASS |
| TC07 | Memory restriction behaviour | PASS |
| TC08 | Output restriction | PASS |
| TC09 | Unsupported language through controller | PASS |
| TC10 | Network isolation | PASS |
| TC11 | Invalid module response handling | PASS |
| TC12 | Missing or non-executable launcher | PASS |
| TC13 | Concurrent execution | PASS |
| TC14 | Temporary container cleanup | PASS |
| TC15 | Controller-to-Python communication | PASS |
| TC16 | Five Python programming demonstrations | PASS |

TC07 confirms the expected `runtime_error`, but does not independently prove the exact operating-system memory termination mechanism.

TC08 verifies that the returned output is exactly 65,536 bytes.

TC16 is supported by the combined Task D and Task E documentation containing the five demonstration execution records.

## 6. Evidence Files

The supporting evidence is stored under `languages/python/tests/evidence/`.

| Evidence File | Description |
|---|---|
| `python_module_tests.txt` | Automated Python module test results |
| `controller_python_integration.txt` | Latest controller integration test results |
| `controller_python_full.txt` | Earlier controller integration evidence |
| `TC10_network_isolation.txt` | Network isolation test |
| `TC11_invalid_response.txt` | Invalid module response test |
| `TC12_launcher_failure.txt` | Missing and non-executable launcher tests |
| `TC14_container_cleanup.txt` | Temporary container cleanup test |

Additional demonstration evidence:

`languages/python/docs/task_d_e_documentation.pdf`

The integration plan is maintained at:

`languages/python/tests/integration_plan.md`

## 7. Outstanding Items and Limitations

The following items remain outstanding:

1. Final review of all Task E documentation and evidence.
2. Confirmation of the approved faculty VM deployment environment by Group 10 and faculty IT.
3. Final GitHub submission and pull request review.

The current test results were obtained in the WSL development environment. They do not establish successful deployment or verification on the faculty VM.

The memory restriction test confirmed the expected `runtime_error`, but the exact operating-system out-of-memory mechanism was not independently asserted.

## 8. Conclusion

The recorded Python module automated test suite completed with 22 passed tests and no failures.

The latest controller integration checker completed with 11 passed tests, zero skipped tests and zero failed tests.

Test cases TC01–TC16 are recorded as PASS based on the available automated results, separate integration evidence and reviewed demonstration documentation.

The Python module has demonstrated successful execution and integration with the MPLab controller in the development environment.

Final documentation review, GitHub submission and approved faculty deployment-environment confirmation remain outstanding.

---

**Group 4 — Team Fahh**
WIF3010 Programming Language Paradigms
Universiti Malaya
Semester 1, 2026/2027