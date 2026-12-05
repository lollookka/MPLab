# Task A2: Compiler / Interpreter Implementation
# WIF3010 - MPLab Group 4
# Member 2

import dis
import sys
import platform

print("=== Python Implementation ===")
print("Implementation:", platform.python_implementation())
print("Python version:", sys.version.split()[0])


def add(a, b):
    return a + b


print("\n=== Function Execution ===")
print("Result:", add(5, 7))

print("\n=== Python Bytecode ===")
dis.dis(add)