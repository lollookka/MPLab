# C Module Testing

Prepared by Saufi Husna.

## Files

- test_cases.md - Test cases and testing results.
- test_executor.py - Automated C module tests.
- api_checker.py - Checks all five API response fields and their data types.
- API_Review.md - API specification review.

## Requirements

- Python 3
- Docker
- GCC 13 Docker image

## Run Tests

From the project root, run:

python3 languages/c/tests/test_executor.py

## Results

All 13 automated C module tests passed.

The automated tests validate the API response format and
expected results. Invalid JSON responses are recorded as
failed tests without stopping the remaining tests.

TC12 uses a simulated slow compilation to verify the
10-second compilation timeout.
