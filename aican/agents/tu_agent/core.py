"""
TuAgent core module for AiCan 2.0
"""

class TuAgent:
    def __init__(self):
        self.name = "TuAgent"
        self.status = "initialized"

    def get_status(self):
        return {"name": self.name, "status": self.status}

def create_tu_agent():
    return TuAgent()
