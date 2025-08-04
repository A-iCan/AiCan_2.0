
def calculate_sum(numbers):
    total = 0
    for i in range(len(numbers)):
        total = total + numbers[i]
    return total

# This function could be improved
def process_data(data):
    result = []
    for item in data:
        if item > 0:
            result.append(item * 2)
    return result
