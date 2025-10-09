#!/usr/bin/env python3
import json, sys
from pathlib import Path

class PromotionGate:
    def __init__(self, outcome_lock_path):
        self.lock = json.loads(Path(outcome_lock_path).read_text())
        self.thresholds = {
            'latency_p95_max': 5.0,
            'error_rate_max': 1.0,
            'cpu_max': 20.0,
            'min_improvement': 20.0
        }
    
    def zero_regression_check(self):
        baseline = self.lock['baseline_metrics']
        treatment = self.lock['treatment_metrics']
        
        violations = []
        if treatment.get('latency_p95',0) > baseline.get('latency_p95',0):
            violations.append('LATENCY_REGRESSION')
        if treatment.get('error_rate',0) > baseline.get('error_rate',0):
            violations.append('ERROR_RATE_REGRESSION')
        if treatment.get('cpu_avg',0) > baseline.get('cpu_avg',0) * 1.05:
            violations.append('CPU_REGRESSION')
        
        return violations
    
    def decide(self):
        violations = self.zero_regression_check()
        stats = self.lock['statistical_results']
        
        if violations:
            return 'ROLLBACK', violations
        if stats['p_value'] < 0.01 and stats['improvement_pct'] >= self.thresholds['min_improvement']:
            return 'SHIP', []
        if stats['p_value'] < 0.05:
            return 'VALIDATE', []
        return 'CORRECT', ['INSUFFICIENT_IMPROVEMENT']

if __name__ == '__main__':
    gate = PromotionGate(sys.argv[1])
    decision, reasons = gate.decide()
    print(f'{decision}: {reasons}')
    sys.exit(0 if decision == 'SHIP' else 1)
