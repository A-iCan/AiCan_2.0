from aican.agents.base import BaseAgent, AgentResponse, AgentContext, Message

class SimpleCodeAgent(BaseAgent):
    def __init__(self):
        super().__init__(agent_id="simple_code_agent", name="Simple Code Agent", description="Compatibility stub for legacy tests", capabilities=["code_generation"])

    async def execute(self, messages, context: AgentContext) -> AgentResponse:
        return AgentResponse(message=Message(content="ok", role="assistant"), completed=True, metadata={})
