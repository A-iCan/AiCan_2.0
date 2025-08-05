"""
Comprehensive Input Validation and Sanitization System
Provides security-focused validation for all agent inputs and configurations
"""

import re
import json
import html
import logging
import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Dict, List, Any, Optional, Union, Callable, Type, Pattern
import urllib.parse
from pathvalidate import sanitize_filename
import bleach

class ValidationResult(Enum):
    """Validation result types"""
    VALID = "valid"
    INVALID = "invalid"
    SANITIZED = "sanitized"
    BLOCKED = "blocked"

class SecurityLevel(Enum):
    """Security validation levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    STRICT = "strict"

@dataclass
class ValidationRule:
    """Individual validation rule"""
    name: str
    pattern: Optional[Pattern] = None
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    allowed_chars: Optional[str] = None
    blocked_chars: Optional[str] = None
    custom_validator: Optional[Callable] = None
    sanitizer: Optional[Callable] = None
    required: bool = False
    security_level: SecurityLevel = SecurityLevel.MEDIUM

@dataclass
class ValidationReport:
    """Validation result report"""
    field_name: str
    original_value: Any
    sanitized_value: Any = None
    result: ValidationResult = ValidationResult.INVALID
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    applied_sanitizations: List[str] = field(default_factory=list)

class BaseValidator(ABC):
    """Base validator interface"""
    
    @abstractmethod
    def validate(self, value: Any, rule: ValidationRule) -> ValidationReport:
        """Validate input against rule"""
        pass

class StringValidator(BaseValidator):
    """String input validator"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Common dangerous patterns
        self.dangerous_patterns = [
            r'<script[^>]*>.*?</script>',  # Script tags
            r'javascript:',               # JavaScript protocol
            r'on\w+\s*=',                # Event handlers
            r'expression\s*\(',          # CSS expressions
            r'eval\s*\(',                # JavaScript eval
            r'exec\s*\(',                # Python exec
            r'import\s+',                # Python imports
            r'__.*__',                   # Python magic methods
            r'\.\./',                    # Path traversal
            r'%2e%2e%2f',               # Encoded path traversal
            r'union\s+select',           # SQL injection
            r'drop\s+table',             # SQL commands
            r'xp_cmdshell',              # SQL Server commands
        ]
    
    def validate(self, value: Any, rule: ValidationRule) -> ValidationReport:
        """Validate string input"""
        report = ValidationReport(
            field_name=rule.name,
            original_value=value
        )
        
        # Convert to string if not already
        if not isinstance(value, str):
            if value is None and not rule.required:
                report.result = ValidationResult.VALID
                report.sanitized_value = None
                return report
            
            try:
                value = str(value)
                report.applied_sanitizations.append("converted_to_string")
            except Exception as e:
                report.errors.append(f"Cannot convert to string: {e}")
                return report
        
        report.sanitized_value = value
        
        # Required field check
        if rule.required and (not value or value.strip() == ""):
            report.errors.append("Field is required")
            return report
        
        # Length validation
        if rule.min_length is not None and len(value) < rule.min_length:
            report.errors.append(f"Minimum length is {rule.min_length}")
        
        if rule.max_length is not None and len(value) > rule.max_length:
            if rule.security_level in [SecurityLevel.HIGH, SecurityLevel.STRICT]:
                report.errors.append(f"Maximum length is {rule.max_length}")
            else:
                # Truncate if not strict
                report.sanitized_value = value[:rule.max_length]
                report.applied_sanitizations.append(f"truncated_to_{rule.max_length}")
                report.warnings.append("Value was truncated")
        
        # Pattern validation
        if rule.pattern and not rule.pattern.match(value):
            report.errors.append(f"Does not match required pattern")
        
        # Character validation
        if rule.allowed_chars:
            invalid_chars = set(value) - set(rule.allowed_chars)
            if invalid_chars:
                report.errors.append(f"Contains invalid characters: {invalid_chars}")
        
        if rule.blocked_chars:
            blocked_found = set(value) & set(rule.blocked_chars)
            if blocked_found:
                report.errors.append(f"Contains blocked characters: {blocked_found}")
        
        # Security validation
        report.sanitized_value = self._apply_security_sanitization(
            report.sanitized_value, rule.security_level, report
        )
        
        # Custom validator
        if rule.custom_validator:
            try:
                custom_result = rule.custom_validator(report.sanitized_value)
                if not custom_result:
                    report.errors.append("Failed custom validation")
            except Exception as e:
                report.errors.append(f"Custom validation error: {e}")
        
        # Apply sanitizer if provided
        if rule.sanitizer:
            try:
                report.sanitized_value = rule.sanitizer(report.sanitized_value)
                report.applied_sanitizations.append("custom_sanitizer")
            except Exception as e:
                report.errors.append(f"Sanitization error: {e}")
        
        # Determine final result
        if report.errors:
            report.result = ValidationResult.INVALID
        elif report.applied_sanitizations or report.warnings:
            report.result = ValidationResult.SANITIZED
        else:
            report.result = ValidationResult.VALID
        
        return report
    
    def _apply_security_sanitization(self, value: str, security_level: SecurityLevel,
                                   report: ValidationReport) -> str:
        """Apply security-focused sanitization"""
        original_value = value
        
        # Check for dangerous patterns
        for pattern in self.dangerous_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                if security_level == SecurityLevel.STRICT:
                    report.errors.append(f"Blocked dangerous pattern: {pattern}")
                    report.result = ValidationResult.BLOCKED
                    return value
                else:
                    # Remove dangerous content
                    value = re.sub(pattern, '', value, flags=re.IGNORECASE)
                    report.applied_sanitizations.append(f"removed_dangerous_pattern")
        
        # HTML sanitization
        if security_level in [SecurityLevel.HIGH, SecurityLevel.STRICT]:
            # Escape HTML
            sanitized = html.escape(value)
            if sanitized != value:
                value = sanitized
                report.applied_sanitizations.append("html_escaped")
        elif security_level == SecurityLevel.MEDIUM:
            # Use bleach for more permissive cleaning
            sanitized = bleach.clean(value, tags=[], attributes={}, strip=True)
            if sanitized != value:
                value = sanitized
                report.applied_sanitizations.append("html_cleaned")
        
        # URL encoding for special characters if needed
        if security_level == SecurityLevel.STRICT:
            encoded = urllib.parse.quote(value, safe='')
            if encoded != value:
                # Only apply if significantly different
                if len(set(value) - set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.~')) > 0:
                    value = encoded
                    report.applied_sanitizations.append("url_encoded")
        
        return value

class NumericValidator(BaseValidator):
    """Numeric input validator"""
    
    def validate(self, value: Any, rule: ValidationRule) -> ValidationReport:
        """Validate numeric input"""
        report = ValidationReport(
            field_name=rule.name,
            original_value=value
        )
        
        # Handle None values
        if value is None:
            if rule.required:
                report.errors.append("Field is required")
                return report
            else:
                report.result = ValidationResult.VALID
                report.sanitized_value = None
                return report
        
        # Convert to number
        try:
            if isinstance(value, str):
                # Remove common formatting
                cleaned = re.sub(r'[^\d.-]', '', value)
                if '.' in cleaned:
                    numeric_value = float(cleaned)
                else:
                    numeric_value = int(cleaned)
                report.applied_sanitizations.append("converted_from_string")
            else:
                numeric_value = float(value) if isinstance(value, (int, float)) else float(value)
        except (ValueError, TypeError) as e:
            report.errors.append(f"Invalid numeric value: {e}")
            return report
        
        report.sanitized_value = numeric_value
        
        # Custom validation
        if rule.custom_validator:
            try:
                if not rule.custom_validator(numeric_value):
                    report.errors.append("Failed custom validation")
            except Exception as e:
                report.errors.append(f"Custom validation error: {e}")
        
        # Determine result
        if report.errors:
            report.result = ValidationResult.INVALID
        elif report.applied_sanitizations:
            report.result = ValidationResult.SANITIZED
        else:
            report.result = ValidationResult.VALID
        
        return report

class DictValidator(BaseValidator):
    """Dictionary/object validator"""
    
    def __init__(self):
        self.string_validator = StringValidator()
        self.numeric_validator = NumericValidator()
    
    def validate(self, value: Any, rule: ValidationRule) -> ValidationReport:
        """Validate dictionary input"""
        report = ValidationReport(
            field_name=rule.name,
            original_value=value
        )
        
        if value is None:
            if rule.required:
                report.errors.append("Field is required")
                return report
            else:
                report.result = ValidationResult.VALID
                report.sanitized_value = None
                return report
        
        # Convert to dict if string (JSON)
        if isinstance(value, str):
            try:
                value = json.loads(value)
                report.applied_sanitizations.append("parsed_json")
            except json.JSONDecodeError as e:
                report.errors.append(f"Invalid JSON: {e}")
                return report
        
        if not isinstance(value, dict):
            report.errors.append("Must be a dictionary/object")
            return report
        
        # Deep sanitization of dict values
        sanitized_dict = {}
        for key, val in value.items():
            # Sanitize key
            key_rule = ValidationRule(
                name=f"{rule.name}.key",
                max_length=100,
                security_level=rule.security_level
            )
            key_report = self.string_validator.validate(key, key_rule)
            
            if key_report.result == ValidationResult.INVALID:
                report.errors.extend([f"Invalid key '{key}': {err}" for err in key_report.errors])
                continue
            
            sanitized_key = key_report.sanitized_value
            
            # Sanitize value based on type
            if isinstance(val, str):
                val_rule = ValidationRule(
                    name=f"{rule.name}.{key}",
                    max_length=10000,  # Reasonable limit
                    security_level=rule.security_level
                )
                val_report = self.string_validator.validate(val, val_rule)
                sanitized_dict[sanitized_key] = val_report.sanitized_value
                
                if val_report.applied_sanitizations:
                    report.applied_sanitizations.extend(
                        [f"{key}: {s}" for s in val_report.applied_sanitizations]
                    )
            
            elif isinstance(val, (int, float)):
                val_rule = ValidationRule(name=f"{rule.name}.{key}")
                val_report = self.numeric_validator.validate(val, val_rule)
                sanitized_dict[sanitized_key] = val_report.sanitized_value
            
            elif isinstance(val, dict):
                # Recursive validation for nested dicts
                nested_rule = ValidationRule(
                    name=f"{rule.name}.{key}",
                    security_level=rule.security_level
                )
                val_report = self.validate(val, nested_rule)
                sanitized_dict[sanitized_key] = val_report.sanitized_value
                
                if val_report.applied_sanitizations:
                    report.applied_sanitizations.extend(
                        [f"{key}: {s}" for s in val_report.applied_sanitizations]
                    )
            
            elif isinstance(val, list):
                # Basic list sanitization
                sanitized_list = []
                for i, item in enumerate(val):
                    if isinstance(item, str):
                        item_rule = ValidationRule(
                            name=f"{rule.name}.{key}[{i}]",
                            max_length=1000,
                            security_level=rule.security_level
                        )
                        item_report = self.string_validator.validate(item, item_rule)
                        sanitized_list.append(item_report.sanitized_value)
                    else:
                        sanitized_list.append(item)
                
                sanitized_dict[sanitized_key] = sanitized_list
            
            else:
                # Keep other types as-is but log
                sanitized_dict[sanitized_key] = val
        
        report.sanitized_value = sanitized_dict
        
        # Custom validation
        if rule.custom_validator:
            try:
                if not rule.custom_validator(sanitized_dict):
                    report.errors.append("Failed custom validation")
            except Exception as e:
                report.errors.append(f"Custom validation error: {e}")
        
        # Determine result
        if report.errors:
            report.result = ValidationResult.INVALID
        elif report.applied_sanitizations:
            report.result = ValidationResult.SANITIZED
        else:
            report.result = ValidationResult.VALID
        
        return report

class FilePathValidator(BaseValidator):
    """File path validator"""
    
    def validate(self, value: Any, rule: ValidationRule) -> ValidationReport:
        """Validate file path"""
        report = ValidationReport(
            field_name=rule.name,
            original_value=value
        )
        
        if not isinstance(value, str):
            report.errors.append("File path must be string")
            return report
        
        # Basic sanitization
        sanitized_path = sanitize_filename(value)
        if sanitized_path != value:
            report.sanitized_value = sanitized_path
            report.applied_sanitizations.append("path_sanitized")
        else:
            report.sanitized_value = value
        
        # Security checks
        dangerous_patterns = ['../', '..\\', '/etc/', '/bin/', 'C:\\Windows\\']
        for pattern in dangerous_patterns:
            if pattern in value.lower():
                if rule.security_level == SecurityLevel.STRICT:
                    report.errors.append(f"Blocked dangerous path pattern: {pattern}")
                    report.result = ValidationResult.BLOCKED
                    return report
                else:
                    report.warnings.append(f"Potentially dangerous path pattern: {pattern}")
        
        # Determine result
        if report.errors:
            report.result = ValidationResult.INVALID
        elif report.applied_sanitizations or report.warnings:
            report.result = ValidationResult.SANITIZED
        else:
            report.result = ValidationResult.VALID
        
        return report

class InputValidationSystem:
    """Main input validation and sanitization system"""
    
    def __init__(self, default_security_level: SecurityLevel = SecurityLevel.MEDIUM):
        self.default_security_level = default_security_level
        self.validators = {
            str: StringValidator(),
            int: NumericValidator(),
            float: NumericValidator(),
            dict: DictValidator(),
            'filepath': FilePathValidator()
        }
        
        self.validation_schemas: Dict[str, Dict[str, ValidationRule]] = {}
        self.logger = logging.getLogger(__name__)
    
    def register_schema(self, schema_name: str, schema: Dict[str, ValidationRule]):
        """Register validation schema"""
        self.validation_schemas[schema_name] = schema
        self.logger.info(f"Registered validation schema: {schema_name}")
    
    def validate_input(self, data: Dict[str, Any], 
                      schema_name: Optional[str] = None,
                      custom_rules: Optional[Dict[str, ValidationRule]] = None) -> Dict[str, ValidationReport]:
        """Validate input data against schema or custom rules"""
        
        # Get validation rules
        if schema_name:
            rules = self.validation_schemas.get(schema_name, {})
        else:
            rules = custom_rules or {}
        
        reports = {}
        sanitized_data = {}
        
        # Validate each field
        for field_name, value in data.items():
            if field_name in rules:
                rule = rules[field_name]
            else:
                # Create default rule based on value type
                rule = ValidationRule(
                    name=field_name,
                    security_level=self.default_security_level
                )
            
            # Get appropriate validator
            validator = self._get_validator(value, rule)
            
            # Perform validation
            report = validator.validate(value, rule)
            reports[field_name] = report
            
            # Store sanitized value if valid
            if report.result in [ValidationResult.VALID, ValidationResult.SANITIZED]:
                sanitized_data[field_name] = report.sanitized_value
        
        return reports
    
    def sanitize_input(self, data: Dict[str, Any], 
                      schema_name: Optional[str] = None) -> Dict[str, Any]:
        """Sanitize input data and return clean version"""
        reports = self.validate_input(data, schema_name)
        
        sanitized = {}
        for field_name, report in reports.items():
            if report.result in [ValidationResult.VALID, ValidationResult.SANITIZED]:
                sanitized[field_name] = report.sanitized_value
            else:
                self.logger.warning(f"Field {field_name} failed validation: {report.errors}")
        
        return sanitized
    
    def is_input_safe(self, data: Dict[str, Any], 
                     schema_name: Optional[str] = None) -> bool:
        """Check if input is safe (passes validation)"""
        reports = self.validate_input(data, schema_name)
        
        for report in reports.values():
            if report.result in [ValidationResult.INVALID, ValidationResult.BLOCKED]:
                return False
        
        return True
    
    def _get_validator(self, value: Any, rule: ValidationRule) -> BaseValidator:
        """Get appropriate validator for value type"""
        value_type = type(value)
        
        # Handle special cases
        if hasattr(rule, 'validator_type'):
            if rule.validator_type == 'filepath':
                return self.validators['filepath']
        
        # Default type-based selection
        if value_type in self.validators:
            return self.validators[value_type]
        elif isinstance(value, (list, tuple)):
            return self.validators[dict]  # Use dict validator for complex types
        else:
            return self.validators[str]  # Default to string validator

# Global validation system
validation_system = InputValidationSystem()

# Common validation schemas
AGENT_CONFIG_SCHEMA = {
    'agent_id': ValidationRule(
        name='agent_id',
        pattern=re.compile(r'^[a-zA-Z0-9_-]+$'),
        min_length=1,
        max_length=50,
        required=True,
        security_level=SecurityLevel.HIGH
    ),
    'agent_type': ValidationRule(
        name='agent_type',
        pattern=re.compile(r'^[a-zA-Z0-9_]+$'),
        max_length=30,
        required=True
    ),
    'config': ValidationRule(
        name='config',
        required=False,
        security_level=SecurityLevel.MEDIUM
    )
}

WORKFLOW_CONFIG_SCHEMA = {
    'workflow_id': ValidationRule(
        name='workflow_id',
        pattern=re.compile(r'^[a-zA-Z0-9_-]+$'),
        max_length=100,
        required=True
    ),
    'steps': ValidationRule(
        name='steps',
        required=True,
        security_level=SecurityLevel.MEDIUM
    ),
    'strategy': ValidationRule(
        name='strategy',
        allowed_chars='abcdefghijklmnopqrstuvwxyz_',
        max_length=20
    )
}

# Register common schemas
validation_system.register_schema('agent_config', AGENT_CONFIG_SCHEMA)
validation_system.register_schema('workflow_config', WORKFLOW_CONFIG_SCHEMA)

# Convenience functions
def validate_agent_config(config: Dict[str, Any]) -> Dict[str, ValidationReport]:
    """Validate agent configuration"""
    return validation_system.validate_input(config, 'agent_config')

def validate_workflow_config(config: Dict[str, Any]) -> Dict[str, ValidationReport]:
    """Validate workflow configuration"""
    return validation_system.validate_input(config, 'workflow_config')

def sanitize_user_input(data: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitize general user input with high security"""
    rules = {
        field: ValidationRule(
            name=field,
            security_level=SecurityLevel.HIGH,
            max_length=1000
        )
        for field in data.keys()
    }
    
    return validation_system.validate_input(data, custom_rules=rules)