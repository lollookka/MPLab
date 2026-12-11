def apply_discount(price):
    price = price - 10
    print("Discounted price: RM", price)

def add_item(cart):
    cart.append("Headphones")

price = 100
cart = ["Mouse", "Keyboard"]

print("Original price: RM", price)
print("Original cart:", cart)

apply_discount(price)
add_item(cart)

print("Saved price: RM", price)
print("Updated cart:", cart)
