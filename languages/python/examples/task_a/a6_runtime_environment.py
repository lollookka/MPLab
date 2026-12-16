# Task A6: Runtime Requirements and Dependencies
# WIF3010 - MPLab Group 4
# Member 2

import sys
import platform
import importlib

# 1. Python Runtime Information
print("=== Python Runtime Environment ===")

print("Implementation:", platform.python_implementation())
print("Python version:", platform.python_version())
print("Operating system:", platform.system())
print("Architecture:", platform.machine())
print("Python executable:", sys.executable)


# 2. Standard Library Availability
print("\n=== Standard Library Verification ===")

modules = [
    "sys",
    "os",
    "subprocess",
    "ast",
    "dis",
    "json",
    "tempfile",
    "pathlib",
    "unittest",
    "venv"
]

for module in modules:
    try:
        importlib.import_module(module)
        print(module + ": Available")
    except ImportError:
        print(module + ": Not available")


# 3. Runtime Dependency Information
print("\n=== Task A Dependencies ===")

print("External packages required: None")
print("Task A examples use the Python standard library.")
print("Final MPLab deployment configuration: Pending")