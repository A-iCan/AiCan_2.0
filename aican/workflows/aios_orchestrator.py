"""AiOS Workflow Orchestrator
Implements the 10/80/10 methodology with full workflow automation.
"""

import asyncio
import json
import yaml
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import os

from aican.agents.aios_workflow_agent import (
    AiOSWorkflowAgent, WorkflowPhase, ToolMode, WorkflowMetrics
)
from aican.agents.podcast_production_agent import PodcastProductionAgent
from aican.communication.podcast_feed import (
    episode_from_artifact,
    build_rss_feed,
    build_json_feed,
    persist_feed,
)
from aican.communication.podcast_audio import generate_placeholder_wav
from aican.state.models import create_initial_state
from aican.state.models import (
    AiCanAgentState, Task, TaskStatus, TaskPriority,
    Artifact, ArtifactType
)


@dataclass
class WorkflowContext:
    """Context for workflow execution"""
    workflow_id: str
    phase: WorkflowPhase
    config: Dict[str, Any]
    state: AiCanAgentState
    metrics: WorkflowMetrics
    artifacts: List[Artifact] = field(default_factory=list)
    errors: List[Dict[str, Any]] = field(default_factory=list)


class AiOSOrchestrator:
    """Main orchestrator for AiOS workflows"""
    
    def __init__(self, config_path: str = "configs/aios_workflow_config.yaml"):
        """Initialize the orchestrator with configuration"""
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.workflow_agent = AiOSWorkflowAgent()
        self.active_workflows: Dict[str, WorkflowContext] = {}
        self.n8n_client = None
        self.azure_client = None
        self._initialize_clients()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load workflow configuration from YAML"""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
                # Substitute environment variables
                return self._substitute_env_vars(config)
        return {}
    
    def _substitute_env_vars(self, config: Any) -> Any:
        """Recursively substitute environment variables in config"""
        if isinstance(config, dict):
            return {k: self._substitute_env_vars(v) for k, v in config.items()}
        elif isinstance(config, list):
            return [self._substitute_env_vars(item) for item in config]
        elif isinstance(config, str) and config.startswith("${") and config.endswith("}"):
            env_var = config[2:-1]
            return os.getenv(env_var, config)
        return config
    
    def _initialize_clients(self):
        """Initialize external service clients"""
        # Initialize n8n client if enabled
        if self.config.get('orchestration', {}).get('n8n', {}).get('enabled'):
            self._init_n8n_client()
        
        # Initialize Azure AI Foundry client if enabled
        if self.config.get('orchestration', {}).get('azure_ai_foundry', {}).get('enabled'):
            self._init_azure_client()
    
    def _init_n8n_client(self):
        """Initialize n8n automation client"""
        n8n_config = self.config['orchestration']['n8n']
        # Simulated n8n client initialization
        self.n8n_client = {
            'base_url': n8n_config.get('base_url'),
            'api_key': n8n_config.get('api_key'),
            'workflows': n8n_config.get('workflows', [])
        }
    
    def _init_azure_client(self):
        """Initialize Azure AI Foundry client"""
        azure_config = self.config['orchestration']['azure_ai_foundry']
        # Simulated Azure client initialization
        self.azure_client = {
            'subscription_id': azure_config.get('subscription_id'),
            'resource_group': azure_config.get('resource_group'),
            'workspace': azure_config.get('workspace'),
            'models': azure_config.get('models', [])
        }
    
    async def create_workflow(self, name: str, description: str) -> str:
        """Create a new workflow instance"""
        workflow_id = f"wf_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Initialize state
        state = AiCanAgentState(
            execution_id=workflow_id,
            timestamp=datetime.now(),
            metadata={
                'name': name,
                'description': description,
                'methodology': '10/80/10'
            }
        )
        
        # Create workflow context
        context = WorkflowContext(
            workflow_id=workflow_id,
            phase=WorkflowPhase.PLANNING,
            config=self.config,
            state=state,
            metrics=WorkflowMetrics()
        )
        
        self.active_workflows[workflow_id] = context
        return workflow_id
    
    async def execute_phase(self, workflow_id: str, phase: WorkflowPhase) -> Dict[str, Any]:
        """Execute a specific workflow phase"""
        if workflow_id not in self.active_workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        context = self.active_workflows[workflow_id]
        context.phase = phase
        
        # Get phase configuration
        phase_config = self.config['workflow']['phases'].get(phase.value, {})
        
        # Track phase start time
        start_time = datetime.now()
        
        try:
            # Execute phase based on type
            if phase == WorkflowPhase.PLANNING:
                result = await self._execute_planning_phase(context, phase_config)
            elif phase == WorkflowPhase.EXECUTION:
                result = await self._execute_execution_phase(context, phase_config)
            elif phase == WorkflowPhase.REFINEMENT:
                result = await self._execute_refinement_phase(context, phase_config)
            elif phase == WorkflowPhase.DEPLOYMENT:
                result = await self._execute_deployment_phase(context)
            elif phase == WorkflowPhase.MONITORING:
                result = await self._execute_monitoring_phase(context)
            else:
                result = {'status': 'unknown_phase'}
            
            # Track phase completion time
            duration = (datetime.now() - start_time).total_seconds()
            context.metrics.phase_times[phase.value] = duration
            
            return {
                'workflow_id': workflow_id,
                'phase': phase.value,
                'status': 'completed',
                'duration': duration,
                'result': result
            }
            
        except Exception as e:
            context.errors.append({
                'phase': phase.value,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            return {
                'workflow_id': workflow_id,
                'phase': phase.value,
                'status': 'failed',
                'error': str(e)
            }
    
    async def _execute_planning_phase(self, context: WorkflowContext, config: Dict) -> Dict:
        """Execute the planning phase (10% allocation)"""
        results = {}
        
        # Execute planning tools
        for tool in config.get('tools', []):
            tool_name = tool['name']
            tool_mode = tool['mode']
            
            # Track tool usage
            context.metrics.tool_usage[tool_name] = \
                context.metrics.tool_usage.get(tool_name, 0) + 1
            
            # Simulate tool execution
            if tool_name == "Perplexity":
                results['research'] = await self._simulate_perplexity_search()
            elif tool_name == "GPT-4o":
                results['plan'] = await self._simulate_gpt4o_planning()
            elif tool_name == "v0":
                results['ui_design'] = await self._simulate_v0_design()
            elif tool_name == "NotebookLM":
                results['deep_research'] = await self._simulate_notebooklm_research()
        
        # Create planning artifacts (TypedDict-compatible)
        for output in config.get('outputs', []):
            artifact = {
                'id': f"planning_{output}_{datetime.now().timestamp()}",
                'type': ArtifactType.DOCUMENTATION,
                'content': f"Planning artifact: {output}",
                'metadata': {'phase': 'planning', 'name': output},
                'created_by': 'aios_orchestrator',
                'created_at': datetime.now(),
                'version': '1.0',
                'validation_status': 'draft',
                'confidence_score': 0.9,
            }
            context.artifacts.append(artifact)  # type: ignore[arg-type]
        
        return results
    
    async def _execute_execution_phase(self, context: WorkflowContext, config: Dict) -> Dict:
        """Execute the main execution phase (80% allocation)"""
        results = {}
        
        # Execute primary tools
        primary_tools = config.get('tools', {}).get('primary', [])
        for tool in primary_tools:
            tool_name = tool['name']
            context.metrics.tool_usage[tool_name] = \
                context.metrics.tool_usage.get(tool_name, 0) + 1
            
            if tool_name == "Copilot":
                results['code_generation'] = await self._simulate_copilot_generation()
            elif tool_name == "Claude":
                results['problem_solving'] = await self._simulate_claude_thinking()
            elif tool_name == "Cursor":
                results['rapid_dev'] = await self._simulate_cursor_development()
        
        # Execute orchestration tools
        if self.n8n_client:
            results['automation'] = await self._execute_n8n_workflows()
        
        if self.azure_client:
            results['ai_models'] = await self._execute_azure_models()

        # Podcast production + feed handling (config-driven)
        try:
            podcast_cfg = (self.config.get('agents', {}) or {}).get('podcast', {}) or {}
            if bool(podcast_cfg.get('enabled', False)):
                # Build a minimal state for the agent with topic and optional episode number
                st = create_initial_state(context.workflow_id, 'Produce AI Daily podcast: AI and healthcare')
                st.setdefault('tasks', []).append({
                    'id': f"task_{datetime.now().strftime('%H%M%S')}",
                    'description': 'produce ai daily episode',
                    'params': {'topic': 'AI and healthcare'},
                })
                agent = PodcastProductionAgent()
                await agent.initialize()
                pres = await agent.run(st)
                citations = []
                if pres.get('artifact') and isinstance(pres['artifact'], dict):
                    citations = list((pres['artifact'].get('content') or {}).get('citations') or [])
                pod = {
                    'success': bool(pres.get('success', False)),
                    'episode_title': pres.get('episode_title'),
                    'segments': pres.get('segments', []),
                    'citations': citations,
                }
                if pres.get('artifact'):
                    context.artifacts.append(pres['artifact'])  # type: ignore[arg-type]
                    # Feed preview and optional persistence
                    feed_cfg = (podcast_cfg.get('feed', {}) or {}) if isinstance(podcast_cfg, dict) else {}
                    if bool(feed_cfg.get('enabled', True)):
                        ep = episode_from_artifact(pres['artifact'])  # type: ignore[arg-type]
                        feed_info = {
                            'title': feed_cfg.get('title', 'AI Daily Podcast'),
                            'link': feed_cfg.get('link', 'https://aican.ai/podcast'),
                            'description': feed_cfg.get('description', 'AI and healthcare updates'),
                            'language': feed_cfg.get('language', 'en-US'),
                        }
                        # If persisting and audio enabled, generate enclosure
                        if bool(feed_cfg.get('persist', False)):
                            outdir = str(feed_cfg.get('output_dir', 'podcast_feed'))
                            audio_cfg = (feed_cfg.get('audio') or {}) if isinstance(feed_cfg, dict) else {}
                            if bool(audio_cfg.get('enabled', False)):
                                audio_dir = os.path.join(outdir, str(audio_cfg.get('subdir', 'audio')))
                                wav_path, wav_size = generate_placeholder_wav(audio_dir, filename=f"{ep.get('guid') or 'episode'}.wav", duration_seconds=int(audio_cfg.get('duration_seconds', 3)))
                                ep['enclosure_url'] = f"https://aican.ai/podcast/audio/{os.path.basename(wav_path)}"
                                ep['enclosure_length'] = wav_size
                                ep['enclosure_type'] = 'audio/wav'
                        rss_str = build_rss_feed([ep], feed_info)
                        json_feed = build_json_feed([ep], feed_info)
                        pod['feed_preview'] = {
                            'rss': rss_str[:5000],
                            'json': {'title': json_feed.get('title'), 'items': json_feed.get('items', [])[:1]},
                        }
                        if bool(feed_cfg.get('persist', False)):
                            try:
                                outdir = str(feed_cfg.get('output_dir', 'podcast_feed'))
                                rss_path, json_path = persist_feed(rss_str, json_feed, outdir)
                                pod['feed_files'] = {'rss': rss_path, 'json': json_path}
                            except Exception:
                                pod['feed_files'] = {'error': 'persist_failed'}
                results['podcast'] = pod
        except Exception:
            results['podcast'] = {'success': False, 'error': 'podcast_integration_failed'}

        return results
    
    async def _execute_refinement_phase(self, context: WorkflowContext, config: Dict) -> Dict:
        """Execute the refinement phase (10% allocation)"""
        results = {}
        
        for tool in config.get('tools', []):
            tool_name = tool['name']
            context.metrics.tool_usage[tool_name] = \
                context.metrics.tool_usage.get(tool_name, 0) + 1
            
            if tool_name == "SonataFlow":
                results['scaling'] = await self._simulate_sonataflow_scaling()
            elif tool_name == "Mem0":
                results['tracking'] = await self._simulate_mem0_tracking()
            elif tool_name == "Cal.com":
                results['scheduling'] = await self._simulate_calcom_scheduling()
        
        return results
    
    async def _execute_deployment_phase(self, context: WorkflowContext) -> Dict:
        """Execute deployment phase"""
        deployment_config = self.config.get('deployment', {})
        environment = deployment_config.get('environments', {}).get('development', {})
        
        return {
            'environment': 'development',
            'auto_deploy': environment.get('auto_deploy', False),
            'url': environment.get('url', 'http://localhost:8000'),
            'status': 'simulated_deployment'
        }
    
    async def _execute_monitoring_phase(self, context: WorkflowContext) -> Dict:
        """Execute monitoring phase"""
        monitoring_config = self.config.get('monitoring', {})
        
        return {
            'metrics': monitoring_config.get('metrics', []),
            'alerts': monitoring_config.get('alerts', []),
            'status': 'monitoring_active'
        }
    
    async def _execute_n8n_workflows(self) -> Dict:
        """Execute n8n automation workflows"""
        results: Dict[str, Any] = {}
        if not self.n8n_client:
            return results

        workflows = self.n8n_client.get('workflows', [])
        sem = asyncio.Semaphore(5)

        async def run_wf(wf: Dict[str, Any]):
            async with sem:
                try:
                    log_event(self.logger, 20, "n8n_start", name=wf.get('name'))
                except Exception:
                    pass
                await asyncio.sleep(0.01)
                results[wf['name']] = {
                    'trigger': wf.get('trigger'),
                    'status': 'simulated_execution'
                }
                try:
                    log_event(self.logger, 20, "n8n_end", name=wf.get('name'), status='completed')
                except Exception:
                    pass

        await asyncio.gather(*[asyncio.create_task(run_wf(wf)) for wf in workflows])
        return results
    
    async def _execute_azure_models(self) -> Dict:
        """Execute Azure AI Foundry models"""
        results: Dict[str, Any] = {}
        if not self.azure_client:
            return results

        models = self.azure_client.get('models', [])
        sem = asyncio.Semaphore(3)

        async def run_model(m: Dict[str, Any]):
            async with sem:
                try:
                    log_event(self.logger, 20, "azure_model_start", name=m.get('name'))
                except Exception:
                    pass
                await asyncio.sleep(0.02)
                results[m['name']] = {
                    'deployment': m.get('deployment'),
                    'status': 'simulated_inference'
                }
                try:
                    log_event(self.logger, 20, "azure_model_end", name=m.get('name'), status='completed')
                except Exception:
                    pass

        await asyncio.gather(*[asyncio.create_task(run_model(m)) for m in models])
        return results
    
    # Simulation methods for tools
    async def _simulate_perplexity_search(self) -> Dict:
        """Simulate Perplexity search"""
        await asyncio.sleep(0.1)
        return {'search_results': ['result1', 'result2'], 'status': 'completed'}
    
    async def _simulate_gpt4o_planning(self) -> Dict:
        """Simulate GPT-4o planning"""
        await asyncio.sleep(0.1)
        return {'project_plan': 'Generated project plan', 'architecture': 'System architecture'}
    
    async def _simulate_v0_design(self) -> Dict:
        """Simulate v0 UI design"""
        await asyncio.sleep(0.1)
        return {'ui_mockups': ['mockup1.png', 'mockup2.png'], 'components': ['header', 'dashboard']}
    
    async def _simulate_notebooklm_research(self) -> Dict:
        """Simulate NotebookLM research"""
        await asyncio.sleep(0.1)
        return {'research_summary': 'Deep research findings', 'references': ['ref1', 'ref2']}
    
    async def _simulate_copilot_generation(self) -> Dict:
        """Simulate GitHub Copilot code generation"""
        await asyncio.sleep(0.1)
        return {'generated_files': ['main.py', 'utils.py'], 'lines_generated': 500}
    
    async def _simulate_claude_thinking(self) -> Dict:
        """Simulate Claude problem solving"""
        await asyncio.sleep(0.1)
        return {'solutions': ['solution1', 'solution2'], 'complexity_handled': 'high'}
    
    async def _simulate_cursor_development(self) -> Dict:
        """Simulate Cursor rapid development"""
        await asyncio.sleep(0.1)
        return {'features_implemented': ['feature1', 'feature2'], 'development_speed': 'fast'}
    
    async def _simulate_sonataflow_scaling(self) -> Dict:
        """Simulate SonataFlow scaling"""
        await asyncio.sleep(0.1)
        return {'scaling_strategy': 'horizontal', 'instances': 5}
    
    async def _simulate_mem0_tracking(self) -> Dict:
        """Simulate Mem0 progress tracking"""
        await asyncio.sleep(0.1)
        return {'progress': 85, 'milestones_completed': ['m1', 'm2']}
    
    async def _simulate_calcom_scheduling(self) -> Dict:
        """Simulate Cal.com scheduling"""
        await asyncio.sleep(0.1)
        return {'scheduled_meetings': ['review', 'demo'], 'next_milestone': '2025-01-10'}
    
    async def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Get the current status of a workflow"""
        if workflow_id not in self.active_workflows:
            return {'error': 'Workflow not found'}
        
        context = self.active_workflows[workflow_id]
        return {
            'workflow_id': workflow_id,
            'current_phase': context.phase.value,
            'metrics': {
                'phase_times': context.metrics.phase_times,
                'tool_usage': context.metrics.tool_usage,
                'cost_tracking': context.metrics.cost_tracking
            },
            'artifacts_count': len(context.artifacts),
            'errors_count': len(context.errors),
            'state': context.state.to_dict() if hasattr(context.state, 'to_dict') else {}
        }
    
    async def complete_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Complete and finalize a workflow"""
        if workflow_id not in self.active_workflows:
            return {'error': 'Workflow not found'}
        
        context = self.active_workflows[workflow_id]
        
        # Calculate final metrics
        total_time = sum(context.metrics.phase_times.values())
        total_cost = sum(context.metrics.cost_tracking.values())
        
        result = {
            'workflow_id': workflow_id,
            'status': 'completed',
            'total_time': total_time,
            'total_cost': total_cost,
            'artifacts': len(context.artifacts),
            'errors': len(context.errors),
            'metrics': {
                'phase_times': context.metrics.phase_times,
                'tool_usage': context.metrics.tool_usage,
                'cost_tracking': context.metrics.cost_tracking,
                'student_savings': context.metrics.student_savings,
                'scalability_score': context.metrics.scalability_score,
                'compliance_score': context.metrics.compliance_score
            }
        }
        
        # Clean up
        del self.active_workflows[workflow_id]
        
        return result


# Convenience functions for standalone usage
async def create_and_run_workflow(name: str, description: str) -> Dict[str, Any]:
    """Create and run a complete workflow"""
    orchestrator = AiOSOrchestrator()
    
    # Create workflow
    workflow_id = await orchestrator.create_workflow(name, description)
    
    # Execute all phases
    results = {}
    for phase in [WorkflowPhase.PLANNING, WorkflowPhase.EXECUTION, WorkflowPhase.REFINEMENT]:
        results[phase.value] = await orchestrator.execute_phase(workflow_id, phase)
    
    # Complete workflow
    final_result = await orchestrator.complete_workflow(workflow_id)
    final_result['phase_results'] = results
    
    return final_result


if __name__ == "__main__":
    # Minimal CLI for ad-hoc runs
    import argparse

    parser = argparse.ArgumentParser(description="Run AiOS Orchestrator")
    parser.add_argument("--name", default="AiOS Development Pipeline")
    parser.add_argument("--description", default="Implement complete AiOS workflow with 10/80/10 methodology")
    parser.add_argument("--use-code-agent", dest="use_code_agent", action="store_true", help="Enable expert Code Agent in execution phase")
    parser.add_argument("--no-use-code-agent", dest="use_code_agent", action="store_false", help="Disable expert Code Agent")
    parser.add_argument("--code-agent-variant", dest="code_agent_variant", choices=["expert", "legacy"], help="Choose code agent implementation")
    parser.set_defaults(use_code_agent=None)
    args = parser.parse_args()

    async def main():
        orch = AiOSOrchestrator()
        # Apply CLI override if provided
        exec_cfg = orch.config.setdefault('workflow', {}).setdefault('phases', {}).setdefault('execution', {})
        if args.use_code_agent is not None:
            exec_cfg['use_code_agent'] = bool(args.use_code_agent)
        if args.code_agent_variant:
            exec_cfg['code_agent_variant'] = args.code_agent_variant

        wf_id = await orch.create_workflow(args.name, args.description)
        phases = [WorkflowPhase.PLANNING, WorkflowPhase.EXECUTION, WorkflowPhase.REFINEMENT]
        # Respect deployment/monitoring auto logic
        try:
            envs = (orch.config.get('deployment', {}) or {}).get('environments', {}) or {}
            if any(bool(cfg.get('auto_deploy')) for cfg in envs.values()):
                phases.append(WorkflowPhase.DEPLOYMENT)
        except Exception:
            pass
        if (orch.config.get('monitoring') or {}):
            phases.append(WorkflowPhase.MONITORING)
        results = {}
        for ph in phases:
            results[ph.value] = await orch.execute_phase(wf_id, ph)
        final = await orch.complete_workflow(wf_id)
        final['phase_results'] = results
        print(json.dumps(final, indent=2, default=str))

    asyncio.run(main())
