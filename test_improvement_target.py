"""Test file for code improvement"""

def calculate_sum(a, b):
    result = eval(f"{a} + {b}")  # Security issue: eval
    return result

def process_data(data):
    for i in range(len(data)):
        for j in range(len(data)):
            for k in range(len(data)):  # Performance issue: triple nested loop
                print(data[i], data[j], data[k])

class DataProcessor:
    def __init__(self):
        self.data = []
    
    def process(self, item):
        # TODO: implement processing logic
        pass