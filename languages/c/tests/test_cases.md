# C Module Test Cases

Prepared by: Saufi Husna Binti Mohd Yusri
Group 1 - Syntax Squad
Role: Testing & QA

## Objective

To check whether the C module works correctly and returns
the expected results based on API Specification v1.1.

## Test Cases

| ID | Test Case | Expected Status | Expected Result |
|---|---|---|---|
| TC01 | Valid C code | success | Displays correct output |
| TC02 | Missing semicolon | compile_error | Shows compiler error |
| TC03 | Program crash | runtime_error | Returns non-zero exit code |
| TC04 | Infinite loop | timeout | Stops after the 5-second limit |
| TC05 | Invalid language | unsupported_language | Rejects the language |
| TC06 | Docker unavailable | internal_error | Returns system error |
| TC07 | C code with input | success | Displays expected output |
| TC08 | Return value of 3 | runtime_error | Returns exit code 3 |
| TC09 | Output above 64 KB | success | Limits output to 64 KB |
| TC10 | Memory limit exceeded | runtime_error | Program terminated with non-zero exit code |
| TC11 | Network restriction | runtime_error | Network connection blocked |
| TC12 | Compilation timeout | compile_error | Simulated slow compilation stops after 10 seconds |
| TC13 | Invalid source code type | internal_error | Rejects non-text source code |

## Testing Environment

- Ubuntu (WSL 2)
- Python 3.14.4
- Docker 29.10.1
- GCC 13.5.0

## Results

| ID | Actual Result | Result |
|---|---|---|
| TC01 | Hello MPLab displayed | Pass |
| TC02 | Syntax error detected | Pass |
| TC03 | Exit code 134 | Pass |
| TC04 | Timeout at 5000 ms | Pass |
| TC05 | Invalid language rejected | Pass |
| TC06 | Simulated missing Docker detected | Pass |
| TC07 | Output: 30 | Pass |
| TC08 | Exit code 3 | Pass |
| TC09 | Output: 65536 bytes | Pass |
| TC10 | Exit code 137 | Pass |
| TC11 | Network connection blocked | Pass |
| TC12 | Compilation timeout detected | Pass |
| TC13 | Invalid source code type rejected | Pass |

All 13 automated test cases passed. TC01-TC10 were also tested manually.
