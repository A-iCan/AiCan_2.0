
class LLMRequest:
    def __init__(self, prompt, max_tokens=2000):
        self.prompt = prompt
        self.max_tokens = max_tokens

class LLMResponse:
    def __init__(self, text):
        self.text = text

class LLMClient:
    def request(self, req: LLMRequest):
        return LLMResponse(f"Generated text for: {req.prompt}")

def get_llm_client():
    return LLMClient()
