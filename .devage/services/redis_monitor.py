#!/usr/bin/env python3
"""
DevAge Redis Monitor Service
Monitors Redis queues, performance, and system health
"""

import asyncio
import json
import logging
import os
import signal
import sys
import time
import traceback
from datetime import datetime
from typing import Any, Dict, List, Optional

import redis
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('redis_monitor')

# Configuration
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379')
MONITOR_INTERVAL = int(os.getenv('MONITOR_INTERVAL', '15'))  # seconds
ALERT_THRESHOLDS = {
    'queue_size_warning': int(os.getenv('QUEUE_SIZE_WARNING', '100')),
    'queue_size_critical': int(os.getenv('QUEUE_SIZE_CRITICAL', '500')),
    'memory_warning': float(os.getenv('MEMORY_WARNING', '80.0')),  # percent
    'memory_critical': float(os.getenv('MEMORY_CRITICAL', '90.0')),  # percent
    'connection_count_warning': int(os.getenv('CONN_WARNING', '100')),
    'connection_count_critical': int(os.getenv('CONN_CRITICAL', '200'))
}

# Redis queues to monitor
MONITORED_QUEUES = [
    'devage:notion_tasks',
    'devage:langgraph_tasks',
    'devage:truth_validation',
    'devage:validated_results',
    'devage:validation_errors'
]

@dataclass
class QueueMetrics:
    """Metrics for a single Redis queue"""
    name: str
    size: int
    status: str  # 'healthy', 'warning', 'critical'
    peak_size: int
    total_processed: int
    avg_processing_rate: float  # items per second
    
@dataclass
class RedisMetrics:
    """Overall Redis metrics"""
    connected_clients: int
    used_memory: int
    used_memory_percent: float
    total_commands_processed: int
    instantaneous_ops_per_sec: int
    uptime_in_seconds: int
    queue_metrics: List[QueueMetrics]
    timestamp: str

class RedisMonitor:
    """Monitors Redis performance and queue health"""
    
    def __init__(self):
        self.redis_client = None
        self.running = False
        self.stats = {
            'monitoring_cycles': 0,
            'alerts_generated': 0,
            'queue_peaks': {},  # Track peak queue sizes
            'queue_totals': {},  # Track total items processed
            'start_time': time.time(),
            'last_command_count': 0
        }
        
    async def initialize(self):
        """Initialize Redis connection and validate configuration"""
        try:
            self.redis_client = redis.from_url(REDIS_URL, decode_responses=True)
            
            # Test Redis connection
            self.redis_client.ping()
            logger.info("Redis connection established")
            
            logger.info(f"Redis monitor initialized - checking every {MONITOR_INTERVAL}s")
            logger.info(f"Monitored queues: {', '.join(MONITORED_QUEUES)}")
            logger.info(f"Alert thresholds: {ALERT_THRESHOLDS}")
            
            # Initialize queue tracking
            for queue in MONITORED_QUEUES:
                self.stats['queue_peaks'][queue] = 0
                self.stats['queue_totals'][queue] = 0
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize: {e}")
            return False
    
    def get_redis_info(self) -> Dict[str, Any]:
        """Get Redis server information"""
        try:
            info = self.redis_client.info()
            return {
                'connected_clients': info.get('connected_clients', 0),
                'used_memory': info.get('used_memory', 0),
                'used_memory_peak': info.get('used_memory_peak', 0),
                'maxmemory': info.get('maxmemory', 0),
                'total_commands_processed': info.get('total_commands_processed', 0),
                'instantaneous_ops_per_sec': info.get('instantaneous_ops_per_sec', 0),
                'uptime_in_seconds': info.get('uptime_in_seconds', 0),
                'keyspace_hits': info.get('keyspace_hits', 0),
                'keyspace_misses': info.get('keyspace_misses', 0)
            }
        except Exception as e:
            logger.error(f"Failed to get Redis info: {e}")
            return {}
    
    def get_queue_metrics(self) -> List[QueueMetrics]:
        """Get metrics for all monitored queues"""
        queue_metrics = []
        
        for queue_name in MONITORED_QUEUES:
            try:
                # Get current queue size
                queue_size = self.redis_client.llen(queue_name)
                
                # Update peak tracking
                if queue_size > self.stats['queue_peaks'][queue_name]:
                    self.stats['queue_peaks'][queue_name] = queue_size
                
                # Estimate processing rate (simplified)
                # In a real implementation, this would track queue size changes over time
                avg_processing_rate = 0.0
                if self.stats['monitoring_cycles'] > 0:
                    # Rough estimate based on total processed vs uptime
                    uptime = time.time() - self.stats['start_time']
                    avg_processing_rate = self.stats['queue_totals'][queue_name] / max(1, uptime)
                
                # Determine queue status
                if queue_size >= ALERT_THRESHOLDS['queue_size_critical']:
                    status = 'critical'
                elif queue_size >= ALERT_THRESHOLDS['queue_size_warning']:
                    status = 'warning'
                else:
                    status = 'healthy'
                
                queue_metrics.append(QueueMetrics(
                    name=queue_name,
                    size=queue_size,
                    status=status,
                    peak_size=self.stats['queue_peaks'][queue_name],
                    total_processed=self.stats['queue_totals'][queue_name],
                    avg_processing_rate=avg_processing_rate
                ))
                
            except Exception as e:
                logger.error(f"Failed to get metrics for queue {queue_name}: {e}")
                queue_metrics.append(QueueMetrics(
                    name=queue_name,
                    size=0,
                    status='error',
                    peak_size=0,
                    total_processed=0,
                    avg_processing_rate=0.0
                ))
        
        return queue_metrics
    
    def calculate_memory_percentage(self, used_memory: int, redis_info: Dict[str, Any]) -> float:
        """Calculate memory usage percentage"""
        maxmemory = redis_info.get('maxmemory', 0)
        if maxmemory > 0:
            return (used_memory / maxmemory) * 100
        else:
            # If no max memory set, use system memory estimation
            # This is a rough estimation - in production, you'd want more accurate system memory info
            estimated_system_memory = 8 * 1024 * 1024 * 1024  # 8GB estimate
            return (used_memory / estimated_system_memory) * 100
    
    async def collect_metrics(self) -> RedisMetrics:
        """Collect comprehensive Redis metrics"""
        try:
            # Get Redis server info
            redis_info = self.get_redis_info()
            
            # Get queue metrics
            queue_metrics = self.get_queue_metrics()
            
            # Calculate memory percentage
            used_memory = redis_info.get('used_memory', 0)
            used_memory_percent = self.calculate_memory_percentage(used_memory, redis_info)
            
            # Update statistics
            current_commands = redis_info.get('total_commands_processed', 0)
            if self.stats['last_command_count'] > 0:
                # Estimate total items processed based on command growth
                command_delta = current_commands - self.stats['last_command_count']
                # Rough approximation: assume some percentage of commands are queue operations
                estimated_queue_ops = int(command_delta * 0.3)  # 30% estimate
                
                # Distribute across active queues
                active_queues = [q for q in queue_metrics if q.size > 0 or q.status != 'healthy']
                if active_queues:
                    ops_per_queue = estimated_queue_ops // len(active_queues)
                    for queue in active_queues:
                        self.stats['queue_totals'][queue.name] += ops_per_queue
            
            self.stats['last_command_count'] = current_commands
            
            return RedisMetrics(
                connected_clients=redis_info.get('connected_clients', 0),
                used_memory=used_memory,
                used_memory_percent=used_memory_percent,
                total_commands_processed=current_commands,
                instantaneous_ops_per_sec=redis_info.get('instantaneous_ops_per_sec', 0),
                uptime_in_seconds=redis_info.get('uptime_in_seconds', 0),
                queue_metrics=queue_metrics,
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Failed to collect metrics: {e}")
            # Return empty metrics on error
            return RedisMetrics(
                connected_clients=0,
                used_memory=0,
                used_memory_percent=0.0,
                total_commands_processed=0,
                instantaneous_ops_per_sec=0,
                uptime_in_seconds=0,
                queue_metrics=[],
                timestamp=datetime.utcnow().isoformat()
            )
    
    def generate_alerts(self, metrics: RedisMetrics) -> List[Dict[str, Any]]:
        """Generate alerts based on metrics"""
        alerts = []
        
        # Memory alerts
        if metrics.used_memory_percent >= ALERT_THRESHOLDS['memory_critical']:
            alerts.append({
                'type': 'memory',
                'severity': 'critical',
                'message': f"Redis memory usage critical: {metrics.used_memory_percent:.1f}%",
                'value': metrics.used_memory_percent,
                'threshold': ALERT_THRESHOLDS['memory_critical']
            })
        elif metrics.used_memory_percent >= ALERT_THRESHOLDS['memory_warning']:
            alerts.append({
                'type': 'memory',
                'severity': 'warning',
                'message': f"Redis memory usage high: {metrics.used_memory_percent:.1f}%",
                'value': metrics.used_memory_percent,
                'threshold': ALERT_THRESHOLDS['memory_warning']
            })
        
        # Connection alerts
        if metrics.connected_clients >= ALERT_THRESHOLDS['connection_count_critical']:
            alerts.append({
                'type': 'connections',
                'severity': 'critical',
                'message': f"Redis connection count critical: {metrics.connected_clients}",
                'value': metrics.connected_clients,
                'threshold': ALERT_THRESHOLDS['connection_count_critical']
            })
        elif metrics.connected_clients >= ALERT_THRESHOLDS['connection_count_warning']:
            alerts.append({
                'type': 'connections',
                'severity': 'warning',
                'message': f"Redis connection count high: {metrics.connected_clients}",
                'value': metrics.connected_clients,
                'threshold': ALERT_THRESHOLDS['connection_count_warning']
            })
        
        # Queue alerts
        for queue in metrics.queue_metrics:
            if queue.status == 'critical':
                alerts.append({
                    'type': 'queue',
                    'severity': 'critical',
                    'message': f"Queue {queue.name} size critical: {queue.size} items",
                    'queue_name': queue.name,
                    'value': queue.size,
                    'threshold': ALERT_THRESHOLDS['queue_size_critical']
                })
            elif queue.status == 'warning':
                alerts.append({
                    'type': 'queue',
                    'severity': 'warning',
                    'message': f"Queue {queue.name} size high: {queue.size} items",
                    'queue_name': queue.name,
                    'value': queue.size,
                    'threshold': ALERT_THRESHOLDS['queue_size_warning']
                })
        
        return alerts
    
    async def monitor_cycle(self):
        """Execute one monitoring cycle"""
        try:
            logger.debug("Starting monitoring cycle")
            
            # Collect metrics
            metrics = await self.collect_metrics()
            
            # Generate alerts
            alerts = self.generate_alerts(metrics)
            
            # Log alerts
            for alert in alerts:
                if alert['severity'] == 'critical':
                    logger.error(f"CRITICAL ALERT: {alert['message']}")
                else:
                    logger.warning(f"WARNING ALERT: {alert['message']}")
            
            self.stats['alerts_generated'] += len(alerts)
            
            # Log summary info
            total_queue_items = sum(q.size for q in metrics.queue_metrics)
            logger.info(f"Redis Health: Memory {metrics.used_memory_percent:.1f}%, "
                       f"Clients {metrics.connected_clients}, "
                       f"Total Queue Items {total_queue_items}, "
                       f"Ops/sec {metrics.instantaneous_ops_per_sec}")
            
            # Store metrics in Redis for other services
            metrics_data = {
                'redis_metrics': asdict(metrics),
                'alerts': alerts,
                'monitor_stats': {
                    'monitoring_cycles': self.stats['monitoring_cycles'],
                    'alerts_generated': self.stats['alerts_generated'],
                    'uptime': time.time() - self.stats['start_time']
                }
            }
            
            self.redis_client.set('devage:redis_monitor:metrics', json.dumps(metrics_data), ex=300)  # 5 min expiry
            
            # Update cycle count
            self.stats['monitoring_cycles'] += 1
            
            # Detailed queue status
            for queue in metrics.queue_metrics:
                if queue.size > 0 or queue.status != 'healthy':
                    logger.info(f"Queue {queue.name}: {queue.size} items ({queue.status}), "
                              f"Peak: {queue.peak_size}, Rate: {queue.avg_processing_rate:.2f}/sec")
            
        except Exception as e:
            logger.error(f"Error in monitoring cycle: {e}")
            logger.debug(f"Monitoring cycle traceback: {traceback.format_exc()}")
    
    async def run(self):
        """Main service loop"""
        self.running = True
        logger.info("Starting Redis monitor service")
        
        while self.running:
            try:
                await self.monitor_cycle()
                
                # Wait for next monitoring interval
                await asyncio.sleep(MONITOR_INTERVAL)
                
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}")
                await asyncio.sleep(10)  # Wait before retrying
    
    def stop(self):
        """Stop the service"""
        logger.info("Stopping Redis monitor service")
        self.running = False

# Global monitor instance for signal handling
monitor = None

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global monitor
    logger.info(f"Received signal {signum}, shutting down...")
    if monitor:
        monitor.stop()

async def main():
    """Main entry point"""
    global monitor
    
    # Set up signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    # Create and initialize monitor
    monitor = RedisMonitor()
    
    if not await monitor.initialize():
        logger.error("Failed to initialize monitor")
        sys.exit(1)
    
    try:
        await monitor.run()
    except KeyboardInterrupt:
        logger.info("Service interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
    finally:
        logger.info("Redis monitor service stopped")

if __name__ == '__main__':
    asyncio.run(main())