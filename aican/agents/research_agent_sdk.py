"""
ResearchAgent with Claude Agent SDK Integration
Enhanced with ML capabilities via Anthropic API

This is the SDK-enabled version that:
- Uses Anthropic Python SDK for Claude reasoning
- Maintains Prometheus instrumentation
- Adds ML-powered research capabilities
- Compatible with existing agent infrastructure
"""

import asyncio
import os
from typing import Any, Dict, List, Optional

from anthropic import Anthropic, AsyncAnthropic
from aican.agents.prometheus_mixin import PrometheusMetricsMixin, track_method
from aican.state.models import AiCanAgentState

# Try to import integration bridge
try:
    from aican.agents.prometheus_integration import use_exporter_metrics
    INTEGRATION_AVAILABLE = True
except ImportError:
    INTEGRATION_AVAILABLE = False


class ResearchAgentSDK(PrometheusMetricsMixin):
    """
    Research Agent with Claude Agent SDK.
    
    Features:
    - Real Claude reasoning via Anthropic API
    - ML-powered research and analysis
    - Prometheus metrics (inherited)
    - Async-native design
    - Tool use capabilities
    
    Emits metrics:
    - research_agent_execution_seconds
    - research_agent_tasks_total{status}
    - research_agent_errors_total{error_type}
    - research_agent_active_tasks
    - research_agent_tokens_total{token_type}
    - research_agent_api_calls_total{model}
    """
    
    def __init__(
        self,
        agent_id: str = "research_agent_sdk",
        api_key: Optional[str] = None,
        model: str = "claude-3-haiku-20240307",  # COST OPTIMIZATION: Haiku (12x cheaper than Sonnet)
        use_shared_registry: bool = True
    ):
        self.agent_id = agent_id
        self.model = model
        
        # Initialize Anthropic SDK
        api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")
        
        self.client = Anthropic(api_key=api_key)
        self.async_client = AsyncAnthropic(api_key=api_key)
        
        # Initialize Prometheus metrics
        self.init_metrics(agent_name="research_agent_sdk")
        
        # Integrate with shared registry if available
        if use_shared_registry and INTEGRATION_AVAILABLE:
            success = use_exporter_metrics(self)
            if not success:
                print(f"⚠️  Could not integrate with exporter, using own registry")
        
        # Conversation history for multi-turn interactions
        self.conversation_history: List[Dict[str, Any]] = []
    
    @track_method
    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """
        Execute research task with Claude SDK.
        
        Uses Claude's reasoning capabilities to:
        - Analyze complex research questions
        - Generate hypotheses
        - Synthesize information
        - Provide ML-powered insights
        """
        try:
            # Extract task from state
            tasks = state.get("tasks", [])
            if not tasks:
                return {"status": "no_tasks", "message": "No tasks to process"}
            
            task = tasks[0]
            task_type = task.get("type", "research")
            task_content = task.get("content", "")
            
            # Build messages for Claude
            messages = [
                {
                    "role": "user",
                    "content": self._build_research_prompt(task_type, task_content)
                }
            ]
            
            # Call Claude API with reasoning
            response = await self.async_client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=messages,
                temperature=0.7
            )
            
            # Track API usage
            self.track_api_call(self.model)
            
            # Track tokens
            usage = response.usage
            self.track_tokens(
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens
            )
            
            # Extract result
            result_text = response.content[0].text if response.content else ""
            
            return {
                "status": "success",
                "agent_id": self.agent_id,
                "model": self.model,
                "result": result_text,
                "token_usage": {
                    "input": usage.input_tokens,
                    "output": usage.output_tokens,
                    "total": usage.input_tokens + usage.output_tokens
                },
                "stop_reason": response.stop_reason
            }
            
        except Exception as e:
            # Track error
            error_type = type(e).__name__
            if hasattr(self, 'errors_counter'):
                self.errors_counter.labels(error_type=error_type).inc()
            
            return {
                "status": "error",
                "agent_id": self.agent_id,
                "error": str(e),
                "error_type": error_type
            }
    
    def _build_research_prompt(self, task_type: str, content: str) -> str:
        """Build research prompt for Claude."""
        prompts = {
            "research": f"""You are a research agent with deep analytical capabilities.

Task: {content}

Please provide:
1. A thorough analysis of the research question
2. Key insights and findings
3. Relevant considerations
4. Actionable recommendations

Be specific, cite reasoning, and provide practical value.""",
            
            "hypothesis": f"""You are a hypothesis generation agent for scientific experimentation.

Context: {content}

Generate testable hypotheses that:
1. Address the core question
2. Are measurable and falsifiable
3. Have clear success criteria
4. Consider practical constraints

Provide hypotheses in priority order.""",
            
            "analysis": f"""You are a code and system analysis agent.

Target: {content}

Analyze and provide:
1. Current state assessment
2. Potential issues or improvements
3. Risk factors
4. Recommended actions

Focus on actionable insights."""
        }
        
        return prompts.get(task_type, prompts["research"])
    
    def track_api_call(self, model: str):
        """Track API call metrics."""
        if hasattr(self, 'registry'):
            try:
                from prometheus_client import Counter
                counter = Counter(
                    'research_agent_api_calls_total',
                    'Total Claude API calls',
                    ['model'],
                    registry=self.registry
                )
                counter.labels(model=model).inc()
            except Exception:
                pass  # Fail gracefully
    
    async def research(self, query: str) -> str:
        """
        Convenience method for research queries.
        
        Usage:
            agent = ResearchAgentSDK()
            result = await agent.research("How does X work?")
        """
        state = {
            "tasks": [{
                "type": "research",
                "content": query
            }]
        }
        result = await self.execute(state)
        return result.get("result", "")
    
    async def generate_hypotheses(self, context: str) -> str:
        """Generate hypotheses for experimentation."""
        state = {
            "tasks": [{
                "type": "hypothesis",
                "content": context
            }]
        }
        result = await self.execute(state)
        return result.get("result", "")
    
    async def analyze(self, target: str) -> str:
        """Analyze code or system."""
        state = {
            "tasks": [{
                "type": "analysis",
                "content": target
            }]
        }
        result = await self.execute(state)
        return result.get("result", "")


# Backward compatibility alias
InstrumentedResearchAgentSDK = ResearchAgentSDK
