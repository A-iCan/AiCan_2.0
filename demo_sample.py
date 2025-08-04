
# Sample code that could be improved
def find_max(numbers):
    max_num = numbers[0]
    for i in range(1, len(numbers)):
        if numbers[i] > max_num:
            max_num = numbers[i]
    return max_num

def count_items(items, target):
    count = 0
    for item in items:
        if item == target:
            count = count + 1
    return count
