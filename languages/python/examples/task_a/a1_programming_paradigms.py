# Task A1: Programming Paradigms
# WIF3010 - MPLab Group 4
# Member 2

# 1. Procedural Programming
print("=== Procedural Programming ===")

def calculate_sum(a, b):
    return a + b

result = calculate_sum(5, 7)
print(result)


# 2. Object-Oriented Programming
print("\n=== Object-Oriented Programming ===")

class Calculator:
    def add(self, a, b):
        return a + b

calculator = Calculator()
print(calculator.add(5, 7))


# 3. Functional Programming
print("\n=== Functional Programming ===")

numbers = [1, 2, 3, 4]
squared = list(map(lambda x: x ** 2, numbers))
print(squared)