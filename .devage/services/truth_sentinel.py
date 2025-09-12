#!/usr/bin/env python3
"""
DevAge Truth Sentinel Service
Validates and verifies task results from LangGraph runner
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
from typing import Any, Dict, List, Optional, Union

import redis
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('truth_sentinel')

# Configuration
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379')
INPUT_QUEUE = 'devage:truth_validation'
OUTPUT_QUEUE = 'devage:validated_results'
ERROR_QUEUE = 'devage:validation_errors'
POLL_INTERVAL = int(os.getenv('POLL_INTERVAL', '3'))  # seconds
VALIDATION_TIMEOUT = int(os.getenv('VALIDATION_TIMEOUT', '30'))  # seconds

@dataclass
class ValidationResult:
    """Represents the result of validating a task result"""
    original_task_id: str
    validation_status: str  # 'valid', 'invalid', 'error', 'timeout'
    confidence_score: float  # 0.0 to 1.0
    validation_checks: Dict[str, bool]
    recommendations: List[str]
    error_message: Optional[str]
    validation_time: float
    timestamp: str
    
    def to_redis_payload(self) -> str:
        """Convert to JSON payload for Redis queue"""
        return json.dumps(asdict(self))

class TruthSentinel:
    """Validates and verifies task results from LangGraph runner"""
    
    def __init__(self):
        self.redis_client = None
        self.running = False
        self.stats = {
            'results_processed': 0,
            'results_valid': 0,
            'results_invalid': 0,
            'results_error': 0,
            'validation_time_total': 0.0,
            'start_time': time.time()
        }
        
    async def initialize(self):
        """Initialize Redis connection and validate configuration"""
        try:
            self.redis_client = redis.from_url(REDIS_URL, decode_responses=True)
            
            # Test Redis connection
            self.redis_client.ping()
            logger.info("Redis connection established")
            
            logger.info(f"Truth sentinel initialized - polling every {POLL_INTERVAL}s")
            logger.info(f"Input queue: {INPUT_QUEUE}")
            logger.info(f"Valid results queue: {OUTPUT_QUEUE}")
            logger.info(f"Error queue: {ERROR_QUEUE}")
            logger.info(f"Validation timeout: {VALIDATION_TIMEOUT}s")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize: {e}")
            return False
    
    async def validate_task_result(self, result_data: Dict[str, Any]) -> ValidationResult:
        """Validate a task result from LangGraph runner"""
        task_id = result_data.get('task_id', 'unknown')
        start_time = time.time()
        
        try:
            logger.info(f"Validating result for task {task_id}")
            
            # Initialize validation checks
            validation_checks = {
                'has_task_id': False,
                'has_valid_status': False,
                'has_result_data': False,
                'result_structure_valid': False,
                'confidence_acceptable': False,
                'processing_time_reasonable': False,
                'timestamp_valid': False
            }
            
            recommendations = []
            
            # Check 1: Task ID exists
            if result_data.get('task_id'):
                validation_checks['has_task_id'] = True
            else:
                recommendations.append("Task ID is missing or empty")
            
            # Check 2: Valid status
            status = result_data.get('status', '').lower()
            if status in ['success', 'error', 'timeout']:
                validation_checks['has_valid_status'] = True
            else:
                recommendations.append(f"Invalid status: {status}")
            
            # Check 3: Result data exists for successful tasks
            if status == 'success':
                result = result_data.get('result')
                if result and isinstance(result, dict):
                    validation_checks['has_result_data'] = True
                    
                    # Check result structure
                    required_fields = ['task_id', 'workflow_type', 'output_data']
                    if all(field in result for field in required_fields):
                        validation_checks['result_structure_valid'] = True
                        
                        # Check confidence score
                        output_data = result.get('output_data', {})
                        confidence = output_data.get('confidence_score', 0.0)
                        if confidence >= 0.7:  # 70% minimum confidence
                            validation_checks['confidence_acceptable'] = True
                        else:
                            recommendations.append(f"Low confidence score: {confidence}")
                    else:
                        recommendations.append("Result structure incomplete")
                else:
                    recommendations.append("Result data missing for successful task")
            else:
                validation_checks['has_result_data'] = True  # Not required for errors
            
            # Check 4: Processing time is reasonable
            processing_time = result_data.get('processing_time', 0.0)
            if 0.1 <= processing_time <= 600:  # Between 100ms and 10 minutes
                validation_checks['processing_time_reasonable'] = True
            else:
                recommendations.append(f"Unusual processing time: {processing_time}s")
            
            # Check 5: Timestamp is valid
            timestamp = result_data.get('timestamp', '')
            if timestamp:
                try:
                    datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    validation_checks['timestamp_valid'] = True
                except ValueError:
                    recommendations.append(f"Invalid timestamp format: {timestamp}")
            else:
                recommendations.append("Timestamp is missing")
            
            # Simulate additional validation (business logic checks)
            await asyncio.sleep(0.5)  # Simulate validation processing time
            
            # Calculate overall validation score
            passed_checks = sum(validation_checks.values())
            total_checks = len(validation_checks)
            confidence_score = passed_checks / total_checks
            
            # Determine validation status
            if confidence_score >= 0.8:
                validation_status = 'valid'
            elif confidence_score >= 0.6:
                validation_status = 'valid'  # Valid with warnings
                recommendations.append("Result has minor validation issues but is acceptable")
            else:
                validation_status = 'invalid'
                recommendations.append("Result failed multiple validation checks")
            
            # Add quality recommendations based on result content
            if status == 'success' and result_data.get('result'):
                result_obj = result_data['result']
                output_data = result_obj.get('output_data', {})
                
                # Check for empty or generic responses
                analysis = output_data.get('analysis', '')
                if len(analysis) < 50:
                    recommendations.append("Analysis response is too brief")
                
                # Check for placeholder content
                if 'placeholder' in analysis.lower() or 'todo' in analysis.lower():
                    recommendations.append("Result contains placeholder content")
                    confidence_score *= 0.8  # Reduce confidence
            
            validation_time = time.time() - start_time
            
            return ValidationResult(
                original_task_id=task_id,
                validation_status=validation_status,
                confidence_score=confidence_score,
                validation_checks=validation_checks,
                recommendations=recommendations,
                error_message=None,
                validation_time=validation_time,
                timestamp=datetime.utcnow().isoformat()
            )
            
        except asyncio.TimeoutError:
            validation_time = time.time() - start_time
            logger.error(f"Validation timeout for task {task_id} after {validation_time:.2f}s")
            
            return ValidationResult(
                original_task_id=task_id,
                validation_status='timeout',
                confidence_score=0.0,
                validation_checks={},
                recommendations=["Validation process timed out"],
                error_message=f"Validation timeout after {validation_time:.2f}s",
                validation_time=validation_time,
                timestamp=datetime.utcnow().isoformat()
            )
            
        except Exception as e:
            validation_time = time.time() - start_time
            error_msg = f"Validation error: {str(e)}"
            logger.error(f"Task {task_id} validation failed: {error_msg}")
            logger.debug(f"Task {task_id} validation traceback: {traceback.format_exc()}")
            
            return ValidationResult(
                original_task_id=task_id,
                validation_status='error',
                confidence_score=0.0,
                validation_checks={},
                recommendations=["Validation process encountered an error"],
                error_message=error_msg,
                validation_time=validation_time,
                timestamp=datetime.utcnow().isoformat()
            )
    
    async def process_queue(self):
        """Process results from the Redis queue"""
        try:
            # Get result from queue (blocking pop with timeout)
            result = self.redis_client.blpop([INPUT_QUEUE], timeout=POLL_INTERVAL)
            
            if not result:
                # No result available, continue polling
                logger.debug("No results in queue, continuing...")
                return
            
            queue_name, result_payload = result
            logger.debug(f"Received result from {queue_name}")
            
            # Parse result data
            try:
                result_data = json.loads(result_payload)
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON in result payload: {e}")
                return
            
            # Validate the result with timeout
            try:
                validation_result = await asyncio.wait_for(
                    self.validate_task_result(result_data),
                    timeout=VALIDATION_TIMEOUT
                )
            except asyncio.TimeoutError:
                validation_result = ValidationResult(
                    original_task_id=result_data.get('task_id', 'unknown'),
                    validation_status='timeout',
                    confidence_score=0.0,
                    validation_checks={},
                    recommendations=["Validation process timed out"],
                    error_message=f"Validation timeout after {VALIDATION_TIMEOUT}s",
                    validation_time=VALIDATION_TIMEOUT,
                    timestamp=datetime.utcnow().isoformat()
                )
            
            # Update statistics
            self.stats['results_processed'] += 1
            self.stats['validation_time_total'] += validation_result.validation_time
            
            if validation_result.validation_status == 'valid':
                self.stats['results_valid'] += 1
                logger.info(f"Task {validation_result.original_task_id} validated successfully (confidence: {validation_result.confidence_score:.2f})")
            elif validation_result.validation_status == 'invalid':
                self.stats['results_invalid'] += 1
                logger.warn(f"Task {validation_result.original_task_id} validation failed (confidence: {validation_result.confidence_score:.2f})")
            else:
                self.stats['results_error'] += 1
                logger.error(f"Task {validation_result.original_task_id} validation error: {validation_result.error_message}")
            
            # Route result to appropriate queue
            try:
                validation_payload = validation_result.to_redis_payload()
                
                if validation_result.validation_status == 'valid':
                    # Send to validated results queue
                    combined_result = {
                        'original_result': result_data,
                        'validation': asdict(validation_result)
                    }
                    self.redis_client.rpush(OUTPUT_QUEUE, json.dumps(combined_result))
                    logger.debug(f"Sent validated result for task {validation_result.original_task_id} to {OUTPUT_QUEUE}")
                else:
                    # Send to error queue for review
                    error_result = {
                        'original_result': result_data,
                        'validation_failure': asdict(validation_result)
                    }
                    self.redis_client.rpush(ERROR_QUEUE, json.dumps(error_result))
                    logger.debug(f"Sent failed validation for task {validation_result.original_task_id} to {ERROR_QUEUE}")
                
            except Exception as e:
                logger.error(f"Failed to queue validation result for task {validation_result.original_task_id}: {e}")
            
            # Log recommendations if any
            if validation_result.recommendations:
                logger.info(f"Recommendations for task {validation_result.original_task_id}: {'; '.join(validation_result.recommendations)}")
            
            # Update Redis stats
            self.update_redis_stats()
            
        except Exception as e:
            logger.error(f"Error processing validation queue: {e}")
            logger.debug(f"Queue processing traceback: {traceback.format_exc()}")
    
    def update_redis_stats(self):
        """Update Redis with validation statistics"""
        try:
            uptime = time.time() - self.stats['start_time']
            avg_validation_time = 0.0
            
            if self.stats['results_processed'] > 0:
                avg_validation_time = self.stats['validation_time_total'] / self.stats['results_processed']
            
            stats = {
                'service': 'truth_sentinel',
                'uptime_seconds': uptime,
                'results_processed': self.stats['results_processed'],
                'results_valid': self.stats['results_valid'],
                'results_invalid': self.stats['results_invalid'],
                'results_error': self.stats['results_error'],
                'validation_rate': (self.stats['results_valid'] / max(1, self.stats['results_processed'])) * 100,
                'avg_validation_time': avg_validation_time,
                'input_queue_size': self.redis_client.llen(INPUT_QUEUE),
                'output_queue_size': self.redis_client.llen(OUTPUT_QUEUE),
                'error_queue_size': self.redis_client.llen(ERROR_QUEUE),
                'last_update': datetime.utcnow().isoformat()
            }
            
            self.redis_client.set('devage:truth_sentinel:stats', json.dumps(stats), ex=3600)
            
        except Exception as e:
            logger.error(f"Failed to update Redis stats: {e}")
    
    async def run(self):
        """Main service loop"""
        self.running = True
        logger.info("Starting Truth Sentinel service")
        
        while self.running:
            try:
                await self.process_queue()
                
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}")
                await asyncio.sleep(5)  # Wait before retrying
    
    def stop(self):
        """Stop the service"""
        logger.info("Stopping Truth Sentinel service")
        self.running = False
        
        # Final stats update
        self.update_redis_stats()

# Global sentinel instance for signal handling
sentinel = None

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global sentinel
    logger.info(f"Received signal {signum}, shutting down...")
    if sentinel:
        sentinel.stop()

async def main():
    """Main entry point"""
    global sentinel
    
    # Set up signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    # Create and initialize sentinel
    sentinel = TruthSentinel()
    
    if not await sentinel.initialize():
        logger.error("Failed to initialize sentinel")
        sys.exit(1)
    
    try:
        await sentinel.run()
    except KeyboardInterrupt:
        logger.info("Service interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
    finally:
        logger.info("Truth Sentinel service stopped")

if __name__ == '__main__':
    asyncio.run(main())