# Week 7 Go Retest

Prepared by: Saufi Husna
Tested commit: 98ddaab

## 1. Go Setup

Installed Go 1.26.8 and followed the updated build
instructions provided by Group 6.

```bash
docker build -t mplab-go languages/go
go build -o languages/go/executor languages/go/executor.go
```

## 2. Testing Commands

```bash
python3 controller/tests/integration_check.py --lang go --concurrency 4
python3 controller/tests/integration_check.py --lang php haskell prolog go --concurrency 4
python3 controller/tests/integration_check.py --concurrency 4
```

## 3. Results

| Test | Passed | Failed |
|---|---:|---:|
| Go retest | 11 | 0 |
| PHP, Haskell, Prolog, Go | 29 | 0 |
| All 10 languages | 65 | 0 |

Test logs: [Week 7 Evidence](evidence/week7/)

## 4. Findings

The missing Go executor issue from Week 6 was resolved
after following Group 6's build instructions.

All seven previous failures passed during retesting.
The full integration test also passed without failures.
