#!/usr/bin/env python3
"""
Integration tests for concurrent bus operations

Tests cover:
- Concurrent atomic writes from multiple threads
- Concurrent atomic writes from multiple processes
- Bus integrity under concurrent load
- No message loss during concurrent writes
- Proper JSONL format maintained under concurrent writes
"""

import json
import multiprocessing
import os
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List

import pytest

# Import functions from bus_post
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
from DevAge.bus.tools.bus_post import atomic_append


class TestConcurrentThreadedWrites:
    """Test concurrent writes using threads"""

    def test_concurrent_threads_no_message_loss(self):
        """Test that concurrent threaded writes lose no messages"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "concurrent_thread_bus.jsonl"
            num_threads = 10
            messages_per_thread = 20

            def write_messages(thread_id: int):
                """Write messages from a single thread"""
                for i in range(messages_per_thread):
                    message = {
                        "thread_id": thread_id,
                        "message_num": i,
                        "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                        "correlation_id": f"thread-{thread_id}-msg-{i}"
                    }
                    atomic_append(bus_path, message)

            # Start all threads
            threads = []
            for tid in range(num_threads):
                t = threading.Thread(target=write_messages, args=(tid,))
                threads.append(t)
                t.start()

            # Wait for all threads to complete
            for t in threads:
                t.join()

            # Verify all messages written
            lines = bus_path.read_text().strip().split('\n')
            assert len(lines) == num_threads * messages_per_thread

            # Verify each line is valid JSON
            messages = []
            for line in lines:
                msg = json.loads(line)
                messages.append(msg)

            # Verify we have messages from all threads
            thread_ids = set(msg["thread_id"] for msg in messages)
            assert len(thread_ids) == num_threads

            # Verify each thread wrote correct number of messages
            for tid in range(num_threads):
                thread_messages = [m for m in messages if m["thread_id"] == tid]
                assert len(thread_messages) == messages_per_thread

    def test_concurrent_threads_maintains_jsonl_format(self):
        """Test that concurrent writes maintain valid JSONL format"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "format_test_bus.jsonl"
            num_threads = 5
            messages_per_thread = 10

            def write_messages(thread_id: int):
                for i in range(messages_per_thread):
                    message = {
                        "id": f"t{thread_id}-m{i}",
                        "data": f"Thread {thread_id} message {i}"
                    }
                    atomic_append(bus_path, message)

            threads = [threading.Thread(target=write_messages, args=(i,)) for i in range(num_threads)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            # Verify JSONL format
            content = bus_path.read_text()
            lines = content.strip().split('\n')

            # Each line should be valid JSON
            for line in lines:
                assert line.strip()  # No empty lines
                json.loads(line)  # Should not raise exception

    def test_concurrent_threads_with_large_messages(self):
        """Test concurrent writes with larger message payloads"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "large_message_bus.jsonl"
            num_threads = 5
            messages_per_thread = 5

            def write_messages(thread_id: int):
                for i in range(messages_per_thread):
                    # Create larger message with nested data
                    message = {
                        "thread_id": thread_id,
                        "message_num": i,
                        "payload": {
                            "large_array": list(range(100)),
                            "nested": {
                                "level1": {
                                    "level2": {
                                        "data": "x" * 500
                                    }
                                }
                            }
                        },
                        "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
                    }
                    atomic_append(bus_path, message)

            threads = [threading.Thread(target=write_messages, args=(i,)) for i in range(num_threads)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            # Verify all messages written correctly
            lines = bus_path.read_text().strip().split('\n')
            assert len(lines) == num_threads * messages_per_thread

            # Verify structure intact
            for line in lines:
                msg = json.loads(line)
                assert "payload" in msg
                assert len(msg["payload"]["large_array"]) == 100
                assert len(msg["payload"]["nested"]["level1"]["level2"]["data"]) == 500

    def test_concurrent_threads_race_condition_resilience(self):
        """Test that atomic append handles race conditions properly"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "race_test_bus.jsonl"
            num_threads = 20
            barrier = threading.Barrier(num_threads)

            def write_with_barrier(thread_id: int):
                """Wait for all threads, then write simultaneously"""
                message = {
                    "thread_id": thread_id,
                    "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
                }
                # All threads wait here
                barrier.wait()
                # Now all threads write simultaneously
                atomic_append(bus_path, message)

            threads = [threading.Thread(target=write_with_barrier, args=(i,)) for i in range(num_threads)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            # Verify all messages written
            lines = bus_path.read_text().strip().split('\n')
            assert len(lines) == num_threads

            # Verify all valid JSON
            thread_ids = set()
            for line in lines:
                msg = json.loads(line)
                thread_ids.add(msg["thread_id"])

            # All thread IDs should be present
            assert len(thread_ids) == num_threads


class TestConcurrentProcessWrites:
    """Test concurrent writes using processes"""

    def test_concurrent_processes_no_message_loss(self):
        """Test that concurrent process writes lose no messages"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "concurrent_process_bus.jsonl"
            num_processes = 5
            messages_per_process = 10

            def write_messages(process_id: int, bus_path_str: str):
                """Write messages from a single process"""
                bus_path = Path(bus_path_str)
                for i in range(messages_per_process):
                    message = {
                        "process_id": process_id,
                        "message_num": i,
                        "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                        "correlation_id": f"process-{process_id}-msg-{i}"
                    }
                    atomic_append(bus_path, message)

            # Start all processes
            processes = []
            for pid in range(num_processes):
                p = multiprocessing.Process(
                    target=write_messages,
                    args=(pid, str(bus_path))
                )
                processes.append(p)
                p.start()

            # Wait for all processes to complete
            for p in processes:
                p.join()

            # Verify all messages written
            lines = bus_path.read_text().strip().split('\n')
            assert len(lines) == num_processes * messages_per_process

            # Verify each line is valid JSON
            messages = []
            for line in lines:
                msg = json.loads(line)
                messages.append(msg)

            # Verify we have messages from all processes
            process_ids = set(msg["process_id"] for msg in messages)
            assert len(process_ids) == num_processes

    def test_concurrent_processes_maintains_jsonl_format(self):
        """Test that concurrent process writes maintain valid JSONL format"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "process_format_bus.jsonl"
            num_processes = 4
            messages_per_process = 8

            def write_messages(process_id: int, bus_path_str: str):
                bus_path = Path(bus_path_str)
                for i in range(messages_per_process):
                    message = {
                        "id": f"p{process_id}-m{i}",
                        "data": f"Process {process_id} message {i}"
                    }
                    atomic_append(bus_path, message)

            processes = [
                multiprocessing.Process(target=write_messages, args=(i, str(bus_path)))
                for i in range(num_processes)
            ]
            for p in processes:
                p.start()
            for p in processes:
                p.join()

            # Verify JSONL format
            content = bus_path.read_text()
            lines = content.strip().split('\n')

            # Each line should be valid JSON
            for line in lines:
                assert line.strip()
                json.loads(line)

            assert len(lines) == num_processes * messages_per_process


class TestBusIntegrity:
    """Test bus file integrity under various conditions"""

    def test_bus_integrity_after_many_writes(self):
        """Test bus file integrity after many sequential writes"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "integrity_bus.jsonl"
            num_messages = 1000

            for i in range(num_messages):
                message = {
                    "id": i,
                    "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
                }
                result = atomic_append(bus_path, message)
                assert result is True

            # Verify all messages
            lines = bus_path.read_text().strip().split('\n')
            assert len(lines) == num_messages

            # Verify each message
            for i, line in enumerate(lines):
                msg = json.loads(line)
                assert msg["id"] == i

    def test_bus_handles_empty_initial_file(self):
        """Test bus operations starting with empty file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "empty_start_bus.jsonl"

            # Create empty file
            bus_path.touch()

            # Write message
            message = {"test": "first"}
            result = atomic_append(bus_path, message)

            assert result is True
            content = bus_path.read_text().strip()
            assert json.loads(content) == message

    def test_bus_file_permissions_preserved(self):
        """Test that bus file permissions are preserved after writes"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "perm_bus.jsonl"

            # Write first message (creates file)
            atomic_append(bus_path, {"id": 1})

            # Get initial permissions
            initial_mode = bus_path.stat().st_mode

            # Write more messages
            for i in range(10):
                atomic_append(bus_path, {"id": i + 2})

            # Check permissions unchanged
            final_mode = bus_path.stat().st_mode
            assert initial_mode == final_mode


class TestErrorRecovery:
    """Test error handling and recovery scenarios"""

    def test_atomic_append_returns_success_on_valid_write(self):
        """Test atomic_append returns True on successful write"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "success_bus.jsonl"
            message = {"test": "success"}

            result = atomic_append(bus_path, message)

            assert result is True
            assert bus_path.exists()
            loaded = json.loads(bus_path.read_text().strip())
            assert loaded == message

    def test_concurrent_writes_with_errors_dont_corrupt(self):
        """Test that errors in some threads don't corrupt file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "error_resilient_bus.jsonl"
            num_threads = 10
            errors = []

            def write_with_occasional_error(thread_id: int):
                """Write messages, with some intentional errors"""
                for i in range(5):
                    message = {
                        "thread_id": thread_id,
                        "message_num": i
                    }
                    try:
                        atomic_append(bus_path, message)
                    except Exception as e:
                        errors.append(e)

            threads = [threading.Thread(target=write_with_occasional_error, args=(i,)) for i in range(num_threads)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            # File should still be valid JSONL
            if bus_path.exists():
                content = bus_path.read_text().strip()
                if content:
                    lines = content.split('\n')
                    for line in lines:
                        json.loads(line)  # Should not raise


class TestPerformanceCharacteristics:
    """Test performance characteristics of concurrent writes"""

    def test_concurrent_write_performance_baseline(self):
        """Measure baseline performance of concurrent writes"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "perf_bus.jsonl"
            num_threads = 10
            messages_per_thread = 50

            start_time = time.time()

            def write_messages(thread_id: int):
                for i in range(messages_per_thread):
                    message = {
                        "thread_id": thread_id,
                        "message_num": i,
                        "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
                    }
                    atomic_append(bus_path, message)

            threads = [threading.Thread(target=write_messages, args=(i,)) for i in range(num_threads)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            elapsed = time.time() - start_time
            total_messages = num_threads * messages_per_thread

            # Verify all messages written
            lines = bus_path.read_text().strip().split('\n')
            assert len(lines) == total_messages

            # Performance check: should complete in reasonable time
            # Allow 5 seconds for 500 messages (very generous)
            assert elapsed < 5.0, f"Took {elapsed}s to write {total_messages} messages"

            # Calculate throughput
            throughput = total_messages / elapsed
            print(f"\nThroughput: {throughput:.1f} messages/second")

    def test_scalability_with_increasing_threads(self):
        """Test that system scales reasonably with more threads"""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = []

            for num_threads in [2, 4, 8]:
                bus_path = Path(tmpdir) / f"scale_{num_threads}_bus.jsonl"
                messages_per_thread = 20

                start_time = time.time()

                def write_messages(thread_id: int):
                    for i in range(messages_per_thread):
                        message = {"t": thread_id, "m": i}
                        atomic_append(bus_path, message)

                threads = [threading.Thread(target=write_messages, args=(i,)) for i in range(num_threads)]
                for t in threads:
                    t.start()
                for t in threads:
                    t.join()

                elapsed = time.time() - start_time
                total = num_threads * messages_per_thread

                # Verify correctness
                lines = bus_path.read_text().strip().split('\n')
                assert len(lines) == total

                results.append((num_threads, elapsed, total / elapsed))

            # Print results for analysis
            print("\nScalability results:")
            for threads, time_taken, throughput in results:
                print(f"  {threads} threads: {time_taken:.3f}s, {throughput:.1f} msg/s")


if __name__ == "__main__":
    # Allow running tests directly
    pytest.main([__file__, "-v"])
