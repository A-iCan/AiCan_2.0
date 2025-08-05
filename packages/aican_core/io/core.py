"""
Core AI/O System Components

Provides the fundamental interfaces and base classes for the AI Input/Output system.
All components follow SOLID principles and integrate with the existing AiCan architecture.
"""

import asyncio
import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Union, Callable, Type, AsyncIterator
from contextlib import asynccontextmanager

# Import existing AiCan components
from ..orchestrator.core import BaseOrchestrator, with_error_handling, with_correlation
from ..validation.input_validation import ValidationResult, SecurityLevel, ValidationReport
from ..orchestrator.error_handling import ErrorSeverity, ErrorCategory


class IOType(Enum):
    """Supported I/O types"""
    TEXT = "text"
    JSON = "json"
    BINARY = "binary"
    STREAM = "stream"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    MARKDOWN = "markdown"
    CODE = "code"
    STRUCTURED = "structured"


class IODirection(Enum):
    """I/O operation direction"""
    INPUT = "input"
    OUTPUT = "output"
    BIDIRECTIONAL = "bidirectional"


class ProcessingMode(Enum):
    """Processing modes for I/O operations"""
    SYNC = "synchronous"
    ASYNC = "asynchronous"
    STREAM = "streaming"
    BATCH = "batch"
    REAL_TIME = "real_time"


class IOStatus(Enum):
    """Status of I/O operations"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


@dataclass
class IOMetadata:
    """Metadata for I/O operations"""
    operation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    source: Optional[str] = None
    destination: Optional[str] = None
    io_type: IOType = IOType.TEXT
    direction: IODirection = IODirection.INPUT
    mode: ProcessingMode = ProcessingMode.ASYNC
    encoding: str = "utf-8"
    content_type: Optional[str] = None
    size: Optional[int] = None
    checksum: Optional[str] = None
    security_level: SecurityLevel = SecurityLevel.MEDIUM
    tags: List[str] = field(default_factory=list)
    custom_attributes: Dict[str, Any] = field(default_factory=dict)


@dataclass
class IOContext:
    """Context for I/O operations with chain of command integration"""
    metadata: IOMetadata
    agent_id: str
    workflow_id: Optional[str] = None
    correlation_id: Optional[str] = None
    tu_approved: bool = False  # Tu Agent approval status
    validation_report: Optional[ValidationReport] = None
    error_context: Dict[str, Any] = field(default_factory=dict)
    performance_metrics: Dict[str, float] = field(default_factory=dict)
    
    def require_tu_approval(self) -> bool:
        """Check if operation requires Tu Agent approval"""
        return (
            self.metadata.security_level in [SecurityLevel.HIGH, SecurityLevel.STRICT] or
            self.metadata.size and self.metadata.size > 10 * 1024 * 1024  # > 10MB
        )


@dataclass
class IOResult:
    """Result of an I/O operation"""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    metadata: Optional[IOMetadata] = None
    validation_result: Optional[ValidationResult] = None
    processing_time: Optional[float] = None
    warnings: List[str] = field(default_factory=list)
    
    @property
    def is_valid(self) -> bool:
        """Check if result is valid and successful"""
        return self.success and self.validation_result in [ValidationResult.VALID, ValidationResult.SANITIZED]


class AIOInterface(ABC):
    """Abstract base interface for AI I/O operations"""
    
    def __init__(self, name: str = "AIOInterface"):
        self.name = name
        self.logger = logging.getLogger(f"{__name__}.{name}")
        self._handlers: Dict[IOType, List[Callable]] = {}
        self._middlewares: List[Callable] = []
        
    @abstractmethod
    async def process(self, data: Any, context: IOContext) -> IOResult:
        """Process input/output data"""
        pass
    
    @abstractmethod
    async def validate(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate data according to context"""
        pass
    
    @abstractmethod
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data between different types"""
        pass
    
    def register_handler(self, io_type: IOType, handler: Callable) -> None:
        """Register a handler for specific I/O type"""
        if io_type not in self._handlers:
            self._handlers[io_type] = []
        self._handlers[io_type].append(handler)
        
    def add_middleware(self, middleware: Callable) -> None:
        """Add processing middleware"""
        self._middlewares.append(middleware)


class InputProcessor(AIOInterface):
    """Base class for input processing with validation and security"""
    
    def __init__(self, name: str = "InputProcessor"):
        super().__init__(name)
        self._validators: List[Callable] = []
        self._sanitizers: List[Callable] = []
        
    async def process(self, data: Any, context: IOContext) -> IOResult:
        """Process input with validation and sanitization"""
        start_time = asyncio.get_event_loop().time()
        
        # Check Tu Agent approval if required
        if context.require_tu_approval() and not context.tu_approved:
            return IOResult(
                success=False,
                error="Tu Agent approval required for this operation",
                metadata=context.metadata
            )
        
        # Validate input
        validation_result = await self.validate(data, context)
        if validation_result == ValidationResult.BLOCKED:
            return IOResult(
                success=False,
                error="Input blocked by security validation",
                validation_result=validation_result,
                metadata=context.metadata
            )
        
        # Apply sanitization
        if validation_result == ValidationResult.SANITIZED:
            data = await self._sanitize(data, context)
        
        # Apply middlewares
        for middleware in self._middlewares:
            data = await middleware(data, context)
        
        # Process with type-specific handler
        if context.metadata.io_type in self._handlers:
            for handler in self._handlers[context.metadata.io_type]:
                data = await handler(data, context)
        
        processing_time = asyncio.get_event_loop().time() - start_time
        
        return IOResult(
            success=True,
            data=data,
            metadata=context.metadata,
            validation_result=validation_result,
            processing_time=processing_time
        )
    
    async def validate(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate input data"""
        for validator in self._validators:
            result = await validator(data, context)
            if result != ValidationResult.VALID:
                return result
        return ValidationResult.VALID
    
    async def _sanitize(self, data: Any, context: IOContext) -> Any:
        """Apply sanitization to data"""
        for sanitizer in self._sanitizers:
            data = await sanitizer(data, context)
        return data
    
    def add_validator(self, validator: Callable) -> None:
        """Add input validator"""
        self._validators.append(validator)
        
    def add_sanitizer(self, sanitizer: Callable) -> None:
        """Add input sanitizer"""
        self._sanitizers.append(sanitizer)


class OutputFormatter(AIOInterface):
    """Base class for output formatting with streaming support"""
    
    def __init__(self, name: str = "OutputFormatter"):
        super().__init__(name)
        self._formatters: Dict[IOType, Callable] = {}
        self._filters: List[Callable] = []
        
    async def process(self, data: Any, context: IOContext) -> IOResult:
        """Format output data"""
        start_time = asyncio.get_event_loop().time()
        
        # Apply filters
        for filter_func in self._filters:
            data = await filter_func(data, context)
        
        # Format based on output type
        if context.metadata.io_type in self._formatters:
            data = await self._formatters[context.metadata.io_type](data, context)
        
        # Apply middlewares
        for middleware in self._middlewares:
            data = await middleware(data, context)
        
        processing_time = asyncio.get_event_loop().time() - start_time
        
        return IOResult(
            success=True,
            data=data,
            metadata=context.metadata,
            processing_time=processing_time
        )
    
    async def validate(self, data: Any, context: IOContext) -> ValidationResult:
        """Validate output data"""
        # Output validation is typically less strict
        return ValidationResult.VALID
    
    def register_formatter(self, io_type: IOType, formatter: Callable) -> None:
        """Register formatter for specific output type"""
        self._formatters[io_type] = formatter
        
    def add_filter(self, filter_func: Callable) -> None:
        """Add output filter"""
        self._filters.append(filter_func)


class StreamHandler(ABC):
    """Abstract base for handling streaming I/O"""
    
    def __init__(self, chunk_size: int = 8192):
        self.chunk_size = chunk_size
        self.logger = logging.getLogger(f"{__name__}.StreamHandler")
        
    @abstractmethod
    async def read_stream(self, source: Any) -> AsyncIterator[bytes]:
        """Read data as stream"""
        pass
    
    @abstractmethod
    async def write_stream(self, data: AsyncIterator[bytes], destination: Any) -> None:
        """Write data as stream"""
        pass
    
    @asynccontextmanager
    async def stream_context(self, context: IOContext):
        """Context manager for streaming operations"""
        try:
            # Setup streaming
            yield self
        finally:
            # Cleanup streaming resources
            pass


class IOPipeline(BaseOrchestrator):
    """Pipeline for chaining I/O operations"""
    
    def __init__(self, name: str = "IOPipeline"):
        super().__init__()
        self.name = name
        self._stages: List[AIOInterface] = []
        self._error_handlers: Dict[Type[Exception], Callable] = {}
        
    def add_stage(self, stage: AIOInterface) -> "IOPipeline":
        """Add processing stage to pipeline"""
        self._stages.append(stage)
        return self
    
    @with_correlation()
    async def execute(self, data: Any, initial_context: IOContext) -> IOResult:
        """Execute pipeline stages sequentially"""
        current_data = data
        current_context = initial_context
        results = []
        
        for stage in self._stages:
            try:
                result = await stage.process(current_data, current_context)
                results.append(result)
                
                if not result.success:
                    # Pipeline failed at this stage
                    return IOResult(
                        success=False,
                        error=f"Pipeline failed at stage {stage.name}: {result.error}",
                        metadata=current_context.metadata,
                        warnings=[r.error for r in results if r.error]
                    )
                
                current_data = result.data
                
            except Exception as e:
                # Try error handlers
                handler = self._error_handlers.get(type(e))
                if handler:
                    current_data = await handler(e, current_data, current_context)
                else:
                    return IOResult(
                        success=False,
                        error=f"Pipeline exception at stage {stage.name}: {str(e)}",
                        metadata=current_context.metadata
                    )
        
        return IOResult(
            success=True,
            data=current_data,
            metadata=current_context.metadata,
            warnings=[r.error for r in results if r.error and not r.success]
        )
    
    def on_error(self, exception_type: Type[Exception], handler: Callable) -> None:
        """Register error handler for specific exception type"""
        self._error_handlers[exception_type] = handler
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data through the pipeline"""
        # This is implemented by the pipeline stages
        raise NotImplementedError("Use execute() to run the pipeline")
    
    async def initialize(self) -> None:
        """Initialize the pipeline"""
        self.is_initialized = True
        self.start_time = datetime.now()
        
    async def shutdown(self) -> None:
        """Shutdown the pipeline"""
        self.is_initialized = False