# Task A4: Data Types, Variable Binding and Scope
# WIF3010 - MPLab Group 4
# Member 2

# 1. Built-in Data Types
print("=== Built-in Data Types ===")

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


# 2. Mutable Data Types
print("\n=== Mutable Data Types ===")

numbers = [1, 2, 3]
numbers.append(4)
print(numbers)


# 3. Dynamic Variable Binding
print("\n=== Dynamic Variable Binding ===")

value = 100
print(value, type(value).__name__)

value = "Python"
print(value, type(value).__name__)


# 4. Local and Global Scope
print("\n=== Local and Global Scope ===")

message = "Global"

def display():
    message = "Local"
    print(message)

display()
print(message)


# 5. Enclosing Scope
print("\n=== Enclosing Scope ===")

def outer():
    message = "Enclosing"

    def inner():
        print(message)

    inner()

outer()


# 6. Parameter Passing
print("\n=== Parameter Passing ===")

def change_number(number):
    number = 20

value = 10
change_number(value)
print("Immutable object:", value)


def add_item(items):
    items.append(4)

numbers = [1, 2, 3]
add_item(numbers)
print("Mutable object:", numbers)