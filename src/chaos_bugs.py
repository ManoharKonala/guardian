
def mysterious_calculation(x):
    # CHAOS BUG 1: Indirect Logic Error (Recursion)
    # This looks like it adds 1, but calls itself without a base case if x > 0
    # The fix should be 'return x + 1'
    if x > 0:
        return mysterious_calculation(x - 1) 
    return 0

def add_numbers(a, b):
    # CHAOS BUG 2: Semantic Ambiguity
    # Function is named 'add' but does subtraction
    return a - b

def process_data(data):
    # CHAOS BUG 3: Subtle Type Error
    # Initializing count as a string, then trying to add an int to it later
    count = "0" 
    for item in data:
        count += 1
    return count
