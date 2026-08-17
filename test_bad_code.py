def calculate_total(prices):
    total = 0
    for i in range(len(prices)):
        total = total + prices[i]
        
    return total

def do_something(x):
    if x == True:
        print("x is true")
        return True
    else:
        print("x is false")
        return False
        
    # this will never run
    print("done")

class User:
    def __init__(self, name):
        self.name = name
    def printName(self):
        print(self.name)
