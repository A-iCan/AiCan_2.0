"""
Comprehensive Test Suite for AI/O System

Tests all components of the AI/O system including processors, formatters,
validators, streaming, and protocol adapters.
"""

import pytest
import asyncio
import json
import tempfile
from datetime import datetime
from typing import AsyncIterator
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import AI/O components
from aican.io_agents import (
    # Core
    AIOInterface, InputProcessor, OutputFormatter, StreamHandler,
    IOPipeline, IOContext, IOResult, IOType, IODirection,
    ProcessingMode, IOStatus, IOMetadata,

    # Processors
    TextProcessor, JSONProcessor, BinaryProcessor,
    ImageProcessor, AudioProcessor, VideoProcessor,
    MarkdownProcessor, CodeProcessor,

    # Formatters
    TextFormatter, JSONFormatter, HTMLFormatter,
    MarkdownFormatter, TableFormatter, ChartFormatter,
    StreamingFormatter,

    # Validators
    InputValidator, OutputValidator, SchemaValidator,
    SecurityValidator,

    # Streaming
    StreamReader, StreamWriter, AsyncStreamHandler,
    ChunkedProcessor, BufferedStream,

    # Protocols
    AIOProtocol, ProtocolAdapter, MCPAdapter, ACPAdapter,
    WebSocketAdapter, HTTPAdapter
)

from aican.validation.input_validation import (
    ValidationResult, SecurityLevel, ValidationReport
)


class TestProgress:
    """Track test progress for reporting"""
    def __init__(self):
        self.total = 0
        self.passed = 0
        self.failed = 0
        self.skipped = 0
        
    def update(self, result: str):
        self.total += 1
        if result == "passed":
            self.passed += 1
        elif result == "failed":
            self.failed += 1
        elif result == "skipped":
            self.skipped += 1
            
    def report(self):
        percentage = (self.passed / self.total * 100) if self.total > 0 else 0
        print(f"\n{'='*50}")
        print(f"Test Progress: {self.passed}/{self.total} ({percentage:.1f}%)")
        print(f"Passed: {self.passed}, Failed: {self.failed}, Skipped: {self.skipped}")
        print(f"{'='*50}\n")


progress = TestProgress()


# Fixtures
@pytest.fixture
def io_context():
    """Create a test IO context"""
    metadata = IOMetadata(
        io_type=IOType.TEXT,
        direction=IODirection.INPUT,
        mode=ProcessingMode.ASYNC,
        security_level=SecurityLevel.MEDIUM
    )
    return IOContext(
        metadata=metadata,
        agent_id="test_agent",
        workflow_id="test_workflow",
        tu_approved=True
    )


@pytest.fixture
def sample_data():
    """Sample test data"""
    return {
        "text": "Hello, AI/O World!",
        "json": {"key": "value", "number": 42},
        "binary": b"Binary data",
        "list": [1, 2, 3, 4, 5]
    }


# Core Tests
class TestCore:
    """Test core AI/O components"""
    
    @pytest.mark.asyncio
    async def test_io_metadata_creation(self):
        """Test IOMetadata creation and defaults"""
        metadata = IOMetadata()
        assert metadata.io_type == IOType.TEXT
        assert metadata.direction == IODirection.INPUT
        assert metadata.encoding == "utf-8"
        assert isinstance(metadata.timestamp, datetime)
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_io_context_tu_approval(self, io_context):
        """Test Tu approval requirements"""
        # Medium security doesn't require Tu approval
        assert not io_context.require_tu_approval()
        
        # High security requires Tu approval
        io_context.metadata.security_level = SecurityLevel.HIGH
        assert io_context.require_tu_approval()
        
        # Large files require Tu approval
        io_context.metadata.security_level = SecurityLevel.MEDIUM
        io_context.metadata.size = 11 * 1024 * 1024  # 11MB
        assert io_context.require_tu_approval()
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_io_result_validation(self):
        """Test IOResult validation logic"""
        result = IOResult(
            success=True,
            data="test",
            validation_result=ValidationResult.VALID
        )
        assert result.is_valid
        
        result.validation_result = ValidationResult.BLOCKED
        assert not result.is_valid
        progress.update("passed")


# Processor Tests
class TestProcessors:
    """Test input processors"""
    
    @pytest.mark.asyncio
    async def test_text_processor(self, io_context, sample_data):
        """Test text processing"""
        processor = TextProcessor(max_length=1000)
        result = await processor.process(sample_data["text"], io_context)
        
        assert result.success
        assert result.data == sample_data["text"]
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_text_processor_sanitization(self, io_context):
        """Test text sanitization"""
        processor = TextProcessor(strip_whitespace=True)
        dirty_text = "  Hello\x00World\r\n  "
        
        result = await processor.process(dirty_text, io_context)
        assert result.success
        assert result.data == "Hello\nWorld"  # Null byte removed, whitespace stripped
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_json_processor(self, io_context, sample_data):
        """Test JSON processing"""
        processor = JSONProcessor()
        io_context.metadata.io_type = IOType.JSON
        
        # Test with dict
        result = await processor.process(sample_data["json"], io_context)
        assert result.success
        assert result.data == sample_data["json"]
        
        # Test with JSON string
        json_str = json.dumps(sample_data["json"])
        result = await processor.process(json_str, io_context)
        assert result.success
        assert result.data == sample_data["json"]
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_json_processor_sanitization(self, io_context):
        """Test JSON sensitive data sanitization"""
        processor = JSONProcessor()
        io_context.metadata.io_type = IOType.JSON
        
        sensitive_data = {
            "username": "test",
            "password": "secret123",
            "api_key": "abc123"
        }
        
        result = await processor.process(sensitive_data, io_context)
        assert result.success
        assert result.data["password"] == "***REDACTED***"
        assert result.data["api_key"] == "***REDACTED***"
        assert result.data["username"] == "test"  # Non-sensitive preserved
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_binary_processor(self, io_context, sample_data):
        """Test binary processing"""
        processor = BinaryProcessor(max_size=1024)
        io_context.metadata.io_type = IOType.BINARY
        
        result = await processor.process(sample_data["binary"], io_context)
        assert result.success
        assert result.data == sample_data["binary"]
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_code_processor_security(self, io_context):
        """Test code processor security validation"""
        processor = CodeProcessor()
        io_context.metadata.io_type = IOType.CODE
        io_context.metadata.security_level = SecurityLevel.HIGH
        
        # Dangerous code should be blocked
        dangerous_code = "import os\nos.system('rm -rf /')"
        result = await processor.process(dangerous_code, io_context)
        assert result.validation_result == ValidationResult.BLOCKED
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_markdown_processor(self, io_context):
        """Test markdown processing"""
        processor = MarkdownProcessor(safe_mode=True)
        io_context.metadata.io_type = IOType.MARKDOWN
        
        markdown = "# Hello\n<script>alert('xss')</script>\n**Bold**"
        result = await processor.process(markdown, io_context)
        
        assert result.success
        assert "<script>" not in result.data  # Script tag removed
        assert "**Bold**" in result.data
        progress.update("passed")


# Formatter Tests
class TestFormatters:
    """Test output formatters"""
    
    @pytest.mark.asyncio
    async def test_text_formatter(self, io_context):
        """Test text formatting"""
        formatter = TextFormatter(width=20, indent=2)
        io_context.metadata.io_type = IOType.TEXT
        
        long_text = "This is a very long line that should be wrapped"
        result = await formatter.process(long_text, io_context)
        
        assert result.success
        lines = result.data.split('\n')
        assert all(len(line) <= 22 for line in lines)  # 20 + 2 indent
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_json_formatter(self, io_context, sample_data):
        """Test JSON formatting"""
        formatter = JSONFormatter(indent=2)
        io_context.metadata.io_type = IOType.JSON
        
        result = await formatter.process(sample_data["json"], io_context)
        assert result.success
        assert isinstance(result.data, str)
        assert "  " in result.data  # Check indentation
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_html_formatter(self, io_context):
        """Test HTML formatting"""
        formatter = HTMLFormatter(escape=True)
        io_context.metadata.io_type = IOType.TEXT
        
        html_text = "<h1>Test</h1> & <script>alert('xss')</script>"
        result = await formatter.process(html_text, io_context)
        
        assert result.success
        assert "&lt;h1&gt;" in result.data  # HTML escaped
        assert "&amp;" in result.data
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_table_formatter(self, io_context):
        """Test table formatting"""
        formatter = TableFormatter(format='markdown')
        io_context.metadata.io_type = IOType.STRUCTURED
        
        data = [
            {"name": "Alice", "age": 30},
            {"name": "Bob", "age": 25}
        ]
        
        result = await formatter.process(data, io_context)
        assert result.success
        assert "|" in result.data  # Markdown table format
        assert "Alice" in result.data
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_streaming_formatter(self, io_context):
        """Test streaming formatter"""
        formatter = StreamingFormatter(chunk_size=10)
        io_context.metadata.io_type = IOType.STREAM
        
        async def data_generator():
            for i in range(5):
                yield {"count": i}
        
        chunks = []
        async for chunk in formatter._format_stream(data_generator(), io_context):
            chunks.append(chunk)
        
        assert len(chunks) == 5
        assert all('{"count":' in chunk for chunk in chunks)
        progress.update("passed")


# Validator Tests
class TestValidators:
    """Test validators"""
    
    @pytest.mark.asyncio
    async def test_input_validator(self, io_context):
        """Test input validation"""
        validator = InputValidator(security_level=SecurityLevel.HIGH)
        
        # Test null bytes detection
        io_context.metadata.io_type = IOType.TEXT
        report = await validator.validate("Hello\x00World", io_context)
        assert report.result == ValidationResult.INVALID
        assert "no_null_bytes" in str(report.violations)
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_output_validator(self, io_context):
        """Test output validation with sensitive data filtering"""
        validator = OutputValidator(filter_sensitive=True)
        
        data = {
            "email": "test@example.com",
            "password": "secret123",
            "info": "This is safe"
        }
        
        report = await validator.validate(data, io_context)
        assert report.result == ValidationResult.SANITIZED
        assert report.sanitized_data["password"] == "[REDACTED]"
        assert "[REDACTED]" in report.sanitized_data["email"]
        assert report.sanitized_data["info"] == "This is safe"
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_security_validator(self, io_context):
        """Test security validation"""
        validator = SecurityValidator()
        
        # Test SQL injection detection
        sql_injection = "'; DROP TABLE users; --"
        report = await validator.validate(sql_injection, io_context)
        assert report.result == ValidationResult.BLOCKED
        assert "sql_injection" in str(report.violations)
        
        # Test XSS detection
        xss = '<script>alert("xss")</script>'
        report = await validator.validate(xss, io_context)
        assert report.result == ValidationResult.BLOCKED
        assert "xss" in str(report.violations)
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_schema_validator(self, io_context):
        """Test schema validation"""
        schema = {
            "required": ["name", "age"],
            "properties": {
                "name": {"type": "string"},
                "age": {"type": "integer"}
            }
        }
        
        validator = SchemaValidator(schema)
        
        # Valid data
        valid_data = {"name": "Alice", "age": 30}
        assert await validator.validate(valid_data, io_context)
        
        # Missing required field
        invalid_data = {"name": "Bob"}
        assert not await validator.validate(invalid_data, io_context)
        progress.update("passed")


# Streaming Tests
class TestStreaming:
    """Test streaming components"""
    
    @pytest.mark.asyncio
    async def test_stream_reader(self):
        """Test stream reader"""
        reader = StreamReader(chunk_size=10)
        
        # Test with string
        data = "Hello, this is a test stream"
        chunks = []
        async for chunk in reader.read_stream(data):
            chunks.append(chunk)
        
        assert len(chunks) == 3  # Data split into chunks
        assert b"".join(chunks).decode() == data
        assert reader.get_metrics().bytes_processed == len(data.encode())
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_stream_writer(self):
        """Test stream writer"""
        writer = StreamWriter(chunk_size=20)
        
        # Create a mock destination
        written_data = []
        async def mock_destination(data):
            written_data.append(data)
        
        # Create test stream
        async def test_stream():
            for i in range(3):
                yield f"Chunk {i}\n".encode()
        
        await writer.write_stream(test_stream(), mock_destination)
        
        assert len(written_data) > 0
        assert writer.get_metrics().chunks_processed == 3
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_buffered_stream(self):
        """Test buffered stream"""
        stream = BufferedStream(max_buffer_size=5)
        
        # Write some data
        for i in range(3):
            await stream.write(f"Item {i}")
        
        assert stream.size == 3
        assert not stream.is_full
        
        # Read data
        items = []
        async for item in stream:
            items.append(item)
            if len(items) >= 3:
                break
        
        assert items == ["Item 0", "Item 1", "Item 2"]
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_chunked_processor(self):
        """Test chunked processor with overlap"""
        processor = ChunkedProcessor(chunk_size=10, overlap=2)
        
        # Simple processor that returns chunk length
        def length_processor(chunk):
            return len(chunk)
        
        data = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        results = []
        async for result in processor.process_chunks(data, length_processor):
            results.append(result)
        
        assert len(results) == 3  # Should produce 3 chunks
        assert results[0] == 10  # First chunk size
        progress.update("passed")


# Pipeline Tests
class TestPipeline:
    """Test IO pipeline"""
    
    @pytest.mark.asyncio
    async def test_simple_pipeline(self, io_context):
        """Test simple processing pipeline"""
        pipeline = IOPipeline("TestPipeline")
        
        # Add stages
        text_processor = TextProcessor()
        json_formatter = JSONFormatter()
        
        pipeline.add_stage(text_processor).add_stage(json_formatter)
        
        # Process data
        result = await pipeline.execute("Hello Pipeline", io_context)
        
        assert result.success
        assert isinstance(result.data, str)
        assert "Hello Pipeline" in result.data
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_pipeline_error_handling(self, io_context):
        """Test pipeline error handling"""
        pipeline = IOPipeline("ErrorPipeline")
        
        # Add a stage that will fail
        class FailingProcessor(InputProcessor):
            async def process(self, data, context):
                raise ValueError("Intentional error")
        
        pipeline.add_stage(FailingProcessor())
        
        # Add error handler
        handled_errors = []
        async def error_handler(e, data, context):
            handled_errors.append(str(e))
            return "Error handled"
        
        pipeline.on_error(ValueError, error_handler)
        
        # Process should handle error
        result = await pipeline.execute("test", io_context)
        assert result.success
        assert result.data == "Error handled"
        assert len(handled_errors) == 1
        progress.update("passed")


# Protocol Tests
class TestProtocols:
    """Test protocol adapters"""
    
    @pytest.mark.asyncio
    async def test_mcp_adapter(self, io_context):
        """Test MCP protocol adapter"""
        adapter = MCPAdapter()
        
        # Connect protocol
        await adapter.protocol.connect(agent_id="test_agent")
        
        # Send data
        test_data = {"message": "Hello MCP"}
        result = await adapter.process(test_data, io_context)
        
        assert result.success
        assert result.data.protocol == "MCP"
        assert result.data.payload == {"data": test_data}
        
        await adapter.protocol.disconnect()
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_acp_adapter(self, io_context):
        """Test ACP protocol adapter"""
        adapter = ACPAdapter()
        
        # Transform coordination data
        coord_data = {
            "action": "distribute",
            "agents": ["agent1", "agent2"],
            "workflow": {"steps": ["step1", "step2"]}
        }
        
        io_context.metadata.io_type = IOType.STRUCTURED
        transformed = await adapter.transform(coord_data, IOType.JSON, IOType.STRUCTURED)
        
        assert "coordination" in transformed
        assert transformed["coordination"]["action"] == "distribute"
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_protocol_bridge(self, io_context):
        """Test protocol bridge routing"""
        from aican.io_agents.protocols import ProtocolBridge
        
        bridge = ProtocolBridge()
        
        # Register adapters
        bridge.register_adapter("mcp", MCPAdapter())
        bridge.register_adapter("acp", ACPAdapter())
        
        # Route to specific protocol
        test_data = {"test": "data"}
        result = await bridge.route(test_data, io_context, "mcp")
        assert result.success
        
        # Broadcast to all
        results = await bridge.broadcast(test_data, io_context)
        assert len(results) == 2
        assert all(r.success for r in results.values())
        progress.update("passed")


# Integration Tests
class TestIntegration:
    """Integration tests for complete workflows"""
    
    @pytest.mark.asyncio
    async def test_text_to_json_workflow(self, io_context):
        """Test complete text to JSON workflow"""
        # Create pipeline
        pipeline = IOPipeline("TextToJSON")
        
        # Add processing stages
        text_proc = TextProcessor()
        
        # Custom transformer to convert to structured data
        class TextToStructuredTransformer(AIOInterface):
            async def process(self, data, context):
                words = data.split()
                return IOResult(
                    success=True,
                    data={
                        "text": data,
                        "word_count": len(words),
                        "words": words
                    }
                )
            
            async def validate(self, data, context):
                return ValidationResult.VALID
            
            async def transform(self, data, from_type, to_type):
                return data
        
        json_formatter = JSONFormatter(indent=2)
        
        pipeline.add_stage(text_proc)
        pipeline.add_stage(TextToStructuredTransformer())
        pipeline.add_stage(json_formatter)
        
        # Process
        result = await pipeline.execute("Hello world from AI/O", io_context)
        
        assert result.success
        data = json.loads(result.data)
        assert data["word_count"] == 4
        assert data["words"] == ["Hello", "world", "from", "AI/O"]
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_streaming_pipeline(self, io_context):
        """Test streaming data through pipeline"""
        # Create async stream handler
        handler = AsyncStreamHandler()
        
        # Add transformer
        async def uppercase_transformer(chunk, context=None):
            return chunk.upper()
        
        handler.add_transformer(uppercase_transformer)
        
        # Create source and destination
        source_data = ["hello", "world", "from", "stream"]
        async def source_generator():
            for item in source_data:
                yield item.encode()
        
        collected = []
        async def destination(data):
            collected.append(data.decode())
        
        # Process stream
        metrics = await handler.process(source_generator(), destination)
        
        assert collected == ["HELLO", "WORLD", "FROM", "STREAM"]
        assert metrics.chunks_processed == 4
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_secure_processing_workflow(self, io_context):
        """Test secure data processing workflow"""
        # High security context
        io_context.metadata.security_level = SecurityLevel.HIGH
        io_context.tu_approved = True
        
        # Create security-focused pipeline
        pipeline = IOPipeline("SecurePipeline")
        
        # Input validation
        input_validator = InputValidator(security_level=SecurityLevel.HIGH)
        
        # Code processor with security checks
        code_proc = CodeProcessor()
        
        # Output validation
        output_validator = OutputValidator(filter_sensitive=True)
        
        # Safe code should pass
        safe_code = """
def calculate_sum(a, b):
    return a + b

result = calculate_sum(5, 3)
print(f"Result: {result}")
"""
        
        io_context.metadata.io_type = IOType.CODE
        result = await code_proc.process(safe_code, io_context)
        
        assert result.success
        assert result.validation_result != ValidationResult.BLOCKED
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_multilingual_processing(self, io_context):
        """Test processing with different encodings"""
        # Test various language texts
        texts = {
            "english": "Hello World",
            "spanish": "Hola Mundo",
            "chinese": "你好世界",
            "arabic": "مرحبا بالعالم",
            "emoji": "Hello 👋 World 🌍"
        }
        
        processor = TextProcessor()
        
        for lang, text in texts.items():
            result = await processor.process(text, io_context)
            assert result.success
            assert result.data == text
        
        progress.update("passed")


# Performance Tests
class TestPerformance:
    """Performance and stress tests"""
    
    @pytest.mark.asyncio
    async def test_large_file_streaming(self):
        """Test streaming large amounts of data"""
        reader = StreamReader(chunk_size=8192)
        
        # Generate 1MB of data
        large_data = "X" * (1024 * 1024)
        
        start_time = asyncio.get_event_loop().time()
        byte_count = 0
        
        async for chunk in reader.read_stream(large_data):
            byte_count += len(chunk)
        
        elapsed = asyncio.get_event_loop().time() - start_time
        
        assert byte_count == len(large_data.encode())
        assert elapsed < 1.0  # Should process 1MB in under 1 second
        
        metrics = reader.get_metrics()
        assert metrics.throughput > 1024 * 1024  # > 1MB/s
        progress.update("passed")
    
    @pytest.mark.asyncio
    async def test_concurrent_processing(self, io_context):
        """Test concurrent processing of multiple items"""
        processor = TextProcessor()
        
        # Create multiple processing tasks
        tasks = []
        for i in range(10):
            task = processor.process(f"Item {i}", io_context)
            tasks.append(task)
        
        # Process concurrently
        results = await asyncio.gather(*tasks)
        
        assert len(results) == 10
        assert all(r.success for r in results)
        assert all(f"Item {i}" in results[i].data for i in range(10))
        progress.update("passed")


# Run all tests and report progress
async def run_all_tests():
    """Run all tests and report progress"""
    print("\n" + "="*60)
    print("AI/O System Test Suite")
    print("="*60 + "\n")
    
    test_classes = [
        TestCore,
        TestProcessors,
        TestFormatters,
        TestValidators,
        TestStreaming,
        TestPipeline,
        TestProtocols,
        TestIntegration,
        TestPerformance
    ]
    
    for test_class in test_classes:
        print(f"\nRunning {test_class.__name__}...")
        test_instance = test_class()
        
        # Get all test methods
        test_methods = [
            method for method in dir(test_instance)
            if method.startswith('test_') and callable(getattr(test_instance, method))
        ]
        
        for method_name in test_methods:
            try:
                method = getattr(test_instance, method_name)
                if asyncio.iscoroutinefunction(method):
                    # Create fixtures if needed
                    if 'io_context' in method.__code__.co_varnames:
                        from aican.io_agents.core import IOContext, IOMetadata  # Fixed: namespace collision resolved
                        metadata = IOMetadata()
                        context = IOContext(
                            metadata=metadata,
                            agent_id="test_agent",
                            tu_approved=True
                        )
                        
                        if 'sample_data' in method.__code__.co_varnames:
                            sample_data = {
                                "text": "Hello, AI/O World!",
                                "json": {"key": "value", "number": 42},
                                "binary": b"Binary data",
                                "list": [1, 2, 3, 4, 5]
                            }
                            await method(context, sample_data)
                        else:
                            await method(context)
                    else:
                        await method()
                    
                    print(f"  ✓ {method_name}")
                    
            except Exception as e:
                print(f"  ✗ {method_name}: {str(e)}")
                progress.update("failed")
    
    progress.report()


if __name__ == "__main__":
    # Run tests
    asyncio.run(run_all_tests())