#!/usr/bin/env python3
"""
DevAge Evaluation Scoring Pipeline
Implements feedback loops with pass@k, latency, and accuracy scoring
Enables agents to auto-refine prompts and code based on performance metrics
"""

import asyncio
import json
import logging
import time
import statistics
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import subprocess
import psutil
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - EvalPipeline - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DevAgeEvalPipeline:
    """Evaluation and scoring system for autonomous agent improvement"""
    
    def __init__(self):
        self.metrics_history = []
        self.performance_thresholds = {
            'pass_rate': 0.8,  # 80% minimum pass rate
            'latency_max': 30.0,  # 30 seconds max response time
            'accuracy_min': 0.85,  # 85% minimum accuracy
            'cost_per_task_max': 0.10  # $0.10 max cost per task
        }
        
        self.eval_categories = [
            'code_generation',
            'problem_solving', 
            'testing',
            'deployment',
            'monitoring',
            'communication'
        ]
        
        self.scoring_weights = {
            'correctness': 0.4,
            'efficiency': 0.3,
            'maintainability': 0.2,
            'innovation': 0.1
        }
    
    async def start_continuous_evaluation(self):
        """Start continuous evaluation loop"""
        logger.info("🎯 Starting DevAge Evaluation Scoring Pipeline")
        
        while True:
            try:
                # Collect performance data
                metrics = await self.collect_agent_metrics()
                
                # Score agent performance  
                scores = await self.score_agent_performance(metrics)
                
                # Generate improvement recommendations
                recommendations = await self.generate_improvements(scores)
                
                # Apply auto-refinements
                await self.apply_auto_refinements(recommendations)
                
                # Save evaluation results
                await self.save_evaluation_results(scores, recommendations)
                
                # Log performance summary
                await self.log_performance_summary(scores)
                
                # Wait before next evaluation cycle
                await asyncio.sleep(300)  # Evaluate every 5 minutes
                
            except Exception as e:
                logger.error(f"❌ Evaluation pipeline error: {e}")
                await asyncio.sleep(60)
    
    async def collect_agent_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive metrics from all agents"""
        logger.info("📊 Collecting agent performance metrics")
        
        metrics = {
            'timestamp': datetime.now().isoformat(),
            'agents': {},
            'system_metrics': await self.get_system_metrics(),
            'task_metrics': await self.get_task_metrics()
        }
        
        # Collect metrics from each agent
        agents_dir = Path.home() / '.devage' / 'agents'
        if agents_dir.exists():
            for agent_file in agents_dir.glob('*.json'):
                agent_id = agent_file.stem
                try:
                    with open(agent_file) as f:
                        agent_data = json.load(f)
                    
                    agent_metrics = await self.evaluate_agent(agent_id, agent_data)
                    metrics['agents'][agent_id] = agent_metrics
                    
                except Exception as e:
                    logger.warning(f"⚠️  Failed to collect metrics for {agent_id}: {e}")
        
        return metrics
    
    async def evaluate_agent(self, agent_id: str, agent_data: Dict) -> Dict[str, Any]:
        """Evaluate individual agent performance"""
        
        # Calculate pass@k metrics
        task_results = await self.get_agent_task_results(agent_id)
        pass_at_k = self.calculate_pass_at_k(task_results, k=5)
        
        # Calculate latency metrics
        latency_metrics = self.calculate_latency_metrics(task_results)
        
        # Calculate accuracy metrics
        accuracy_metrics = self.calculate_accuracy_metrics(task_results)
        
        # Calculate cost metrics
        cost_metrics = await self.calculate_cost_metrics(agent_id)
        
        # Composite scoring
        composite_score = self.calculate_composite_score({
            'pass_at_k': pass_at_k,
            'latency': latency_metrics,
            'accuracy': accuracy_metrics,
            'cost': cost_metrics
        })
        
        return {
            'agent_id': agent_id,
            'category': agent_data.get('category', 'unknown'),
            'pass_at_k': pass_at_k,
            'latency': latency_metrics,
            'accuracy': accuracy_metrics,
            'cost': cost_metrics,
            'composite_score': composite_score,
            'last_active': agent_data.get('last_heartbeat'),
            'uptime': self.calculate_uptime(agent_data),
            'resource_usage': await self.get_agent_resource_usage(agent_id)
        }
    
    def calculate_pass_at_k(self, task_results: List[Dict], k: int = 5) -> float:
        """Calculate pass@k metric - probability that at least one of k attempts passes"""
        if not task_results:
            return 0.0
        
        # Group results by task type
        task_groups = {}
        for result in task_results:
            task_type = result.get('task_type', 'default')
            if task_type not in task_groups:
                task_groups[task_type] = []
            task_groups[task_type].append(result)
        
        pass_rates = []
        for task_type, results in task_groups.items():
            # Take up to k most recent attempts
            recent_results = sorted(results, key=lambda x: x.get('timestamp', ''))[-k:]
            
            # Check if at least one passed
            passed = any(r.get('success', False) for r in recent_results)
            pass_rates.append(1.0 if passed else 0.0)
        
        return statistics.mean(pass_rates) if pass_rates else 0.0
    
    def calculate_latency_metrics(self, task_results: List[Dict]) -> Dict[str, float]:
        """Calculate latency performance metrics"""
        latencies = [r.get('execution_time', 0) for r in task_results if r.get('execution_time')]
        
        if not latencies:
            return {'mean': 0, 'p95': 0, 'p99': 0}
        
        return {
            'mean': statistics.mean(latencies),
            'median': statistics.median(latencies),
            'p95': sorted(latencies)[int(0.95 * len(latencies))],
            'p99': sorted(latencies)[int(0.99 * len(latencies))] if len(latencies) > 10 else max(latencies)
        }
    
    def calculate_accuracy_metrics(self, task_results: List[Dict]) -> Dict[str, float]:
        """Calculate accuracy metrics across different dimensions"""
        if not task_results:
            return {'overall': 0, 'code_quality': 0, 'functional': 0}
        
        # Overall success rate
        overall_accuracy = sum(1 for r in task_results if r.get('success')) / len(task_results)
        
        # Code quality accuracy (for code generation tasks)
        code_tasks = [r for r in task_results if r.get('task_type') == 'code_generation']
        code_quality = 0
        if code_tasks:
            code_quality = sum(1 for r in code_tasks if r.get('code_quality_score', 0) >= 0.8) / len(code_tasks)
        
        # Functional accuracy (tests passing)
        functional_tasks = [r for r in task_results if r.get('tests_passed') is not None]
        functional_accuracy = 0
        if functional_tasks:
            functional_accuracy = sum(1 for r in functional_tasks if r.get('tests_passed', 0) > 0) / len(functional_tasks)
        
        return {
            'overall': overall_accuracy,
            'code_quality': code_quality,
            'functional': functional_accuracy
        }
    
    async def calculate_cost_metrics(self, agent_id: str) -> Dict[str, float]:
        """Calculate cost efficiency metrics"""
        # Stub implementation - replace with actual cost tracking
        return {
            'tokens_used': 1000,  # Example values
            'cost_per_task': 0.05,
            'cost_efficiency_score': 0.9
        }
    
    def calculate_composite_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate weighted composite performance score"""
        scores = []
        
        # Pass@k score (higher is better)
        pass_score = metrics.get('pass_at_k', 0)
        scores.append(('correctness', pass_score))
        
        # Latency score (lower latency is better)
        latency = metrics.get('latency', {}).get('mean', 30)
        latency_score = max(0, 1 - (latency / 60))  # Normalize against 60s max
        scores.append(('efficiency', latency_score))
        
        # Accuracy score
        accuracy_score = metrics.get('accuracy', {}).get('overall', 0)
        scores.append(('maintainability', accuracy_score))
        
        # Cost efficiency score
        cost_score = metrics.get('cost', {}).get('cost_efficiency_score', 0.5)
        scores.append(('innovation', cost_score))
        
        # Calculate weighted average
        weighted_sum = sum(self.scoring_weights.get(category, 0.25) * score 
                          for category, score in scores)
        
        return weighted_sum
    
    async def score_agent_performance(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Score overall agent performance and identify areas for improvement"""
        logger.info("🏆 Scoring agent performance across all categories")
        
        scores = {
            'timestamp': metrics['timestamp'],
            'overall_system_health': self.calculate_system_health_score(metrics),
            'agent_scores': {},
            'category_averages': {},
            'improvement_areas': [],
            'top_performers': []
        }
        
        # Score individual agents
        for agent_id, agent_metrics in metrics['agents'].items():
            scores['agent_scores'][agent_id] = {
                'composite_score': agent_metrics['composite_score'],
                'category': agent_metrics['category'],
                'performance_grade': self.get_performance_grade(agent_metrics['composite_score']),
                'strengths': self.identify_strengths(agent_metrics),
                'weaknesses': self.identify_weaknesses(agent_metrics)
            }
        
        # Calculate category averages
        for category in self.eval_categories:
            category_agents = [
                agent_data for agent_data in scores['agent_scores'].values() 
                if agent_data.get('category') == category
            ]
            
            if category_agents:
                avg_score = statistics.mean([a['composite_score'] for a in category_agents])
                scores['category_averages'][category] = {
                    'average_score': avg_score,
                    'agent_count': len(category_agents),
                    'performance_grade': self.get_performance_grade(avg_score)
                }
        
        # Identify improvement areas
        scores['improvement_areas'] = self.identify_improvement_areas(scores)
        
        # Identify top performers
        scores['top_performers'] = self.identify_top_performers(scores)
        
        return scores
    
    async def generate_improvements(self, scores: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate specific improvement recommendations based on scores"""
        logger.info("💡 Generating improvement recommendations")
        
        recommendations = []
        
        # System-wide improvements
        if scores['overall_system_health'] < 0.8:
            recommendations.append({
                'type': 'system',
                'priority': 'high',
                'area': 'system_health',
                'action': 'Optimize system resources and agent coordination',
                'expected_impact': 'Improve overall system performance by 15-25%'
            })
        
        # Agent-specific improvements
        for agent_id, agent_score in scores['agent_scores'].items():
            if agent_score['composite_score'] < 0.7:
                recommendations.extend(self.generate_agent_improvements(agent_id, agent_score))
        
        # Category improvements
        for category, category_data in scores['category_averages'].items():
            if category_data['average_score'] < 0.75:
                recommendations.append({
                    'type': 'category',
                    'priority': 'medium',
                    'area': category,
                    'action': f'Enhance {category} agent capabilities',
                    'expected_impact': f'Improve {category} performance by 10-20%'
                })
        
        # Sort by priority
        priority_order = {'high': 3, 'medium': 2, 'low': 1}
        recommendations.sort(key=lambda x: priority_order.get(x['priority'], 0), reverse=True)
        
        return recommendations
    
    def generate_agent_improvements(self, agent_id: str, agent_score: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate improvement recommendations for specific agent"""
        improvements = []
        
        # Check specific weaknesses
        for weakness in agent_score.get('weaknesses', []):
            if weakness == 'low_pass_rate':
                improvements.append({
                    'type': 'agent',
                    'agent_id': agent_id,
                    'priority': 'high',
                    'area': 'pass_rate',
                    'action': 'Refine prompts and add error handling',
                    'expected_impact': 'Increase pass rate by 20-30%'
                })
            elif weakness == 'high_latency':
                improvements.append({
                    'type': 'agent',
                    'agent_id': agent_id,
                    'priority': 'medium',
                    'area': 'latency',
                    'action': 'Optimize processing pipeline and caching',
                    'expected_impact': 'Reduce response time by 40-60%'
                })
            elif weakness == 'low_accuracy':
                improvements.append({
                    'type': 'agent',
                    'agent_id': agent_id,
                    'priority': 'high',
                    'area': 'accuracy',
                    'action': 'Improve validation and testing procedures',
                    'expected_impact': 'Increase accuracy by 15-25%'
                })
        
        return improvements
    
    async def apply_auto_refinements(self, recommendations: List[Dict[str, Any]]):
        """Apply automated improvements based on recommendations"""
        logger.info("🔧 Applying automated refinements")
        
        applied_count = 0
        
        for rec in recommendations:
            if rec['type'] == 'agent' and rec['priority'] == 'high':
                try:
                    if rec['area'] == 'pass_rate':
                        await self.refine_agent_prompts(rec['agent_id'])
                        applied_count += 1
                    elif rec['area'] == 'latency':
                        await self.optimize_agent_performance(rec['agent_id'])
                        applied_count += 1
                        
                except Exception as e:
                    logger.warning(f"⚠️  Failed to apply refinement for {rec['agent_id']}: {e}")
        
        logger.info(f"✅ Applied {applied_count} automated refinements")
    
    async def refine_agent_prompts(self, agent_id: str):
        """Automatically refine agent prompts based on performance data"""
        logger.info(f"🎯 Refining prompts for agent: {agent_id}")
        
        # Create refined prompt template
        refined_prompt = f"""
# REFINED PROMPT FOR {agent_id.upper()}
# Generated by DevAge Eval Pipeline - {datetime.now().isoformat()}

## Performance-Based Improvements:
1. Enhanced error handling and validation
2. Improved step-by-step reasoning
3. Added quality checks and self-verification
4. Optimized for higher pass rates

## Core Instructions:
[Previous instructions with performance optimizations applied]

## Success Criteria:
- Pass rate target: >85%
- Response time target: <15 seconds  
- Accuracy target: >90%

## Auto-Refinement History:
- Refined on: {datetime.now().isoformat()}
- Reason: Low pass rate performance
- Expected improvement: 20-30% pass rate increase
"""
        
        # Save refined prompt
        prompt_file = Path.home() / '.devage' / 'prompts' / f'{agent_id}_refined.txt'
        prompt_file.parent.mkdir(exist_ok=True)
        
        with open(prompt_file, 'w') as f:
            f.write(refined_prompt)
        
        logger.info(f"✅ Saved refined prompt for {agent_id}")
    
    # Additional helper methods...
    def get_performance_grade(self, score: float) -> str:
        """Convert numeric score to letter grade"""
        if score >= 0.9: return 'A'
        elif score >= 0.8: return 'B'
        elif score >= 0.7: return 'C'
        elif score >= 0.6: return 'D'
        else: return 'F'
    
    def calculate_system_health_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate overall system health score"""
        system_metrics = metrics.get('system_metrics', {})
        
        # Weight different factors
        memory_score = max(0, 1 - (system_metrics.get('memory_percent', 50) / 100))
        cpu_score = max(0, 1 - (system_metrics.get('cpu_percent', 50) / 100))
        agent_count_score = min(1, len(metrics.get('agents', {})) / 26)
        
        return (memory_score * 0.3 + cpu_score * 0.3 + agent_count_score * 0.4)
    
    async def get_system_metrics(self) -> Dict[str, Any]:
        """Get current system resource metrics"""
        return {
            'memory_percent': psutil.virtual_memory().percent,
            'cpu_percent': psutil.cpu_percent(interval=1),
            'disk_percent': psutil.disk_usage('/').percent,
            'load_average': os.getloadavg()[0] if hasattr(os, 'getloadavg') else 0
        }
    
    async def save_evaluation_results(self, scores: Dict[str, Any], recommendations: List[Dict]):
        """Save evaluation results for historical tracking"""
        results = {
            'timestamp': datetime.now().isoformat(),
            'scores': scores,
            'recommendations': recommendations,
            'pipeline_version': '1.0'
        }
        
        results_file = Path.home() / '.devage' / 'eval_results' / f"eval_{int(time.time())}.json"
        results_file.parent.mkdir(exist_ok=True)
        
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)

async def main():
    """Main entry point for evaluation pipeline"""
    pipeline = DevAgeEvalPipeline()
    await pipeline.start_continuous_evaluation()

if __name__ == "__main__":
    asyncio.run(main())