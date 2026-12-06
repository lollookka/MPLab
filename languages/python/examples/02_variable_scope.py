price = 100

def member_discount():
    price = 80
    print("Member price: RM", price)

def update_price():
    global price
    price = 90

member_discount()
print("Regular price: RM", price)

update_price()
print("Updated regular price: RM", price)
