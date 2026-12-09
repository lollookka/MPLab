Ruby Module

Owner: Group 7
Language: Ruby
Interpreter: Ruby 3.4
Execution Environment: Docker

1. Overview

The Ruby Module is part of MPLab, an online multi-language programming and assessment platform.

It receives a JSON request through standard input, executes Ruby source code inside an isolated Docker container, and returns a JSON response through standard output.

2. Requirements

* Python 3 (runs the shared sandbox runner)
* Docker Desktop or Docker Engine
* Docker daemon running

3. Installation and Setup

Clone the MPLab repository:

git clone https://github.com/lollookka/MPLab.git
cd MPLab

Pull the official Ruby Docker image:

docker pull ruby:3.4-slim

Verify the image:

docker run --rm ruby:3.4-slim ruby --version

4. How the Module Works

languages/ruby/execute runs the shared Docker sandbox runner that every MPLab language uses (see languages/README.md). For Ruby it checks the syntax with `ruby -c main.rb` in one ruby:3.4-slim container, then runs `ruby main.rb` in a second container where the source is read-only.

5. Request Format

Example request:

{
  "language": "ruby",
  "source_code": "puts 10 + 20",
  "stdin": ""
}

* language: Must be "ruby".
* source_code: Ruby source code to execute.
* stdin: Optional standard input. Defaults to an empty string.

6. Response Format

Example successful response:

{
  "status": "success",
  "stdout": "30\n",
  "stderr": "",
  "exit_code": 0,
  "execution_time_ms": 169
}

Supported status values:

* success
* compile_error
* runtime_error
* timeout
* unsupported_language
* internal_error

7. Execution Limits

The Docker execution environment applies the following restrictions:

Resource	Limit
Execution time	5 seconds
Compilation timeout	10 seconds
Memory	256 MB
CPU	1 CPU
Output	64 KB
Network	Disabled
Process count	64

Additional Docker restrictions include a read-only root filesystem, dropped Linux capabilities, and disabled privilege escalation.

8. Running the Module

Run the executor from the MPLab repository root:

printf '%s' '{"language":"ruby","source_code":"puts 10 + 20","stdin":""}' | languages/ruby/execute

Expected output:

{
  "status": "success",
  "stdout": "30\n",
  "stderr": "",
  "exit_code": 0,
  "execution_time_ms": 169
}

The execution time may vary.

9. Automated Testing

Run the Ruby smoke tests (success with stdin, syntax error, runtime error):

python3 tests/smoke_all_languages.py ruby

10. Integration

The module communicates using JSON through standard input and standard output.

The controller runs languages/ruby/execute, pipes the request to its stdin and reads the response from its stdout.

## Security Verification Results

The Ruby execution environment was tested using Docker.

1. Memory Limit (256 MB)
   Result: Passed.
   Docker confirmed OOMKilled: true and Exit Code: 137.

2. Network Isolation
   Result: Passed.
   External network connection was blocked with Errno::ENETUNREACH.

3. Execution Timeout (5 seconds)
   Result: Passed.
   Infinite loop was terminated after 5 seconds.

4. Container Cleanup
   Result: Passed.
   No remaining execution containers were found after timeout.

All four security verification tests passed successfully.

⸻

Group 7 – Ruby Module
MPLab Project 2026/2027