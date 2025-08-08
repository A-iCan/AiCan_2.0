"""
AI/O (AI Input/Output) System for AiCan 2.0

A comprehensive input/output system designed for AI agents to handle various data formats,
streaming capabilities, and protocol-based communication with integrated validation and
error handling.

Core Components:
- Input Processing Pipeline: Handles diverse data types with validation
- Output Formatting System: Supports multiple output formats and streaming
- Protocol Integration: Works with existing MCP, ACP, ANP, and A2A protocols
- Security & Validation: Built-in input sanitization and output filtering
- Error Handling: Robust error recovery and graceful degradation

Chain of Command: All AI/O operations follow Tu Agent approval for security.
"""

from .core import (
    AIOInterface,
    InputProcessor,
    OutputFormatter,
    StreamHandler,
    IOPipeline,
    IOContext,
    IOResult,
    IOMetadata,
    IOType,
    IODirection,
    ProcessingMode,
    IOStatus
)

from .processors import (
    TextProcessor,
    JSONProcessor,
    BinaryProcessor,
    ImageProcessor,
    AudioProcessor,
    VideoProcessor,
    MarkdownProcessor,
    CodeProcessor
)

from .formatters import (
    TextFormatter,
    JSONFormatter,
    HTMLFormatter,
    MarkdownFormatter,
    TableFormatter,
    ChartFormatter,
    StreamingFormatter
)

from .validators import (
    InputValidator,
    OutputValidator,
    SchemaValidator,
    SecurityValidator
)

from .streaming import (
    StreamReader,
    StreamWriter,
    AsyncStreamHandler,
    ChunkedProcessor,
    BufferedStream
)

from .protocols import (
    AIOProtocol,
    ProtocolAdapter,
    MCPAdapter,
    ACPAdapter,
    WebSocketAdapter,
    HTTPAdapter,
    ProtocolBridge
)

__version__ = "2.0.0"

__all__ = [
    # Core
    "AIOInterface",
    "InputProcessor",
    "OutputFormatter",
    "StreamHandler",
    "IOPipeline",
    "IOContext",
    "IOResult",
    "IOMetadata",
    "IOType",
    "IODirection",
    "ProcessingMode",
    "IOStatus",
    
    # Processors
    "TextProcessor",
    "JSONProcessor",
    "BinaryProcessor",
    "ImageProcessor",
    "AudioProcessor",
    "VideoProcessor",
    "MarkdownProcessor",
    "CodeProcessor",
    
    # Formatters
    "TextFormatter",
    "JSONFormatter",
    "HTMLFormatter",
    "MarkdownFormatter",
    "TableFormatter",
    "ChartFormatter",
    "StreamingFormatter",
    
    # Validators
    "InputValidator",
    "OutputValidator",
    "SchemaValidator",
    "SecurityValidator",
    
    # Streaming
    "StreamReader",
    "StreamWriter",
    "AsyncStreamHandler",
    "ChunkedProcessor",
    "BufferedStream",
    
    # Protocols
    "AIOProtocol",
    "ProtocolAdapter",
    "MCPAdapter",
    "ACPAdapter",
    "WebSocketAdapter",
    "HTTPAdapter",
    "ProtocolBridge"
]