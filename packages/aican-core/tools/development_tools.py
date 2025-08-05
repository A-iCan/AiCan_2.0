"""
Development Tools for AiCan Agents

This module provides tools for code manipulation, testing, deployment, and monitoring
that agents can use during development workflows.
"""

from typing import Dict, List, Any, Optional, Tuple, Union
from datetime import datetime
import subprocess
import asyncio
import json
import yaml
import os
import re
import ast
import shutil
from pathlib import Path
import tempfile
import hashlib
import difflib
from dataclasses import dataclass
from enum import Enum


class ToolResult:
    """Standard result format for tools"""
    def __init__(self, success: bool, data: Any = None, error: str = None):
        self.success = success
        self.data = data
        self.error = error
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error
        }


class CodeLanguage(Enum):
    """Supported programming languages"""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    GO = "go"
    RUST = "rust"
    CPP = "cpp"
    CSHARP = "csharp"


@dataclass
class CodeFile:
    """Represents a code file"""
    path: Path
    content: str
    language: CodeLanguage
    metadata: Dict[str, Any] = None


class CodeManipulationTools:
    """Tools for code manipulation and transformation"""
    
    @staticmethod
    async def parse_code(code: str, language: CodeLanguage) -> ToolResult:
        """Parse code into AST or structured format"""
        try:
            if language == CodeLanguage.PYTHON:
                tree = ast.parse(code)
                return ToolResult(True, {
                    "ast": tree,
                    "functions": CodeManipulationTools._extract_python_functions(tree),
                    "classes": CodeManipulationTools._extract_python_classes(tree),
                    "imports": CodeManipulationTools._extract_python_imports(tree)
                })
            else:
                # For other languages, use regex-based parsing
                return ToolResult(True, {
                    "functions": CodeManipulationTools._extract_functions_regex(code, language),
                    "classes": CodeManipulationTools._extract_classes_regex(code, language)
                })
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    def _extract_python_functions(tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract function information from Python AST"""
        functions = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                functions.append({
                    "name": node.name,
                    "args": [arg.arg for arg in node.args.args],
                    "decorators": [d.id for d in node.decorator_list if isinstance(d, ast.Name)],
                    "is_async": isinstance(node, ast.AsyncFunctionDef),
                    "lineno": node.lineno
                })
        return functions
    
    @staticmethod
    def _extract_python_classes(tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract class information from Python AST"""
        classes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes.append({
                    "name": node.name,
                    "bases": [base.id for base in node.bases if isinstance(base, ast.Name)],
                    "methods": [n.name for n in node.body if isinstance(n, ast.FunctionDef)],
                    "lineno": node.lineno
                })
        return classes
    
    @staticmethod
    def _extract_python_imports(tree: ast.AST) -> List[Dict[str, Any]]:
        """Extract import information from Python AST"""
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append({
                        "module": alias.name,
                        "alias": alias.asname,
                        "type": "import"
                    })
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    imports.append({
                        "module": node.module,
                        "name": alias.name,
                        "alias": alias.asname,
                        "type": "from"
                    })
        return imports
    
    @staticmethod
    def _extract_functions_regex(code: str, language: CodeLanguage) -> List[Dict[str, Any]]:
        """Extract functions using regex for non-Python languages"""
        functions = []
        
        patterns = {
            CodeLanguage.JAVASCRIPT: r'(?:async\s+)?function\s+(\w+)\s*\([^)]*\)',
            CodeLanguage.TYPESCRIPT: r'(?:async\s+)?(?:function\s+)?(\w+)\s*(?:<[^>]*>)?\s*\([^)]*\)\s*(?::\s*\w+)?',
            CodeLanguage.JAVA: r'(?:public|private|protected)?\s*(?:static\s+)?(?:\w+\s+)?(\w+)\s*\([^)]*\)',
            CodeLanguage.GO: r'func\s+(?:\([^)]+\)\s+)?(\w+)\s*\([^)]*\)',
        }
        
        pattern = patterns.get(language)
        if pattern:
            for match in re.finditer(pattern, code):
                functions.append({
                    "name": match.group(1),
                    "match": match.group(0)
                })
        
        return functions
    
    @staticmethod
    def _extract_classes_regex(code: str, language: CodeLanguage) -> List[Dict[str, Any]]:
        """Extract classes using regex"""
        classes = []
        
        patterns = {
            CodeLanguage.JAVASCRIPT: r'class\s+(\w+)(?:\s+extends\s+(\w+))?',
            CodeLanguage.TYPESCRIPT: r'(?:export\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?',
            CodeLanguage.JAVA: r'(?:public\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?',
            CodeLanguage.GO: r'type\s+(\w+)\s+struct',
        }
        
        pattern = patterns.get(language)
        if pattern:
            for match in re.finditer(pattern, code):
                classes.append({
                    "name": match.group(1),
                    "extends": match.group(2) if match.lastindex > 1 else None
                })
        
        return classes
    
    @staticmethod
    async def format_code(code: str, language: CodeLanguage) -> ToolResult:
        """Format code according to language standards"""
        try:
            if language == CodeLanguage.PYTHON:
                # Use black for Python
                process = await asyncio.create_subprocess_exec(
                    "black", "-", 
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await process.communicate(code.encode())
                
                if process.returncode == 0:
                    return ToolResult(True, stdout.decode())
                else:
                    # Fallback to basic formatting
                    return ToolResult(True, code)
                    
            elif language in [CodeLanguage.JAVASCRIPT, CodeLanguage.TYPESCRIPT]:
                # Use prettier for JS/TS
                process = await asyncio.create_subprocess_exec(
                    "prettier", "--parser", "typescript",
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await process.communicate(code.encode())
                
                if process.returncode == 0:
                    return ToolResult(True, stdout.decode())
                else:
                    return ToolResult(True, code)
            else:
                # Return as-is for unsupported languages
                return ToolResult(True, code)
                
        except Exception as e:
            # If formatters not available, return original code
            return ToolResult(True, code)
    
    @staticmethod
    async def lint_code(code: str, language: CodeLanguage) -> ToolResult:
        """Lint code for common issues"""
        issues = []
        
        try:
            if language == CodeLanguage.PYTHON:
                # Basic Python linting
                tree = ast.parse(code)
                
                # Check for unused imports
                imports = CodeManipulationTools._extract_python_imports(tree)
                for imp in imports:
                    if imp["module"] not in code[code.find(imp["module"]) + len(imp["module"]):]:
                        issues.append({
                            "type": "warning",
                            "message": f"Unused import: {imp['module']}",
                            "severity": "low"
                        })
                
                # Check for bare excepts
                for node in ast.walk(tree):
                    if isinstance(node, ast.ExceptHandler) and node.type is None:
                        issues.append({
                            "type": "warning",
                            "message": "Bare except clause",
                            "line": node.lineno,
                            "severity": "medium"
                        })
            
            # Common checks for all languages
            lines = code.split('\n')
            for i, line in enumerate(lines, 1):
                # Check line length
                if len(line) > 120:
                    issues.append({
                        "type": "style",
                        "message": f"Line too long ({len(line)} > 120)",
                        "line": i,
                        "severity": "low"
                    })
                
                # Check for TODO/FIXME
                if "TODO" in line or "FIXME" in line:
                    issues.append({
                        "type": "info",
                        "message": f"Unresolved comment: {line.strip()}",
                        "line": i,
                        "severity": "info"
                    })
            
            return ToolResult(True, {"issues": issues, "total": len(issues)})
            
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def generate_diff(original: str, modified: str, 
                          context_lines: int = 3) -> ToolResult:
        """Generate diff between two code versions"""
        try:
            diff = list(difflib.unified_diff(
                original.splitlines(keepends=True),
                modified.splitlines(keepends=True),
                fromfile="original",
                tofile="modified",
                n=context_lines
            ))
            
            # Calculate statistics
            additions = sum(1 for line in diff if line.startswith('+') and not line.startswith('+++'))
            deletions = sum(1 for line in diff if line.startswith('-') and not line.startswith('---'))
            
            return ToolResult(True, {
                "diff": ''.join(diff),
                "additions": additions,
                "deletions": deletions,
                "total_changes": additions + deletions
            })
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def extract_dependencies(code: str, language: CodeLanguage) -> ToolResult:
        """Extract project dependencies from code"""
        dependencies = []
        
        try:
            if language == CodeLanguage.PYTHON:
                tree = ast.parse(code)
                imports = CodeManipulationTools._extract_python_imports(tree)
                
                # Filter standard library modules
                stdlib_modules = {'os', 'sys', 'json', 'datetime', 'pathlib', 
                                're', 'typing', 'collections', 'itertools'}
                
                for imp in imports:
                    module = imp["module"]
                    if module and not module.startswith('.') and module.split('.')[0] not in stdlib_modules:
                        dependencies.append(module.split('.')[0])
                        
            elif language in [CodeLanguage.JAVASCRIPT, CodeLanguage.TYPESCRIPT]:
                # Extract from import/require statements
                import_pattern = r'(?:import|require)\s*\(?[\'"]([^\'"]+)[\'"]\)?'
                for match in re.finditer(import_pattern, code):
                    dep = match.group(1)
                    if not dep.startswith('.') and not dep.startswith('/'):
                        dependencies.append(dep)
            
            # Remove duplicates while preserving order
            seen = set()
            unique_deps = []
            for dep in dependencies:
                if dep not in seen:
                    seen.add(dep)
                    unique_deps.append(dep)
            
            return ToolResult(True, unique_deps)
            
        except Exception as e:
            return ToolResult(False, error=str(e))


class TestingTools:
    """Tools for test generation and execution"""
    
    @staticmethod
    async def generate_test_template(code: str, language: CodeLanguage) -> ToolResult:
        """Generate test template for given code"""
        try:
            if language == CodeLanguage.PYTHON:
                return await TestingTools._generate_python_tests(code)
            elif language in [CodeLanguage.JAVASCRIPT, CodeLanguage.TYPESCRIPT]:
                return await TestingTools._generate_javascript_tests(code)
            else:
                return ToolResult(False, error=f"Test generation not supported for {language.value}")
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def _generate_python_tests(code: str) -> ToolResult:
        """Generate Python test template"""
        parse_result = await CodeManipulationTools.parse_code(code, CodeLanguage.PYTHON)
        if not parse_result.success:
            return parse_result
        
        functions = parse_result.data["functions"]
        classes = parse_result.data["classes"]
        
        test_code = """import pytest
import unittest
from unittest.mock import Mock, patch, MagicMock

# Import the module to test
# from your_module import *

"""
        
        # Generate test classes for each class
        for cls in classes:
            test_code += f"""
class Test{cls['name']}(unittest.TestCase):
    \"\"\"Test cases for {cls['name']}\"\"\"
    
    def setUp(self):
        \"\"\"Set up test fixtures\"\"\"
        # self.instance = {cls['name']}()
        pass
    
    def tearDown(self):
        \"\"\"Clean up after tests\"\"\"
        pass
    
    def test_initialization(self):
        \"\"\"Test {cls['name']} initialization\"\"\"
        # instance = {cls['name']}()
        # self.assertIsNotNone(instance)
        pass
"""
            
            # Add test methods for each method in class
            for method in cls.get('methods', []):
                if not method.startswith('_'):
                    test_code += f"""
    def test_{method}(self):
        \"\"\"Test {method} method\"\"\"
        # result = self.instance.{method}()
        # self.assertEqual(result, expected)
        pass
"""
        
        # Generate test functions for standalone functions
        if functions:
            test_code += "\n\n# Test functions for standalone functions\n"
            
        for func in functions:
            test_code += f"""
def test_{func['name']}():
    \"\"\"Test {func['name']} function\"\"\"
    # Test with valid input
    # result = {func['name']}(valid_input)
    # assert result == expected_output
    
    # Test edge cases
    # with pytest.raises(ValueError):
    #     {func['name']}(invalid_input)
    pass
"""
        
        return ToolResult(True, test_code)
    
    @staticmethod
    async def _generate_javascript_tests(code: str) -> ToolResult:
        """Generate JavaScript test template"""
        parse_result = await CodeManipulationTools.parse_code(code, CodeLanguage.JAVASCRIPT)
        if not parse_result.success:
            return parse_result
        
        functions = parse_result.data["functions"]
        classes = parse_result.data["classes"]
        
        test_code = """import { describe, it, expect, beforeEach, afterEach, jest } from '@jest/globals';

// Import the module to test
// import { functionName, ClassName } from './your-module';

"""
        
        # Generate tests for classes
        for cls in classes:
            test_code += f"""
describe('{cls["name"]}', () => {{
    let instance;
    
    beforeEach(() => {{
        // instance = new {cls["name"]}();
    }});
    
    afterEach(() => {{
        // Clean up
    }});
    
    describe('constructor', () => {{
        it('should create instance', () => {{
            // expect(instance).toBeDefined();
        }});
    }});
    
    // Add more test cases for methods
}});
"""
        
        # Generate tests for functions
        for func in functions:
            test_code += f"""
describe('{func["name"]}', () => {{
    it('should handle valid input', () => {{
        // const result = {func["name"]}(validInput);
        // expect(result).toBe(expectedOutput);
    }});
    
    it('should handle edge cases', () => {{
        // expect(() => {func["name"]}(invalidInput)).toThrow();
    }});
}});
"""
        
        return ToolResult(True, test_code)
    
    @staticmethod
    async def run_tests(test_file: str, language: CodeLanguage, 
                       coverage: bool = False) -> ToolResult:
        """Run tests and return results"""
        try:
            if language == CodeLanguage.PYTHON:
                cmd = ["pytest", test_file, "-v"]
                if coverage:
                    cmd.extend(["--cov", "--cov-report=json"])
                    
            elif language in [CodeLanguage.JAVASCRIPT, CodeLanguage.TYPESCRIPT]:
                cmd = ["npm", "test", test_file]
                if coverage:
                    cmd.append("--coverage")
            else:
                return ToolResult(False, error=f"Test execution not supported for {language.value}")
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            return ToolResult(
                success=process.returncode == 0,
                data={
                    "stdout": stdout.decode(),
                    "stderr": stderr.decode(),
                    "exit_code": process.returncode
                }
            )
            
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def generate_mock_data(schema: Dict[str, Any]) -> ToolResult:
        """Generate mock data based on schema"""
        try:
            mock_data = {}
            
            for field, field_type in schema.items():
                if field_type == "string":
                    mock_data[field] = f"mock_{field}"
                elif field_type == "number":
                    mock_data[field] = 123
                elif field_type == "boolean":
                    mock_data[field] = True
                elif field_type == "array":
                    mock_data[field] = [f"item_{i}" for i in range(3)]
                elif field_type == "object":
                    mock_data[field] = {"nested": "value"}
                elif isinstance(field_type, dict):
                    # Nested schema
                    nested_result = await TestingTools.generate_mock_data(field_type)
                    if nested_result.success:
                        mock_data[field] = nested_result.data
                else:
                    mock_data[field] = None
            
            return ToolResult(True, mock_data)
            
        except Exception as e:
            return ToolResult(False, error=str(e))


class DeploymentTools:
    """Tools for deployment and infrastructure"""
    
    @staticmethod
    async def generate_dockerfile(language: CodeLanguage, 
                                dependencies: List[str],
                                app_file: str = "app.py") -> ToolResult:
        """Generate Dockerfile for application"""
        try:
            dockerfile = ""
            
            if language == CodeLanguage.PYTHON:
                dockerfile = f"""FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    gcc \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Run application
CMD ["python", "{app_file}"]
"""
            elif language in [CodeLanguage.JAVASCRIPT, CodeLanguage.TYPESCRIPT]:
                dockerfile = f"""FROM node:18-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./
RUN npm ci --only=production

# Copy application
COPY . .

# Build TypeScript if needed
{f'RUN npm run build' if language == CodeLanguage.TYPESCRIPT else ''}

# Create non-root user
RUN addgroup -g 1001 -S nodejs && adduser -S nodejs -u 1001
USER nodejs

# Expose port
EXPOSE 3000

# Run application
CMD ["node", "{app_file}"]
"""
            else:
                return ToolResult(False, error=f"Dockerfile generation not supported for {language.value}")
            
            return ToolResult(True, dockerfile)
            
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def generate_docker_compose(services: List[Dict[str, Any]]) -> ToolResult:
        """Generate docker-compose.yml"""
        try:
            compose = {
                "version": "3.8",
                "services": {},
                "networks": {
                    "app-network": {
                        "driver": "bridge"
                    }
                }
            }
            
            for service in services:
                service_config = {
                    "build": service.get("build", "."),
                    "ports": [f"{service.get('port', 8000)}:{service.get('port', 8000)}"],
                    "environment": service.get("environment", {}),
                    "networks": ["app-network"],
                    "restart": "unless-stopped"
                }
                
                if service.get("volumes"):
                    service_config["volumes"] = service["volumes"]
                
                if service.get("depends_on"):
                    service_config["depends_on"] = service["depends_on"]
                
                compose["services"][service["name"]] = service_config
            
            # Convert to YAML
            yaml_content = yaml.dump(compose, default_flow_style=False)
            
            return ToolResult(True, yaml_content)
            
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def generate_kubernetes_manifests(app_name: str, 
                                          image: str,
                                          port: int = 8000) -> ToolResult:
        """Generate Kubernetes deployment and service manifests"""
        try:
            deployment = {
                "apiVersion": "apps/v1",
                "kind": "Deployment",
                "metadata": {
                    "name": app_name,
                    "labels": {
                        "app": app_name
                    }
                },
                "spec": {
                    "replicas": 3,
                    "selector": {
                        "matchLabels": {
                            "app": app_name
                        }
                    },
                    "template": {
                        "metadata": {
                            "labels": {
                                "app": app_name
                            }
                        },
                        "spec": {
                            "containers": [{
                                "name": app_name,
                                "image": image,
                                "ports": [{
                                    "containerPort": port
                                }],
                                "resources": {
                                    "limits": {
                                        "cpu": "500m",
                                        "memory": "512Mi"
                                    },
                                    "requests": {
                                        "cpu": "250m",
                                        "memory": "256Mi"
                                    }
                                },
                                "livenessProbe": {
                                    "httpGet": {
                                        "path": "/health",
                                        "port": port
                                    },
                                    "initialDelaySeconds": 30,
                                    "periodSeconds": 10
                                },
                                "readinessProbe": {
                                    "httpGet": {
                                        "path": "/ready",
                                        "port": port
                                    },
                                    "initialDelaySeconds": 5,
                                    "periodSeconds": 5
                                }
                            }]
                        }
                    }
                }
            }
            
            service = {
                "apiVersion": "v1",
                "kind": "Service",
                "metadata": {
                    "name": app_name
                },
                "spec": {
                    "selector": {
                        "app": app_name
                    },
                    "ports": [{
                        "protocol": "TCP",
                        "port": 80,
                        "targetPort": port
                    }],
                    "type": "LoadBalancer"
                }
            }
            
            manifests = {
                "deployment.yaml": yaml.dump(deployment, default_flow_style=False),
                "service.yaml": yaml.dump(service, default_flow_style=False)
            }
            
            return ToolResult(True, manifests)
            
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def generate_ci_cd_pipeline(platform: str, 
                                    language: CodeLanguage) -> ToolResult:
        """Generate CI/CD pipeline configuration"""
        try:
            if platform == "github":
                return await DeploymentTools._generate_github_actions(language)
            elif platform == "gitlab":
                return await DeploymentTools._generate_gitlab_ci(language)
            else:
                return ToolResult(False, error=f"CI/CD generation not supported for {platform}")
                
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def _generate_github_actions(language: CodeLanguage) -> ToolResult:
        """Generate GitHub Actions workflow"""
        workflow = {
            "name": "CI/CD Pipeline",
            "on": {
                "push": {
                    "branches": ["main", "develop"]
                },
                "pull_request": {
                    "branches": ["main"]
                }
            },
            "jobs": {
                "test": {
                    "runs-on": "ubuntu-latest",
                    "steps": []
                },
                "build": {
                    "runs-on": "ubuntu-latest",
                    "needs": "test",
                    "steps": []
                },
                "deploy": {
                    "runs-on": "ubuntu-latest",
                    "needs": "build",
                    "if": "github.ref == 'refs/heads/main'",
                    "steps": []
                }
            }
        }
        
        # Common steps
        checkout_step = {
            "uses": "actions/checkout@v3"
        }
        
        if language == CodeLanguage.PYTHON:
            workflow["jobs"]["test"]["steps"] = [
                checkout_step,
                {
                    "name": "Set up Python",
                    "uses": "actions/setup-python@v4",
                    "with": {
                        "python-version": "3.11"
                    }
                },
                {
                    "name": "Install dependencies",
                    "run": "pip install -r requirements.txt"
                },
                {
                    "name": "Run tests",
                    "run": "pytest tests/ --cov --cov-report=xml"
                },
                {
                    "name": "Upload coverage",
                    "uses": "codecov/codecov-action@v3"
                }
            ]
        elif language in [CodeLanguage.JAVASCRIPT, CodeLanguage.TYPESCRIPT]:
            workflow["jobs"]["test"]["steps"] = [
                checkout_step,
                {
                    "name": "Setup Node.js",
                    "uses": "actions/setup-node@v3",
                    "with": {
                        "node-version": "18"
                    }
                },
                {
                    "name": "Install dependencies",
                    "run": "npm ci"
                },
                {
                    "name": "Run tests",
                    "run": "npm test -- --coverage"
                }
            ]
        
        # Build steps
        workflow["jobs"]["build"]["steps"] = [
            checkout_step,
            {
                "name": "Build Docker image",
                "run": "docker build -t ${{ github.repository }}:${{ github.sha }} ."
            },
            {
                "name": "Push to registry",
                "run": "docker push ${{ github.repository }}:${{ github.sha }}"
            }
        ]
        
        # Deploy steps
        workflow["jobs"]["deploy"]["steps"] = [
            checkout_step,
            {
                "name": "Deploy to production",
                "run": "echo 'Deploy to production environment'"
            }
        ]
        
        return ToolResult(True, yaml.dump(workflow, default_flow_style=False))
    
    @staticmethod
    async def _generate_gitlab_ci(language: CodeLanguage) -> ToolResult:
        """Generate GitLab CI configuration"""
        config = {
            "stages": ["test", "build", "deploy"],
            "variables": {
                "DOCKER_DRIVER": "overlay2"
            }
        }
        
        if language == CodeLanguage.PYTHON:
            config["test"] = {
                "stage": "test",
                "image": "python:3.11",
                "script": [
                    "pip install -r requirements.txt",
                    "pytest tests/ --cov"
                ]
            }
        elif language in [CodeLanguage.JAVASCRIPT, CodeLanguage.TYPESCRIPT]:
            config["test"] = {
                "stage": "test",
                "image": "node:18",
                "script": [
                    "npm ci",
                    "npm test"
                ]
            }
        
        config["build"] = {
            "stage": "build",
            "image": "docker:latest",
            "services": ["docker:dind"],
            "script": [
                "docker build -t $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA .",
                "docker push $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"
            ]
        }
        
        config["deploy"] = {
            "stage": "deploy",
            "script": [
                "echo 'Deploy to production'"
            ],
            "only": ["main"]
        }
        
        return ToolResult(True, yaml.dump(config, default_flow_style=False))


class MonitoringTools:
    """Tools for monitoring and observability"""
    
    @staticmethod
    async def generate_prometheus_config(scrape_targets: List[Dict[str, Any]]) -> ToolResult:
        """Generate Prometheus configuration"""
        try:
            config = {
                "global": {
                    "scrape_interval": "15s",
                    "evaluation_interval": "15s"
                },
                "scrape_configs": []
            }
            
            for target in scrape_targets:
                job_config = {
                    "job_name": target["name"],
                    "static_configs": [{
                        "targets": [f"{target['host']}:{target.get('port', 9090)}"]
                    }]
                }
                
                if target.get("metrics_path"):
                    job_config["metrics_path"] = target["metrics_path"]
                
                config["scrape_configs"].append(job_config)
            
            return ToolResult(True, yaml.dump(config, default_flow_style=False))
            
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def generate_grafana_dashboard(metrics: List[Dict[str, Any]], 
                                       title: str = "Application Dashboard") -> ToolResult:
        """Generate Grafana dashboard JSON"""
        try:
            dashboard = {
                "dashboard": {
                    "title": title,
                    "panels": [],
                    "schemaVersion": 16,
                    "version": 0,
                    "refresh": "5s"
                }
            }
            
            panel_id = 1
            grid_pos = {"x": 0, "y": 0, "w": 12, "h": 8}
            
            for metric in metrics:
                panel = {
                    "id": panel_id,
                    "title": metric["title"],
                    "type": metric.get("type", "graph"),
                    "gridPos": grid_pos.copy(),
                    "targets": [{
                        "expr": metric["query"],
                        "legendFormat": metric.get("legend", "")
                    }]
                }
                
                dashboard["dashboard"]["panels"].append(panel)
                
                # Update grid position
                panel_id += 1
                grid_pos["x"] = (grid_pos["x"] + 12) % 24
                if grid_pos["x"] == 0:
                    grid_pos["y"] += 8
            
            return ToolResult(True, dashboard)
            
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def generate_logging_config(log_level: str = "INFO",
                                    output_format: str = "json") -> ToolResult:
        """Generate logging configuration"""
        try:
            if output_format == "json":
                config = {
                    "version": 1,
                    "disable_existing_loggers": False,
                    "formatters": {
                        "json": {
                            "format": "%(asctime)s %(name)s %(levelname)s %(message)s",
                            "class": "pythonjsonlogger.jsonlogger.JsonFormatter"
                        }
                    },
                    "handlers": {
                        "console": {
                            "class": "logging.StreamHandler",
                            "level": log_level,
                            "formatter": "json",
                            "stream": "ext://sys.stdout"
                        },
                        "file": {
                            "class": "logging.handlers.RotatingFileHandler",
                            "level": log_level,
                            "formatter": "json",
                            "filename": "app.log",
                            "maxBytes": 10485760,
                            "backupCount": 5
                        }
                    },
                    "loggers": {
                        "": {
                            "level": log_level,
                            "handlers": ["console", "file"]
                        }
                    }
                }
            else:
                config = {
                    "version": 1,
                    "disable_existing_loggers": False,
                    "formatters": {
                        "standard": {
                            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
                        }
                    },
                    "handlers": {
                        "console": {
                            "class": "logging.StreamHandler",
                            "level": log_level,
                            "formatter": "standard",
                            "stream": "ext://sys.stdout"
                        }
                    },
                    "loggers": {
                        "": {
                            "level": log_level,
                            "handlers": ["console"]
                        }
                    }
                }
            
            return ToolResult(True, config)
            
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def generate_alerts(alert_rules: List[Dict[str, Any]]) -> ToolResult:
        """Generate alert configuration for monitoring systems"""
        try:
            alerts = {
                "groups": [{
                    "name": "application_alerts",
                    "interval": "30s",
                    "rules": []
                }]
            }
            
            for rule in alert_rules:
                alert_rule = {
                    "alert": rule["name"],
                    "expr": rule["condition"],
                    "for": rule.get("duration", "5m"),
                    "labels": {
                        "severity": rule.get("severity", "warning")
                    },
                    "annotations": {
                        "summary": rule.get("summary", "Alert triggered"),
                        "description": rule.get("description", "")
                    }
                }
                
                alerts["groups"][0]["rules"].append(alert_rule)
            
            return ToolResult(True, yaml.dump(alerts, default_flow_style=False))
            
        except Exception as e:
            return ToolResult(False, error=str(e))


class SecurityTools:
    """Tools for security scanning and hardening"""
    
    @staticmethod
    async def scan_for_secrets(code: str) -> ToolResult:
        """Scan code for potential secrets and credentials"""
        try:
            secrets_found = []
            
            # Patterns for common secrets
            patterns = [
                (r'api[_-]?key\s*[:=]\s*["\']([^"\']+)["\']', "API Key"),
                (r'password\s*[:=]\s*["\']([^"\']+)["\']', "Password"),
                (r'secret\s*[:=]\s*["\']([^"\']+)["\']', "Secret"),
                (r'token\s*[:=]\s*["\']([^"\']+)["\']', "Token"),
                (r'["\']([A-Za-z0-9+/]{40})["\']', "Potential Base64 Secret"),
                (r'-----BEGIN\s+(?:RSA\s+)?PRIVATE\s+KEY-----', "Private Key"),
                (r'aws_access_key_id\s*=\s*["\']([^"\']+)["\']', "AWS Access Key"),
                (r'aws_secret_access_key\s*=\s*["\']([^"\']+)["\']', "AWS Secret Key")
            ]
            
            lines = code.split('\n')
            for i, line in enumerate(lines, 1):
                for pattern, secret_type in patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        secrets_found.append({
                            "type": secret_type,
                            "line": i,
                            "severity": "critical"
                        })
            
            return ToolResult(True, {
                "secrets_found": len(secrets_found),
                "details": secrets_found,
                "secure": len(secrets_found) == 0
            })
            
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def scan_dependencies(dependencies: List[str], 
                              language: CodeLanguage) -> ToolResult:
        """Scan dependencies for known vulnerabilities"""
        try:
            # In a real implementation, this would check against vulnerability databases
            # For now, return mock results
            vulnerabilities = []
            
            # Known vulnerable packages (mock data)
            vulnerable_packages = {
                "requests": {"version": "2.5.0", "severity": "high", "cve": "CVE-2018-18074"},
                "lodash": {"version": "4.17.11", "severity": "medium", "cve": "CVE-2019-10744"}
            }
            
            for dep in dependencies:
                if dep.lower() in vulnerable_packages:
                    vuln = vulnerable_packages[dep.lower()]
                    vulnerabilities.append({
                        "package": dep,
                        "vulnerability": vuln["cve"],
                        "severity": vuln["severity"],
                        "recommendation": f"Update {dep} to latest version"
                    })
            
            return ToolResult(True, {
                "total_dependencies": len(dependencies),
                "vulnerabilities_found": len(vulnerabilities),
                "details": vulnerabilities,
                "secure": len(vulnerabilities) == 0
            })
            
        except Exception as e:
            return ToolResult(False, error=str(e))
    
    @staticmethod
    async def generate_security_headers() -> ToolResult:
        """Generate recommended security headers"""
        try:
            headers = {
                "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "X-XSS-Protection": "1; mode=block",
                "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';",
                "Referrer-Policy": "strict-origin-when-cross-origin",
                "Permissions-Policy": "geolocation=(), microphone=(), camera=()"
            }
            
            return ToolResult(True, headers)
            
        except Exception as e:
            return ToolResult(False, error=str(e))


# Tool Registry for easy access
TOOL_REGISTRY = {
    "code": {
        "parse": CodeManipulationTools.parse_code,
        "format": CodeManipulationTools.format_code,
        "lint": CodeManipulationTools.lint_code,
        "diff": CodeManipulationTools.generate_diff,
        "dependencies": CodeManipulationTools.extract_dependencies
    },
    "testing": {
        "generate_template": TestingTools.generate_test_template,
        "run": TestingTools.run_tests,
        "mock_data": TestingTools.generate_mock_data
    },
    "deployment": {
        "dockerfile": DeploymentTools.generate_dockerfile,
        "docker_compose": DeploymentTools.generate_docker_compose,
        "kubernetes": DeploymentTools.generate_kubernetes_manifests,
        "ci_cd": DeploymentTools.generate_ci_cd_pipeline
    },
    "monitoring": {
        "prometheus": MonitoringTools.generate_prometheus_config,
        "grafana": MonitoringTools.generate_grafana_dashboard,
        "logging": MonitoringTools.generate_logging_config,
        "alerts": MonitoringTools.generate_alerts
    },
    "security": {
        "scan_secrets": SecurityTools.scan_for_secrets,
        "scan_dependencies": SecurityTools.scan_dependencies,
        "security_headers": SecurityTools.generate_security_headers
    }
}


async def get_tool(category: str, tool_name: str) -> Optional[callable]:
    """Get a specific tool by category and name"""
    if category in TOOL_REGISTRY and tool_name in TOOL_REGISTRY[category]:
        return TOOL_REGISTRY[category][tool_name]
    return None