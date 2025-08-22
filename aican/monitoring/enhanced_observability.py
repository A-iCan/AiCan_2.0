#!/usr/bin/env python3
"""
Enhanced Observability Mixin

Provides observability capabilities for agents including metrics, tracing, and logging.
Follows SOLID principles for clean integration.
"""

import logging
import time
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod


class ObservabilityMixin:
    """
    Mixin class providing observability capabilities to agents.
    
    Provides:
    - Structured logging
    - Metric collection
    - Performance tracking
    - Health monitoring
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.logger = logging.getLogger(self.__class__.__name__)
        self.metrics = {}
        self.start_time = time.time()
        
    def log_metric(self, name: str, value: float, labels: Optional[Dict[str, str]] = None):
        """Log a metric value"""
        self.metrics[name] = {
            "value": value,
            "timestamp": time.time(),
            "labels": labels or {}
        }
        
    def get_metrics(self) -> Dict[str, Any]:
        """Get all collected metrics"""
        return self.metrics
        
    def get_uptime(self) -> float:
        """Get uptime in seconds"""
        return time.time() - self.start_time
        
    async def health_check(self) -> bool:
        """Basic health check"""
        return True