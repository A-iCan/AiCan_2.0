#!/usr/bin/env python3
import json
import numpy as np
from pathlib import Path

class AdaptiveHealthCalculator:
    def __init__(self):
        config_path = Path('.devage/adaptive_health_config.json')
        if config_path.exists():
            with open(config_path) as f:
                self.config = json.load(f)
        else:
            self.config = {"algorithms": {}}
        
        self.previous_scores = {}
    
    def calculate_health(self, metrics, algorithm='ewma'):
        if algorithm == 'ewma':
            return self._ewma_health(metrics)
        elif algorithm == 'sigmoid':
            return self._sigmoid_health(metrics)
        elif algorithm == 'percentile':
            return self._percentile_health(metrics)
        else:
            return self._linear_health(metrics)
    
    def _ewma_health(self, metrics):
        alpha = self.config['algorithms']['ewma']['alpha']
        scores = []
        for key, value in metrics.items():
            current_score = max(0, min(100, value))
            if key in self.previous_scores:
                smoothed = alpha * current_score + (1 - alpha) * self.previous_scores[key]
            else:
                smoothed = current_score
            self.previous_scores[key] = smoothed
            scores.append(smoothed)
        return sum(scores) / len(scores) if scores else 0
    
    def _sigmoid_health(self, metrics):
        scores = []
        target = self.config['algorithms']['sigmoid']['target_threshold']
        scale = self.config['algorithms']['sigmoid']['scale_factor']
        for value in metrics.values():
            normalized = 1 / (1 + np.exp((target - value) / scale))
            scores.append(normalized * 100)
        return sum(scores) / len(scores) if scores else 0
    
    def _percentile_health(self, metrics):
        p95 = self.config['algorithms']['percentile']['p95_threshold']
        p99 = self.config['algorithms']['percentile']['p99_threshold']
        scores = []
        for value in metrics.values():
            if value >= p99:
                score = 100
            elif value >= p95:
                score = 80
            else:
                score = max(0, value)
            scores.append(score)
        return sum(scores) / len(scores) if scores else 0
    
    def _linear_health(self, metrics):
        return sum(metrics.values()) / len(metrics) if metrics else 0

if __name__ == "__main__":
    calculator = AdaptiveHealthCalculator()
    test_metrics = {"cpu": 75, "memory": 68, "disk": 82}
    
    for alg in ['ewma', 'sigmoid', 'percentile', 'linear']:
        health = calculator.calculate_health(test_metrics, alg)
        print(f"{alg.upper()} Health Score: {health:.1f}%")
