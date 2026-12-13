# Haskell through `POST /api/execute`: real request and response pairs
Recorded by `run_task_e.py` against the controller on http://127.0.0.1:50533.

## Successful execution

Request:

```json
{
  "language": "haskell",
  "source_code": "main :: IO ()\nmain = putStrLn \"Hello, MPLab!\"",
  "stdin": ""
}
```

Response (HTTP 200):

```json
{
  "status": "success",
  "stdout": "Hello, MPLab!\n",
  "stderr": "",
  "exit_code": 0,
  "execution_time_ms": 214
}
```

## Standard input

Request:

```json
{
  "language": "haskell",
  "source_code": "main = do\n  name <- getLine\n  putStrLn (\"Hello, \" ++ name)",
  "stdin": "Yuzhe\n"
}
```

Response (HTTP 200):

```json
{
  "status": "success",
  "stdout": "Hello, Yuzhe\n",
  "stderr": "",
  "exit_code": 0,
  "execution_time_ms": 264
}
```

## Compilation error (type error)

Request:

```json
{
  "language": "haskell",
  "source_code": "main = putStrLn (1 :: Int)",
  "stdin": ""
}
```

Response (HTTP 200):

```json
{
  "status": "compile_error",
  "stdout": "",
  "stderr": "\nMain.hs:1:18: error: [GHC-83865]\n    • Couldn't match type ‘Int’ with ‘[Char]’\n      Expected: String\n        Actual: Int\n    • In the first argument of ‘putStrLn’, namely ‘(1 :: Int)’\n      In the expression: putStrLn (1 :: Int)\n      In an equation for ‘main’: main = putStrLn (1 :: Int)\n  |\n1 | main = putStrLn (1 :: Int)\n  |                  ^^^^^^^^\n",
  "exit_code": null,
  "execution_time_ms": null
}
```

## Runtime error

Request:

```json
{
  "language": "haskell",
  "source_code": "main = print (head ([] :: [Int]))",
  "stdin": ""
}
```

Response (HTTP 200):

```json
{
  "status": "runtime_error",
  "stdout": "",
  "stderr": "program: Prelude.head: empty list\nCallStack (from HasCallStack):\n  error, called at libraries/base/GHC/List.hs:1644:3 in base:GHC.List\n  errorEmptyList, called at libraries/base/GHC/List.hs:87:11 in base:GHC.List\n  badHead, called at libraries/base/GHC/List.hs:83:28 in base:GHC.List\n  head, called at Main.hs:1:15 in main:Main\n",
  "exit_code": 1,
  "execution_time_ms": 214
}
```

## Timeout

Request:

```json
{
  "language": "haskell",
  "source_code": "import Control.Monad\nmain = forever (return ())",
  "stdin": ""
}
```

Response (HTTP 200):

```json
{
  "status": "timeout",
  "stdout": "",
  "stderr": "",
  "exit_code": null,
  "execution_time_ms": 5000
}
```
