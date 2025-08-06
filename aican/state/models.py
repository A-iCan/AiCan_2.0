"""
State models for AiCan 2.0
"""

class AiCanAgentState:
    def __init__(self, agent_name, status):
        self.agent_name = agent_name
        self.status = status

class Artifact:
    def __init__(self, name, type):
        self.name = name
        self.type = type

class ArtifactType:
    CODE = "code"
    DOCUMENT = "document"
    DATA = "data"
    CONFIGURATION = "configuration"

class Task:
    pass

class TaskStatus:
    pass
