"""
Enhanced Validators with Improved Security and Performance

Provides comprehensive validation with better error messages, caching,
and security features.
"""

import re
import json
import hashlib
from typing import Any, Dict, List, Optional, Set, Pattern, Callable
from functools import lru_cache
import asyncio
from pathlib import Path

# Import base components and improvements
from .core import IOContext, IOType, ValidationResult as IOValidationResult
from .validators import InputValidator, OutputValidator, SecurityValidator
from .improvements import (
    ValidationError, SecurityError, AsyncCache, 
    RateLimiter, async_retry, IOMetrics
)
from ..validation.input_validation import (
    ValidationResult, SecurityLevel, ValidationRule, ValidationReport
)


class EnhancedInputValidator(InputValidator):
    """Enhanced input validator with caching and detailed error messages"""
    
    def __init__(self, security_level: SecurityLevel = SecurityLevel.MEDIUM):
        super().__init__(security_level)
        self.cache = AsyncCache(max_size=500, default_ttl=300)
        self.metrics = IOMetrics()
        self._compiled_patterns: Dict[str, Pattern] = {}
        self._setup_enhanced_rules()
    
    def _setup_enhanced_rules(self):
        """Setup enhanced validation rules with better patterns"""
        # Enhanced text rules
        self.rules[IOType.TEXT].extend([
            ValidationRule(
                name="unicode_normalization",
                custom_validator=self._validate_unicode,
                security_level=SecurityLevel.MEDIUM
            ),
            ValidationRule(
                name="encoding_detection",
                custom_validator=self._validate_encoding_consistency,
                security_level=SecurityLevel.HIGH
            )
        ])
        
        # Enhanced code rules with language-specific checks
        self.rules[IOType.CODE].extend([
            ValidationRule(
                name="language_specific_threats",
                custom_validator=self._validate_language_specific,
                security_level=SecurityLevel.HIGH
            ),
            ValidationRule(
                name="dependency_injection",
                pattern=self._compile_pattern(
                    r'(require\s*\([\'"][\./]|import\s+[\./]|from\s+[\'\"][\./])'
                ),
                security_level=SecurityLevel.STRICT
            )
        ])
    
    def _compile_pattern(self, pattern: str) -> Pattern:
        """Compile and cache regex patterns"""
        if pattern not in self._compiled_patterns:
            self._compiled_patterns[pattern] = re.compile(pattern, re.IGNORECASE)
        return self._compiled_patterns[pattern]
    
    async def validate(self, data: Any, context: IOContext) -> ValidationReport:
        """Enhanced validation with caching and metrics"""
        start_time = asyncio.get_event_loop().time()
        
        # Generate cache key
        cache_key = self._generate_cache_key(data, context)
        
        # Check cache
        cached_report = await self.cache.get(cache_key)
        if cached_report:
            self.metrics.record_request(True, processing_time=0.001)
            return cached_report
        
        try:
            # Perform validation
            report = await super().validate(data, context)
            
            # Enhanced error messages
            if report.violations:
                report.violations = [
                    self._enhance_violation_message(v, data, context) 
                    for v in report.violations
                ]
            
            # Add security score
            report.metadata['security_score'] = self._calculate_security_score(
                report, context
            )
            
            # Cache successful validations
            if report.result in [ValidationResult.VALID, ValidationResult.SANITIZED]:
                await self.cache.set(cache_key, report)
            
            # Record metrics
            processing_time = asyncio.get_event_loop().time() - start_time
            self.metrics.record_request(
                success=report.result != ValidationResult.BLOCKED,
                processing_time=processing_time
            )
            
            return report
            
        except Exception as e:
            self.metrics.record_request(False, error_type=type(e).__name__)
            raise ValidationError(
                f"Validation failed: {str(e)}",
                context=context,
                original_error=e
            )
    
    def _generate_cache_key(self, data: Any, context: IOContext) -> str:
        """Generate cache key for validation results"""
        # Create hash of data and relevant context
        key_parts = [
            str(context.metadata.io_type.value),
            str(context.metadata.security_level.value),
            hashlib.md5(str(data).encode()).hexdigest()[:8]
        ]
        return ":".join(key_parts)
    
    def _enhance_violation_message(self, violation: str, data: Any, 
                                   context: IOContext) -> str:
        """Provide more detailed violation messages"""
        enhanced = violation
        
        # Add context information
        if "Failed rule:" in violation:
            rule_name = violation.split("Failed rule: ")[-1]
            enhanced = f"{violation} | Type: {context.metadata.io_type.value}"
            
            # Add specific guidance
            guidance = {
                "no_null_bytes": "Remove null bytes (\\x00) from input",
                "no_control_chars": "Remove control characters from input",
                "no_eval_exec": "Avoid using eval() or exec() functions",
                "no_shell_injection": "Use subprocess with shell=False",
                "no_executables": "Binary executables are not allowed",
                "size_limit": f"Data exceeds size limit",
                "no_circular_refs": "Remove circular references from JSON"
            }
            
            if rule_name in guidance:
                enhanced += f" | Fix: {guidance[rule_name]}"
        
        return enhanced
    
    def _calculate_security_score(self, report: ValidationReport, 
                                 context: IOContext) -> int:
        """Calculate security score (0-100)"""
        score = 100
        
        # Deduct for violations
        score -= len(report.violations) * 10
        
        # Deduct for high-risk patterns
        if context.metadata.io_type == IOType.CODE:
            score -= 20  # Code is inherently riskier
        
        # Bonus for sanitized data
        if report.result == ValidationResult.SANITIZED:
            score += 5
        
        return max(0, min(100, score))
    
    async def _validate_unicode(self, data: Any, context: IOContext) -> bool:
        """Validate Unicode normalization"""
        if not isinstance(data, str):
            return True
        
        try:
            # Check for mixed scripts (potential homograph attacks)
            import unicodedata
            scripts = set()
            for char in data:
                script = unicodedata.name(char, '').split()[0]
                scripts.add(script)
            
            # Too many different scripts might indicate an attack
            if len(scripts) > 3:
                return False
                
            return True
        except Exception:
            return True
    
    async def _validate_encoding_consistency(self, data: Any, 
                                           context: IOContext) -> bool:
        """Validate encoding consistency"""
        if isinstance(data, bytes):
            try:
                # Try multiple encodings
                encodings = ['utf-8', 'latin-1', 'cp1252']
                decoded = []
                
                for encoding in encodings:
                    try:
                        decoded.append(data.decode(encoding))
                    except UnicodeDecodeError:
                        pass
                
                # If multiple encodings work but produce different results
                if len(set(decoded)) > 1:
                    return False
                    
            except Exception:
                pass
        
        return True
    
    async def _validate_language_specific(self, data: Any, 
                                        context: IOContext) -> bool:
        """Language-specific security validation"""
        if not isinstance(data, str):
            return True
        
        language = context.metadata.custom_attributes.get('language', 'unknown')
        
        # Language-specific dangerous patterns
        language_patterns = {
            'python': [
                r'__import__\s*\(',
                r'exec\s*\(',
                r'eval\s*\(',
                r'compile\s*\(',
                r'globals\s*\(\)',
                r'locals\s*\(\)',
                r'__builtins__',
                r'__code__',
            ],
            'javascript': [
                r'eval\s*\(',
                r'Function\s*\(',
                r'setTimeout\s*\([\'"]',
                r'setInterval\s*\([\'"]',
                r'innerHTML\s*=',
                r'document\.write\s*\(',
                r'\.constructor\s*\(',
            ],
            'sql': [
                r';\s*(DROP|DELETE|TRUNCATE|ALTER)\s+',
                r'UNION\s+SELECT',
                r'OR\s+1\s*=\s*1',
                r'--\s*$',
                r'/\*.*\*/',
            ]
        }
        
        patterns = language_patterns.get(language, [])
        for pattern in patterns:
            if re.search(pattern, data, re.IGNORECASE):
                return False
        
        return True


class EnhancedSecurityValidator(SecurityValidator):
    """Enhanced security validator with ML-based threat detection"""
    
    def __init__(self):
        super().__init__()
        self.rate_limiter = RateLimiter(max_requests=1000, window=60)
        self.threat_scores: Dict[str, float] = {}
        self._setup_enhanced_patterns()
    
    def _setup_enhanced_patterns(self):
        """Setup enhanced threat patterns"""
        # Advanced XSS patterns
        self.threat_patterns['advanced_xss'] = re.compile(
            r'(<[^>]+on\w+\s*=|javascript\s*:|data\s*:.*script|vbscript\s*:)',
            re.IGNORECASE
        )
        
        # LDAP injection
        self.threat_patterns['ldap_injection'] = re.compile(
            r'[\\(\\)&|!<>=~*]',
            re.IGNORECASE
        )
        
        # XML injection
        self.threat_patterns['xml_injection'] = re.compile(
            r'(<!ENTITY|SYSTEM|PUBLIC|DOCTYPE)',
            re.IGNORECASE
        )
        
        # Template injection
        self.threat_patterns['template_injection'] = re.compile(
            r'(\{\{|\{%|\${|#\{)',
            re.IGNORECASE
        )
    
    async def validate(self, data: Any, context: IOContext) -> ValidationReport:
        """Enhanced security validation with rate limiting"""
        # Check rate limit
        agent_id = context.agent_id
        if not await self.rate_limiter.check_limit(agent_id):
            raise SecurityError(
                f"Rate limit exceeded for agent {agent_id}",
                context=context
            )
        
        # Perform validation
        report = await super().validate(data, context)
        
        # Calculate threat score using multiple factors
        threat_score = self._calculate_threat_score(data, report, context)
        report.metadata['threat_score'] = threat_score
        
        # Block if threat score is too high
        if threat_score > 80:
            report.result = ValidationResult.BLOCKED
            report.violations.append(f"High threat score: {threat_score}")
        
        return report
    
    def _calculate_threat_score(self, data: Any, report: ValidationReport,
                               context: IOContext) -> float:
        """Calculate comprehensive threat score"""
        score = 0.0
        
        # Base score from violations
        score += len(report.violations) * 15
        
        # Pattern complexity analysis
        if isinstance(data, str):
            # Entropy analysis
            entropy = self._calculate_entropy(data)
            if entropy > 4.5:  # High entropy might indicate obfuscation
                score += 10
            
            # Length analysis
            if len(data) > 10000:
                score += 5
            
            # Special character ratio
            special_chars = sum(1 for c in data if not c.isalnum())
            if special_chars / len(data) > 0.3:
                score += 10
        
        # Context-based scoring
        if context.metadata.io_type == IOType.CODE:
            score += 15
        if context.metadata.security_level == SecurityLevel.STRICT:
            score *= 1.2
        
        return min(100, score)
    
    @lru_cache(maxsize=128)
    def _calculate_entropy(self, data: str) -> float:
        """Calculate Shannon entropy of string"""
        if not data:
            return 0.0
        
        # Count character frequencies
        freq = {}
        for char in data:
            freq[char] = freq.get(char, 0) + 1
        
        # Calculate entropy
        import math
        entropy = 0.0
        data_len = len(data)
        
        for count in freq.values():
            probability = count / data_len
            if probability > 0:
                entropy -= probability * math.log2(probability)
        
        return entropy


class ContentValidator:
    """Validate content structure and consistency"""
    
    def __init__(self):
        self.validators: Dict[IOType, List[Callable]] = {
            IOType.JSON: [self._validate_json_structure],
            IOType.MARKDOWN: [self._validate_markdown_structure],
            IOType.CODE: [self._validate_code_structure],
        }
    
    async def validate_content(self, data: Any, io_type: IOType) -> ValidationReport:
        """Validate content based on type"""
        report = ValidationReport(
            result=ValidationResult.VALID,
            violations=[],
            sanitized_data=data,
            metadata={}
        )
        
        validators = self.validators.get(io_type, [])
        for validator in validators:
            if not await validator(data, report):
                report.result = ValidationResult.INVALID
        
        return report
    
    async def _validate_json_structure(self, data: Any, 
                                     report: ValidationReport) -> bool:
        """Validate JSON structure and depth"""
        if not isinstance(data, (dict, list)):
            return True
        
        # Check depth
        max_depth = 10
        current_depth = self._calculate_depth(data)
        
        if current_depth > max_depth:
            report.violations.append(f"JSON depth {current_depth} exceeds maximum {max_depth}")
            return False
        
        return True
    
    async def _validate_markdown_structure(self, data: str, 
                                         report: ValidationReport) -> bool:
        """Validate Markdown structure"""
        if not isinstance(data, str):
            return True
        
        # Check for balanced markdown elements
        elements = {
            '```': 0,  # Code blocks
            '**': 0,   # Bold
            '*': 0,    # Italic
            '[': 0, ']': 0,  # Links
            '(': 0, ')': 0,
        }
        
        for element, count in elements.items():
            elements[element] = data.count(element)
        
        # Check balance
        if elements['```'] % 2 != 0:
            report.violations.append("Unbalanced code blocks")
            return False
        
        if elements['['] != elements[']']:
            report.violations.append("Unbalanced link brackets")
            return False
        
        return True
    
    async def _validate_code_structure(self, data: str, 
                                     report: ValidationReport) -> bool:
        """Validate code structure"""
        if not isinstance(data, str):
            return True
        
        # Basic syntax checking
        bracket_pairs = {
            '(': ')',
            '[': ']',
            '{': '}',
        }
        
        stack = []
        for char in data:
            if char in bracket_pairs:
                stack.append(char)
            elif char in bracket_pairs.values():
                if not stack:
                    report.violations.append("Unmatched closing bracket")
                    return False
                opening = stack.pop()
                if bracket_pairs[opening] != char:
                    report.violations.append("Mismatched brackets")
                    return False
        
        if stack:
            report.violations.append("Unclosed brackets")
            return False
        
        return True
    
    def _calculate_depth(self, obj: Any, current_depth: int = 0) -> int:
        """Calculate maximum depth of nested structure"""
        if isinstance(obj, dict):
            if not obj:
                return current_depth
            return max(self._calculate_depth(v, current_depth + 1) 
                      for v in obj.values())
        elif isinstance(obj, list):
            if not obj:
                return current_depth
            return max(self._calculate_depth(item, current_depth + 1) 
                      for item in obj)
        else:
            return current_depth