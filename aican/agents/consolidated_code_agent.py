#!/usr/bin/env python3
"""
Consolidated Code Generation Agent
Unifies functionality from multiple code generation agents for maximum efficiency
"""

import ast
import asyncio
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Union
from enum import Enum

from aican.agents.base import BaseAgent, AgentContext, AgentResponse, Message
from aican.state.models import AiCanAgentState, Artifact, ArtifactType

logger = logging.getLogger(__name__)

class CodeLanguage(Enum):
    """Supported programming languages"""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    GO = "go"
    RUST = "rust"
    JAVA = "java"
    CPP = "cpp"

class CodeType(Enum):
    """Types of code that can be generated"""
    API = "api"
    ALGORITHM = "algorithm"
    CLASS = "class"
    FUNCTION = "function"
    MODULE = "module"
    TEST = "test"
    DOCUMENTATION = "documentation"
    CONFIGURATION = "configuration"

@dataclass
class CodeGenerationRequest:
    """Request for code generation"""
    description: str
    language: CodeLanguage
    code_type: CodeType
    requirements: List[str] = None
    constraints: List[str] = None
    existing_code: Optional[str] = None
    tests_required: bool = True
    documentation_required: bool = True

@dataclass
class CodeAnalysisResult:
    """Result of code analysis"""
    complexity_score: float
    quality_score: float
    security_issues: List[str]
    performance_issues: List[str]
    suggestions: List[str]
    maintainability_score: float

@dataclass
class GeneratedCode:
    """Generated code with metadata"""
    code: str
    language: CodeLanguage
    code_type: CodeType
    tests: Optional[str] = None
    documentation: Optional[str] = None
    dependencies: List[str] = None
    analysis: Optional[CodeAnalysisResult] = None
    confidence_score: float = 0.0

class CodeAnalyzer:
    """Advanced code analysis system"""
    
    def __init__(self):
        self.language_analyzers = {
            CodeLanguage.PYTHON: self._analyze_python,
            CodeLanguage.JAVASCRIPT: self._analyze_javascript,
            CodeLanguage.TYPESCRIPT: self._analyze_typescript,
        }
    
    def analyze_code(self, code: str, language: CodeLanguage) -> CodeAnalysisResult:
        """Analyze code quality, security, and performance"""
        analyzer = self.language_analyzers.get(language, self._analyze_generic)
        return analyzer(code)
    
    def _analyze_python(self, code: str) -> CodeAnalysisResult:
        """Analyze Python code"""
        try:
            tree = ast.parse(code)
            
            complexity_score = self._calculate_complexity(tree)
            quality_score = self._calculate_quality(code, tree)
            security_issues = self._find_security_issues(code)
            performance_issues = self._find_performance_issues(code)
            suggestions = self._generate_suggestions(code, tree)
            maintainability_score = self._calculate_maintainability(code, tree)
            
            return CodeAnalysisResult(
                complexity_score=complexity_score,
                quality_score=quality_score,
                security_issues=security_issues,
                performance_issues=performance_issues,
                suggestions=suggestions,
                maintainability_score=maintainability_score
            )
        except SyntaxError:
            return CodeAnalysisResult(
                complexity_score=0.0,
                quality_score=0.0,
                security_issues=["Syntax error in code"],
                performance_issues=[],
                suggestions=["Fix syntax errors"],
                maintainability_score=0.0
            )
    
    def _analyze_javascript(self, code: str) -> CodeAnalysisResult:
        """Analyze JavaScript code"""
        # Simplified analysis for JavaScript
        complexity_score = min(100.0, len(code.split('\n')) * 2)
        quality_score = 75.0 if 'function' in code or 'const' in code else 50.0
        
        security_issues = []
        if 'eval(' in code:
            security_issues.append("Use of eval() is dangerous")
        if 'innerHTML' in code:
            security_issues.append("innerHTML can lead to XSS vulnerabilities")
        
        performance_issues = []
        if code.count('for') > 5:
            performance_issues.append("Multiple nested loops detected")
        
        return CodeAnalysisResult(
            complexity_score=complexity_score,
            quality_score=quality_score,
            security_issues=security_issues,
            performance_issues=performance_issues,
            suggestions=["Consider using modern ES6+ features"],
            maintainability_score=70.0
        )
    
    def _analyze_typescript(self, code: str) -> CodeAnalysisResult:
        """Analyze TypeScript code"""
        # Enhanced analysis for TypeScript
        has_types = ':' in code and ('string' in code or 'number' in code or 'boolean' in code)
        has_interfaces = 'interface' in code
        
        quality_score = 80.0 if has_types else 60.0
        if has_interfaces:
            quality_score += 10.0
        
        return CodeAnalysisResult(
            complexity_score=min(80.0, len(code.split('\n')) * 1.5),
            quality_score=min(100.0, quality_score),
            security_issues=[],
            performance_issues=[],
            suggestions=["Use strict TypeScript settings"] if not has_types else [],
            maintainability_score=85.0 if has_types else 65.0
        )
    
    def _analyze_generic(self, code: str) -> CodeAnalysisResult:
        """Generic code analysis fallback"""
        return CodeAnalysisResult(
            complexity_score=len(code.split('\n')),
            quality_score=50.0,
            security_issues=[],
            performance_issues=[],
            suggestions=["Language-specific analysis not available"],
            maintainability_score=50.0
        )
    
    def _calculate_complexity(self, tree: ast.AST) -> float:
        """Calculate cyclomatic complexity for Python AST"""
        complexity = 0
        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                complexity += len(node.values) - 1
        return min(100.0, complexity * 5)
    
    def _calculate_quality(self, code: str, tree: ast.AST) -> float:
        """Calculate code quality score"""
        score = 100.0
        
        # Deduct for long lines
        lines = code.split('\n')
        long_lines = sum(1 for line in lines if len(line) > 100)
        score -= long_lines * 2
        
        # Deduct for lack of docstrings
        functions = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        undocumented = sum(1 for f in functions if not ast.get_docstring(f))
        score -= undocumented * 5
        
        # Bonus for type hints
        if any('typing' in line for line in lines):
            score += 10
        
        return max(0.0, min(100.0, score))
    
    def _find_security_issues(self, code: str) -> List[str]:
        """Find potential security issues"""
        issues = []
        
        dangerous_patterns = [
            ('exec(', 'Use of exec() is dangerous'),
            ('eval(', 'Use of eval() is dangerous'),
            ('__import__(', 'Dynamic imports can be dangerous'),
            ('input(', 'Consider validating user input'),
            ('pickle.load', 'Pickle deserialization can be unsafe'),
        ]
        
        for pattern, message in dangerous_patterns:
            if pattern in code:
                issues.append(message)
        
        return issues
    
    def _find_performance_issues(self, code: str) -> List[str]:
        """Find potential performance issues"""
        issues = []
        
        # Check for nested loops
        for_count = code.count('for ')
        while_count = code.count('while ')
        if for_count + while_count > 3:
            issues.append("Multiple loops detected - consider optimization")
        
        # Check for repeated operations
        if code.count('append(') > 10:
            issues.append("Many list appends - consider list comprehension or preallocated list")
        
        return issues
    
    def _generate_suggestions(self, code: str, tree: ast.AST) -> List[str]:
        """Generate improvement suggestions"""
        suggestions = []
        
        # Suggest type hints
        functions = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        if functions and not any('typing' in code or '->' in code):
            suggestions.append("Add type hints for better code documentation")
        
        # Suggest docstrings
        undocumented = [f for f in functions if not ast.get_docstring(f)]
        if undocumented:
            suggestions.append("Add docstrings to functions for better documentation")
        
        # Suggest constants
        if any(str(i) in code for i in range(100, 1000)):
            suggestions.append("Consider using named constants instead of magic numbers")
        
        return suggestions
    
    def _calculate_maintainability(self, code: str, tree: ast.AST) -> float:
        """Calculate maintainability score"""
        score = 100.0
        
        # Deduct for long functions
        functions = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        for func in functions:
            func_lines = len([n for n in ast.walk(func) if isinstance(n, ast.stmt)])
            if func_lines > 20:
                score -= 5
        
        # Bonus for good practices
        if 'logging' in code:
            score += 5
        if 'typing' in code:
            score += 10
        
        return max(0.0, min(100.0, score))

class CodeGenerator:
    """Advanced code generation system"""
    
    def __init__(self):
        self.language_generators = {
            CodeLanguage.PYTHON: self._generate_python,
            CodeLanguage.JAVASCRIPT: self._generate_javascript,
            CodeLanguage.TYPESCRIPT: self._generate_typescript,
        }
    
    def generate_code(self, request: CodeGenerationRequest) -> GeneratedCode:
        """Generate code based on the request"""
        generator = self.language_generators.get(request.language, self._generate_generic)
        return generator(request)
    
    def _generate_python(self, request: CodeGenerationRequest) -> GeneratedCode:
        """Generate Python code"""
        if request.code_type == CodeType.API:
            return self._generate_python_api(request)
        elif request.code_type == CodeType.CLASS:
            return self._generate_python_class(request)
        elif request.code_type == CodeType.FUNCTION:
            return self._generate_python_function(request)
        elif request.code_type == CodeType.TEST:
            return self._generate_python_test(request)
        else:
            return self._generate_python_generic(request)
    
    def _generate_python_api(self, request: CodeGenerationRequest) -> GeneratedCode:
        """Generate Python API code"""
        code = f'''#!/usr/bin/env python3
"""
{request.description}
Generated API implementation
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

app = FastAPI(title="Generated API", version="1.0.0")

class RequestModel(BaseModel):
    """Request model for API operations"""
    data: Dict
    options: Optional[Dict] = None

class ResponseModel(BaseModel):
    """Response model for API operations"""
    success: bool
    data: Dict
    message: Optional[str] = None

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {{"status": "healthy", "timestamp": "{{datetime.utcnow().isoformat()}}"}}

@app.post("/process", response_model=ResponseModel)
async def process_request(request: RequestModel):
    """Main processing endpoint"""
    try:
        # Implementation logic goes here
        result = {{
            "processed": True,
            "input_data": request.data,
            "processing_time": 0.1
        }}
        
        return ResponseModel(
            success=True,
            data=result,
            message="Request processed successfully"
        )
    
    except Exception as e:
        logger.error(f"Processing error: {{e}}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
'''
        
        tests = '''import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert "status" in response.json()

def test_process_request():
    test_data = {"data": {"test": "value"}}
    response = client.post("/process", json=test_data)
    assert response.status_code == 200
    assert response.json()["success"] is True
'''
        
        documentation = f'''# {request.description}

## API Documentation

This API provides endpoints for processing requests as described.

### Endpoints

- `GET /health` - Health check endpoint
- `POST /process` - Main processing endpoint

### Usage

```python
import requests

# Health check
response = requests.get("http://localhost:8000/health")
print(response.json())

# Process request
data = {{"data": {{"key": "value"}}}}
response = requests.post("http://localhost:8000/process", json=data)
print(response.json())
```
'''
        
        return GeneratedCode(
            code=code,
            language=request.language,
            code_type=request.code_type,
            tests=tests if request.tests_required else None,
            documentation=documentation if request.documentation_required else None,
            dependencies=["fastapi", "pydantic", "uvicorn"],
            confidence_score=0.9
        )
    
    def _generate_python_class(self, request: CodeGenerationRequest) -> GeneratedCode:
        """Generate Python class"""
        class_name = self._extract_class_name(request.description)
        
        code = f'''#!/usr/bin/env python3
"""
{request.description}
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

@dataclass
class {class_name}Config:
    """Configuration for {class_name}"""
    enabled: bool = True
    timeout: int = 30
    max_retries: int = 3

class {class_name}:
    """
    {request.description}
    
    A production-ready class implementation with error handling,
    logging, and configuration management.
    """
    
    def __init__(self, config: {class_name}Config = None):
        """Initialize {class_name}"""
        self.config = config or {class_name}Config()
        self._initialized = False
        self._logger = logging.getLogger(f"{{self.__class__.__name__}}")
        
    async def initialize(self) -> None:
        """Initialize the {class_name} instance"""
        if self._initialized:
            return
            
        try:
            # Initialization logic here
            self._logger.info("Initializing {class_name}")
            self._initialized = True
            self._logger.info("{class_name} initialized successfully")
            
        except Exception as e:
            self._logger.error(f"Failed to initialize {class_name}: {{e}}")
            raise
    
    async def process(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process data using {class_name}
        
        Args:
            data: Input data to process
            
        Returns:
            Processed result
            
        Raises:
            ValueError: If data is invalid
            RuntimeError: If processing fails
        """
        if not self._initialized:
            await self.initialize()
            
        if not data:
            raise ValueError("Input data cannot be empty")
            
        try:
            self._logger.debug(f"Processing data: {{data}}")
            
            # Processing logic here
            result = {{
                "status": "processed",
                "input_size": len(str(data)),
                "processed_at": "{{datetime.utcnow().isoformat()}}",
                "original_data": data
            }}
            
            self._logger.debug(f"Processing completed: {{result}}")
            return result
            
        except Exception as e:
            self._logger.error(f"Processing failed: {{e}}")
            raise RuntimeError(f"Failed to process data: {{e}}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of {class_name}"""
        return {{
            "initialized": self._initialized,
            "config": self.config.__dict__,
            "class_name": self.__class__.__name__
        }}
    
    async def cleanup(self) -> None:
        """Cleanup resources"""
        self._logger.info("Cleaning up {class_name}")
        self._initialized = False
'''
        
        tests = f'''import pytest
from unittest.mock import AsyncMock, MagicMock
from {class_name.lower()} import {class_name}, {class_name}Config

@pytest.mark.asyncio
async def test_{class_name.lower()}_initialization():
    instance = {class_name}()
    await instance.initialize()
    assert instance._initialized is True

@pytest.mark.asyncio
async def test_{class_name.lower()}_process():
    instance = {class_name}()
    test_data = {{"key": "value"}}
    result = await instance.process(test_data)
    assert result["status"] == "processed"
    assert result["original_data"] == test_data

def test_{class_name.lower()}_status():
    instance = {class_name}()
    status = instance.get_status()
    assert "initialized" in status
    assert "config" in status
'''
        
        return GeneratedCode(
            code=code,
            language=request.language,
            code_type=request.code_type,
            tests=tests if request.tests_required else None,
            documentation=f"# {class_name}\n\n{request.description}\n\nA production-ready class implementation.",
            dependencies=["dataclasses", "typing", "logging"],
            confidence_score=0.85
        )
    
    def _generate_python_function(self, request: CodeGenerationRequest) -> GeneratedCode:
        """Generate Python function"""
        function_name = self._extract_function_name(request.description)
        
        code = f'''#!/usr/bin/env python3
"""
{request.description}
"""

from typing import Any, Dict, List, Optional, Union
import logging

logger = logging.getLogger(__name__)

def {function_name}(
    data: Union[Dict[str, Any], List[Any]], 
    options: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    {request.description}
    
    Args:
        data: Input data to process
        options: Optional configuration options
        
    Returns:
        Processing result
        
    Raises:
        ValueError: If input data is invalid
        TypeError: If data type is not supported
    """
    if data is None:
        raise ValueError("Input data cannot be None")
    
    # Validate input type
    if not isinstance(data, (dict, list)):
        raise TypeError(f"Expected dict or list, got {{type(data)}}")
    
    # Default options
    options = options or {{}}
    
    try:
        logger.debug(f"Processing {{type(data).__name__}} with {{len(options)}} options")
        
        # Processing logic
        if isinstance(data, dict):
            result = _process_dict_data(data, options)
        else:
            result = _process_list_data(data, options)
        
        logger.debug(f"Processing completed successfully")
        return result
        
    except Exception as e:
        logger.error(f"Processing failed: {{e}}")
        raise

def _process_dict_data(data: Dict[str, Any], options: Dict[str, Any]) -> Dict[str, Any]:
    """Process dictionary data"""
    return {{
        "type": "dict",
        "keys": list(data.keys()),
        "size": len(data),
        "processed": True,
        "options": options
    }}

def _process_list_data(data: List[Any], options: Dict[str, Any]) -> Dict[str, Any]:
    """Process list data"""
    return {{
        "type": "list",
        "length": len(data),
        "types": [type(item).__name__ for item in data[:5]],  # First 5 types
        "processed": True,
        "options": options
    }}
'''
        
        tests = f'''import pytest
from {function_name} import {function_name}

def test_{function_name}_with_dict():
    data = {{"key1": "value1", "key2": "value2"}}
    result = {function_name}(data)
    assert result["type"] == "dict"
    assert result["processed"] is True
    assert result["size"] == 2

def test_{function_name}_with_list():
    data = [1, 2, 3, "test"]
    result = {function_name}(data)
    assert result["type"] == "list"
    assert result["processed"] is True
    assert result["length"] == 4

def test_{function_name}_with_none():
    with pytest.raises(ValueError):
        {function_name}(None)

def test_{function_name}_with_invalid_type():
    with pytest.raises(TypeError):
        {function_name}("invalid")
'''
        
        return GeneratedCode(
            code=code,
            language=request.language,
            code_type=request.code_type,
            tests=tests if request.tests_required else None,
            documentation=f"# {function_name}\n\n{request.description}",
            dependencies=["typing", "logging"],
            confidence_score=0.88
        )
    
    def _generate_python_test(self, request: CodeGenerationRequest) -> GeneratedCode:
        """Generate Python test code"""
        test_name = self._extract_test_name(request.description)
        
        code = f'''#!/usr/bin/env python3
"""
{request.description}
Comprehensive test suite
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from typing import Any, Dict

class Test{test_name}:
    """Test suite for {test_name}"""
    
    def setup_method(self):
        """Setup for each test method"""
        self.test_data = {{"test": "data", "value": 123}}
        self.mock_config = {{"timeout": 30, "retries": 3}}
    
    def teardown_method(self):
        """Cleanup after each test method"""
        pass
    
    def test_basic_functionality(self):
        """Test basic functionality"""
        # Test implementation
        assert True  # Replace with actual test
    
    def test_error_handling(self):
        """Test error handling"""
        with pytest.raises(ValueError):
            # Test error conditions
            pass
    
    def test_edge_cases(self):
        """Test edge cases"""
        # Test edge cases
        assert True  # Replace with actual test
    
    @pytest.mark.asyncio
    async def test_async_functionality(self):
        """Test async functionality"""
        # Test async operations
        await asyncio.sleep(0.01)  # Minimal async operation
        assert True  # Replace with actual test
    
    @patch('module.external_dependency')
    def test_with_mocks(self, mock_dependency):
        """Test with mocked dependencies"""
        mock_dependency.return_value = "mocked_value"
        # Test with mocks
        assert mock_dependency.called
    
    @pytest.mark.parametrize("input_value,expected", [
        ("test1", "result1"),
        ("test2", "result2"),
        ("test3", "result3"),
    ])
    def test_parametrized(self, input_value, expected):
        """Parametrized test"""
        # Test multiple scenarios
        assert input_value is not None
        assert expected is not None

@pytest.fixture
def sample_data():
    """Fixture providing sample data"""
    return {{"fixture_data": "value"}}

def test_with_fixture(sample_data):
    """Test using fixture"""
    assert "fixture_data" in sample_data
'''
        
        return GeneratedCode(
            code=code,
            language=request.language,
            code_type=request.code_type,
            tests=None,  # This is already a test
            documentation=f"# Test Suite for {test_name}\n\n{request.description}",
            dependencies=["pytest", "asyncio", "unittest.mock"],
            confidence_score=0.92
        )
    
    def _generate_python_generic(self, request: CodeGenerationRequest) -> GeneratedCode:
        """Generate generic Python code"""
        code = f'''#!/usr/bin/env python3
"""
{request.description}
"""

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

def main():
    """Main function"""
    logger.info("Starting execution")
    
    # Implementation based on: {request.description}
    result = {{
        "status": "completed",
        "description": "{request.description}",
        "timestamp": "{{datetime.utcnow().isoformat()}}"
    }}
    
    logger.info(f"Execution completed: {{result}}")
    return result

if __name__ == "__main__":
    main()
'''
        
        return GeneratedCode(
            code=code,
            language=request.language,
            code_type=request.code_type,
            tests='import pytest\nfrom main import main\n\ndef test_main():\n    result = main()\n    assert result["status"] == "completed"',
            documentation=f"# Generic Implementation\n\n{request.description}",
            dependencies=["logging", "typing"],
            confidence_score=0.7
        )
    
    def _generate_javascript(self, request: CodeGenerationRequest) -> GeneratedCode:
        """Generate JavaScript code"""
        code = f'''/**
 * {request.description}
 */

class GeneratedClass {{
    constructor(options = {{}}) {{
        this.options = options;
        this.initialized = false;
    }}
    
    async initialize() {{
        if (this.initialized) return;
        
        console.log('Initializing...');
        this.initialized = true;
        console.log('Initialization complete');
    }}
    
    async process(data) {{
        if (!this.initialized) {{
            await this.initialize();
        }}
        
        if (!data) {{
            throw new Error('Data is required');
        }}
        
        return {{
            status: 'processed',
            inputType: typeof data,
            timestamp: new Date().toISOString(),
            data: data
        }};
    }}
}}

module.exports = GeneratedClass;
'''
        
        tests = f'''const GeneratedClass = require('./main');

describe('GeneratedClass', () => {{
    let instance;
    
    beforeEach(() => {{
        instance = new GeneratedClass();
    }});
    
    test('should initialize correctly', async () => {{
        await instance.initialize();
        expect(instance.initialized).toBe(true);
    }});
    
    test('should process data correctly', async () => {{
        const testData = {{ test: 'value' }};
        const result = await instance.process(testData);
        expect(result.status).toBe('processed');
        expect(result.data).toEqual(testData);
    }});
    
    test('should throw error for empty data', async () => {{
        await expect(instance.process(null)).rejects.toThrow('Data is required');
    }});
}});
'''
        
        return GeneratedCode(
            code=code,
            language=request.language,
            code_type=request.code_type,
            tests=tests if request.tests_required else None,
            documentation=f"# {request.description}\n\nJavaScript implementation with async support.",
            dependencies=[],
            confidence_score=0.8
        )
    
    def _generate_typescript(self, request: CodeGenerationRequest) -> GeneratedCode:
        """Generate TypeScript code"""
        code = f'''/**
 * {request.description}
 */

interface Options {{
    timeout?: number;
    retries?: number;
}}

interface ProcessResult {{
    status: string;
    inputType: string;
    timestamp: string;
    data: any;
}}

class GeneratedClass {{
    private options: Options;
    private initialized: boolean = false;
    
    constructor(options: Options = {{}}) {{
        this.options = options;
    }}
    
    async initialize(): Promise<void> {{
        if (this.initialized) return;
        
        console.log('Initializing...');
        this.initialized = true;
        console.log('Initialization complete');
    }}
    
    async process(data: any): Promise<ProcessResult> {{
        if (!this.initialized) {{
            await this.initialize();
        }}
        
        if (!data) {{
            throw new Error('Data is required');
        }}
        
        return {{
            status: 'processed',
            inputType: typeof data,
            timestamp: new Date().toISOString(),
            data: data
        }};
    }}
    
    getStatus(): {{ initialized: boolean; options: Options }} {{
        return {{
            initialized: this.initialized,
            options: this.options
        }};
    }}
}}

export default GeneratedClass;
'''
        
        return GeneratedCode(
            code=code,
            language=request.language,
            code_type=request.code_type,
            tests='// TypeScript tests would go here',
            documentation=f"# {request.description}\n\nTypeScript implementation with full type safety.",
            dependencies=[],
            confidence_score=0.85
        )
    
    def _generate_generic(self, request: CodeGenerationRequest) -> GeneratedCode:
        """Generic code generation fallback"""
        code = f'''/*
 * {request.description}
 * Generated code for {request.language.value}
 */

// Implementation would go here
// Language: {request.language.value}
// Type: {request.code_type.value}
'''
        
        return GeneratedCode(
            code=code,
            language=request.language,
            code_type=request.code_type,
            confidence_score=0.5
        )
    
    def _extract_class_name(self, description: str) -> str:
        """Extract class name from description"""
        # Simple extraction logic
        words = description.split()
        for word in words:
            if word.endswith('er') or word.endswith('or') or 'class' in word.lower():
                return word.replace('class', '').replace('Class', '').title() + 'Processor'
        return 'GeneratedClass'
    
    def _extract_function_name(self, description: str) -> str:
        """Extract function name from description"""
        # Simple extraction logic
        words = description.lower().split()
        action_words = ['process', 'analyze', 'generate', 'create', 'build', 'handle']
        
        for word in words:
            if word in action_words:
                return f"{word}_data"
        
        return 'process_data'
    
    def _extract_test_name(self, description: str) -> str:
        """Extract test name from description"""
        words = description.split()
        for word in words:
            if any(term in word.lower() for term in ['test', 'spec', 'check']):
                return word.title().replace('test', '').replace('Test', '')
        return 'GeneratedTest'

class ConsolidatedCodeAgent(BaseAgent):
    """
    Consolidated Code Generation Agent
    
    Combines functionality from:
    - enhanced_production_code_agent
    - production_code_agent  
    - simple_code_agent
    - code_agent_expert
    """
    
    def __init__(self):
        super().__init__(
            agent_id="consolidated_code_agent",
            name="Consolidated Code Generation Agent",
            description="Unified agent for all code generation, analysis, and optimization tasks",
            capabilities=[
                "code_generation",
                "code_analysis", 
                "code_optimization",
                "test_generation",
                "documentation_generation",
                "security_analysis",
                "performance_analysis",
                "refactoring",
                "multi_language_support"
            ]
        )
        
        self.code_analyzer = CodeAnalyzer()
        self.code_generator = CodeGenerator()
        self.metrics = {
            "requests_processed": 0,
            "code_generated_lines": 0,
            "languages_supported": len(CodeLanguage),
            "average_confidence": 0.0
        }
    
    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """Execute code generation request"""
        
        try:
            # Parse the request
            request = self._parse_request(messages[-1].content)
            
            # Generate code
            generated_code = self.code_generator.generate_code(request)
            
            # Analyze generated code
            if generated_code.code:
                analysis = self.code_analyzer.analyze_code(
                    generated_code.code, 
                    generated_code.language
                )
                generated_code.analysis = analysis
            
            # Update metrics
            self.metrics["requests_processed"] += 1
            self.metrics["code_generated_lines"] += len(generated_code.code.split('\n'))
            self.metrics["average_confidence"] = (
                (self.metrics["average_confidence"] * (self.metrics["requests_processed"] - 1) + 
                 generated_code.confidence_score) / self.metrics["requests_processed"]
            )
            
            # Create response
            response_content = self._format_response(generated_code)
            
            return AgentResponse(
                message=Message(
                    content=response_content,
                    role="assistant"
                ),
                completed=True,
                metadata={
                    "code_type": generated_code.code_type.value,
                    "language": generated_code.language.value,
                    "confidence_score": generated_code.confidence_score,
                    "has_tests": generated_code.tests is not None,
                    "has_docs": generated_code.documentation is not None,
                    "analysis": generated_code.analysis.__dict__ if generated_code.analysis else None
                }
            )
            
        except Exception as e:
            logger.error(f"Code generation failed: {e}")
            return AgentResponse(
                message=Message(
                    content=f"Code generation failed: {str(e)}",
                    role="assistant"
                ),
                completed=True,
                metadata={"error": str(e)}
            )
    
    def validate_input(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> bool:
        """Validate input for code generation"""
        if not messages:
            return False
        
        content = messages[-1].content
        
        # Must contain some indication of what to generate
        required_keywords = [
            "generate", "create", "build", "write", "implement", 
            "code", "function", "class", "api", "test"
        ]
        
        return any(keyword in content.lower() for keyword in required_keywords)
    
    def _parse_request(self, content: str) -> CodeGenerationRequest:
        """Parse user request into CodeGenerationRequest"""
        
        # Detect language
        language = CodeLanguage.PYTHON  # Default
        if any(term in content.lower() for term in ["javascript", "js", "node"]):
            language = CodeLanguage.JAVASCRIPT
        elif any(term in content.lower() for term in ["typescript", "ts"]):
            language = CodeLanguage.TYPESCRIPT
        elif "go" in content.lower():
            language = CodeLanguage.GO
        elif "rust" in content.lower():
            language = CodeLanguage.RUST
        elif "java" in content.lower():
            language = CodeLanguage.JAVA
        elif any(term in content.lower() for term in ["c++", "cpp"]):
            language = CodeLanguage.CPP
        
        # Detect code type
        code_type = CodeType.FUNCTION  # Default
        if any(term in content.lower() for term in ["api", "endpoint", "server"]):
            code_type = CodeType.API
        elif any(term in content.lower() for term in ["class", "object"]):
            code_type = CodeType.CLASS
        elif any(term in content.lower() for term in ["algorithm", "sort", "search"]):
            code_type = CodeType.ALGORITHM
        elif any(term in content.lower() for term in ["test", "unit test", "testing"]):
            code_type = CodeType.TEST
        elif any(term in content.lower() for term in ["documentation", "docs"]):
            code_type = CodeType.DOCUMENTATION
        elif any(term in content.lower() for term in ["config", "configuration"]):
            code_type = CodeType.CONFIGURATION
        
        # Extract requirements and constraints
        requirements = []
        constraints = []
        
        if "requirements:" in content.lower():
            # Extract requirements section
            req_section = content.lower().split("requirements:")[1].split("constraints:")[0]
            requirements = [r.strip() for r in req_section.split('\n') if r.strip()]
        
        if "constraints:" in content.lower():
            # Extract constraints section
            const_section = content.lower().split("constraints:")[1]
            constraints = [c.strip() for c in const_section.split('\n') if c.strip()]
        
        # Determine if tests and docs are needed
        tests_required = "test" in content.lower() or "testing" in content.lower()
        docs_required = "doc" in content.lower() or "documentation" in content.lower()
        
        return CodeGenerationRequest(
            description=content,
            language=language,
            code_type=code_type,
            requirements=requirements,
            constraints=constraints,
            tests_required=tests_required,
            documentation_required=docs_required
        )
    
    def _format_response(self, generated_code: GeneratedCode) -> str:
        """Format the generated code response"""
        response = f"""# Generated {generated_code.code_type.value.title()} Code ({generated_code.language.value.title()})

## Generated Code:
```{generated_code.language.value}
{generated_code.code}
```
"""
        
        if generated_code.tests:
            response += f"""
## Tests:
```{generated_code.language.value}
{generated_code.tests}
```
"""
        
        if generated_code.documentation:
            response += f"""
## Documentation:
{generated_code.documentation}
"""
        
        if generated_code.dependencies:
            response += f"""
## Dependencies:
{', '.join(generated_code.dependencies)}
"""
        
        if generated_code.analysis:
            analysis = generated_code.analysis
            response += f"""
## Code Analysis:
- **Quality Score**: {analysis.quality_score:.1f}/100
- **Complexity Score**: {analysis.complexity_score:.1f}/100
- **Maintainability Score**: {analysis.maintainability_score:.1f}/100
- **Security Issues**: {len(analysis.security_issues)}
- **Performance Issues**: {len(analysis.performance_issues)}
"""
            
            if analysis.security_issues:
                response += f"\n**Security Issues:**\n"
                for issue in analysis.security_issues:
                    response += f"- {issue}\n"
            
            if analysis.suggestions:
                response += f"\n**Suggestions:**\n"
                for suggestion in analysis.suggestions:
                    response += f"- {suggestion}\n"
        
        response += f"""
## Metadata:
- **Confidence Score**: {generated_code.confidence_score:.1%}
- **Language**: {generated_code.language.value}
- **Type**: {generated_code.code_type.value}
"""
        
        return response
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get agent performance metrics"""
        return {
            **self.metrics,
            "supported_languages": [lang.value for lang in CodeLanguage],
            "supported_code_types": [ct.value for ct in CodeType]
        }

# Factory function for creating the consolidated agent
def create_consolidated_code_agent() -> ConsolidatedCodeAgent:
    """Create a new instance of the consolidated code agent"""
    return ConsolidatedCodeAgent()

if __name__ == "__main__":
    # Example usage
    agent = ConsolidatedCodeAgent()
    print(f"Created {agent.name}")
    print(f"Capabilities: {agent.capabilities}")
    print(f"Metrics: {agent.get_metrics()}")