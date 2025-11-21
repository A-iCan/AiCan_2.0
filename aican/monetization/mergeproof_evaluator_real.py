#!/usr/bin/env python3
"""
Real MergeProof evaluator - replaces hardcoded 0.85 scores.
Implements actual Lighthouse score analysis + regression detection.
"""

import json
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import statistics

@dataclass
class LighthouseMetrics:
    """Lighthouse audit metrics."""
    performance: float
    accessibility: float
    best_practices: float
    seo: float
    timestamp: str
    
    def overall_score(self) -> float:
        """Calculate weighted overall score."""
        return (self.performance * 0.40 + 
                self.accessibility * 0.20 + 
                self.best_practices * 0.20 + 
                self.seo * 0.20)


class MergeProofRealEvaluator:
    """Real evaluator that actually analyzes Lighthouse metrics."""
    
    def __init__(self, baseline_path: Optional[str] = None):
        self.baseline_metrics: Dict[str, LighthouseMetrics] = {}
        self.audit_history: List[LighthouseMetrics] = []
        if baseline_path:
            self._load_baseline(baseline_path)
    
    def evaluate_dashboard_quality(
        self, 
        page_title: str,
        page_url: str,
        lh_scores: Dict[str, float],
        baseline: Optional[Dict[str, float]] = None
    ) -> Dict:
        """
        Evaluate actual dashboard/page quality.
        
        Args:
            page_title: Dashboard/page name
            page_url: URL being audited
            lh_scores: Lighthouse scores {metric: score}
            baseline: Previous audit scores for regression detection
            
        Returns:
            dict with:
            - quality_rating: 0-1 score
            - recommendations: List of actionable items
            - regressions: List of detected regressions
            - next_steps: Recommended actions
        """
        
        # Create metrics object
        metrics = LighthouseMetrics(
            performance=lh_scores.get('performance', 50),
            accessibility=lh_scores.get('accessibility', 50),
            best_practices=lh_scores.get('best_practices', 50),
            seo=lh_scores.get('seo', 50),
            timestamp=datetime.now().isoformat()
        )
        self.audit_history.append(metrics)
        
        # Calculate actual quality rating
        overall = metrics.overall_score()
        quality_rating = overall / 100.0  # Normalize 0-1
        
        # Detect regressions (if baseline provided)
        regressions = self._detect_regressions(metrics, baseline) if baseline else []
        
        # Generate recommendations
        recommendations = self._generate_recommendations(metrics)
        
        # Determine priority level
        priority = self._assess_priority(quality_rating, regressions)
        
        return {
            "page_title": page_title,
            "page_url": page_url,
            "quality_rating": round(quality_rating, 3),
            "overall_score": round(overall, 1),
            "scores": {
                "performance": metrics.performance,
                "accessibility": metrics.accessibility,
                "best_practices": metrics.best_practices,
                "seo": metrics.seo
            },
            "regressions": regressions,
            "recommendations": recommendations,
            "priority_level": priority,
            "audit_timestamp": metrics.timestamp,
            "actionable_insights": self._generate_insights(metrics, recommendations),
            "cost_estimate": self._estimate_audit_cost(priority)
        }
    
    def _detect_regressions(
        self, 
        current: LighthouseMetrics,
        baseline: Dict[str, float]
    ) -> List[Dict]:
        """Detect performance regressions from baseline."""
        regressions = []
        
        metrics_map = {
            "performance": current.performance,
            "accessibility": current.accessibility,
            "best_practices": current.best_practices,
            "seo": current.seo
        }
        
        for metric, current_score in metrics_map.items():
            baseline_score = baseline.get(metric, current_score)
            difference = baseline_score - current_score
            
            if difference > 10:  # Threshold: >10 point drop = regression
                regressions.append({
                    "metric": metric,
                    "baseline": baseline_score,
                    "current": current_score,
                    "regression_points": round(difference, 1),
                    "severity": "critical" if difference > 30 else "high" if difference > 20 else "medium"
                })
        
        return regressions
    
    def _generate_recommendations(self, metrics: LighthouseMetrics) -> List[Dict]:
        """Generate actionable recommendations based on scores."""
        recommendations = []
        
        # Performance recommendations
        if metrics.performance < 70:
            recommendations.append({
                "category": "Performance",
                "priority": "high",
                "action": "Optimize Core Web Vitals - LCP, FID, CLS",
                "estimated_impact": "10-25% improvement",
                "effort": "2-4 weeks"
            })
        
        # Accessibility recommendations
        if metrics.accessibility < 80:
            recommendations.append({
                "category": "Accessibility",
                "priority": "medium",
                "action": "Fix ARIA labels, color contrast issues",
                "estimated_impact": "5-15% improvement",
                "effort": "1-2 weeks"
            })
        
        # Best practices
        if metrics.best_practices < 80:
            recommendations.append({
                "category": "Best Practices",
                "priority": "medium",
                "action": "Update dependencies, fix security issues",
                "estimated_impact": "5-10% improvement",
                "effort": "3-5 days"
            })
        
        # SEO recommendations
        if metrics.seo < 80:
            recommendations.append({
                "category": "SEO",
                "priority": "low",
                "action": "Add meta tags, improve structured data",
                "estimated_impact": "5-10% improvement",
                "effort": "2-3 days"
            })
        
        return recommendations
    
    def _assess_priority(self, quality_rating: float, regressions: List) -> str:
        """Assess priority level for audit."""
        if quality_rating < 0.50 or any(r["severity"] == "critical" for r in regressions):
            return "critical"
        elif quality_rating < 0.70 or any(r["severity"] == "high" for r in regressions):
            return "high"
        elif quality_rating < 0.85:
            return "medium"
        else:
            return "low"
    
    def _generate_insights(self, metrics: LighthouseMetrics, recommendations: List) -> List[str]:
        """Generate human-readable insights."""
        insights = []
        
        overall = metrics.overall_score()
        
        if overall >= 90:
            insights.append("Excellent performance across all metrics")
        elif overall >= 80:
            insights.append("Good baseline - focus on targeted improvements")
        elif overall >= 70:
            insights.append("Moderate performance - significant improvements possible")
        else:
            insights.append("Performance is below industry standards - urgent attention needed")
        
        if len(recommendations) > 0:
            insights.append(f"Found {len(recommendations)} actionable improvement areas")
        
        return insights
    
    def _estimate_audit_cost(self, priority: str) -> Dict:
        """Estimate cost for full audit based on priority."""
        pricing = {
            "critical": {"standard": 2500, "rush": 4000},
            "high": {"standard": 2000, "rush": 3000},
            "medium": {"standard": 1500, "rush": 2500},
            "low": {"standard": 1000, "rush": 1500}
        }
        return pricing.get(priority, pricing["medium"])
    
    def get_audit_summary(self) -> Dict:
        """Get summary of all audits performed."""
        if not self.audit_history:
            return {"audits_performed": 0, "average_score": 0}
        
        scores = [m.overall_score() for m in self.audit_history]
        
        return {
            "audits_performed": len(self.audit_history),
            "average_score": round(statistics.mean(scores), 1),
            "best_score": round(max(scores), 1),
            "worst_score": round(min(scores), 1),
            "trend": "improving" if scores[-1] > scores[0] else "declining"
        }
    
    def _load_baseline(self, path: str) -> None:
        """Load baseline metrics from file."""
        try:
            with open(path, 'r') as f:
                data = json.load(f)
                for key, value in data.items():
                    self.baseline_metrics[key] = LighthouseMetrics(**value)
        except (FileNotFoundError, json.JSONDecodeError):
            pass  # Use empty baseline if file doesn't exist


# Example usage
if __name__ == "__main__":
    evaluator = MergeProofRealEvaluator()
    
    # Test evaluation
    result = evaluator.evaluate_dashboard_quality(
        page_title="Example Dashboard",
        page_url="https://example.com",
        lh_scores={
            "performance": 72,
            "accessibility": 85,
            "best_practices": 88,
            "seo": 79
        },
        baseline={
            "performance": 65,
            "accessibility": 90,
            "best_practices": 88,
            "seo": 75
        }
    )
    
    print(json.dumps(result, indent=2))
