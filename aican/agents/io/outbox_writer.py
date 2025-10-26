# Python code for Outbox Writer

class OutboxWriter:
    def __init__(self, destination):
        self.destination = destination

    def write(self, message):
        with open(self.destination, 'a') as f:
            f.write(message + '\n')

# Example usage
if __name__ == '__main__':
    writer = OutboxWriter('outbox.txt')
    writer.write('Hello, World!')