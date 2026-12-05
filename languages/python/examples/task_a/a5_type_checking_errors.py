# Task A5: Type Checking and Error Handling
# WIF3010 - MPLab Group 4
# Member 2

# 1. Dynamic Type Checking
print("=== Dynamic Type Checking ===")

value = 10
print(type(value).__name__)

value = "Hello"
print(type(value).__name__)


# 2. Strong Typing
print("\n=== Strong Typing ===")

try:
    print(10 + "5")
except TypeError as error:
    print("TypeError:", error)


# 3. Implicit Type Conversion
print("\n=== Implicit Type Conversion ===")

result = 10 + 2.5
print(result)


# 4. Explicit Type Conversion
print("\n=== Explicit Type Conversion ===")

result = 10 + int("5")
print(result)


# 5. Optional Type Annotations
print("\n=== Optional Type Annotations ===")

def add(a: int, b: int) -> int:
    return a + b

print(add(5, 7))


# 6. Syntax Error
print("\n=== Syntax Error ===")

try:
    compile('if 10 > 5\n    print("Valid")',
            "<string>", "exec")
except SyntaxError as error:
    print("SyntaxError:", error.msg)


# 7. Runtime Error
print("\n=== Runtime Error ===")

try:
    result = 10 / 0
except ZeroDivisionError as error:
    print("ZeroDivisionError:", error)


# 8. Logical Error
print("\n=== Logical Error ===")

a = 5
b = 7

print("Actual output:", a - b)
print("Intended output:", a + b)


# 9. Exception Handling
print("\n=== Exception Handling ===")

try:
    result = 10 / 0
    print(result)

except ZeroDivisionError:
    print("Cannot divide by zero.")

finally:
    print("Execution completed.")