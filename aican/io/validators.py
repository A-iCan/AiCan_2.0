"""
Validators for AI/O System

Implements input and output validation with security checks and schema validation.
"""

import re
import json
from typing import Any, Dict, List, Optional, Union, Callable, Pattern
from pathlib import Path
import hashlib

# Import core components
from .core import IOContext, IOType, ValidationResult as IOValidationResult, AIOInterface
from ..validation.input_validation import (
    ValidationResult, SecurityLevel, ValidationRule,
    ValidationReport, sanitize_filename
)


class InputValidator(AIOInterface):
    """Comprehensive input validation with security focus"""
    
    def __init__(self, security_level: SecurityLevel = SecurityLevel.MEDIUM):
        super().__init__("InputValidator")
        self.security_level = security_level
        self.rules: Dict[IOType, List[ValidationRule]] = {}
        self._setup_default_rules()
        
    def _setup_default_rules(self):
        """Setup default validation rules for each type"""
        # Text rules
        self.rules[IOType.TEXT] = [
            ValidationRule(
                name="no_null_bytes",
                pattern=re.compile(r'[\x00]'),
                security_level=SecurityLevel.HIGH
            ),
            ValidationRule(
                name="no_control_chars",
                pattern=re.compile(r'[\x01-\x08\x0B-\x0C\x0E-\x1F\x7F]'),
                security_level=SecurityLevel.STRICT
            )
        ]
        
        # JSON rules
        self.rules[IOType.JSON] = [
            ValidationRule(
                name="valid_json",
                custom_validator=self._validate_json_structure,
                security_level=SecurityLevel.LOW
            ),
            ValidationRule(
                name="no_circular_refs",
                custom_validator=self._check_circular_refs,
                security_level=SecurityLevel.MEDIUM
            )
        ]
        
        # Binary rules
        self.rules[IOType.BINARY] = [
            ValidationRule(
                name="no_executables",
                custom_validator=self._check_executable_signatures,
                security_level=SecurityLevel.HIGH
            ),
            ValidationRule(
                name="size_limit",
                custom_validator=self._check_size_limit,
                security_level=SecurityLevel.MEDIUM
            )
        ]
        
        # Code rules
        self.rules[IOType.CODE] = [
            ValidationRule(
                name="no_eval_exec",
                pattern=re.compile(r'\b(eval|exec|compile|__import__)\s*\('),
                security_level=SecurityLevel.HIGH
            ),
            ValidationRule(
                name="no_shell_injection",
                pattern=re.compile(r'(os\.system|subprocess\.|shell=True)'),
                security_level=SecurityLevel.STRICT
            )
        ]
    
    async def validate(self, data: Any, context: IOContext) -> ValidationReport:
        """Validate input data against rules"""
        report = ValidationReport(
            result=ValidationResult.VALID,
            violations=[],
            sanitized_data=data,
            metadata={}
        )
        
        # Get rules for this IO type
        type_rules = self.rules.get(context.metadata.io_type, [])
        
        for rule in type_rules:
            # Check security level
            if rule.security_level.value > self.security_level.value:
                continue
                
            # Apply rule
            if rule.pattern:
                if isinstance(data, str) and rule.pattern.search(data):
                    report.violations.append(f"Failed rule: {rule.name}")
                    report.result = ValidationResult.INVALID
                    
            if rule.custom_validator:
                result = await rule.custom_validator(data, context)
                if not result:
                    report.violations.append(f"Failed rule: {rule.name}")
                    report.result = ValidationResult.INVALID
        
        # Check for required Tu approval
        if context.require_tu_approval() and not context.tu_approved:
            report.violations.append("Tu Agent approval required")
            report.result = ValidationResult.BLOCKED
        
        return report
    
    async def _validate_json_structure(self, data: Any, context: IOContext) -> bool:
        """Validate JSON structure"""
        if isinstance(data, str):
            try:
                json.loads(data)
                return True
            except json.JSONDecodeError:
                return False
        return isinstance(data, (dict, list))
    
    async def _check_circular_refs(self, data: Any, context: IOContext) -> bool:
        """Check for circular references in JSON"""
        seen = set()
        
        def check_refs(obj, path=""):
            obj_id = id(obj)
            if obj_id in seen:
                return False
            seen.add(obj_id)
            
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if not check_refs(value, f"{path}.{key}"):
                        return False
            elif isinstance(obj, list):
                for i, value in enumerate(obj):
                    if not check_refs(value, f"{path}[{i}]"):
                        return False
            
            seen.remove(obj_id)
            return True
        
        return check_refs(data)
    
    async def _check_executable_signatures(self, data: Any, context: IOContext) -> bool:
        """Check for executable file signatures"""
        if not isinstance(data, bytes):
            return True
            
        # Common executable signatures
        signatures = [
            b'MZ',  # PE/COFF
            b'\x7fELF',  # ELF
            b'\xca\xfe\xba\xbe',  # Mach-O
            b'\xfe\xed\xfa\xce',  # Mach-O
            b'#!/',  # Shebang
        ]
        
        for sig in signatures:
            if data.startswith(sig):
                return False
        
        return True
    
    async def _check_size_limit(self, data: Any, context: IOContext) -> bool:
        """Check data size limits"""
        max_size = context.metadata.custom_attributes.get('max_size', 100 * 1024 * 1024)
        
        if isinstance(data, (str, bytes)):
            return len(data) <= max_size
        elif isinstance(data, dict):
            # Estimate JSON size
            return len(json.dumps(data)) <= max_size
        
        return True
    
    async def process(self, data: Any, context: IOContext) -> IOValidationResult:
        """Process validation"""
        report = await self.validate(data, context)
        return IOValidationResult(
            success=report.result == ValidationResult.VALID,
            data=report.sanitized_data,
            validation_result=report.result
        )
    
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data (validation doesn't transform)"""
        return data


class OutputValidator:
    """Output validation to ensure safe data transmission"""
    
    def __init__(self, filter_sensitive: bool = True):
        self.filter_sensitive = filter_sensitive
        self.sensitive_patterns = [
            re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),  # Email
            re.compile(r'\b(?:\d{4}[\s-]?){3}\d{4}\b'),  # Credit card
            re.compile(r'\b\d{3}-\d{2}-\d{4}\b'),  # SSN
            re.compile(r'(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*["\']?([^"\'\\s]+)'),  # Secrets
        ]
    
    async def validate(self, data: Any, context: IOContext) -> ValidationReport:
        """Validate output data"""
        report = ValidationReport(
            result=ValidationResult.VALID,
            violations=[],
            sanitized_data=data,
            metadata={}
        )
        
        if self.filter_sensitive:
            data = await self._filter_sensitive_data(data, report)
            report.sanitized_data = data
            if report.violations:
                report.result = ValidationResult.SANITIZED
        
        return report
    
    async def _filter_sensitive_data(self, data: Any, report: ValidationReport) -> Any:
        """Filter sensitive data from output"""
        if isinstance(data, str):
            for pattern in self.sensitive_patterns:
                if pattern.search(data):
                    report.violations.append(f"Sensitive data pattern detected")
                    data = pattern.sub('[REDACTED]', data)
        
        elif isinstance(data, dict):
            filtered = {}
            for key, value in data.items():
                # Check key names
                if any(s in key.lower() for s in ['password', 'secret', 'token', 'key']):
                    filtered[key] = '[REDACTED]'
                    report.violations.append(f"Sensitive field: {key}")
                else:
                    filtered[key] = await self._filter_sensitive_data(value, report)
            return filtered
        
        elif isinstance(data, list):
            return [await self._filter_sensitive_data(item, report) for item in data]
        
        return data


class SchemaValidator:
    """JSON Schema validation for structured data"""
    
    def __init__(self, schema: Dict[str, Any]):
        self.schema = schema
        
    async def validate(self, data: Any, context: IOContext) -> bool:
        """Validate data against schema"""
        # Simplified schema validation
        # In production, use jsonschema library
        
        if not isinstance(data, dict):
            return False
        
        # Check required fields
        required = self.schema.get('required', [])
        for field in required:
            if field not in data:
                return False
        
        # Check field types
        properties = self.schema.get('properties', {})
        for field, value in data.items():
            if field in properties:
                expected_type = properties[field].get('type')
                if not self._check_type(value, expected_type):
                    return False
        
        return True
    
    def _check_type(self, value: Any, expected: str) -> bool:
        """Check if value matches expected type"""
        type_map = {
            'string': str,
            'number': (int, float),
            'integer': int,
            'boolean': bool,
            'array': list,
            'object': dict
        }
        
        expected_types = type_map.get(expected)
        if expected_types:
            return isinstance(value, expected_types)
        
        return True


class SecurityValidator:
    """Advanced security validation for AI/O operations"""
    
    def __init__(self):
        self.threat_patterns = {
            'sql_injection': re.compile(
                r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER)\b.*\b(FROM|INTO|WHERE)\b)",
                re.IGNORECASE
            ),
            'xss': re.compile(
                r"(<script[^>]*>.*?</script>|javascript:|on\w+\s*=)",
                re.IGNORECASE
            ),
            'path_traversal': re.compile(
                r"(\.\./|\.\.\\|%2e%2e|%252e%252e)"
            ),
            'command_injection': re.compile(
                r"([;&|`$]|\$\(|\||&&)"
            )
        }
    
    async def validate(self, data: Any, context: IOContext) -> ValidationReport:
        """Perform security validation"""
        report = ValidationReport(
            result=ValidationResult.VALID,
            violations=[],
            sanitized_data=data,
            metadata={}
        )
        
        # Convert to string for pattern matching
        data_str = str(data) if not isinstance(data, str) else data
        
        # Check threat patterns
        for threat_name, pattern in self.threat_patterns.items():
            if pattern.search(data_str):
                report.violations.append(f"Potential {threat_name} detected")
                report.result = ValidationResult.BLOCKED
        
        # Check file paths
        if context.metadata.io_type in [IOType.CODE, IOType.TEXT]:
            if await self._check_path_security(data_str):
                report.violations.append("Unsafe path detected")
                report.result = ValidationResult.BLOCKED
        
        # Calculate risk score
        risk_score = len(report.violations) * 20
        report.metadata['risk_score'] = min(risk_score, 100)
        
        return report
    
    async def _check_path_security(self, data: str) -> bool:
        """Check for path security issues"""
        # Look for absolute paths or path traversal
        unsafe_patterns = [
            r'^/',  # Absolute paths
            r'^[A-Za-z]:',  # Windows absolute paths
            r'\.\.',  # Parent directory
            r'~/',  # Home directory
        ]
        
        for pattern in unsafe_patterns:
            if re.search(pattern, data):
                return True
        
        return False