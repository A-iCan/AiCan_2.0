"""
Streaming Components for AI/O System

Implements async streaming handlers for real-time data processing.
"""

import asyncio
from typing import AsyncIterator, Any, Optional, Callable, Union, List
from collections import deque
import time
from dataclasses import dataclass
import logging

# Import core components
from .core import IOContext, IOType, StreamHandler


@dataclass
class StreamMetrics:
    """Metrics for stream processing"""
    bytes_processed: int = 0
    chunks_processed: int = 0
    start_time: float = 0.0
    errors: int = 0
    
    @property
    def duration(self) -> float:
        return time.time() - self.start_time if self.start_time else 0.0
    
    @property
    def throughput(self) -> float:
        """Bytes per second"""
        if self.duration > 0:
            return self.bytes_processed / self.duration
        return 0.0


class StreamReader(StreamHandler):
    """Async stream reader with buffering and error handling"""
    
    def __init__(self, chunk_size: int = 8192, buffer_size: int = 10):
        super().__init__(chunk_size)
        self.buffer_size = buffer_size
        self._buffer: deque = deque(maxlen=buffer_size)
        self._metrics = StreamMetrics()
    
    async def write_stream(self, data: AsyncIterator[bytes], destination: Any) -> None:
        """Write stream (not implemented for reader)"""
        raise NotImplementedError("StreamReader does not support writing")
        
    async def read_stream(self, source: Any) -> AsyncIterator[bytes]:
        """Read data as stream with buffering"""
        self._metrics.start_time = time.time()
        
        try:
            if hasattr(source, 'read'):
                # File-like object
                async for chunk in self._read_file_stream(source):
                    yield chunk
                    
            elif hasattr(source, '__aiter__'):
                # Already an async iterator
                async for chunk in source:
                    self._metrics.chunks_processed += 1
                    if isinstance(chunk, str):
                        chunk = chunk.encode('utf-8')
                    self._metrics.bytes_processed += len(chunk)
                    yield chunk
                    
            elif isinstance(source, (str, bytes)):
                # String or bytes - chunk it
                data = source.encode('utf-8') if isinstance(source, str) else source
                for i in range(0, len(data), self.chunk_size):
                    chunk = data[i:i + self.chunk_size]
                    self._metrics.chunks_processed += 1
                    self._metrics.bytes_processed += len(chunk)
                    yield chunk
                    
        except Exception as e:
            self._metrics.errors += 1
            self.logger.error(f"Stream reading error: {e}")
            raise
    
    async def _read_file_stream(self, file_obj) -> AsyncIterator[bytes]:
        """Read from file-like object"""
        while True:
            if asyncio.iscoroutinefunction(file_obj.read):
                chunk = await file_obj.read(self.chunk_size)
            else:
                # Sync read in thread pool
                loop = asyncio.get_event_loop()
                chunk = await loop.run_in_executor(None, file_obj.read, self.chunk_size)
            
            if not chunk:
                break
                
            if isinstance(chunk, str):
                chunk = chunk.encode('utf-8')
                
            self._metrics.chunks_processed += 1
            self._metrics.bytes_processed += len(chunk)
            yield chunk
    
    def get_metrics(self) -> StreamMetrics:
        """Get stream processing metrics"""
        return self._metrics


class StreamWriter(StreamHandler):
    """Async stream writer with buffering and flushing"""
    
    def __init__(self, chunk_size: int = 8192, auto_flush: bool = True):
        super().__init__(chunk_size)
        self.auto_flush = auto_flush
        self._buffer: bytearray = bytearray()
        self._metrics = StreamMetrics()
    
    async def read_stream(self, source: Any) -> AsyncIterator[bytes]:
        """Read stream (not implemented for writer)"""
        raise NotImplementedError("StreamWriter does not support reading")
        yield b""  # Never reached but satisfies type checker
        
    async def write_stream(self, data: AsyncIterator[bytes], destination: Any) -> None:
        """Write data stream to destination"""
        self._metrics.start_time = time.time()
        
        try:
            async for chunk in data:
                self._buffer.extend(chunk)
                self._metrics.bytes_processed += len(chunk)
                self._metrics.chunks_processed += 1
                
                # Flush if buffer is full
                if len(self._buffer) >= self.chunk_size:
                    await self._flush_buffer(destination)
            
            # Final flush
            if self._buffer:
                await self._flush_buffer(destination)
                
        except Exception as e:
            self._metrics.errors += 1
            self.logger.error(f"Stream writing error: {e}")
            raise
    
    async def _flush_buffer(self, destination: Any) -> None:
        """Flush buffer to destination"""
        if not self._buffer:
            return
            
        data = bytes(self._buffer)
        self._buffer.clear()
        
        if hasattr(destination, 'write'):
            if asyncio.iscoroutinefunction(destination.write):
                await destination.write(data)
            else:
                # Sync write in thread pool
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, destination.write, data)
                
            if self.auto_flush and hasattr(destination, 'flush'):
                if asyncio.iscoroutinefunction(destination.flush):
                    await destination.flush()
                else:
                    await loop.run_in_executor(None, destination.flush)
        
        elif callable(destination):
            # Destination is a callback
            await destination(data)
    
    def get_metrics(self) -> StreamMetrics:
        """Get stream processing metrics"""
        return self._metrics


class AsyncStreamHandler:
    """Advanced async stream handler with transformation pipeline"""
    
    def __init__(self, 
                 reader: Optional[StreamReader] = None,
                 writer: Optional[StreamWriter] = None):
        self.reader = reader or StreamReader()
        self.writer = writer or StreamWriter()
        self.transformers: List[Callable] = []
        self.logger = logging.getLogger(f"{__name__}.AsyncStreamHandler")
        
    def add_transformer(self, transformer: Callable) -> "AsyncStreamHandler":
        """Add a transformation function to the pipeline"""
        self.transformers.append(transformer)
        return self
        
    async def process(self, 
                     source: Any, 
                     destination: Any,
                     context: Optional[IOContext] = None) -> StreamMetrics:
        """Process stream from source to destination with transformations"""
        # Create processing pipeline
        stream = self.reader.read_stream(source)
        
        # Apply transformations
        for transformer in self.transformers:
            stream = self._apply_transformer(stream, transformer, context)
        
        # Write to destination
        await self.writer.write_stream(stream, destination)
        
        # Combine metrics
        metrics = StreamMetrics(
            bytes_processed=self.reader.get_metrics().bytes_processed,
            chunks_processed=self.reader.get_metrics().chunks_processed,
            start_time=self.reader.get_metrics().start_time,
            errors=self.reader.get_metrics().errors + self.writer.get_metrics().errors
        )
        
        return metrics
    
    async def _apply_transformer(self, 
                                stream: AsyncIterator[bytes], 
                                transformer: Callable,
                                context: Optional[IOContext]) -> AsyncIterator[bytes]:
        """Apply transformation to stream"""
        async for chunk in stream:
            try:
                if asyncio.iscoroutinefunction(transformer):
                    if context:
                        transformed = await transformer(chunk, context)
                    else:
                        transformed = await transformer(chunk)
                else:
                    if context:
                        transformed = transformer(chunk, context)
                    else:
                        transformed = transformer(chunk)
                
                if isinstance(transformed, str):
                    transformed = transformed.encode('utf-8')
                    
                yield transformed
                
            except Exception as e:
                self.logger.error(f"Transformation error: {e}")
                # Optionally skip bad chunks or re-raise
                raise


class ChunkedProcessor:
    """Process data in chunks with overlap for context"""
    
    def __init__(self, 
                 chunk_size: int = 1024,
                 overlap: int = 128):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.logger = logging.getLogger(f"{__name__}.ChunkedProcessor")
        
    async def process_chunks(self, 
                           data: Union[str, bytes, AsyncIterator],
                           processor: Callable) -> AsyncIterator[Any]:
        """Process data in overlapping chunks"""
        buffer = bytearray()
        
        # Convert to stream if needed
        if isinstance(data, (str, bytes)):
            async def _single_chunk():
                yield data.encode('utf-8') if isinstance(data, str) else data
            stream = _single_chunk()
        else:
            stream = data
        
        async for chunk in stream:
            buffer.extend(chunk)
            
            # Process complete chunks
            while len(buffer) >= self.chunk_size:
                # Extract chunk with overlap
                process_chunk = bytes(buffer[:self.chunk_size])
                
                # Process chunk
                if asyncio.iscoroutinefunction(processor):
                    result = await processor(process_chunk)
                else:
                    result = processor(process_chunk)
                
                yield result
                
                # Move buffer forward, keeping overlap
                buffer = buffer[self.chunk_size - self.overlap:]
        
        # Process remaining data
        if buffer:
            if asyncio.iscoroutinefunction(processor):
                result = await processor(bytes(buffer))
            else:
                result = processor(bytes(buffer))
            yield result


class BufferedStream:
    """Buffered stream with back-pressure handling"""
    
    def __init__(self, max_buffer_size: int = 100):
        self.max_buffer_size = max_buffer_size
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=max_buffer_size)
        self._closed = False
        self.logger = logging.getLogger(f"{__name__}.BufferedStream")
        
    async def write(self, data: Any) -> None:
        """Write data to buffer"""
        if self._closed:
            raise RuntimeError("Stream is closed")
            
        try:
            await self._queue.put(data)
        except asyncio.QueueFull:
            self.logger.warning("Buffer full, applying back-pressure")
            # Wait with timeout
            await asyncio.wait_for(self._queue.put(data), timeout=30.0)
    
    async def read(self) -> Any:
        """Read data from buffer"""
        if self._closed and self._queue.empty():
            raise StopAsyncIteration
            
        try:
            return await self._queue.get()
        except asyncio.QueueEmpty:
            if self._closed:
                raise StopAsyncIteration
            raise
    
    def close(self) -> None:
        """Close the stream"""
        self._closed = True
    
    async def __aiter__(self) -> AsyncIterator[Any]:
        """Async iteration support"""
        while not self._closed or not self._queue.empty():
            try:
                data = await self.read()
                yield data
            except StopAsyncIteration:
                break
    
    @property
    def size(self) -> int:
        """Current buffer size"""
        return self._queue.qsize()
    
    @property
    def is_full(self) -> bool:
        """Check if buffer is full"""
        return self._queue.full()
    
    @property
    def is_empty(self) -> bool:
        """Check if buffer is empty"""
        return self._queue.empty()