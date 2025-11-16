"""
Agent Registry
==============

Declarative agent configuration from YAML.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import yaml
from pathlib import Path
import importlib

@dataclass
class AgentConfig:
    id: str
    name: str
    class_path: str
    enabled: bool
    llm_provider: str
    llm_model: str
    tools: List[str]
    max_tokens: int = 2048
    max_steps: int = 10
    timeout_seconds: int = 300
    metadata: Dict[str, Any] = field(default_factory=dict)

class AgentRegistry:
    """Agent registry from YAML"""

    def __init__(self, config_path: str = "agents_registry.yaml"):
        self.config_path = Path(config_path)
        self.agents: Dict[str, AgentConfig] = {}
        self._load()

    def _load(self):
        """Load from YAML"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Registry not found: {self.config_path}")

        with open(self.config_path) as f:
            data = yaml.safe_load(f)

        for agent_id, agent_data in data.get("agents", {}).items():
            self.agents[agent_id] = AgentConfig(
                id=agent_id,
                name=agent_data["name"],
                class_path=agent_data["class"],
                enabled=agent_data.get("enabled", True),
                llm_provider=agent_data["llm"]["provider"],
                llm_model=agent_data["llm"]["model"],
                tools=agent_data.get("tools", []),
                max_tokens=agent_data.get("limits", {}).get("max_tokens", 2048),
                max_steps=agent_data.get("limits", {}).get("max_steps", 10),
                timeout_seconds=agent_data.get("limits", {}).get("timeout_seconds", 300),
                metadata=agent_data.get("metadata", {})
            )

    def get(self, agent_id: str) -> Optional[AgentConfig]:
        """Get agent config"""
        return self.agents.get(agent_id)

    def list(self, enabled_only: bool = True) -> List[AgentConfig]:
        """List agents"""
        agents = list(self.agents.values())
        if enabled_only:
            agents = [a for a in agents if a.enabled]
        return agents

    def instantiate(self, agent_id: str) -> Any:
        """Instantiate agent dynamically"""
        config = self.get(agent_id)
        if not config:
            raise ValueError(f"Agent not found: {agent_id}")

        # Import class
        module_path, class_name = config.class_path.rsplit(".", 1)
        module = importlib.import_module(module_path)
        agent_class = getattr(module, class_name)

        # Instantiate
        return agent_class()
