# API Specification Review

Prepared by: Saufi Husna (24063606)

## Request Fields

- language
- source_code
- stdin

## Response Fields

- status
- stdout
- stderr
- exit_code
- execution_time_ms

## Status Values

- success
- compile_error
- runtime_error
- timeout
- unsupported_language
- internal_error

## Execution Limits

- Compilation: 10 seconds
- Execution: 5 seconds
- Memory: 256 MB
- Output: 64 KB
- Network access: blocked

## Testing Plan

Prepare test cases for each status and compare the
actual results with API Specification v1.1.
