
# Task A: Python Language Investigation

- **Course:** WIF3010 - Programming Language Paradigms
- **Project:** MPLab
- **Group:** 4 (Team Fahh)
- **Programming Language:** Python
- **Responsibility:** Member 2

## Introduction

This investigation examines the programming paradigms, language characteristics, implementation methods, execution process, data types, variable binding, scope, type checking, error handling, and runtime requirements of Python.

The purpose of this investigation is to establish the technical foundation for integrating Python into the MPLab programming learning and assessment platform.

## A1. Programming Paradigms and Characteristics

### A1.1 Overview of Python

Python is a high-level, general-purpose, dynamically typed programming language. It supports multiple programming paradigms, allowing developers to select different programming approaches according to the problem being solved.

Python supports procedural, object-oriented, and functional programming [1, 7].

### A1.2 Procedural Programming

Procedural programming is an approach within the imperative paradigm that organizes programs into procedures or functions. Instructions are executed in a sequence to perform a specific task.

Python supports procedural programming through functions, variables, selection statements, and iterative statements.

Example:

```python
def calculate_sum(a, b):
    return a + b

result = calculate_sum(5, 7)
print(result)
```

Expected output:

```text
12
```

This example demonstrates procedural programming by organizing the calculation into a reusable function.

### A1.3 Object-Oriented Programming (OOP)

Object-oriented programming organizes programs around classes and objects. Objects combine data and behaviour through attributes and methods.

Python supports object-oriented concepts such as encapsulation, inheritance, polymorphism, and abstraction.

Example:

```python
class Calculator:
    def add(self, a, b):
        return a + b

calculator = Calculator()
print(calculator.add(5, 7))
```

Expected output:

```text
12
```

The Calculator class defines a method called add(). An object is created from the class to perform the calculation.

### A1.4 Functional Programming

Functional programming emphasizes computation through functions and encourages reducing mutable state and side effects.

Python supports functional programming through first-class functions, lambda expressions, and higher-order functions such as map() and filter().

Example:

```python
numbers = [1, 2, 3, 4]
squared = list(map(lambda x: x ** 2, numbers))
print(squared)
```

Expected output:

```text
[1, 4, 9, 16]
```

This example applies a function to each element of a list without modifying the original list.

Python supports functional programming but is not a purely functional programming language.

### A1.5 Main Characteristics of Python

| Characteristic | Description |
| --- | --- |
| High-level language | Provides abstractions that reduce the need to manage low-level hardware operations. |
| Multi-paradigm | Supports procedural, object-oriented, and functional programming. |
| Dynamic typing | Types are associated with objects, and names can be rebound to objects of different types during execution. |
| Readability | Uses clear syntax and indentation to define code blocks. |
| Automatic memory management | CPython manages memory using reference counting and cyclic garbage collection. |
| Portability | Python programs can run on supported operating systems when compatible interpreters and dependencies are available. |
| Extensive standard library | Provides built-in modules for common programming tasks. |
| Bytecode-based execution | CPython compiles source code into bytecode before executing it. |

### A1.6 Programming Language Evaluation

Based on the programming language evaluation criteria introduced in Lecture 01 [1, 2], Python can be evaluated as follows:

- **Readability:** Python uses relatively simple syntax and indentation to improve code readability.
- **Writability:** Python provides high-level data structures and reusable functions that simplify software development.
- **Reliability:** Python provides exception handling and runtime type checking. However, dynamic typing means that some type errors are detected only during execution.
- **Cost:** Python is freely available and open-source. Its extensive libraries can reduce development and maintenance effort, although execution performance depends on the workload and implementation.

### A1.7 Comparison with Compiled Languages

Unlike conventional ahead-of-time compiled languages such as C and C++, CPython normally compiles Python source code into bytecode, which is executed by its virtual machine.

C and C++ typically compile source code into native machine code before execution.

Python's execution approach provides flexibility and supports rapid development, making it suitable for educational programming platforms such as MPLab.

### A1.8 Relevance to MPLab

Python's readable syntax, multiple programming paradigms, and straightforward execution process make it suitable for teaching and assessing programming concepts.

Through MPLab, students can practise procedural, object-oriented, and functional programming while the Python execution module processes their submitted code and captures the resulting output.

## A2. Compiler / Interpreter Implementation

### A2.1 Python Implementation

Python is a programming language with several implementations, including CPython, PyPy, Jython, and IronPython.

CPython is the standard and most widely used implementation of Python. It is primarily implemented in the C programming language [7].

CPython is the proposed implementation for the Python execution module in MPLab.

### A2.2 Compilation and Interpretation

Programming language implementation methods include compilation, pure interpretation, and hybrid implementation [1, 2].

CPython uses a combination of compilation and interpretation. Instead of directly translating Python source code into native machine code, CPython normally compiles the source code into an intermediate representation called bytecode.

The bytecode is then executed by the Python Virtual Machine (PVM).

Therefore, although Python is commonly described as an interpreted language, CPython also performs a compilation stage before execution.

### A2.3 Python Bytecode

Bytecode is a set of intermediate instructions generated from Python source code.

These instructions represent operations such as loading values, performing calculations, storing variables, and calling functions.

Python provides the dis module in its standard library, which allows developers to inspect bytecode instructions [11].

Example:

```python
import dis

def add(a, b):
    return a + b

dis.dis(add)
```

This program displays the bytecode instructions generated for the add() function.

The exact instructions and their offsets may differ depending on the CPython version.

### A2.4 Python Virtual Machine (PVM)

The Python Virtual Machine is the execution mechanism within CPython that processes bytecode instructions.

Its responsibilities include:

- Executing bytecode instructions.
- Performing arithmetic and logical operations.
- Managing function calls.
- Accessing Python objects and variables.
- Supporting runtime exception handling.

The PVM allows Python programs to execute without requiring the user to manually compile source code into a native executable file.

### A2.5 Comparison of Implementation Methods

| Language | Typical implementation | Execution approach |
| --- | --- | --- |
| C | Ahead-of-time compilation | Native machine code |
| C++ | Ahead-of-time compilation | Native machine code |
| Java | Bytecode compilation and JVM execution | Interpretation and JIT compilation |
| Python (CPython) | Bytecode compilation and interpretation | Python Virtual Machine |

### A2.6 Python Version for MPLab

The Group 4 Python Execution Module README identifies Python 3.13 as the proposed version for preliminary local development [18]. Separately, the Task A demonstration environment uses CPython 3.14.10 on Windows, as documented in Section A6.4.

The Task B member, Maredu Anes, also reported preliminary interpreter testing with CPython 3.14.10 on Ubuntu through Windows Subsystem for Linux (WSL) [20]. These are distinct development and testing environments; they should not be presented as one confirmed deployment configuration.

The final Python version and faculty virtual machine configuration remain pending confirmation.

The development and deployment environments should use compatible Python versions to ensure consistent execution and assessment results.

### A2.7 Relevance to MPLab

Understanding CPython's implementation is important for developing the MPLab Python execution module.

The execution module must be able to invoke the Python interpreter, execute submitted source code, capture standard output and standard error, and report execution failures.

A consistent Python runtime environment is necessary to ensure reliable assessment of student submissions.

## A3. Source-Code Execution Process

### A3.1 Overview

The execution of Python source code in CPython involves several stages, including lexical analysis, syntax analysis, abstract syntax tree generation, bytecode compilation, and bytecode execution.

These stages transform human-readable source code into instructions that can be executed by the Python Virtual Machine (PVM).

### A3.2 Lexical Analysis

Lexical analysis is the process of converting characters in the source code into a sequence of tokens [1, 3, 10].

The lexical analyzer, also known as a tokenizer, identifies lexemes and classifies them into lexical categories such as identifiers, operators, keywords, and literals.

Example:

```python
total = 5 + 7
```

The source code contains the following main tokens:

| Lexeme | Token category |
| --- | --- |
| total | Identifier |
| = | Assignment operator |
| 5 | Integer literal |
| + | Arithmetic operator |
| 7 | Integer literal |

Python's tokenizer also recognizes indentation and line boundaries, which are important for determining the structure of Python programs.

### A3.3 Syntax Analysis

Syntax analysis is performed by a syntax analyzer, also known as a parser.

The parser examines the sequence of tokens to determine whether the source code follows Python's grammatical rules [1, 3].

Unlike lexical analysis, which focuses on individual tokens, syntax analysis focuses on the relationships between tokens and the overall program structure.

Example of valid syntax:

```python
total = 5 + 7
```

Example of invalid syntax:

```python
total = 5 +
```

The second example produces a SyntaxError because the arithmetic expression is incomplete.

### A3.4 Abstract Syntax Tree (AST)

An Abstract Syntax Tree is a hierarchical representation of the syntactic structure of a program.

CPython's parser produces an AST that represents the operations and relationships within the source code.

Python provides the ast module for inspecting the AST [12].

Example:

```python
import ast

source_code = "total = 5 + 7"
tree = ast.parse(source_code)

print(ast.dump(tree, indent=4))
```

The resulting AST represents an assignment operation containing a target variable and an addition expression.

### A3.5 Bytecode Compilation

After syntax analysis and AST generation, CPython performs additional compilation steps and generates a code object containing bytecode instructions.

Bytecode represents intermediate instructions rather than native machine code.

Python may cache compiled bytecode for imported modules in .pyc files within the __pycache__ directory.

Caching allows compatible bytecode to be reused when the module is imported again.

### A3.6 Bytecode Execution

The Python Virtual Machine executes the generated bytecode instructions.

During execution, CPython performs operations such as:

- Loading and storing object references.
- Performing arithmetic calculations.
- Evaluating conditional expressions.
- Executing loops and function calls.
- Handling runtime exceptions.
- Producing program output.

Example:

```python
num1 = 5
num2 = 7
total = num1 + num2

print("The sum is:", total)
```

Expected output:

```text
The sum is: 12
```

### A3.7 Python Source-Code Execution Diagram

```mermaid
flowchart TD
    A[Python Source Code - .py] --> B[Lexical Analysis]
    B --> C[Sequence of Tokens]
    C --> D[Syntax Analysis - Parser]
    D --> E[Abstract Syntax Tree - AST]
    E --> F[Bytecode Compilation]
    F --> G[Python Bytecode]
    G --> H[Python Virtual Machine]
    H --> I[Program Output]

    B -->|Invalid lexical structure| J[Syntax Error]
    D -->|Invalid syntax| J
    F -->|Invalid program structure| J
    H -->|Unhandled exception| K[Runtime Error]
```

Figure 1: Simplified CPython source-code execution process. (Author's illustration based on references [3, 10, 11, 12].)

The diagram illustrates how Python source code is transformed into tokens, an abstract syntax tree, and bytecode before execution.

Errors detected during source-code analysis or compilation prevent normal execution, while runtime errors occur during program execution.

### A3.8 Relevance to MPLab

When a student submits Python source code through MPLab, the Python execution module invokes the configured Python interpreter.

The interpreter processes and executes the submitted source code.

The execution module should capture:

- Standard output (stdout).
- Standard error (stderr).
- Process exit code.
- Execution time.
- Timeout status, where applicable.

These results allow MPLab to distinguish successful execution from syntax errors, runtime errors, and execution timeouts.

The captured output can then be provided to the assessment module for comparison with the expected output.

## A4. Data Types, Variable Binding and Scope

### A4.1 Data Types in Python

A data type defines a collection of data objects and the operations that can be performed on those objects [1, 5].

Python provides several built-in data types that allow developers to represent and manipulate different kinds of information.

Unlike statically typed languages, Python does not require explicit variable type declarations.

### A4.2 Built-in Data Types

| Category | Data type | Example |
| --- | --- | --- |
| Integer | int | 10 |
| Floating-point | float | 3.14 |
| Complex number | complex | 7 + 3j |
| Boolean | bool | True |
| String | str | "Hello" |
| List | list | [1, 2, 3] |
| Tuple | tuple | (1, 2, 3) |
| Dictionary | dict | {"name": "Ali"} |
| Set | set | {1, 2, 3} |
| Range | range | range(5) |
| Null value | NoneType | None |

Python provides the type() function to determine the type of an object during execution.

Example:

```python
age = 21
price = 10.50
name = "Python"
is_valid = True
numbers = [1, 2, 3]

print(type(age).__name__)
print(type(price).__name__)
print(type(name).__name__)
print(type(is_valid).__name__)
print(type(numbers).__name__)
```

Expected output:

```text
int
float
str
bool
list
```

### A4.3 Mutable and Immutable Data Types

Python objects can be classified as mutable or immutable [8].

Mutable objects can be modified after they are created. Immutable objects cannot be modified after creation.

| Mutable types | Immutable types |
| --- | --- |
| list | int |
| dict | float |
| set | complex |
| bytearray | bool |
| | str |
| | tuple |

Example:

```python
numbers = [1, 2, 3]
numbers.append(4)

print(numbers)
```

Expected output:

```text
[1, 2, 3, 4]
```

The list is mutable because its contents can be changed without creating a new list.

In contrast, operations that appear to modify an immutable object produce or refer to another object instead.

### A4.4 Variable Binding

A binding is an association between an entity and an attribute, such as a variable and its value or type [1, 4].

In Python, assignment binds a name to an object. The object has a type, identity, and value.

Python uses dynamic typing, which allows a name to be rebound to objects of different types during execution.

Example:

```python
value = 100
print(value, type(value).__name__)

value = "Python"
print(value, type(value).__name__)
```

Expected output:

```text
100 int
Python str
```

Initially, the name value refers to an integer object. It is later rebound to a string object.

The integer object itself does not change into a string.

### A4.5 Name Binding and Scope Resolution

Name binding is the association of a name with an object. In Python, an assignment statement binds or rebinds a name to the object on the right-hand side. This happens during program execution.

For example, a name can first refer to an integer object and later be rebound to a string object. This behavior is related to Python's dynamic typing.

Python uses lexical scoping to determine where names can be resolved. The scope of a function is determined by the program's source-code structure, rather than by the sequence of function calls at runtime.

Therefore, dynamic typing, runtime name binding, and lexical scoping describe different aspects of Python. Python does not use dynamic scoping for ordinary function name resolution.

### A4.6 Variable Scope

Scope refers to the region of a program in which a name is visible or accessible [1, 4, 9].

For ordinary function name resolution, Python follows the LEGB rule:

- Local (L): Names defined inside the current function.
- Enclosing (E): Names defined in enclosing functions.
- Global (G): Names defined at the module level.
- Built-in (B): Predefined names provided by Python.

Python generally searches these scopes in the LEGB order when resolving a name.

### A4.7 Local and Global Scope

A local variable is defined within a function and is normally accessible within that function.

A global variable is defined at the module level and can be accessed from functions in that module.

Example:

```python
message = "Global"

def display():
    message = "Local"
    print(message)

display()
print(message)
```

Expected output:

```text
Local
Global
```

The local name message inside display() is separate from the global name message.

Python also provides the global keyword for rebinding a global name from inside a function.

Example:

```python
count = 0

def increment():
    global count
    count += 1

increment()
print(count)
```

Expected output:

```text
1
```

### A4.8 Enclosing and Built-in Scope

An enclosing scope exists when a function is defined inside another function.

Example:

```python
def outer():
    message = "Enclosing"

    def inner():
        print(message)

    inner()

outer()
```

Expected output:

```text
Enclosing
```

The inner function accesses the message defined in the enclosing outer function.

Python also provides the nonlocal keyword for rebinding a name in an enclosing function scope.

Built-in scope contains predefined names such as print(), len(), type(), and range().

### A4.9 Scope and Lifetime

Scope and lifetime are related but different concepts.

Scope determines where a name can be accessed, while lifetime describes how long an entity exists during program execution.

Local bindings are normally created when a function is called. Objects may continue to exist after the function returns if other references to them remain.

CPython uses automatic memory management, including reference counting and cyclic garbage collection, to reclaim objects that are no longer needed.

### A4.10 Parameter Passing in Python

Python uses a parameter-passing mechanism commonly known as pass-by-object-sharing or call-by-sharing [6, 7].

When an argument is passed to a function, the function parameter is bound to the same object as the supplied argument.

The effect of operations on a parameter depends on whether the object is mutable or immutable. Reassigning a parameter does not change the caller's original binding, regardless of the object's mutability.

#### Immutable Object Example

```python
def change_number(number):
    number = 20

value = 10
change_number(value)
print(value)
```

Expected output:

```text
10
```

Reassigning the local parameter does not change the original binding outside the function.

#### Mutable Object Example

```python
def add_item(items):
    items.append(4)

numbers = [1, 2, 3]
add_item(numbers)
print(numbers)
```

Expected output:

```text
[1, 2, 3, 4]
```

The function modifies the same list object that is referenced by the caller.

Understanding parameter passing is important when developing functions and evaluating Python programs submitted through MPLab.

### A4.11 Relevance to MPLab

Understanding Python data types, variable binding, and scope is important when executing and assessing student submissions.

Students may submit programs involving:

- Numerical calculations.
- String manipulation.
- Lists and dictionaries.
- Functions and local variables.
- Global variables.
- Nested functions.

The Python execution module must allow these language features to operate according to Python's semantics.

Student submissions should be executed in isolated environments so that variables and program state from one submission do not interfere with another submission.

This supports consistent and reliable assessment within MPLab.

## A5. Type Checking and Error Handling

### A5.1 Type Checking

Type checking is the process of ensuring that operands used in an operation have compatible data types [1, 5].

Programming languages use type checking to detect invalid operations and improve program reliability.

Type checking can generally be classified into static type checking and dynamic type checking.

### A5.2 Static and Dynamic Type Checking

| Type checking | Description |
| --- | --- |
| Static type checking | Type compatibility is primarily checked before program execution. |
| Dynamic type checking | Type compatibility is checked during program execution. |

Languages such as C, C++, and Java primarily use static type checking.

Python uses dynamic type checking because types are associated with objects rather than permanently assigned to variable names.

Example:

```python
value = 10
print(type(value).__name__)

value = "Hello"
print(type(value).__name__)
```

Expected output:

```text
int
str
```

The same name can refer to objects of different types during program execution.

### A5.3 Strong Typing and Type Compatibility

Dynamic typing and strong typing describe different properties of a programming language. Dynamic typing means that type compatibility is checked during program execution. Strong typing refers to how a language handles operations involving incompatible types.

Python is dynamically typed and is commonly described as strongly typed because it generally does not silently convert unrelated types to make an invalid operation succeed [1, 5, 13].

Example:

```python
number = 10
message = "5"

print(number + message)
```

Expected result:

```text
TypeError
```

Python does not automatically convert the string into an integer for this operation.

However, Python supports certain implicit conversions between compatible numeric types.

Example:

```python
result = 10 + 2.5
print(result)
```

Expected output:

```text
12.5
```

The integer and floating-point values are compatible for this arithmetic operation.

### A5.4 Explicit Type Conversion

Python provides built-in functions for converting values between compatible data types.

Common type conversion functions include:

- int()
- float()
- str()
- bool()
- list()
- tuple()

Example:

```python
number = 10
message = "5"

result = number + int(message)
print(result)
```

Expected output:

```text
15
```

The int() function explicitly converts the string into an integer before the addition operation.

### A5.5 Optional Type Annotations

Python supports optional type annotations that allow developers to describe expected data types.

Example:

```python
def add(a: int, b: int) -> int:
    return a + b

print(add(5, 7))
```

Expected output:

```text
12
```

Type annotations improve readability and support static analysis tools such as mypy and Pyright.

However, Python does not automatically enforce these annotations during normal runtime execution [7].

### A5.6 Types of Programming Errors

Python programs may encounter syntax errors, runtime errors, and logical errors.

| Error category | Description | Example |
| --- | --- | --- |
| Syntax error | Source code violates Python's grammatical rules. | Missing colon after an if statement. |
| Runtime error | An exception occurs during program execution. | Division by zero. |
| Logical error | The program executes but produces an incorrect result. | Using subtraction instead of addition. |

#### Syntax Error Example

```python
if 10 > 5
    print("Valid")
```

Expected result:

```text
SyntaxError
```

The colon is missing after the if condition.

The source code cannot be executed normally because it does not follow Python's syntax rules.

#### Runtime Error Example

```python
result = 10 / 0
print(result)
```

Expected result:

```text
ZeroDivisionError
```

The source code is syntactically valid, but an exception occurs during execution.

#### Logical Error Example

```python
a = 5
b = 7

result = a - b
print(result)
```

Actual output:

```text
-2
```

Intended output:

```text
12
```

The program executes successfully but produces an incorrect result because the wrong arithmetic operator is used.

### A5.7 Common Python Exceptions

| Exception | Description |
| --- | --- |
| SyntaxError | Invalid Python syntax. |
| IndentationError | Incorrect indentation structure. |
| TypeError | An operation is applied to an incompatible type. |
| ValueError | An argument has an inappropriate value. |
| NameError | A referenced name cannot be resolved. |
| ZeroDivisionError | Division or modulo by zero. |
| IndexError | A sequence index is outside its valid range. |
| KeyError | A dictionary key does not exist. |
| FileNotFoundError | A requested file cannot be found. |
| ModuleNotFoundError | A requested module cannot be located. |

### A5.8 Exception Handling

Python provides exception handling mechanisms that allow programs to respond to errors during execution [13].

The main exception handling keywords are:

- try: Contains statements that may raise exceptions.
- except: Handles specified exceptions.
- else: Executes when the try block completes without raising an exception.
- finally: Executes when control leaves the try statement, whether an exception occurs or not.
- raise: Explicitly raises an exception.

Example:

```python
try:
    result = 10 / 0
    print(result)

except ZeroDivisionError:
    print("Cannot divide by zero.")

finally:
    print("Execution completed.")
```

Expected output:

```text
Cannot divide by zero.
Execution completed.
```

The exception is handled by the except block, allowing the program to continue without an unhandled ZeroDivisionError.

The finally block performs the final operation.

### A5.9 Relevance to MPLab

Type checking and error handling are important for evaluating Python programs submitted by students.

The Python execution module should distinguish between successful execution, syntax errors, unhandled runtime exceptions, and execution timeouts.

For successful execution, the assessment module can compare the actual output with the expected output.

Logical errors may not generate exceptions and therefore require appropriate test cases to detect incorrect results.

The execution module should capture standard output, standard error, and process exit status to provide useful information to the assessment module.

These mechanisms support reliable execution, automated assessment, and meaningful feedback for students using MPLab.

## A6. Runtime Requirements and Dependencies

### A6.1 Python Runtime Environment

A runtime environment provides the software and system resources required to execute a program.

For Python, the runtime environment includes the Python interpreter, standard library, operating system, and any additional dependencies required by the program.

CPython is the proposed interpreter for the MPLab Python execution module.

### A6.2 CPython Installation Requirements

The basic requirements for executing Python programs include:

- A compatible operating system.
- An installed CPython interpreter.
- Sufficient memory and processing resources.
- Sufficient storage for Python and program files.
- Appropriate execution permissions.
- Required libraries and dependencies.

Python can be downloaded from the official Python website [17]:

https://www.python.org/downloads/

A compatible interpreter must be available before Python source code can be executed.

### A6.3 Supported Operating Systems

Python supports multiple operating systems, making it suitable for cross-platform development.

| Operating system | Description |
| --- | --- |
| Windows | Supports Python installation and local development using PowerShell or Command Prompt. |
| Linux | Supports Python execution through the terminal and is commonly used for server environments. |
| macOS | Supports Python installation and command-line execution. |

Python source code is generally portable across supported operating systems.

However, operating-system-specific libraries, file paths, permissions, and external dependencies may affect portability.

According to the Group 4 Python Execution Module README, Linux or Windows Subsystem for Linux (WSL) is proposed for integration with the MPLab execution controller.

Preliminary testing was conducted on Ubuntu through WSL using CPython 3.14.10.

The final faculty virtual machine operating system and deployment configuration remain pending confirmation with Group 10 and faculty IT.

### A6.4 Local Development Environment

The current local development environment used for Task A is:

| Component | Specification |
| --- | --- |
| Operating system | Windows |
| Programming language | Python |
| Local Python version | 3.14.10 |
| Code editor | Visual Studio Code |
| Terminal | PowerShell |
| Version control | Git |
| Repository platform | GitHub |

The installed Python version can be verified using the following command:

```bash
python --version
```

Recorded local output:

```text
Python 3.14.10
```

This environment is used for preliminary research and testing of Python programming concepts.

It does not represent the confirmed final MPLab deployment environment.

### A6.5 Python Standard Library

Python provides an extensive standard library containing modules that support common programming and system operations [14].

Examples of relevant standard library modules include:

| Module | Purpose |
| --- | --- |
| sys | Access interpreter and system-related information. |
| os | Interact with operating system functionality. |
| subprocess | Create and manage external processes. |
| ast | Inspect Python abstract syntax trees. |
| dis | Inspect Python bytecode instructions. |
| json | Encode and decode JSON data. |
| tempfile | Create temporary files and directories. |
| pathlib | Manage filesystem paths. |
| unittest | Support automated unit testing. |

The standard library modules listed above are included with typical CPython installations and do not normally require separate installation through pip.

The ast and dis modules are particularly useful for demonstrating Python's internal execution process.

The subprocess, json, and tempfile modules may be useful when developing the Python execution module, depending on the approved system architecture.

### A6.6 External Dependencies

External dependencies are additional software packages that are not included in Python's standard library.

Python provides pip as a package management tool for installing third-party packages [16].

Example installation command:

```bash
python -m pip install package_name
```

A requirements.txt file can be used to record external package dependencies.

Dependencies listed in the file can be installed using:

```bash
python -m pip install -r requirements.txt
```

The programming examples included in Task A use Python's built-in functionality and standard library.

Therefore, no additional third-party packages are required for these examples.

The final MPLab dependencies must be confirmed according to the agreed execution module design.

#### MPLab Project Dependencies

Based on information reported by the Task B member, the following technologies are part of the proposed or preliminary MPLab development and testing setup. Their final deployment use remains subject to confirmation:

| Technology | Purpose |
| --- | --- |
| CPython | Python source-code execution |
| Docker | Isolated container execution |
| cgroup v2 | Host-level resource management |
| Flask | Web API framework |
| Waitress | WSGI application server |
| Python standard library | Programming demonstrations |

The host environment is reported to require Docker with cgroup v2 support.

The API is reported to use Flask and Waitress, while the Python programming demonstrations require only the Python standard library. These project technologies should be confirmed against the final implementation and deployment configuration.

### A6.7 Python Virtual Environments

Python provides the venv module for creating isolated Python package environments [15].

A virtual environment allows projects to maintain separate package installations and dependencies.

Example command:

```bash
python -m venv .venv
```

A virtual environment can help reduce dependency conflicts between different Python projects.

However, a Python virtual environment does not provide a security sandbox for executing untrusted student source code.

MPLab must use the approved isolated execution infrastructure for running student submissions.

### A6.8 Execution Environment Requirements for MPLab

MPLab is designed to execute Python source code submitted by students.

The execution environment should support:

- Execution of Python source files.
- Standard input (stdin).
- Standard output (stdout).
- Standard error (stderr).
- Process exit codes.
- Execution time limits.
- Memory and resource restrictions.
- Isolation between student submissions.
- Restricted filesystem and network access.
- Consistent Python runtime configuration.

These requirements help prevent submitted programs from interfering with the host system or other student submissions.

The final implementation must follow the approved sandbox infrastructure and shared MPLab execution API.

#### MPLab Execution Limits

According to the official MPLab API Specification v1.1 (30 November 2026), the Python execution module must follow these resource limits [19]:

| Resource | Limit |
| --- | --- |
| Syntax checking / compilation | 10 seconds |
| Program execution | 5 seconds |
| Memory usage | 256 MB |
| Output size | 64 KB |
| Network access | Blocked |
| Controller module response | 30 seconds total |

The 30-second controller response limit represents the overall module response duration rather than the permitted execution time of a student program.

The execution environment must also support concurrent requests, unique temporary resources, resource cleanup, and valid JSON responses.

The selected sandbox must be approved and tested before executing untrusted student submissions.

#### Reported Preliminary Docker Sandbox Testing

The Task B member reported preliminary sandbox testing using a fresh Linux Docker container for each submitted program [20]. The reported setup includes:

- A separate container for each submission.
- Disabled network access.
- A read-only file system except for designated scratch space.
- CPU, memory, and execution-time restrictions.
- Docker host support for cgroup v2.

These controls are intended to improve execution isolation and reduce interference between submitted programs and the host environment.

These details are recorded as preliminary information reported by the Task B member. They have not been independently validated as part of this Task A document. Final faculty VM deployment, security review, and complete integration verification remain pending.

### A6.9 Runtime Version and Environment Coordination

The Group 4 Python Execution Module README identifies Python 3.13 as the proposed version for preliminary local development [18]. The Task A demonstration environment documented in Section A6.4 uses CPython 3.14.10 on Windows. The Task B member separately reported preliminary CPython 3.14.10 testing on Ubuntu through WSL [20].

These versions describe different development and testing contexts. Neither statement confirms the final faculty deployment version. The final runtime version and environment must be confirmed with the member responsible for CPython installation and configuration under Task B.

The following table summarizes the current development, testing, and planned deployment environment:

| Requirement | Current status |
| --- | --- |
| Python interpreter | CPython |
| Proposed preliminary development version (Group 4 README) | Python 3.13 |
| Task A local environment | CPython 3.14.10 on Windows |
| Interpreter version reported for WSL testing | CPython 3.14.10 |
| WSL testing operating system | Ubuntu via WSL (reported by Task B) |
| Sandbox approach | Linux Docker containers (reported as preliminary) |
| Container allocation | Fresh container per submission (reported as preliminary) |
| Host requirements | Docker with cgroup v2 (reported as preliminary) |
| API technologies | Flask and Waitress (reported; final deployment confirmation pending) |
| Demonstration dependencies | Python standard library |
| Network restriction | Disabled in reported preliminary sandbox |
| File system restriction | Read-only except scratch space in reported preliminary sandbox |
| Resource restrictions | CPU, memory and time limits in reported preliminary sandbox |
| Final Python version | Pending confirmation |
| Faculty VM configuration | Pending confirmation |
| Final integration and security verification | Pending |

The preliminary runtime and sandbox details in this section were reported through coordination with the Task B member, Maredu Anes, on 3 December 2026 [20]. They are distinguished from confirmed local Task A testing and from the final deployment environment.

The information should be updated if Task B testing, Group 10 deployment planning, or faculty VM configuration establishes different requirements.

### A6.10 Relevance to MPLab

A consistent runtime environment is essential for reliable execution and assessment of Python programs.

Differences in Python versions, operating systems, dependencies, and system configurations may affect program behavior.

By using a standardized and approved execution environment, MPLab can provide more consistent assessment results and meaningful feedback.

Coordination between Task A, Task B, Task C, and Task E is necessary to ensure that the Python execution module satisfies the shared MPLab integration requirements.

## Practical Testing and Verification

Practical demonstrations were conducted using CPython 3.14.10 on Windows through Visual Studio Code and PowerShell to verify the Python language concepts discussed in sections A1–A6.

All demonstration programs were executed locally using Python's built-in functionality and standard library.

### Practical Testing Results

| Task | Testing objective | Actual result | Status |
| --- | --- | --- | --- |
| A1 | Verify programming paradigms | Procedural, object-oriented and functional examples produced the expected results. | Pass |
| A2 | Verify CPython and bytecode execution | Function returned 12 and bytecode instructions were displayed. | Pass |
| A3 | Demonstrate source-code execution | Tokenization, AST generation, bytecode compilation and execution were demonstrated. Final result was 12. | Pass |
| A4 | Verify data types, binding, scope and parameter passing | All demonstrated behaviours matched the expected results. | Pass |
| A5 | Verify type checking and error handling | Expected errors were detected and exception handling worked correctly. | Pass |
| A6 | Verify the local runtime environment | CPython 3.14.10 and all ten selected standard library modules were available. | Pass |

### Screenshot Evidence

#### A1 – Programming Paradigms

![A1 Programming Paradigms](task_a_evidence/A1_Programming_Paradigms.png)

#### A2 – Compiler and Interpreter Implementation

![A2 Python Bytecode](task_a_evidence/A2_Python_Bytecode.png)

#### A3 – Source-Code Execution Process

![A3 Lexical Analysis and AST](task_a_evidence/A3_Lexical_Analysis_AST.png)

![A3 Source Code Execution](task_a_evidence/A3_Source_Code_Execution.png)

#### A4 – Data Types, Variable Binding and Scope

![A4 Data Types Binding and Scope](task_a_evidence/A4_Data_Types_Binding_Scope.png)

#### A5 – Type Checking and Error Handling

![A5 Type Checking and Error Handling](task_a_evidence/A5_Type_Checking_Error_Handling.png)

#### A6 – Runtime Requirements and Dependencies

![A6 Runtime Environment](task_a_evidence/A6_Runtime_Environment.png)

### Demonstration Source Files

The Python demonstration programs are stored in the examples/task_a directory of the Group 4 development repository.

- [A1 Programming Paradigms](../examples/task_a/a1_programming_paradigms.py)
- [A2 Python Bytecode](../examples/task_a/a2_bytecode.py)
- [A3 Source-Code Execution](../examples/task_a/a3_source_execution.py)
- [A4 Data Types, Binding and Scope](../examples/task_a/a4_data_types_binding_scope.py)
- [A5 Type Checking and Error Handling](../examples/task_a/a5_type_checking_errors.py)
- [A6 Runtime Environment](../examples/task_a/a6_runtime_environment.py)

### Testing Summary

All six local demonstration programs executed successfully and produced the expected results.

The practical testing supports the theoretical findings presented in Task A.

These results represent local Python language verification rather than complete MPLab integration or sandbox security testing.

The final deployment environment and integration verification remain pending confirmation.

## Conclusion

This investigation examined Python's programming paradigms, language characteristics, CPython implementation, source-code execution process, data types, variable binding, scope, type checking, error handling, and runtime requirements.

Python supports procedural, object-oriented, and functional programming, making it suitable for teaching various programming language concepts.

CPython combines bytecode compilation with virtual machine execution. Python also provides dynamic typing, lexical scoping, automatic memory management, and exception handling.

These characteristics establish the technical foundation for developing the MPLab Python execution module.

A consistent interpreter version, approved execution environment, appropriate dependency management, and reliable error handling are important for successful integration with MPLab.

The findings of Task A support the installation, execution module development, programming demonstrations, integration, and testing activities performed by other Group 4 members.

## References

### Academic References

[1] Sebesta, R. W. (2016). *Concepts of Programming Languages* (11th ed., Global Edition). Pearson Education Limited.

[2] Raja Jamilah Raja Yusof. (n.d.). *WIF3010 Lecture 01: Introduction* [Lecture slides]. Universiti Malaya.

[3] WIF3010 Course Materials. (n.d.). *Chapter 4: Lexical and Syntax Analysis* [Lecture slides].

[4] WIF3010 Course Materials. (n.d.). *Chapter 5: Names, Bindings, and Scopes* [Lecture slides].

[5] WIF3010 Course Materials. (n.d.). *Chapter 6: Data Types* [Lecture slides].

[6] WIF3010 Course Materials. (n.d.). *Chapter 9: Subprograms* [Lecture slides].

### Official Python Documentation

[7] Python Software Foundation. (n.d.). *The Python Tutorial*.
https://docs.python.org/3.14/tutorial/

[8] Python Software Foundation. (n.d.). *Python Language Reference: Data Model*.
https://docs.python.org/3.14/reference/datamodel.html

[9] Python Software Foundation. (n.d.). *Python Language Reference: Execution Model*.
https://docs.python.org/3.14/reference/executionmodel.html

[10] Python Software Foundation. (n.d.). *Lexical Analysis*.
https://docs.python.org/3.14/reference/lexical_analysis.html

[11] Python Software Foundation. (n.d.). *dis — Disassembler for Python Bytecode*.
https://docs.python.org/3.14/library/dis.html

[12] Python Software Foundation. (n.d.). *ast — Abstract Syntax Trees*.
https://docs.python.org/3.14/library/ast.html

[13] Python Software Foundation. (n.d.). *Errors and Exceptions*.
https://docs.python.org/3.14/tutorial/errors.html

[14] Python Software Foundation. (n.d.). *The Python Standard Library*.
https://docs.python.org/3.14/library/

[15] Python Software Foundation. (n.d.). *venv — Creation of Virtual Environments*.
https://docs.python.org/3.14/library/venv.html

[16] Python Software Foundation. (n.d.). *Installing Python Modules*.
https://docs.python.org/3.14/installing/

[17] Python Software Foundation. (n.d.). *Python Downloads*.
https://www.python.org/downloads/

### MPLab Project References

[18] MPLab Group 4. (2026). *Python Execution Module README*. MPLab GitHub Repository.
https://github.com/lollookka/MPLab/blob/group4/python-executor/languages/python/README.md

[19] MPLab Group 1. (2026, November 30). *MPLab Execution API Specification* (Version 1.1).
https://github.com/lollookka/MPLab/blob/main/API_SPEC.md

### Project Coordination

[20] Maredu Anes. (2026, December 3). Personal communication regarding reported CPython testing, preliminary Docker sandbox configuration, and MPLab project dependencies.
