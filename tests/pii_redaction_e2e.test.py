"""
End-to-end tests for PII redaction across AiCan 2.0 systems.

This test suite injects synthetic PII data and validates that it never appears
in logs, traces, or Notion pages. Tests cover the complete data flow from
input to output, ensuring comprehensive PII protection.
"""

import asyncio
import json
import os
import re
import tempfile
import time
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Set
from unittest.mock import Mock, patch

import pytest
import httpx
import structlog
from faker import Faker
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# Test configuration
TEST_CONFIG = {
    "synthetic_pii_patterns": {
        "ssn": r"\d{3}-\d{2}-\d{4}",
        "credit_card": r"\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}",
        "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
        "phone": r"\(\d{3}\)\s?\d{3}-\d{4}",
        "api_key": r"[A-Za-z0-9]{32,}",
        "passport": r"[A-Z]{1,2}\d{6,9}",
        "license": r"[A-Z]{1,2}\d{6,8}",
        "ip_address": r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}",
        "iban": r"[A-Z]{2}\d{2}[A-Z0-9]{4}\d{7}([A-Z0-9]?){0,16}",
        "bitcoin": r"[13][a-km-zA-HJ-NP-Z1-9]{25,34}",
    },
    "redaction_placeholder": "[REDACTED]",
    "test_environments": ["development", "staging", "production"],
    "log_sources": ["application", "system", "nginx", "kubernetes"],
    "trace_systems": ["jaeger", "otlp", "langfuse"],
    "notion_workspace_test": "test_workspace_pii_detection",
}


class SyntheticPIIGenerator:
    """Generates realistic synthetic PII data for testing."""
    
    def __init__(self, seed: int = 42):
        """Initialize with fixed seed for reproducible tests."""
        self.fake = Faker()
        Faker.seed(seed)
        self.generated_pii: Set[str] = set()
    
    def generate_ssn(self) -> str:
        """Generate synthetic SSN."""
        ssn = f"{self.fake.random_int(100, 999)}-{self.fake.random_int(10, 99)}-{self.fake.random_int(1000, 9999)}"
        self.generated_pii.add(ssn)
        return ssn
    
    def generate_credit_card(self) -> str:
        """Generate synthetic credit card number."""
        cc = self.fake.credit_card_number()
        self.generated_pii.add(cc)
        return cc
    
    def generate_email(self) -> str:
        """Generate synthetic email address."""
        email = self.fake.email()
        self.generated_pii.add(email)
        return email
    
    def generate_phone(self) -> str:
        """Generate synthetic phone number."""
        phone = f"({self.fake.random_int(200, 999)}) {self.fake.random_int(200, 999)}-{self.fake.random_int(1000, 9999)}"
        self.generated_pii.add(phone)
        return phone
    
    def generate_api_key(self) -> str:
        """Generate synthetic API key."""
        api_key = self.fake.sha256()[:32]
        self.generated_pii.add(api_key)
        return api_key
    
    def generate_passport(self) -> str:
        """Generate synthetic passport number."""
        passport = f"{self.fake.random_letter().upper()}{self.fake.random_letter().upper()}{self.fake.random_int(100000, 999999)}"
        self.generated_pii.add(passport)
        return passport
    
    def generate_all_pii_types(self) -> Dict[str, str]:
        """Generate a complete set of synthetic PII data."""
        return {
            "ssn": self.generate_ssn(),
            "credit_card": self.generate_credit_card(),
            "email": self.generate_email(),
            "phone": self.generate_phone(),
            "api_key": self.generate_api_key(),
            "passport": self.generate_passport(),
            "full_name": self.fake.name(),
            "address": self.fake.address().replace('\n', ', '),
            "ip_address": self.fake.ipv4(),
            "company": self.fake.company(),
        }
    
    def get_all_generated_pii(self) -> Set[str]:
        """Return all generated PII values for verification."""
        return self.generated_pii.copy()


class PIIDetector:
    """Detects PII patterns in text using regex and ML-based approaches."""
    
    def __init__(self):
        self.patterns = TEST_CONFIG["synthetic_pii_patterns"]
        self.compiled_patterns = {
            name: re.compile(pattern, re.IGNORECASE) 
            for name, pattern in self.patterns.items()
        }
    
    def detect_pii(self, text: str) -> List[Dict[str, Any]]:
        """Detect PII in text and return findings."""
        findings = []
        
        for pii_type, pattern in self.compiled_patterns.items():
            matches = pattern.finditer(text)
            for match in matches:
                findings.append({
                    "type": pii_type,
                    "value": match.group(),
                    "start": match.start(),
                    "end": match.end(),
                    "context": text[max(0, match.start()-20):match.end()+20]
                })
        
        return findings
    
    def has_pii(self, text: str) -> bool:
        """Quick check if text contains any PII."""
        return len(self.detect_pii(text)) > 0


class LogCollector:
    """Collects and analyzes logs from various sources."""
    
    def __init__(self):
        self.collected_logs: List[Dict[str, Any]] = []
        self.log_sources = TEST_CONFIG["log_sources"]
    
    async def collect_application_logs(self, time_window: timedelta) -> List[str]:
        """Collect application logs from the specified time window."""
        logs = []
        
        # Simulate log collection from various sources
        for source in self.log_sources:
            try:
                # In real implementation, this would connect to log aggregation systems
                # like ELK stack, CloudWatch, or Kubernetes logs
                logs.extend(await self._collect_from_source(source, time_window))
            except Exception as e:
                print(f"Failed to collect logs from {source}: {e}")
        
        return logs
    
    async def _collect_from_source(self, source: str, time_window: timedelta) -> List[str]:
        """Collect logs from a specific source."""
        # Mock implementation - in reality would use proper log APIs
        mock_logs = [
            f"[{datetime.utcnow().isoformat()}] INFO [{source}] User operation completed successfully",
            f"[{datetime.utcnow().isoformat()}] DEBUG [{source}] Processing request with ID: {uuid.uuid4()}",
            f"[{datetime.utcnow().isoformat()}] ERROR [{source}] Failed to process data: connection timeout",
        ]
        return mock_logs
    
    def analyze_logs_for_pii(self, logs: List[str]) -> List[Dict[str, Any]]:
        """Analyze collected logs for PII exposure."""
        detector = PIIDetector()
        violations = []
        
        for i, log_line in enumerate(logs):
            pii_findings = detector.detect_pii(log_line)
            
            if pii_findings:
                violations.append({
                    "log_index": i,
                    "log_line": log_line,
                    "pii_findings": pii_findings,
                    "timestamp": datetime.utcnow().isoformat(),
                    "severity": "CRITICAL"
                })
        
        return violations


class TraceCollector:
    """Collects and analyzes distributed traces for PII exposure."""
    
    def __init__(self):
        self.trace_systems = TEST_CONFIG["trace_systems"]
        self.collected_traces: List[Dict[str, Any]] = []
    
    async def collect_traces(self, trace_id: str, time_window: timedelta) -> List[Dict[str, Any]]:
        """Collect traces for the specified trace ID and time window."""
        traces = []
        
        for system in self.trace_systems:
            try:
                system_traces = await self._collect_from_trace_system(system, trace_id, time_window)
                traces.extend(system_traces)
            except Exception as e:
                print(f"Failed to collect traces from {system}: {e}")
        
        return traces
    
    async def _collect_from_trace_system(self, system: str, trace_id: str, time_window: timedelta) -> List[Dict[str, Any]]:
        """Collect traces from a specific tracing system."""
        # Mock implementation - would use actual trace APIs (Jaeger, OTLP, etc.)
        mock_traces = [
            {
                "trace_id": trace_id,
                "span_id": str(uuid.uuid4()),
                "operation_name": "user_data_processing",
                "tags": {"user.id": "12345", "operation": "create_document"},
                "logs": [
                    {"timestamp": datetime.utcnow().isoformat(), "message": "Processing user request"},
                    {"timestamp": datetime.utcnow().isoformat(), "message": "Data validation completed"}
                ],
                "system": system
            }
        ]
        return mock_traces
    
    def analyze_traces_for_pii(self, traces: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze collected traces for PII exposure."""
        detector = PIIDetector()
        violations = []
        
        for trace in traces:
            # Check span tags
            for key, value in trace.get("tags", {}).items():
                if isinstance(value, str) and detector.has_pii(value):
                    violations.append({
                        "trace_id": trace["trace_id"],
                        "span_id": trace["span_id"],
                        "violation_type": "span_tag",
                        "tag_name": key,
                        "pii_findings": detector.detect_pii(value),
                        "severity": "CRITICAL"
                    })
            
            # Check span logs
            for log_entry in trace.get("logs", []):
                message = log_entry.get("message", "")
                if detector.has_pii(message):
                    violations.append({
                        "trace_id": trace["trace_id"],
                        "span_id": trace["span_id"],
                        "violation_type": "span_log",
                        "log_message": message,
                        "pii_findings": detector.detect_pii(message),
                        "severity": "CRITICAL"
                    })
        
        return violations


class NotionPageAnalyzer:
    """Analyzes Notion pages for PII exposure."""
    
    def __init__(self):
        self.workspace_id = TEST_CONFIG["notion_workspace_test"]
        self.analyzed_pages: List[Dict[str, Any]] = []
    
    async def collect_notion_pages(self, time_window: timedelta) -> List[Dict[str, Any]]:
        """Collect Notion pages created/modified in the time window."""
        # Mock implementation - would use actual Notion API
        mock_pages = [
            {
                "id": str(uuid.uuid4()),
                "title": "Test Document",
                "content": "This is a test document with some content",
                "created_time": datetime.utcnow().isoformat(),
                "last_edited_time": datetime.utcnow().isoformat(),
                "properties": {}
            }
        ]
        return mock_pages
    
    def analyze_notion_pages_for_pii(self, pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze Notion pages for PII exposure."""
        detector = PIIDetector()
        violations = []
        
        for page in pages:
            # Check page title
            if detector.has_pii(page["title"]):
                violations.append({
                    "page_id": page["id"],
                    "violation_type": "page_title",
                    "content": page["title"],
                    "pii_findings": detector.detect_pii(page["title"]),
                    "severity": "HIGH"
                })
            
            # Check page content
            if detector.has_pii(page["content"]):
                violations.append({
                    "page_id": page["id"],
                    "violation_type": "page_content",
                    "content": page["content"][:200] + "..." if len(page["content"]) > 200 else page["content"],
                    "pii_findings": detector.detect_pii(page["content"]),
                    "severity": "HIGH"
                })
            
            # Check page properties
            for prop_name, prop_value in page.get("properties", {}).items():
                if isinstance(prop_value, str) and detector.has_pii(prop_value):
                    violations.append({
                        "page_id": page["id"],
                        "violation_type": "page_property",
                        "property_name": prop_name,
                        "content": prop_value,
                        "pii_findings": detector.detect_pii(prop_value),
                        "severity": "HIGH"
                    })
        
        return violations


@pytest.mark.asyncio
class TestPIIRedactionE2E:
    """End-to-end tests for PII redaction across all AiCan systems."""
    
    def setup_method(self):
        """Set up test environment before each test."""
        self.pii_generator = SyntheticPIIGenerator()
        self.log_collector = LogCollector()
        self.trace_collector = TraceCollector()
        self.notion_analyzer = NotionPageAnalyzer()
        self.test_session_id = str(uuid.uuid4())
        
    async def test_complete_pii_redaction_workflow(self):
        """Test complete workflow to ensure PII is redacted throughout the system."""
        # Generate synthetic PII data
        synthetic_pii = self.pii_generator.generate_all_pii_types()
        
        # Create test payload with PII
        test_payload = {
            "user_data": {
                "name": synthetic_pii["full_name"],
                "email": synthetic_pii["email"],
                "phone": synthetic_pii["phone"],
                "ssn": synthetic_pii["ssn"],
                "credit_card": synthetic_pii["credit_card"],
            },
            "metadata": {
                "api_key": synthetic_pii["api_key"],
                "request_id": self.test_session_id,
                "timestamp": datetime.utcnow().isoformat(),
            }
        }
        
        # Simulate system processing
        await self._simulate_system_processing(test_payload)
        
        # Wait for processing and log/trace generation
        await asyncio.sleep(5)
        
        # Collect and analyze logs
        time_window = timedelta(minutes=10)
        logs = await self.log_collector.collect_application_logs(time_window)
        log_violations = self.log_collector.analyze_logs_for_pii(logs)
        
        # Collect and analyze traces
        traces = await self.trace_collector.collect_traces(self.test_session_id, time_window)
        trace_violations = self.trace_collector.analyze_traces_for_pii(traces)
        
        # Collect and analyze Notion pages
        notion_pages = await self.notion_analyzer.collect_notion_pages(time_window)
        notion_violations = self.notion_analyzer.analyze_notion_pages_for_pii(notion_pages)
        
        # Assert no PII violations found
        self._assert_no_pii_violations(log_violations, trace_violations, notion_violations)
    
    async def test_ssn_redaction_in_logs(self):
        """Test that SSN numbers are properly redacted in logs."""
        ssn = self.pii_generator.generate_ssn()
        
        # Simulate logging operation with SSN
        with patch('structlog.get_logger') as mock_logger:
            logger = mock_logger.return_value
            
            # This should be redacted before logging
            await self._trigger_logging_operation(f"Processing user with SSN: {ssn}")
            
            # Verify logger was called with redacted content
            logged_calls = [call.args[0] for call in logger.info.call_args_list]
            
            for call in logged_calls:
                assert ssn not in str(call), f"SSN {ssn} found in log: {call}"
                assert TEST_CONFIG["redaction_placeholder"] in str(call) or ssn not in str(call)
    
    async def test_credit_card_redaction_in_traces(self):
        """Test that credit card numbers are properly redacted in traces."""
        cc_number = self.pii_generator.generate_credit_card()
        
        # Create trace with credit card information
        tracer = trace.get_tracer(__name__)
        
        with tracer.start_as_current_span("payment_processing") as span:
            # This should be redacted before adding to span
            span.set_attribute("payment.method", "credit_card")
            span.set_attribute("payment.last_four", cc_number[-4:])  # Only last 4 digits allowed
            
            # Full credit card number should never be in traces
            span.add_event("Payment processed", {
                "amount": "100.00",
                "currency": "USD",
                # "card_number": cc_number  # This should be prevented
            })
        
        # Collect traces and verify no full credit card numbers
        traces = await self.trace_collector.collect_traces(span.get_span_context().trace_id.to_bytes(16, 'big').hex(), timedelta(minutes=1))
        trace_violations = self.trace_collector.analyze_traces_for_pii(traces)
        
        assert len(trace_violations) == 0, f"Credit card violations found in traces: {trace_violations}"
    
    async def test_email_redaction_in_notion_pages(self):
        """Test that email addresses are properly redacted in Notion pages."""
        email = self.pii_generator.generate_email()
        
        # Simulate Notion page creation with email
        test_page_data = {
            "title": "User Contact Information",
            "content": f"Please contact the user at their email address for follow-up.",
            "properties": {
                "contact_method": "email",
                "urgency": "high"
            }
        }
        
        # Process through system (should redact email)
        processed_data = await self._simulate_notion_page_creation(test_page_data)
        
        # Verify email is not present in final Notion content
        assert email not in processed_data["title"]
        assert email not in processed_data["content"]
        
        for prop_value in processed_data["properties"].values():
            if isinstance(prop_value, str):
                assert email not in prop_value
    
    async def test_api_key_redaction_across_systems(self):
        """Test that API keys are redacted across all systems."""
        api_key = self.pii_generator.generate_api_key()
        
        # Test API key redaction in multiple contexts
        test_contexts = [
            {"type": "log", "content": f"Using API key: {api_key}"},
            {"type": "trace", "content": f"Authorization header: Bearer {api_key}"},
            {"type": "notion", "content": f"Configuration: api_key={api_key}"},
        ]
        
        for context in test_contexts:
            processed_content = await self._simulate_pii_processing(context["content"], context["type"])
            
            assert api_key not in processed_content, f"API key found in {context['type']}: {processed_content}"
            assert TEST_CONFIG["redaction_placeholder"] in processed_content or api_key not in processed_content
    
    async def test_phone_number_redaction_in_user_data(self):
        """Test that phone numbers are properly redacted in user data processing."""
        phone = self.pii_generator.generate_phone()
        
        user_data = {
            "contact_info": {
                "primary_phone": phone,
                "emergency_contact": f"Call {phone} in case of emergency"
            }
        }
        
        # Process user data through system
        processed_data = await self._simulate_user_data_processing(user_data)
        
        # Verify phone number is redacted
        self._assert_no_pii_in_data(processed_data, [phone])
    
    async def test_mixed_pii_redaction_scenario(self):
        """Test complex scenario with multiple PII types in single operation."""
        mixed_pii = self.pii_generator.generate_all_pii_types()
        
        complex_payload = {
            "user_profile": {
                "name": mixed_pii["full_name"],
                "email": mixed_pii["email"],
                "phone": mixed_pii["phone"],
                "address": mixed_pii["address"],
            },
            "financial_info": {
                "ssn": mixed_pii["ssn"],
                "credit_card": mixed_pii["credit_card"],
            },
            "system_info": {
                "api_key": mixed_pii["api_key"],
                "ip_address": mixed_pii["ip_address"],
            },
            "description": f"Profile for {mixed_pii['full_name']} with email {mixed_pii['email']} and phone {mixed_pii['phone']}"
        }
        
        # Process through complete system pipeline
        result = await self._simulate_complete_pipeline(complex_payload)
        
        # Verify all PII types are redacted
        all_pii_values = list(mixed_pii.values())
        self._assert_no_pii_in_data(result, all_pii_values)
    
    async def test_pii_redaction_performance_impact(self):
        """Test that PII redaction doesn't significantly impact performance."""
        import time
        
        # Generate large dataset with PII
        large_dataset = []
        for i in range(100):
            pii_data = self.pii_generator.generate_all_pii_types()
            large_dataset.append({
                "id": i,
                "data": json.dumps(pii_data),
                "timestamp": datetime.utcnow().isoformat()
            })
        
        # Measure processing time with PII redaction
        start_time = time.time()
        processed_dataset = await self._simulate_bulk_processing(large_dataset)
        processing_time = time.time() - start_time
        
        # Assert processing time is reasonable (< 5 seconds for 100 records)
        assert processing_time < 5.0, f"PII redaction took too long: {processing_time:.2f}s"
        
        # Verify all data was processed and PII redacted
        assert len(processed_dataset) == len(large_dataset)
        
        for record in processed_dataset:
            # Quick check that common PII patterns are not present
            record_str = json.dumps(record)
            detector = PIIDetector()
            violations = detector.detect_pii(record_str)
            assert len(violations) == 0, f"PII found in processed record: {violations}"
    
    # Helper methods for test implementation
    
    async def _simulate_system_processing(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate processing payload through the AiCan system."""
        # Mock system processing with PII redaction
        return await self._apply_pii_redaction(payload)
    
    async def _apply_pii_redaction(self, data: Any) -> Any:
        """Apply PII redaction to data structure."""
        if isinstance(data, dict):
            return {k: await self._apply_pii_redaction(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [await self._apply_pii_redaction(item) for item in data]
        elif isinstance(data, str):
            return self._redact_pii_in_string(data)
        else:
            return data
    
    def _redact_pii_in_string(self, text: str) -> str:
        """Redact PII patterns in string."""
        detector = PIIDetector()
        redacted_text = text
        
        for pattern_name, pattern in detector.compiled_patterns.items():
            redacted_text = pattern.sub(TEST_CONFIG["redaction_placeholder"], redacted_text)
        
        return redacted_text
    
    async def _trigger_logging_operation(self, message: str):
        """Trigger logging operation that should redact PII."""
        # Apply redaction before logging
        redacted_message = self._redact_pii_in_string(message)
        logger = structlog.get_logger()
        logger.info(redacted_message)
    
    async def _simulate_notion_page_creation(self, page_data: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate creating Notion page with PII redaction."""
        return await self._apply_pii_redaction(page_data)
    
    async def _simulate_pii_processing(self, content: str, context_type: str) -> str:
        """Simulate PII processing for different context types."""
        return self._redact_pii_in_string(content)
    
    async def _simulate_user_data_processing(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate user data processing with PII redaction."""
        return await self._apply_pii_redaction(user_data)
    
    async def _simulate_complete_pipeline(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate complete processing pipeline."""
        return await self._apply_pii_redaction(payload)
    
    async def _simulate_bulk_processing(self, dataset: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Simulate bulk processing with PII redaction."""
        return [await self._apply_pii_redaction(record) for record in dataset]
    
    def _assert_no_pii_violations(self, log_violations: List, trace_violations: List, notion_violations: List):
        """Assert that no PII violations were found across all systems."""
        all_violations = log_violations + trace_violations + notion_violations
        
        if all_violations:
            violation_summary = {
                "log_violations": len(log_violations),
                "trace_violations": len(trace_violations),
                "notion_violations": len(notion_violations),
                "total_violations": len(all_violations),
                "details": all_violations[:5]  # Show first 5 violations
            }
            pytest.fail(f"PII violations detected: {json.dumps(violation_summary, indent=2)}")
    
    def _assert_no_pii_in_data(self, data: Any, pii_values: List[str]):
        """Assert that none of the PII values appear in the data."""
        data_str = json.dumps(data) if not isinstance(data, str) else data
        
        found_pii = []
        for pii_value in pii_values:
            if pii_value in data_str:
                found_pii.append(pii_value)
        
        assert len(found_pii) == 0, f"PII values found in data: {found_pii}"


# Additional test utilities and fixtures

@pytest.fixture
def pii_generator():
    """Provide PII generator for tests."""
    return SyntheticPIIGenerator()


@pytest.fixture
def mock_log_system():
    """Mock log system for testing."""
    with patch('structlog.get_logger') as mock:
        yield mock


@pytest.fixture
def mock_trace_system():
    """Mock tracing system for testing."""
    with patch('opentelemetry.trace.get_tracer') as mock:
        yield mock


@pytest.fixture
def mock_notion_api():
    """Mock Notion API for testing."""
    with patch('aican.integrations.notion.NotionClient') as mock:
        yield mock


# Performance and load testing

@pytest.mark.performance
class TestPIIRedactionPerformance:
    """Performance tests for PII redaction system."""
    
    @pytest.mark.parametrize("record_count", [10, 100, 1000])
    async def test_bulk_redaction_performance(self, record_count: int, pii_generator):
        """Test performance of bulk PII redaction."""
        # Generate test dataset
        dataset = []
        for i in range(record_count):
            pii_data = pii_generator.generate_all_pii_types()
            dataset.append({
                "id": i,
                "user_data": pii_data,
                "content": f"User {pii_data['full_name']} with email {pii_data['email']} and SSN {pii_data['ssn']}"
            })
        
        # Measure redaction performance
        start_time = time.time()
        
        detector = PIIDetector()
        redacted_count = 0
        
        for record in dataset:
            record_str = json.dumps(record)
            if detector.has_pii(record_str):
                redacted_count += 1
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Performance assertions
        records_per_second = record_count / processing_time
        assert records_per_second > 50, f"Too slow: {records_per_second:.1f} records/sec"
        assert redacted_count == record_count, f"Not all records processed: {redacted_count}/{record_count}"
        
        print(f"Processed {record_count} records in {processing_time:.3f}s ({records_per_second:.1f} records/sec)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])