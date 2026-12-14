Ruby Module

Owner: Group 7
Language: Ruby
Docker Image: mplab-ruby:3.4
Execution Environment: Docker

1. Overview

The Ruby Module is part of MPLab, an online multi-language programming and assessment platform.

It receives a JSON request through standard input, executes Ruby source code inside an isolated Docker container, and returns a JSON response through standard output.

2. Requirements

* Ruby interpreter on the host machine (Ruby 3.4 is not required on the host).
* Docker Desktop or Docker Engine.
* Docker daemon running.

The Docker image provides the Ruby 3.4 runtime used to execute student programs.

3. Installation and Setup

Clone the MPLab repository:

git clone https://github.com/lollookka/MPLab.git
cd MPLab

Build the Ruby Docker image:

docker build -t mplab-ruby:3.4 ./languages/ruby

Verify the image:

docker run --rm mplab-ruby:3.4 ruby --version

4. How the Module Works

The execution process consists of the following steps:

1. Read a JSON request from standard input.
2. Validate the requested language and input fields.
3. Save the Ruby source code into a temporary file.
4. Check Ruby syntax inside a Docker container.
5. Execute the Ruby program inside a separate Docker container.
6. Capture standard output and standard error independently.
7. Enforce output, execution-time and resource limits.
8. Convert the output into valid UTF-8 and return a JSON response.
9. Clean up temporary files and execution containers.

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
stdout	64 KB
stderr	64 KB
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

Run the Ruby module tests:

ruby tests/ruby_executor_test.rb

The test suite covers:

1. Normal execution
2. Runtime errors
3. Syntax errors
4. Standard input
5. Unsupported languages
6. Execution timeout
7. Output size limit
8. UTF-8 output truncation
9. Independent stdout and stderr limits

10. Integration

The Ruby Module communicates using JSON through standard input and standard output.

The controller can invoke languages/ruby/execute as a subprocess and pass the execution request through standard input. The JSON response is returned through standard output.

For the integration workflow, refer to API_SPEC.md, Section 5.2 (How a Language Module Plugs In).

Security Verification Results

The Ruby execution environment was tested using Docker.

1. Memory Limit (256 MB)
    Result: Passed.
    Docker confirmed OOMKilled: true and exit code 137.
2. Network Isolation
    Result: Passed.
    External network connection was blocked with Errno::ENETUNREACH.
3. Execution Timeout (5 seconds)
    Result: Passed.
    Infinite loop was terminated after the configured execution limit.
4. Container Cleanup
    Result: Passed.
    No remaining execution containers were found after timeout testing.

All four security verification tests passed successfully.

⸻

Group 7 – Ruby Module
MPLab Project 2026/2027