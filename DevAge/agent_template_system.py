#!/usr/bin/env python3
"""
DevAge Agent Template System
============================

Inspired by:
- Google Vertex AI Agent Development Kit (ADK)
- AWS Bedrock Multi-Agent Collaboration
- Salesforce AgentForce Agent Builder
- LangGraph graph-based orchestration
- CrewAI role-based agents

Purpose: Enable rapid agent composition and deployment through templates

Architecture:
- Template Registry (JSON-based)
- Agent Composition Engine (LangGraph + CrewAI hybrid)
- Marketplace Integration
- Performance Tracking

Author: CC (Claude Code)
Date: 2025-11-16
Version: 1.0.0
"""

import asyncio
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

logger = logging.getLogger(__name__)


class AgentCategory(Enum):
    """Agent categories for marketplace organization"""
    STATISTICAL = "statistical"
    ORCHESTRATION = "orchestration"
    INTEGRATION = "integration"
    MONITORING = "monitoring"
    DEVELOPMENT = "development"
    CUSTOM = "custom"


class PricingModel(Enum):
    """Pricing models (Microsoft Marketplace pattern)"""
    FREE = "free"
    PER_USER = "per_user"
    USAGE_BASED = "usage_based"
    TIERED = "tiered"
    ENTERPRISE = "enterprise"


class OrchestrationMode(Enum):
    """Orchestration modes (AWS Bedrock pattern)"""
    SUPERVISOR = "supervisor"  # Supervisor coordinates sub-agents
    ROUTING = "routing"        # Direct routing to specialists
    SEQUENTIAL = "sequential"  # One agent after another
    PARALLEL = "parallel"      # Multiple agents concurrently
    HYBRID = "hybrid"          # Combination of above


@dataclass
class AgentNode:
    """
    Agent node for graph-based composition (LangGraph pattern)
    """
    id: str
    name: str
    role: str  # CrewAI pattern
    capabilities: List[str]
    tools: List[str]
    state_fields: List[str]  # Fields this node updates
    conditional_edges: bool = False


@dataclass
class AgentEdge:
    """
    Agent edge for workflow connections (LangGraph pattern)
    """
    from_node: str
    to_node: str
    condition: Optional[str] = None  # Python expression for conditional routing
    priority: int = 1


@dataclass
class PerformanceMetrics:
    """
    Performance metrics for agent templates
    """
    success_rate: float  # 0.0 to 1.0
    average_latency: float  # seconds
    p95_latency: float  # seconds
    p99_latency: float  # seconds
    error_rate: float  # 0.0 to 1.0
    total_executions: int
    total_cost: float  # USD
    cost_per_execution: float  # USD


@dataclass
class AgentPricing:
    """
    Pricing configuration for agent templates
    """
    model: PricingModel
    base_price: float  # USD
    per_user_price: Optional[float] = None
    usage_unit: Optional[str] = None  # e.g., "execution", "minute", "token"
    usage_price: Optional[float] = None  # Price per usage unit
    tiers: Optional[List[Dict[str, Any]]] = None  # Tiered pricing config
    free_tier_limit: Optional[int] = None


@dataclass
class AgentTemplate:
    """
    Agent template for DevAge marketplace

    Combines:
    - Google ADK: Simple creation (<100 lines)
    - AWS Bedrock: Composability and orchestration
    - Salesforce: Role-based configuration
    - LangGraph: Graph-based workflows
    - CrewAI: Role and backstory
    """

    # Identity
    id: str
    name: str
    version: str
    description: str
    author: str
    created_at: str
    updated_at: str

    # Classification
    category: AgentCategory
    tags: List[str]

    # Agent Definition (CrewAI pattern)
    role: str
    backstory: str
    goal: str
    capabilities: List[str]

    # Graph Structure (LangGraph pattern)
    nodes: List[AgentNode]
    edges: List[AgentEdge]
    orchestration_mode: OrchestrationMode

    # Tools and Integration
    tools: List[Dict[str, Any]]
    dependencies: List[str]  # Other templates required

    # Performance
    metrics: PerformanceMetrics

    # Marketplace
    pricing: AgentPricing
    is_published: bool
    downloads: int = 0
    rating: float = 0.0
    reviews_count: int = 0

    # Configuration
    config_schema: Dict[str, Any] = field(default_factory=dict)
    environment_variables: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        # Convert enums to strings
        data['category'] = self.category.value
        data['orchestration_mode'] = self.orchestration_mode.value
        data['pricing']['model'] = self.pricing.model.value
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentTemplate':
        """Create from dictionary"""
        # Convert string enums back to Enum types
        data['category'] = AgentCategory(data['category'])
        data['orchestration_mode'] = OrchestrationMode(data['orchestration_mode'])

        # Reconstruct nested objects
        data['nodes'] = [AgentNode(**node) for node in data['nodes']]
        data['edges'] = [AgentEdge(**edge) for edge in data['edges']]
        data['metrics'] = PerformanceMetrics(**data['metrics'])

        pricing_data = data['pricing']
        pricing_data['model'] = PricingModel(pricing_data['model'])
        data['pricing'] = AgentPricing(**pricing_data)

        return cls(**data)


class AgentTemplateRegistry:
    """
    Template registry with persistence and search

    Inspired by:
    - Google Agentspace: Centralized registry
    - Microsoft Marketplace: Search and filter
    """

    def __init__(self, registry_path: Path = None):
        self.registry_path = registry_path or Path("DevAge/marketplace/templates")
        self.registry_path.mkdir(parents=True, exist_ok=True)

        self.templates: Dict[str, AgentTemplate] = {}
        self.index: Dict[str, List[str]] = {
            'category': {},
            'tags': {},
            'author': {},
        }

        self.load_templates()

    def load_templates(self):
        """Load all templates from registry"""
        for template_file in self.registry_path.glob("*.json"):
            try:
                with open(template_file, 'r') as f:
                    data = json.load(f)
                template = AgentTemplate.from_dict(data)
                self.templates[template.id] = template
                self._update_index(template)
                logger.info(f"Loaded template: {template.name} ({template.id})")
            except Exception as e:
                logger.error(f"Failed to load template {template_file}: {e}")

    def save_template(self, template: AgentTemplate):
        """Save template to registry"""
        template_file = self.registry_path / f"{template.id}.json"

        with open(template_file, 'w') as f:
            json.dump(template.to_dict(), f, indent=2, default=str)

        self.templates[template.id] = template
        self._update_index(template)

        logger.info(f"Saved template: {template.name} ({template.id})")

    def get_template(self, template_id: str) -> Optional[AgentTemplate]:
        """Get template by ID"""
        return self.templates.get(template_id)

    def list_templates(
        self,
        category: Optional[AgentCategory] = None,
        tags: Optional[List[str]] = None,
        author: Optional[str] = None,
        published_only: bool = True
    ) -> List[AgentTemplate]:
        """List templates with filters"""
        templates = list(self.templates.values())

        if published_only:
            templates = [t for t in templates if t.is_published]

        if category:
            templates = [t for t in templates if t.category == category]

        if tags:
            templates = [t for t in templates if any(tag in t.tags for tag in tags)]

        if author:
            templates = [t for t in templates if t.author == author]

        # Sort by rating and downloads
        templates.sort(
            key=lambda t: (t.rating, t.downloads),
            reverse=True
        )

        return templates

    def search_templates(self, query: str) -> List[AgentTemplate]:
        """Search templates by keyword"""
        query_lower = query.lower()
        results = []

        for template in self.templates.values():
            if not template.is_published:
                continue

            # Search in name, description, tags
            if (query_lower in template.name.lower() or
                query_lower in template.description.lower() or
                any(query_lower in tag.lower() for tag in template.tags)):
                results.append(template)

        return results

    def get_top_rated(self, limit: int = 10) -> List[AgentTemplate]:
        """Get top-rated templates"""
        templates = [t for t in self.templates.values() if t.is_published]
        templates.sort(key=lambda t: (t.rating, t.downloads), reverse=True)
        return templates[:limit]

    def get_most_downloaded(self, limit: int = 10) -> List[AgentTemplate]:
        """Get most downloaded templates"""
        templates = [t for t in self.templates.values() if t.is_published]
        templates.sort(key=lambda t: t.downloads, reverse=True)
        return templates[:limit]

    def increment_downloads(self, template_id: str):
        """Increment download counter"""
        template = self.get_template(template_id)
        if template:
            template.downloads += 1
            self.save_template(template)

    def update_rating(self, template_id: str, new_rating: float):
        """Update template rating"""
        template = self.get_template(template_id)
        if template:
            # Weighted average with existing rating
            total_reviews = template.reviews_count
            template.rating = (
                (template.rating * total_reviews + new_rating) /
                (total_reviews + 1)
            )
            template.reviews_count += 1
            self.save_template(template)

    def _update_index(self, template: AgentTemplate):
        """Update search index"""
        # Category index
        category_key = template.category.value
        if category_key not in self.index['category']:
            self.index['category'][category_key] = []
        if template.id not in self.index['category'][category_key]:
            self.index['category'][category_key].append(template.id)

        # Tags index
        for tag in template.tags:
            if tag not in self.index['tags']:
                self.index['tags'][tag] = []
            if template.id not in self.index['tags'][tag]:
                self.index['tags'][tag].append(template.id)

        # Author index
        if template.author not in self.index['author']:
            self.index['author'][template.author] = []
        if template.id not in self.index['author'][template.author]:
            self.index['author'][template.author].append(template.id)

    def get_stats(self) -> Dict[str, Any]:
        """Get registry statistics"""
        templates = list(self.templates.values())
        published = [t for t in templates if t.is_published]

        # Calculate average rating
        ratings = [t.rating for t in published if t.rating > 0]
        if HAS_NUMPY and ratings:
            avg_rating = float(np.mean(ratings))
        elif ratings:
            avg_rating = sum(ratings) / len(ratings)
        else:
            avg_rating = 0.0

        return {
            "total_templates": len(templates),
            "published_templates": len(published),
            "total_downloads": sum(t.downloads for t in published),
            "average_rating": avg_rating,
            "categories": {
                cat.value: len([t for t in published if t.category == cat])
                for cat in AgentCategory
            },
            "top_tags": self._get_top_tags(limit=10),
            "top_authors": self._get_top_authors(limit=5)
        }

    def _get_top_tags(self, limit: int = 10) -> List[Tuple[str, int]]:
        """Get most popular tags"""
        tag_counts = {}
        for template in self.templates.values():
            if template.is_published:
                for tag in template.tags:
                    tag_counts[tag] = tag_counts.get(tag, 0) + 1

        return sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:limit]

    def _get_top_authors(self, limit: int = 5) -> List[Tuple[str, int]]:
        """Get most prolific authors"""
        author_counts = {}
        for template in self.templates.values():
            if template.is_published:
                author_counts[template.author] = author_counts.get(template.author, 0) + 1

        return sorted(author_counts.items(), key=lambda x: x[1], reverse=True)[:limit]


class AgentCompositionEngine:
    """
    Agent composition engine for building workflows

    Inspired by:
    - AWS Bedrock: Supervisor + Routing modes
    - LangGraph: Graph-based composition
    - CrewAI: Role-based collaboration
    """

    def __init__(self, registry: AgentTemplateRegistry):
        self.registry = registry

    async def compose_workflow(
        self,
        agent_ids: List[str],
        orchestration_mode: OrchestrationMode,
        workflow_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compose workflow from multiple agent templates

        Args:
            agent_ids: List of agent template IDs to compose
            orchestration_mode: How to orchestrate (supervisor/routing/etc.)
            workflow_config: Configuration for the workflow

        Returns:
            Composed workflow specification
        """
        templates = [self.registry.get_template(aid) for aid in agent_ids]

        if any(t is None for t in templates):
            raise ValueError("One or more agent templates not found")

        # Build workflow graph
        workflow = {
            "id": workflow_config.get("id", f"workflow_{datetime.now().timestamp()}"),
            "name": workflow_config.get("name", "Composed Workflow"),
            "orchestration_mode": orchestration_mode.value,
            "agents": [t.to_dict() for t in templates],
            "nodes": [],
            "edges": [],
            "entry_point": None,
            "config": workflow_config
        }

        # Compose based on orchestration mode
        if orchestration_mode == OrchestrationMode.SUPERVISOR:
            workflow = self._compose_supervisor(templates, workflow)
        elif orchestration_mode == OrchestrationMode.ROUTING:
            workflow = self._compose_routing(templates, workflow)
        elif orchestration_mode == OrchestrationMode.SEQUENTIAL:
            workflow = self._compose_sequential(templates, workflow)
        elif orchestration_mode == OrchestrationMode.PARALLEL:
            workflow = self._compose_parallel(templates, workflow)
        else:
            workflow = self._compose_hybrid(templates, workflow)

        return workflow

    def _compose_supervisor(
        self,
        templates: List[AgentTemplate],
        workflow: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Supervisor mode composition (AWS Bedrock pattern)

        Supervisor breaks down task and delegates to sub-agents
        """
        # Create supervisor node
        supervisor_node = {
            "id": "supervisor",
            "name": "Workflow Supervisor",
            "role": "Task Coordinator",
            "type": "supervisor",
            "sub_agents": [t.id for t in templates]
        }

        workflow["nodes"].append(supervisor_node)
        workflow["entry_point"] = "supervisor"

        # Add sub-agent nodes
        for template in templates:
            workflow["nodes"].extend([asdict(node) for node in template.nodes])

        # Supervisor edges to all sub-agents
        for template in templates:
            workflow["edges"].append({
                "from": "supervisor",
                "to": template.nodes[0].id,
                "condition": f"task_requires_{template.category.value}"
            })

        return workflow

    def _compose_routing(
        self,
        templates: List[AgentTemplate],
        workflow: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Routing mode composition (AWS Bedrock pattern)

        Direct routing to specialized agents based on task type
        """
        # Create router node
        router_node = {
            "id": "router",
            "name": "Task Router",
            "role": "Route tasks to specialists",
            "type": "router",
            "routes": {
                t.category.value: t.id
                for t in templates
            }
        }

        workflow["nodes"].append(router_node)
        workflow["entry_point"] = "router"

        # Add specialist nodes
        for template in templates:
            workflow["nodes"].extend([asdict(node) for node in template.nodes])

            # Router edges to specialists
            workflow["edges"].append({
                "from": "router",
                "to": template.nodes[0].id,
                "condition": f"category == '{template.category.value}'"
            })

        return workflow

    def _compose_sequential(
        self,
        templates: List[AgentTemplate],
        workflow: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Sequential composition

        Agents execute one after another in order
        """
        # Add all nodes
        for template in templates:
            workflow["nodes"].extend([asdict(node) for node in template.nodes])

        # Set entry point to first agent
        workflow["entry_point"] = templates[0].nodes[0].id

        # Create sequential edges
        for i in range(len(templates) - 1):
            current_template = templates[i]
            next_template = templates[i + 1]

            # Edge from last node of current to first node of next
            workflow["edges"].append({
                "from": current_template.nodes[-1].id,
                "to": next_template.nodes[0].id
            })

        return workflow

    def _compose_parallel(
        self,
        templates: List[AgentTemplate],
        workflow: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Parallel composition

        All agents execute concurrently
        """
        # Create parallel coordinator
        coordinator_node = {
            "id": "parallel_coordinator",
            "name": "Parallel Coordinator",
            "role": "Execute agents in parallel",
            "type": "coordinator",
            "parallel_agents": [t.id for t in templates]
        }

        workflow["nodes"].append(coordinator_node)
        workflow["entry_point"] = "parallel_coordinator"

        # Add all agent nodes
        for template in templates:
            workflow["nodes"].extend([asdict(node) for node in template.nodes])

            # Coordinator edges to all agents
            workflow["edges"].append({
                "from": "parallel_coordinator",
                "to": template.nodes[0].id
            })

        return workflow

    def _compose_hybrid(
        self,
        templates: List[AgentTemplate],
        workflow: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Hybrid composition

        Combination of supervisor, routing, sequential, and parallel
        """
        # Default to supervisor mode for hybrid
        return self._compose_supervisor(templates, workflow)


# Factory functions
def create_template_registry(path: Path = None) -> AgentTemplateRegistry:
    """Factory function to create template registry"""
    return AgentTemplateRegistry(path)


def create_composition_engine(registry: AgentTemplateRegistry) -> AgentCompositionEngine:
    """Factory function to create composition engine"""
    return AgentCompositionEngine(registry)


if __name__ == "__main__":
    """Demo agent template system"""
    print("\n" + "=" * 70)
    print("DEVAGE AGENT TEMPLATE SYSTEM - DEMO")
    print("=" * 70)

    # Create registry
    registry = create_template_registry()

    print(f"\n✅ Template Registry Created")
    print(f"   Registry Path: {registry.registry_path}")
    print(f"   Loaded Templates: {len(registry.templates)}")

    # Get stats
    stats = registry.get_stats()
    print(f"\n📊 Registry Statistics:")
    print(f"   Total Templates: {stats['total_templates']}")
    print(f"   Published: {stats['published_templates']}")
    print(f"   Total Downloads: {stats['total_downloads']}")
    print(f"   Average Rating: {stats['average_rating']:.2f}")

    print("\n" + "=" * 70)
    print("READY FOR TEMPLATE CREATION")
    print("=" * 70)
