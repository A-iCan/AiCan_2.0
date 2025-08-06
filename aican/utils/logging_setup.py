"""
Standard logging setup for AiCan 2.0
Consolidates logging configuration patterns found across files
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional


def setup_standard_logging(
    name: str,
    level: int = logging.INFO,
    log_file: Optional[str] = None,
    console_output: bool = True,
    format_string: Optional[str] = None
) -> logging.Logger:
    """
    Setup standard logging configuration used across AiCan files
    
    Args:
        name: Logger name
        level: Logging level
        log_file: Optional log file path
        console_output: Whether to output to console
        format_string: Custom format string
    
    Returns:
        Configured logger instance
    """
    if format_string is None:
        format_string = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Clear existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(format_string)
    
    # Console handler
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        # Create log directory if it doesn't exist
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def setup_component_logging(component_name: str, base_dir: str = "logs") -> logging.Logger:
    """
    Setup logging for a specific component with timestamped log file
    Common pattern found in many AiCan components
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = f"{base_dir}/{component_name}_{timestamp}.log"
    
    return setup_standard_logging(
        name=component_name,
        log_file=log_file,
        console_output=True
    )


def setup_deployment_logging(deployment_name: str) -> logging.Logger:
    """Setup logging for deployment scripts"""
    return setup_component_logging(f"deployment_{deployment_name}", "deployment/logs")


def setup_agent_logging(agent_name: str) -> logging.Logger:
    """Setup logging for agent components"""
    return setup_component_logging(f"agent_{agent_name}", "agents/logs")


def setup_service_logging(service_name: str) -> logging.Logger:
    """Setup logging for service components"""
    return setup_component_logging(f"service_{service_name}", "services/logs")