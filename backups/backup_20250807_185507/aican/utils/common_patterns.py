"""
Common patterns found across multiple files in the codebase
Consolidates repeated main(), run(), and __init__ patterns
"""

import asyncio
import logging
import signal
import sys
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, Optional, Callable


class BaseExecutor(ABC):
    """Base class for common execution patterns found in many files"""
    
    def __init__(self, name: str = "base_executor"):
        self.name = name
        self.start_time = datetime.now()
        self.running = False
        self.logger = logging.getLogger(self.name)
        
        # Setup signal handlers for graceful shutdown
        self.setup_signal_handlers()
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, shutting down...")
            self.shutdown()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    @abstractmethod
    def run(self):
        """Main execution method - must be implemented by subclasses"""
        pass
    
    def shutdown(self):
        """Graceful shutdown - can be overridden by subclasses"""
        self.running = False
        duration = datetime.now() - self.start_time
        self.logger.info(f"Shutdown complete. Runtime: {duration.total_seconds():.2f}s")
    
    def execute(self):
        """Standard execution wrapper"""
        try:
            self.logger.info(f"Starting {self.name}...")
            self.running = True
            result = self.run()
            self.logger.info(f"{self.name} completed successfully")
            return result
        except Exception as e:
            self.logger.error(f"Error in {self.name}: {str(e)}")
            raise
        finally:
            self.shutdown()


class AsyncBaseExecutor(BaseExecutor):
    """Base class for async execution patterns"""
    
    @abstractmethod
    async def run_async(self):
        """Async execution method - must be implemented by subclasses"""
        pass
    
    def run(self):
        """Wrapper to run async method"""
        return asyncio.run(self.run_async())


class StandardMainFunction:
    """Standardizes the common main() function patterns found across files"""
    
    def __init__(self, 
                 name: str,
                 setup_function: Optional[Callable] = None,
                 main_function: Optional[Callable] = None,
                 cleanup_function: Optional[Callable] = None,
                 is_async: bool = False):
        self.name = name
        self.setup_function = setup_function
        self.main_function = main_function
        self.cleanup_function = cleanup_function
        self.is_async = is_async
        self.logger = logging.getLogger(name)
    
    def run(self):
        """Execute the standard main pattern"""
        try:
            # Setup phase
            if self.setup_function:
                self.logger.info("Running setup...")
                if self.is_async:
                    asyncio.run(self.setup_function())
                else:
                    self.setup_function()
            
            # Main execution phase
            if self.main_function:
                self.logger.info("Running main function...")
                if self.is_async:
                    result = asyncio.run(self.main_function())
                else:
                    result = self.main_function()
            else:
                result = None
            
            self.logger.info(f"{self.name} completed successfully")
            return result
            
        except KeyboardInterrupt:
            self.logger.info("Interrupted by user")
        except Exception as e:
            self.logger.error(f"Error in {self.name}: {str(e)}")
            raise
        finally:
            # Cleanup phase
            if self.cleanup_function:
                try:
                    self.logger.info("Running cleanup...")
                    if self.is_async:
                        asyncio.run(self.cleanup_function())
                    else:
                        self.cleanup_function()
                except Exception as e:
                    self.logger.error(f"Error during cleanup: {str(e)}")


class SimpleServer(BaseExecutor):
    """Base class for simple server implementations"""
    
    def __init__(self, name: str, port: int = 8000, host: str = "localhost"):
        super().__init__(name)
        self.port = port
        self.host = host
        self.server = None
    
    def start_server(self):
        """Start the server - to be overridden by subclasses"""
        self.logger.info(f"Starting server on {self.host}:{self.port}")
        # Base implementation - subclasses should override
        pass
    
    def stop_server(self):
        """Stop the server - to be overridden by subclasses"""
        self.logger.info("Stopping server")
        if self.server:
            self.server.shutdown()
    
    def run(self):
        """Standard server run pattern"""
        self.start_server()
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Server interrupted")
        finally:
            self.stop_server()


class TaskProcessor(AsyncBaseExecutor):
    """Base class for task processing patterns"""
    
    def __init__(self, name: str, batch_size: int = 10, interval: int = 1):
        super().__init__(name)
        self.batch_size = batch_size
        self.interval = interval
        self.task_queue = asyncio.Queue()
        self.processed_count = 0
        self.failed_count = 0
    
    async def process_task(self, task: Any) -> bool:
        """Process a single task - to be overridden by subclasses"""
        # Base implementation
        await asyncio.sleep(0.1)  # Simulate processing
        return True
    
    async def get_tasks(self) -> list:
        """Get tasks to process - to be overridden by subclasses"""
        return []
    
    async def run_async(self):
        """Main task processing loop"""
        while self.running:
            try:
                # Get tasks
                tasks = await self.get_tasks()
                
                if tasks:
                    self.logger.info(f"Processing {len(tasks)} tasks")
                    
                    # Process tasks in batches
                    for i in range(0, len(tasks), self.batch_size):
                        batch = tasks[i:i + self.batch_size]
                        
                        # Process batch concurrently
                        results = await asyncio.gather(
                            *[self.process_task(task) for task in batch],
                            return_exceptions=True
                        )
                        
                        # Count results
                        for result in results:
                            if isinstance(result, Exception):
                                self.failed_count += 1
                                self.logger.error(f"Task failed: {result}")
                            else:
                                self.processed_count += 1
                
                # Wait before next iteration
                await asyncio.sleep(self.interval)
                
            except Exception as e:
                self.logger.error(f"Error in processing loop: {str(e)}")
                await asyncio.sleep(5)  # Wait before retry
        
        self.logger.info(f"Processing complete. Processed: {self.processed_count}, Failed: {self.failed_count}")


def create_executor(executor_type: str, **kwargs):
    """Factory function to create executor instances"""
    if executor_type == "simple_server":
        return SimpleServer(**kwargs)
    elif executor_type == "task_processor":
        return TaskProcessor(**kwargs)
    elif executor_type == "main_function":
        return StandardMainFunction(**kwargs)
    else:
        raise ValueError(f"Unknown executor type: {executor_type}")


# Decorator for standardizing main functions
def standard_main(name: str, is_async: bool = False):
    """Decorator to standardize main function patterns"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            executor = StandardMainFunction(name, main_function=func, is_async=is_async)
            return executor.run()
        return wrapper
    return decorator