def factorial(n):
    if n == 0:
        return 1

    return n * factorial(n - 1)
  
number = int(input())

if number >= 0:
    print("Factorial:", factorial(number))
else:
    print("Invalid input")
  
