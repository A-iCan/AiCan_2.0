"""
Enhanced Streaming Components with Better Performance and Error Handling

Provides advanced streaming capabilities with backpressure handling,
error recovery, and performance monitoring.
"""

import asyncio
import time
from typing import AsyncIterator, Any, Optional, Callable, List, Union, TypeVar
from dataclasses import dataclass, field
from collections import deque
import logging
from contextlib import asynccontextmanager
from abc import ABC, abstractmethod

# Import core components
from .core import IOContext, IOType, StreamHandler
from .streaming import StreamMetrics, BufferedStream
from .improvements import ProcessingError, CircuitBreaker, async_retry


T = TypeVar('T')


@dataclass
class EnhancedStreamMetrics(StreamMetrics):
    """Enhanced metrics with percentiles and rate tracking"""
    chunk_sizes: List[int] = field(default_factory=list)
    error_types: dict = field(default_factory=dict)
    backpressure_events: int = 0
    
    def record_chunk(self, size: int):
        """Record chunk size for analysis"""
        self.chunk_sizes.append(size)
        if len(self.chunk_sizes) > 1000:  # Keep last 1000 for memory
            self.chunk_sizes.pop(0)
    
    @property
    def avg_chunk_size(self) -> float:
        """Average chunk size"""
        if not self.chunk_sizes:
            return 0.0
        return sum(self.chunk_sizes) / len(self.chunk_sizes)
    
    @property
    def throughput_mbps(self) -> float:
        """Throughput in MB/s"""
        return self.throughput / (1024 * 1024)
    
    def get_percentile(self, percentile: float) -> float:
        """Get chunk size percentile"""
        if not self.chunk_sizes:
            return 0.0
        sorted_sizes = sorted(self.chunk_sizes)
        index = int(len(sorted_sizes) * percentile / 100)
        return sorted_sizes[min(index, len(sorted_sizes) - 1)]


class AdaptiveStreamReader(StreamHandler):
    """Stream reader with adaptive chunk sizing and error recovery"""
    
    def __init__(self, 
                 initial_chunk_size: int = 8192,
                 min_chunk_size: int = 1024,
                 max_chunk_size: int = 1024 * 1024,
                 buffer_size: int = 10):
        super().__init__(initial_chunk_size)
        self.min_chunk_size = min_chunk_size
        self.max_chunk_size = max_chunk_size
        self.buffer_size = buffer_size
        self._buffer: deque = deque(maxlen=buffer_size)
        self._metrics = EnhancedStreamMetrics()
        self._circuit_breaker = CircuitBreaker()
        self._current_chunk_size = initial_chunk_size
        self._last_adjustment_time = 0
    
    async def read_stream(self, source: Any) -> AsyncIterator[bytes]:
        """Read with adaptive chunk sizing"""
        self._metrics.start_time = time.time()
        
        async for chunk in self._read_with_recovery(source):
            # Record metrics
            self._metrics.chunks_processed += 1
            self._metrics.bytes_processed += len(chunk)
            self._metrics.record_chunk(len(chunk))
            
            # Adjust chunk size based on performance
            await self._adjust_chunk_size()
            
            yield chunk
    
    async def _read_with_recovery(self, source: Any) -> AsyncIterator[bytes]:
        """Read with error recovery"""
        retry_count = 0
        max_retries = 3
        
        while True:
            try:
                async for chunk in self._read_source(source):
                    retry_count = 0  # Reset on success
                    yield chunk
                break  # Normal completion
                
            except asyncio.CancelledError:
                raise
            except Exception as e:
                self._metrics.errors += 1
                self._metrics.error_types[type(e).__name__] = \
                    self._metrics.error_types.get(type(e).__name__, 0) + 1
                
                if retry_count >= max_retries:
                    self.logger.error(f"Max retries exceeded: {e}")
                    raise
                
                retry_count += 1
                wait_time = min(2 ** retry_count, 30)  # Exponential backoff
                self.logger.warning(f"Stream error, retrying in {wait_time}s: {e}")
                await asyncio.sleep(wait_time)
    
    async def _read_source(self, source: Any) -> AsyncIterator[bytes]:
        """Read from various source types"""
        if hasattr(source, '__aiter__'):
            # Async iterator
            async for chunk in source:
                if isinstance(chunk, str):
                    chunk = chunk.encode('utf-8')
                yield chunk[:self._current_chunk_size]
                
        elif hasattr(source, 'read'):
            # File-like object
            while True:
                if asyncio.iscoroutinefunction(source.read):
                    chunk = await source.read(self._current_chunk_size)
                else:
                    loop = asyncio.get_event_loop()
                    chunk = await loop.run_in_executor(
                        None, source.read, self._current_chunk_size
                    )
                
                if not chunk:
                    break
                
                if isinstance(chunk, str):
                    chunk = chunk.encode('utf-8')
                yield chunk
                
        else:
            # Convert to bytes and chunk
            data = source.encode('utf-8') if isinstance(source, str) else source
            for i in range(0, len(data), self._current_chunk_size):
                yield data[i:i + self._current_chunk_size]
    
    async def _adjust_chunk_size(self):
        """Dynamically adjust chunk size based on throughput"""
        now = time.time()
        if now - self._last_adjustment_time < 1.0:  # Adjust at most once per second
            return
        
        self._last_adjustment_time = now
        
        # Calculate current throughput
        throughput = self._metrics.throughput
        
        # Adjust based on throughput
        if throughput > 10 * 1024 * 1024:  # > 10 MB/s
            # Increase chunk size for better performance
            self._current_chunk_size = min(
                int(self._current_chunk_size * 1.5),
                self.max_chunk_size
            )
        elif throughput < 1 * 1024 * 1024:  # < 1 MB/s
            # Decrease chunk size for better responsiveness
            self._current_chunk_size = max(
                int(self._current_chunk_size * 0.75),
                self.min_chunk_size
            )
    
    async def write_stream(self, data: AsyncIterator[bytes], destination: Any) -> None:
        """Not implemented for reader"""
        raise NotImplementedError("Use StreamWriter for writing")


class ParallelStreamProcessor:
    """Process stream data in parallel with order preservation"""
    
    def __init__(self, 
                 processor: Callable[[bytes], Any],
                 max_workers: int = 4,
                 preserve_order: bool = True):
        self.processor = processor
        self.max_workers = max_workers
        self.preserve_order = preserve_order
        self.logger = logging.getLogger(f"{__name__}.ParallelStreamProcessor")
    
    async def process_stream(self, 
                           stream: AsyncIterator[bytes]) -> AsyncIterator[Any]:
        """Process stream with parallel workers"""
        if self.preserve_order:
            async for result in self._process_ordered(stream):
                yield result
        else:
            async for result in self._process_unordered(stream):
                yield result
    
    async def _process_ordered(self, 
                             stream: AsyncIterator[bytes]) -> AsyncIterator[Any]:
        """Process maintaining order"""
        pending = {}
        next_index = 0
        current_index = 0
        
        async def worker(chunk: bytes, index: int):
            try:
                if asyncio.iscoroutinefunction(self.processor):
                    result = await self.processor(chunk)
                else:
                    loop = asyncio.get_event_loop()
                    result = await loop.run_in_executor(None, self.processor, chunk)
                return index, result
            except Exception as e:
                return index, ('error', e)
        
        # Create worker pool
        workers = []
        
        async for chunk in stream:
            # Start processing
            task = asyncio.create_task(worker(chunk, current_index))
            workers.append(task)
            current_index += 1
            
            # Maintain worker pool size
            if len(workers) >= self.max_workers:
                # Wait for any worker to complete
                done, workers = await asyncio.wait(
                    workers, return_when=asyncio.FIRST_COMPLETED
                )
                
                # Process completed results
                for task in done:
                    idx, result = await task
                    pending[idx] = result
                
                # Yield results in order
                while next_index in pending:
                    result = pending.pop(next_index)
                    if isinstance(result, tuple) and result[0] == 'error':
                        raise result[1]
                    yield result
                    next_index += 1
                
                workers = list(workers)
        
        # Process remaining workers
        for task in asyncio.as_completed(workers):
            idx, result = await task
            pending[idx] = result
        
        # Yield remaining results in order
        while next_index in pending:
            result = pending.pop(next_index)
            if isinstance(result, tuple) and result[0] == 'error':
                raise result[1]
            yield result
            next_index += 1
    
    async def _process_unordered(self, 
                               stream: AsyncIterator[bytes]) -> AsyncIterator[Any]:
        """Process without preserving order (faster)"""
        async def worker(queue: asyncio.Queue, results: asyncio.Queue):
            while True:
                chunk = await queue.get()
                if chunk is None:  # Sentinel
                    break
                
                try:
                    if asyncio.iscoroutinefunction(self.processor):
                        result = await self.processor(chunk)
                    else:
                        loop = asyncio.get_event_loop()
                        result = await loop.run_in_executor(
                            None, self.processor, chunk
                        )
                    await results.put(result)
                except Exception as e:
                    await results.put(('error', e))
        
        # Create queues
        work_queue = asyncio.Queue(maxsize=self.max_workers * 2)
        result_queue = asyncio.Queue()
        
        # Start workers
        workers = [
            asyncio.create_task(worker(work_queue, result_queue))
            for _ in range(self.max_workers)
        ]
        
        # Feed work
        async def feeder():
            async for chunk in stream:
                await work_queue.put(chunk)
            
            # Send sentinels
            for _ in range(self.max_workers):
                await work_queue.put(None)
        
        feeder_task = asyncio.create_task(feeder())
        
        # Yield results
        items_processed = 0
        while True:
            try:
                result = await asyncio.wait_for(result_queue.get(), timeout=1.0)
                if isinstance(result, tuple) and result[0] == 'error':
                    raise result[1]
                yield result
                items_processed += 1
            except asyncio.TimeoutError:
                # Check if we're done
                if feeder_task.done() and all(w.done() for w in workers):
                    break
        
        # Cleanup
        await asyncio.gather(*workers, return_exceptions=True)


class StreamTransformer(ABC):
    """Abstract base for stream transformations"""
    
    @abstractmethod
    async def transform(self, chunk: bytes) -> bytes:
        """Transform a chunk of data"""
        pass
    
    async def __call__(self, stream: AsyncIterator[bytes]) -> AsyncIterator[bytes]:
        """Apply transformation to stream"""
        async for chunk in stream:
            transformed = await self.transform(chunk)
            if transformed:  # Skip empty chunks
                yield transformed


class CompressionTransformer(StreamTransformer):
    """Compress stream data"""
    
    def __init__(self, compression: str = 'gzip'):
        self.compression = compression
        self._compressor = None
        self._setup_compressor()
    
    def _setup_compressor(self):
        """Setup compression handler"""
        import zlib
        if self.compression == 'gzip':
            self._compressor = zlib.compressobj(
                level=6, 
                wbits=zlib.MAX_WBITS | 16  # gzip format
            )
        elif self.compression == 'deflate':
            self._compressor = zlib.compressobj(level=6)
    
    async def transform(self, chunk: bytes) -> bytes:
        """Compress chunk"""
        if self._compressor:
            return self._compressor.compress(chunk)
        return chunk
    
    async def finalize(self) -> bytes:
        """Get final compressed data"""
        if self._compressor:
            return self._compressor.flush()
        return b''


class EncryptionTransformer(StreamTransformer):
    """Encrypt stream data"""
    
    def __init__(self, key: bytes):
        try:
            from cryptography.fernet import Fernet
            self.cipher = Fernet(key)
        except ImportError:
            self.cipher = None
            logging.warning("Cryptography not available for encryption")
    
    async def transform(self, chunk: bytes) -> bytes:
        """Encrypt chunk"""
        if self.cipher and chunk:
            # Fernet requires padding for small chunks
            return self.cipher.encrypt(chunk)
        return chunk


class StreamPipeline:
    """Pipeline for chaining stream transformations"""
    
    def __init__(self):
        self.transformers: List[StreamTransformer] = []
        self.metrics = EnhancedStreamMetrics()
    
    def add_transformer(self, transformer: StreamTransformer) -> 'StreamPipeline':
        """Add transformer to pipeline"""
        self.transformers.append(transformer)
        return self
    
    async def process(self, 
                     stream: AsyncIterator[bytes]) -> AsyncIterator[bytes]:
        """Process stream through pipeline"""
        current_stream = stream
        
        # Apply each transformer
        for transformer in self.transformers:
            current_stream = transformer(current_stream)
        
        # Yield final results with metrics
        async for chunk in current_stream:
            self.metrics.chunks_processed += 1
            self.metrics.bytes_processed += len(chunk)
            yield chunk


class ReliableBufferedStream(BufferedStream):
    """Enhanced buffered stream with persistence and recovery"""
    
    def __init__(self, 
                 max_buffer_size: int = 100,
                 persist_threshold: int = 50,
                 persist_path: Optional[str] = None):
        super().__init__(max_buffer_size)
        self.persist_threshold = persist_threshold
        self.persist_path = persist_path
        self._persisted_items = 0
    
    async def write(self, data: Any) -> None:
        """Write with optional persistence"""
        await super().write(data)
        
        # Check if we should persist
        if self.size >= self.persist_threshold and self.persist_path:
            await self._persist_buffer()
    
    async def _persist_buffer(self):
        """Persist buffer to disk"""
        if not self.persist_path:
            return
        
        try:
            import pickle
            items = []
            
            # Drain some items to persist
            persist_count = self.size - self.persist_threshold + 10
            for _ in range(min(persist_count, self.size)):
                try:
                    item = self._queue.get_nowait()
                    items.append(item)
                except asyncio.QueueEmpty:
                    break
            
            if items:
                # Persist to disk
                persist_file = f"{self.persist_path}.{self._persisted_items}"
                with open(persist_file, 'wb') as f:
                    pickle.dump(items, f)
                self._persisted_items += 1
                
                self.logger.info(f"Persisted {len(items)} items to {persist_file}")
                
        except Exception as e:
            self.logger.error(f"Failed to persist buffer: {e}")
            # Put items back in queue
            for item in items:
                await self._queue.put(item)
    
    async def recover(self) -> int:
        """Recover persisted items"""
        if not self.persist_path:
            return 0
        
        recovered = 0
        import glob
        import pickle
        
        # Find persisted files
        pattern = f"{self.persist_path}.*"
        files = sorted(glob.glob(pattern))
        
        for file in files:
            try:
                with open(file, 'rb') as f:
                    items = pickle.load(f)
                
                # Re-queue items
                for item in items:
                    await self.write(item)
                    recovered += 1
                
                # Remove recovered file
                import os
                os.remove(file)
                
            except Exception as e:
                self.logger.error(f"Failed to recover from {file}: {e}")
        
        self.logger.info(f"Recovered {recovered} items from persistence")
        return recovered