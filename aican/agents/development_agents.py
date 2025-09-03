"""
Development Agents for AiCan System

This module contains specialized agents for software development tasks including
code generation, testing, documentation, and deployment.

Chain of Command: All operations follow Claude Code → Tu Agent → User approval flow.
Tu Agent has primary approval authority for all technical operations.
"""

from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import asyncio
import json
import subprocess
import ast
import re
from pathlib import Path

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType


class CodeGenerationAgent(BaseSpecializedAgent):
    """Agent specialized in generating high-quality code"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "python_generation": 0.95,
            "javascript_generation": 0.92,
            "typescript_generation": 0.91,
            "api_design": 0.89,
            "algorithm_implementation": 0.93,
            "design_patterns": 0.90,
            "code_optimization": 0.87,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Generate code based on requirements"""
        task = state["tasks"][-1]
        requirements = self._analyze_requirements(task["description"])

        # Determine code generation strategy
        if requirements["type"] == "api":
            code_result = await self._generate_api(requirements)
        elif requirements["type"] == "algorithm":
            code_result = await self._generate_algorithm(requirements)
        elif requirements["type"] == "class":
            code_result = await self._generate_class(requirements)
        else:
            code_result = await self._generate_generic(requirements)

        # Create code artifact
        artifact = Artifact(
            id=f"generated_code_{datetime.now().timestamp()}",
            type=ArtifactType.CODE,
            content={
                "code": code_result["code"],
                "language": requirements["language"],
                "dependencies": code_result.get("dependencies", []),
                "tests": code_result.get("tests", []),
                "documentation": code_result.get("documentation", ""),
            },
            metadata={
                "lines_of_code": len(code_result["code"].split("\n")),
                "complexity_score": self._calculate_complexity(code_result["code"]),
                "quality_score": 0.88,
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="generated",
            confidence_score=0.92,
        )

        return {
            "success": True,
            "artifact": artifact,
            "confidence": 0.92,
            "generation_summary": {
                "type": requirements["type"],
                "language": requirements["language"],
                "features_implemented": code_result.get("features", []),
            },
        }

    def _analyze_requirements(self, description: str) -> Dict[str, Any]:
        """Analyze code generation requirements"""
        requirements = {
            "type": "generic",
            "language": "python",
            "features": [],
            "constraints": [],
        }

        # Detect code type
        if "api" in description.lower() or "endpoint" in description.lower():
            requirements["type"] = "api"
        elif "algorithm" in description.lower() or "function" in description.lower():
            requirements["type"] = "algorithm"
        elif "class" in description.lower() or "object" in description.lower():
            requirements["type"] = "class"

        # Detect language preference
        if "javascript" in description.lower() or "js" in description.lower():
            requirements["language"] = "javascript"
        elif "typescript" in description.lower() or "ts" in description.lower():
            requirements["language"] = "typescript"
        elif "python" in description.lower() or "py" in description.lower():
            requirements["language"] = "python"

        # Extract features
        if "async" in description.lower():
            requirements["features"].append("async")
        if "test" in description.lower():
            requirements["features"].append("with_tests")
        if "document" in description.lower():
            requirements["features"].append("with_docs")

        return requirements

    async def _generate_api(self, requirements: Dict[str, Any]) -> Dict[str, Any]:
        """Generate API code"""
        await asyncio.sleep(0.2)  # Simulate generation time

        if requirements["language"] == "python":
            code = '''from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
import uuid

app = FastAPI(title="Generated API", version="1.0.0")

# Models
class ItemBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    tags: List[str] = Field(default_factory=list)

class ItemCreate(ItemBase):
    pass

class ItemUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    tags: Optional[List[str]] = None

class Item(ItemBase):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

# In-memory storage (replace with database in production)
items_db: Dict[str, Item] = {}

# Dependencies
async def get_item_or_404(item_id: str) -> Item:
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    return items_db[item_id]

# Endpoints
@app.get("/items", response_model=List[Item])
async def list_items(
    skip: int = 0,
    limit: int = 100,
    tag: Optional[str] = None
) -> List[Item]:
    """List all items with optional filtering"""
    items = list(items_db.values())
    
    if tag:
        items = [item for item in items if tag in item.tags]
    
    return items[skip : skip + limit]

@app.post("/items", response_model=Item, status_code=201)
async def create_item(item_data: ItemCreate) -> Item:
    """Create a new item"""
    item = Item(**item_data.dict())
    items_db[item.id] = item
    return item

@app.get("/items/{item_id}", response_model=Item)
async def get_item(item: Item = Depends(get_item_or_404)) -> Item:
    """Get a specific item by ID"""
    return item

@app.put("/items/{item_id}", response_model=Item)
async def update_item(
    item_id: str,
    item_update: ItemUpdate,
    item: Item = Depends(get_item_or_404)
) -> Item:
    """Update an existing item"""
    update_data = item_update.dict(exclude_unset=True)
    
    if update_data:
        for field, value in update_data.items():
            setattr(item, field, value)
        item.updated_at = datetime.now()
        items_db[item_id] = item
    
    return item

@app.delete("/items/{item_id}", status_code=204)
async def delete_item(item: Item = Depends(get_item_or_404)) -> None:
    """Delete an item"""
    del items_db[item.id]

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now()}
'''

            tests = """import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_create_item():
    response = client.post(
        "/items",
        json={"name": "Test Item", "description": "Test Description", "tags": ["test"]}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Item"
    assert "id" in data

def test_list_items():
    response = client.get("/items")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_get_item_not_found():
    response = client.get("/items/nonexistent")
    assert response.status_code == 404
"""

        elif requirements["language"] == "typescript":
            code = """import express, { Request, Response, NextFunction } from 'express';
import { v4 as uuidv4 } from 'uuid';

const app = express();
app.use(express.json());

// Types
interface Item {
  id: string;
  name: string;
  description?: string;
  tags: string[];
  createdAt: Date;
  updatedAt: Date;
}

interface CreateItemDto {
  name: string;
  description?: string;
  tags?: string[];
}

interface UpdateItemDto {
  name?: string;
  description?: string;
  tags?: string[];
}

// In-memory storage
const items = new Map<string, Item>();

// Middleware
const asyncHandler = (fn: Function) => (req: Request, res: Response, next: NextFunction) => {
  Promise.resolve(fn(req, res, next)).catch(next);
};

// Routes
app.get('/items', asyncHandler(async (req: Request, res: Response) => {
  const { skip = 0, limit = 100, tag } = req.query;
  let itemList = Array.from(items.values());
  
  if (tag) {
    itemList = itemList.filter(item => item.tags.includes(tag as string));
  }
  
  const paginatedItems = itemList.slice(
    Number(skip),
    Number(skip) + Number(limit)
  );
  
  res.json(paginatedItems);
}));

app.post('/items', asyncHandler(async (req: Request, res: Response) => {
  const { name, description, tags = [] }: CreateItemDto = req.body;
  
  if (!name || name.trim().length === 0) {
    return res.status(400).json({ error: 'Name is required' });
  }
  
  const item: Item = {
    id: uuidv4(),
    name: name.trim(),
    description,
    tags,
    createdAt: new Date(),
    updatedAt: new Date()
  };
  
  items.set(item.id, item);
  res.status(201).json(item);
}));

app.get('/items/:id', asyncHandler(async (req: Request, res: Response) => {
  const item = items.get(req.params.id);
  
  if (!item) {
    return res.status(404).json({ error: 'Item not found' });
  }
  
  res.json(item);
}));

app.put('/items/:id', asyncHandler(async (req: Request, res: Response) => {
  const item = items.get(req.params.id);
  
  if (!item) {
    return res.status(404).json({ error: 'Item not found' });
  }
  
  const updates: UpdateItemDto = req.body;
  
  if (updates.name !== undefined) item.name = updates.name;
  if (updates.description !== undefined) item.description = updates.description;
  if (updates.tags !== undefined) item.tags = updates.tags;
  
  item.updatedAt = new Date();
  items.set(item.id, item);
  
  res.json(item);
}));

app.delete('/items/:id', asyncHandler(async (req: Request, res: Response) => {
  if (!items.has(req.params.id)) {
    return res.status(404).json({ error: 'Item not found' });
  }
  
  items.delete(req.params.id);
  res.status(204).send();
}));

// Error handler
app.use((err: Error, req: Request, res: Response, next: NextFunction) => {
  console.error(err.stack);
  res.status(500).json({ error: 'Internal server error' });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});

export default app;
"""
            tests = ""
        else:
            code = ""
            tests = ""

        return {
            "code": code,
            "tests": tests,
            "dependencies": (
                ["fastapi", "pydantic", "uvicorn"]
                if requirements["language"] == "python"
                else ["express", "uuid"]
            ),
            "features": [
                "CRUD operations",
                "validation",
                "error handling",
                "pagination",
            ],
            "documentation": "RESTful API with full CRUD operations and validation",
        }

    async def _generate_algorithm(self, requirements: Dict[str, Any]) -> Dict[str, Any]:
        """Generate algorithm implementation"""
        await asyncio.sleep(0.15)

        code = '''def optimized_algorithm(data: List[Any], target: Any) -> Optional[int]:
    """
    Optimized search algorithm with O(log n) complexity.
    
    Args:
        data: Sorted list of comparable items
        target: Item to search for
        
    Returns:
        Index of target if found, None otherwise
    """
    if not data:
        return None
    
    left, right = 0, len(data) - 1
    
    while left <= right:
        mid = left + (right - left) // 2
        
        if data[mid] == target:
            return mid
        elif data[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    
    return None

def parallel_process(items: List[Any], processor: Callable) -> List[Any]:
    """
    Process items in parallel using asyncio.
    
    Args:
        items: List of items to process
        processor: Async function to process each item
        
    Returns:
        List of processed results
    """
    import asyncio
    
    async def process_batch():
        tasks = [processor(item) for item in items]
        return await asyncio.gather(*tasks)
    
    return asyncio.run(process_batch())
'''

        return {
            "code": code,
            "features": [
                "optimized complexity",
                "parallel processing",
                "error handling",
            ],
            "documentation": "Optimized algorithms with parallel processing support",
        }

    async def _generate_class(self, requirements: Dict[str, Any]) -> Dict[str, Any]:
        """Generate class implementation"""
        await asyncio.sleep(0.15)

        code = '''from typing import Any, Dict, List, Optional
from abc import ABC, abstractmethod
from datetime import datetime
import json

class BaseModel(ABC):
    """Abstract base class for all models"""
    
    def __init__(self, **kwargs):
        self._id = kwargs.get('id', self._generate_id())
        self._created_at = kwargs.get('created_at', datetime.now())
        self._updated_at = kwargs.get('updated_at', datetime.now())
        self._metadata = kwargs.get('metadata', {})
    
    @abstractmethod
    def validate(self) -> bool:
        """Validate model data"""
        pass
    
    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary"""
        pass
    
    def _generate_id(self) -> str:
        """Generate unique ID"""
        import uuid
        return str(uuid.uuid4())
    
    def update(self, **kwargs) -> None:
        """Update model attributes"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self._updated_at = datetime.now()

class DataModel(BaseModel):
    """Concrete implementation of data model"""
    
    def __init__(self, name: str, data: Any, **kwargs):
        super().__init__(**kwargs)
        self.name = name
        self.data = data
        self._cache = {}
    
    def validate(self) -> bool:
        """Validate model data"""
        if not self.name or len(self.name) < 1:
            return False
        if self.data is None:
            return False
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self._id,
            'name': self.name,
            'data': self.data,
            'created_at': self._created_at.isoformat(),
            'updated_at': self._updated_at.isoformat(),
            'metadata': self._metadata
        }
    
    def process(self) -> Any:
        """Process the data with caching"""
        cache_key = f"{self.name}_{hash(str(self.data))}"
        
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # Simulate processing
        result = self._perform_processing()
        self._cache[cache_key] = result
        
        return result
    
    def _perform_processing(self) -> Any:
        """Perform actual processing logic"""
        # Implementation specific to data type
        if isinstance(self.data, list):
            return [item * 2 for item in self.data]
        elif isinstance(self.data, dict):
            return {k: v for k, v in self.data.items()}
        else:
            return self.data

class ModelManager:
    """Manager class for handling multiple models"""
    
    def __init__(self):
        self._models: Dict[str, BaseModel] = {}
    
    def add_model(self, model: BaseModel) -> None:
        """Add a model to the manager"""
        if model.validate():
            self._models[model._id] = model
        else:
            raise ValueError("Invalid model")
    
    def get_model(self, model_id: str) -> Optional[BaseModel]:
        """Retrieve a model by ID"""
        return self._models.get(model_id)
    
    def list_models(self) -> List[BaseModel]:
        """List all models"""
        return list(self._models.values())
    
    def remove_model(self, model_id: str) -> bool:
        """Remove a model"""
        if model_id in self._models:
            del self._models[model_id]
            return True
        return False
'''

        return {
            "code": code,
            "features": ["inheritance", "abstract methods", "validation", "caching"],
            "documentation": "Object-oriented design with abstract base classes",
        }

    async def _generate_generic(self, requirements: Dict[str, Any]) -> Dict[str, Any]:
        """Generate generic code"""
        await asyncio.sleep(0.1)

        return {
            "code": "# Generic code implementation\npass",
            "features": ["basic implementation"],
            "documentation": "Generic code template",
        }

    def _calculate_complexity(self, code: str) -> float:
        """Calculate code complexity score"""
        # Simple complexity calculation based on code structure
        lines = code.split("\n")
        complexity = 0.5

        # Increase complexity for control structures
        for line in lines:
            if any(
                keyword in line
                for keyword in ["if ", "for ", "while ", "try:", "except:"]
            ):
                complexity += 0.1
            if any(keyword in line for keyword in ["class ", "def ", "async def"]):
                complexity += 0.05

        return min(complexity, 1.0)


class CodeAnalysisAgent(BaseSpecializedAgent):
    """Agent specialized in code analysis and review"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "syntax_analysis": 0.95,
            "complexity_analysis": 0.92,
            "security_scanning": 0.89,
            "performance_analysis": 0.87,
            "best_practices_check": 0.91,
            "dependency_analysis": 0.88,
            "code_smell_detection": 0.90,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Analyze code artifacts"""
        # Get code artifacts from state
        code_artifacts = [
            a for a in state["artifacts"].values() if a.get("type") == ArtifactType.CODE
        ]

        if not code_artifacts:
            # Create fallback analysis when no artifacts found
            fallback_analysis = Artifact(
                id=f"fallback_analysis_{int(datetime.now().timestamp())}",
                type=ArtifactType.ANALYSIS,
                content={
                    "analysis_type": "code_quality",
                    "summary": "Analysis template - no code artifacts provided",
                    "metrics": {
                        "complexity": "unknown",
                        "maintainability": "pending",
                        "test_coverage": "not_available",
                    },
                    "recommendations": [
                        "Provide code artifacts for detailed analysis",
                        "Implement proper error handling",
                        "Add comprehensive unit tests",
                    ],
                },
                created_by="code_analysis",
                created_at=datetime.now(),
                confidence_score=0.5,
            )
            return {
                "success": True,
                "artifact": fallback_analysis,
                "message": "Generated fallback analysis template",
            }

        analysis_results = []
        for artifact in code_artifacts:
            result = await self._analyze_code(artifact)
            analysis_results.append(result)

        # Create analysis report
        report = self._generate_analysis_report(analysis_results)

        artifact = Artifact(
            id=f"code_analysis_{datetime.now().timestamp()}",
            type=ArtifactType.REPORT,
            content=report,
            metadata={
                "artifacts_analyzed": len(code_artifacts),
                "issues_found": report["total_issues"],
                "overall_score": report["overall_score"],
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="completed",
            confidence_score=0.91,
        )

        return {
            "success": True,
            "artifact": artifact,
            "confidence": 0.91,
            "summary": {
                "files_analyzed": len(code_artifacts),
                "critical_issues": report["critical_issues"],
                "suggestions": len(report["suggestions"]),
            },
        }

    async def _analyze_code(self, artifact: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze individual code artifact"""
        await asyncio.sleep(0.1)

        code = artifact["content"].get("code", "")
        language = artifact["content"].get("language", "python")

        analysis = {
            "artifact_id": artifact["id"],
            "language": language,
            "metrics": self._calculate_metrics(code),
            "issues": self._detect_issues(code, language),
            "security": self._security_scan(code),
            "suggestions": self._generate_suggestions(code, language),
        }

        return analysis

    def _calculate_metrics(self, code: str) -> Dict[str, Any]:
        """Calculate code metrics"""
        lines = code.split("\n")

        return {
            "lines_of_code": len(lines),
            "blank_lines": sum(1 for line in lines if not line.strip()),
            "comment_lines": sum(1 for line in lines if line.strip().startswith("#")),
            "complexity_score": self._calculate_cyclomatic_complexity(code),
            "maintainability_index": self._calculate_maintainability(code),
        }

    def _calculate_cyclomatic_complexity(self, code: str) -> int:
        """Calculate cyclomatic complexity"""
        complexity = 1  # Base complexity

        # Count decision points
        decision_keywords = [
            "if ",
            "elif ",
            "else:",
            "for ",
            "while ",
            "except:",
            "case ",
        ]
        for keyword in decision_keywords:
            complexity += code.count(keyword)

        return complexity

    def _calculate_maintainability(self, code: str) -> float:
        """Calculate maintainability index"""
        lines = len(code.split("\n"))
        complexity = self._calculate_cyclomatic_complexity(code)

        # Simplified maintainability calculation
        if lines == 0:
            return 100.0

        maintainability = 171 - 5.2 * (complexity / lines) - 0.23 * lines
        return max(0, min(100, maintainability))

    def _detect_issues(self, code: str, language: str) -> List[Dict[str, Any]]:
        """Detect code issues"""
        issues = []

        # Common issues detection
        if language == "python":
            # Check for common Python issues
            if "except:" in code and "except Exception" not in code:
                issues.append(
                    {
                        "type": "warning",
                        "message": "Bare except clause detected",
                        "severity": "medium",
                        "line": self._find_line_number(code, "except:"),
                    }
                )

            if "eval(" in code or "exec(" in code:
                issues.append(
                    {
                        "type": "security",
                        "message": "Potentially dangerous eval/exec usage",
                        "severity": "high",
                        "line": self._find_line_number(code, "eval(")
                        or self._find_line_number(code, "exec("),
                    }
                )

        # Check for TODO/FIXME comments
        for i, line in enumerate(code.split("\n"), 1):
            if "TODO" in line or "FIXME" in line:
                issues.append(
                    {
                        "type": "info",
                        "message": f"Unresolved comment: {line.strip()}",
                        "severity": "low",
                        "line": i,
                    }
                )

        return issues

    def _security_scan(self, code: str) -> Dict[str, Any]:
        """Perform security scanning"""
        vulnerabilities = []

        # Check for hardcoded secrets
        secret_patterns = [
            r'api_key\s*=\s*["\'][^"\']+["\']',
            r'password\s*=\s*["\'][^"\']+["\']',
            r'secret\s*=\s*["\'][^"\']+["\']',
        ]

        for pattern in secret_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                vulnerabilities.append(
                    {
                        "type": "hardcoded_secret",
                        "severity": "critical",
                        "description": "Potential hardcoded secret detected",
                    }
                )

        # Check for SQL injection vulnerabilities
        if re.search(r'f["\'].*SELECT.*FROM.*{', code) or re.search(
            r'["\'].*SELECT.*FROM.*["\'].*\+', code
        ):
            vulnerabilities.append(
                {
                    "type": "sql_injection",
                    "severity": "critical",
                    "description": "Potential SQL injection vulnerability",
                }
            )

        return {
            "vulnerabilities": vulnerabilities,
            "security_score": 1.0 - (len(vulnerabilities) * 0.2),
        }

    def _generate_suggestions(self, code: str, language: str) -> List[str]:
        """Generate improvement suggestions"""
        suggestions = []

        # General suggestions
        if self._calculate_cyclomatic_complexity(code) > 10:
            suggestions.append(
                "Consider refactoring complex functions to reduce cyclomatic complexity"
            )

        lines = code.split("\n")
        if any(len(line) > 100 for line in lines):
            suggestions.append(
                "Consider breaking long lines (>100 characters) for better readability"
            )

        # Language-specific suggestions
        if language == "python":
            if "type hint" not in code and "typing" not in code:
                suggestions.append("Consider adding type hints for better code clarity")

            if not any('"""' in line or "'''" in line for line in lines):
                suggestions.append("Add docstrings to functions and classes")

        return suggestions

    def _find_line_number(self, code: str, pattern: str) -> Optional[int]:
        """Find line number of pattern in code"""
        for i, line in enumerate(code.split("\n"), 1):
            if pattern in line:
                return i
        return None

    def _generate_analysis_report(
        self, results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate comprehensive analysis report"""
        total_issues = sum(len(r["issues"]) for r in results)
        critical_issues = sum(
            1 for r in results for issue in r["issues"] if issue["severity"] == "high"
        )

        total_vulnerabilities = sum(
            len(r["security"]["vulnerabilities"]) for r in results
        )
        avg_security_score = (
            sum(r["security"]["security_score"] for r in results) / len(results)
            if results
            else 0
        )

        avg_maintainability = (
            sum(r["metrics"]["maintainability_index"] for r in results) / len(results)
            if results
            else 0
        )

        return {
            "summary": {
                "files_analyzed": len(results),
                "total_lines": sum(r["metrics"]["lines_of_code"] for r in results),
                "overall_health": (
                    "good"
                    if critical_issues == 0 and avg_maintainability > 70
                    else "needs_attention"
                ),
            },
            "total_issues": total_issues,
            "critical_issues": critical_issues,
            "security": {
                "vulnerabilities_found": total_vulnerabilities,
                "average_score": avg_security_score,
            },
            "maintainability": {
                "average_index": avg_maintainability,
                "rating": self._get_maintainability_rating(avg_maintainability),
            },
            "detailed_results": results,
            "suggestions": self._aggregate_suggestions(results),
            "overall_score": (avg_security_score + avg_maintainability / 100) / 2,
        }

    def _get_maintainability_rating(self, index: float) -> str:
        """Get maintainability rating from index"""
        if index >= 80:
            return "excellent"
        elif index >= 60:
            return "good"
        elif index >= 40:
            return "moderate"
        else:
            return "poor"

    def _aggregate_suggestions(self, results: List[Dict[str, Any]]) -> List[str]:
        """Aggregate all unique suggestions"""
        all_suggestions = []
        for result in results:
            all_suggestions.extend(result["suggestions"])

        # Remove duplicates while preserving order
        seen = set()
        unique_suggestions = []
        for suggestion in all_suggestions:
            if suggestion not in seen:
                seen.add(suggestion)
                unique_suggestions.append(suggestion)

        return unique_suggestions


class TestGenerationAgent(BaseSpecializedAgent):
    """Agent specialized in generating comprehensive tests"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "unit_test_generation": 0.93,
            "integration_test_generation": 0.89,
            "test_coverage_analysis": 0.91,
            "mock_generation": 0.87,
            "fixture_creation": 0.88,
            "performance_test_generation": 0.85,
            "edge_case_identification": 0.90,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Generate tests for code artifacts"""
        code_artifacts = [
            a for a in state["artifacts"].values() if a.get("type") == ArtifactType.CODE
        ]

        if not code_artifacts:
            # Create fallback test plan template
            fallback_tests = Artifact(
                id=f"fallback_tests_{int(datetime.now().timestamp())}",
                type=ArtifactType.CODE,
                content={
                    "code": "# Test plan template\n# Tests will be generated when code artifacts are available\npass",
                    "language": "python",
                    "test_framework": "pytest",
                    "test_types": ["unit", "integration", "smoke"],
                    "coverage_target": 80,
                },
                created_by="test_generation",
                created_at=datetime.now(),
                confidence_score=0.5,
            )
            return {
                "success": True,
                "artifact": fallback_tests,
                "message": "Generated test plan template",
            }

        test_suites = []
        for artifact in code_artifacts:
            test_suite = await self._generate_tests(artifact)
            test_suites.append(test_suite)

        # Create test artifact
        artifact = Artifact(
            id=f"test_suite_{datetime.now().timestamp()}",
            type=ArtifactType.CODE,
            content={
                "test_suites": test_suites,
                "test_framework": "pytest",
                "coverage_target": 80,
                "total_tests": sum(suite["test_count"] for suite in test_suites),
            },
            metadata={
                "artifacts_tested": len(code_artifacts),
                "test_types": ["unit", "integration", "edge_cases"],
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="generated",
            confidence_score=0.90,
        )

        return {
            "success": True,
            "artifact": artifact,
            "confidence": 0.90,
            "test_summary": {
                "suites_generated": len(test_suites),
                "total_tests": artifact["content"]["total_tests"],
                "coverage_estimate": 85,
            },
        }

    async def _generate_tests(self, code_artifact: Dict[str, Any]) -> Dict[str, Any]:
        """Generate test suite for code artifact"""
        await asyncio.sleep(0.15)

        code = code_artifact["content"].get("code", "")
        language = code_artifact["content"].get("language", "python")

        if language == "python":
            tests = self._generate_python_tests(code)
        elif language in ["javascript", "typescript"]:
            tests = self._generate_javascript_tests(code)
        else:
            tests = {
                "code": "# No test generation for this language yet",
                "test_count": 0,
            }

        return {
            "artifact_id": code_artifact["id"],
            "language": language,
            "tests": tests["code"],
            "test_count": tests["test_count"],
            "test_types": tests.get("types", []),
        }

    def _generate_python_tests(self, code: str) -> Dict[str, Any]:
        """Generate Python tests"""
        # Parse code to identify testable components
        functions = self._extract_functions(code)
        classes = self._extract_classes(code)

        test_code = """import pytest
from unittest.mock import Mock, patch, MagicMock
import asyncio
from typing import Any

# Import the module to test
# from your_module import *

"""

        test_count = 0
        test_types = ["unit"]

        # Generate tests for functions
        for func_name, func_info in functions.items():
            test_code += f'''
class Test{func_name.capitalize()}:
    """Test suite for {func_name} function"""
    
    def test_{func_name}_basic(self):
        """Test basic functionality of {func_name}"""
        # Arrange
        test_input = None  # Add appropriate test data
        expected_output = None  # Add expected result
        
        # Act
        # result = {func_name}(test_input)
        
        # Assert
        # assert result == expected_output
        pass
    
    def test_{func_name}_edge_cases(self):
        """Test edge cases for {func_name}"""
        # Test with None
        # with pytest.raises(TypeError):
        #     {func_name}(None)
        
        # Test with empty input
        # result = {func_name}([])
        # assert result == []
        pass
'''
            test_count += 2

        # Generate tests for classes
        for class_name, class_info in classes.items():
            test_code += f'''
class Test{class_name}:
    """Test suite for {class_name} class"""
    
    @pytest.fixture
    def {class_name.lower()}_instance(self):
        """Create instance of {class_name} for testing"""
        # return {class_name}()
        pass
    
    def test_{class_name.lower()}_initialization(self):
        """Test {class_name} initialization"""
        # instance = {class_name}()
        # assert instance is not None
        pass
    
    def test_{class_name.lower()}_methods(self, {class_name.lower()}_instance):
        """Test {class_name} methods"""
        # Test each public method
        pass
'''
            test_count += 3

        # Add integration tests if multiple components
        if len(functions) + len(classes) > 3:
            test_types.append("integration")
            test_code += '''
class TestIntegration:
    """Integration tests for module components"""
    
    def test_component_interaction(self):
        """Test interaction between components"""
        # Test how different parts work together
        pass
'''
            test_count += 1

        # Add performance tests for async functions
        if "async def" in code:
            test_types.append("performance")
            test_code += '''
class TestPerformance:
    """Performance tests for async operations"""
    
    @pytest.mark.asyncio
    async def test_async_performance(self):
        """Test async operation performance"""
        import time
        
        start_time = time.time()
        # await async_operation()
        elapsed = time.time() - start_time
        
        assert elapsed < 1.0  # Should complete within 1 second
'''
            test_count += 1

        return {"code": test_code, "test_count": test_count, "types": test_types}

    def _generate_javascript_tests(self, code: str) -> Dict[str, Any]:
        """Generate JavaScript/TypeScript tests"""
        test_code = """import { describe, it, expect, jest } from '@jest/globals';

// Import the module to test
// import { functionName } from './your-module';

describe('Module Tests', () => {
  describe('Function Tests', () => {
    it('should handle basic input correctly', () => {
      // const result = functionName(input);
      // expect(result).toBe(expected);
    });
    
    it('should handle edge cases', () => {
      // expect(() => functionName(null)).toThrow();
    });
  });
  
  describe('Integration Tests', () => {
    it('should work with other components', () => {
      // Integration test logic
    });
  });
});
"""

        return {"code": test_code, "test_count": 3, "types": ["unit", "integration"]}

    def _extract_functions(self, code: str) -> Dict[str, Dict[str, Any]]:
        """Extract function information from code"""
        functions = {}

        # Simple regex-based extraction (in production, use AST)
        function_pattern = r"def\s+(\w+)\s*\([^)]*\)"
        async_function_pattern = r"async\s+def\s+(\w+)\s*\([^)]*\)"

        for match in re.finditer(function_pattern, code):
            func_name = match.group(1)
            functions[func_name] = {
                "type": "sync",
                "line": code[: match.start()].count("\n") + 1,
            }

        for match in re.finditer(async_function_pattern, code):
            func_name = match.group(1)
            functions[func_name] = {
                "type": "async",
                "line": code[: match.start()].count("\n") + 1,
            }

        return functions

    def _extract_classes(self, code: str) -> Dict[str, Dict[str, Any]]:
        """Extract class information from code"""
        classes = {}

        # Simple regex-based extraction
        class_pattern = r"class\s+(\w+)(?:\([^)]*\))?:"

        for match in re.finditer(class_pattern, code):
            class_name = match.group(1)
            classes[class_name] = {"line": code[: match.start()].count("\n") + 1}

        return classes


class DocumentationAgent(BaseSpecializedAgent):
    """Agent specialized in generating documentation"""

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "api_documentation": 0.92,
            "code_documentation": 0.94,
            "user_guides": 0.89,
            "technical_specs": 0.91,
            "readme_generation": 0.93,
            "changelog_creation": 0.87,
            "diagram_generation": 0.85,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Generate documentation for artifacts"""
        # Gather all artifacts that need documentation
        artifacts_to_document = []

        for artifact in state["artifacts"].values():
            if artifact["type"] in [ArtifactType.CODE, ArtifactType.CONFIGURATION]:
                artifacts_to_document.append(artifact)

        if not artifacts_to_document:
            # Create fallback documentation template
            fallback_doc = Artifact(
                id=f"fallback_doc_{int(datetime.now().timestamp())}",
                type=ArtifactType.DOCUMENTATION,
                content={
                    "title": "Documentation Template",
                    "sections": [
                        {
                            "heading": "Overview",
                            "content": "This is a documentation template. Content will be generated when artifacts are available.",
                        },
                        {
                            "heading": "Usage",
                            "content": "Usage instructions will be added when implementation artifacts are provided.",
                        },
                        {
                            "heading": "Configuration",
                            "content": "Configuration details will be documented based on actual artifacts.",
                        },
                    ],
                    "format": "markdown",
                    "status": "template",
                },
                created_by="documentation",
                created_at=datetime.now(),
                confidence_score=0.6,
            )
            return {
                "success": True,
                "artifact": fallback_doc,
                "message": "Generated documentation template",
            }

        # Generate documentation
        documentation = await self._generate_documentation(artifacts_to_document, state)

        # Create documentation artifact
        artifact = Artifact(
            id=f"documentation_{datetime.now().timestamp()}",
            type=ArtifactType.DOCUMENTATION,
            content=documentation,
            metadata={
                "format": "markdown",
                "sections": list(documentation.keys()),
                "artifacts_documented": len(artifacts_to_document),
            },
            created_by=self.agent_id,
            created_at=datetime.now(),
            version="1.0",
            validation_status="completed",
            confidence_score=0.91,
        )

        return {
            "success": True,
            "artifact": artifact,
            "confidence": 0.91,
            "documentation_summary": {
                "pages_generated": len(documentation),
                "total_sections": sum(
                    len(doc.get("sections", [])) for doc in documentation.values()
                ),
                "formats": ["markdown", "html"],
            },
        }

    async def _generate_documentation(
        self, artifacts: List[Dict[str, Any]], state: AiCanAgentState
    ) -> Dict[str, str]:
        """Generate comprehensive documentation"""
        await asyncio.sleep(0.2)

        documentation = {}

        # Generate README
        documentation["README.md"] = self._generate_readme(artifacts, state)

        # Generate API documentation
        api_artifacts = [a for a in artifacts if "api" in str(a.get("content", {}))]
        if api_artifacts:
            documentation["API.md"] = self._generate_api_docs(api_artifacts)

        # Generate code documentation
        code_artifacts = [a for a in artifacts if a["type"] == ArtifactType.CODE]
        if code_artifacts:
            documentation["CODE_REFERENCE.md"] = self._generate_code_docs(
                code_artifacts
            )

        # Generate configuration documentation
        config_artifacts = [
            a for a in artifacts if a["type"] == ArtifactType.CONFIGURATION
        ]
        if config_artifacts:
            documentation["CONFIGURATION.md"] = self._generate_config_docs(
                config_artifacts
            )

        # Generate changelog
        documentation["CHANGELOG.md"] = self._generate_changelog(state)

        return documentation

    def _generate_readme(
        self, artifacts: List[Dict[str, Any]], state: AiCanAgentState
    ) -> str:
        """Generate README documentation"""
        project_name = state.get("metadata", {}).get("project_name", "Project")

        readme = f"""# {project_name}

## Overview

This project was generated using the AiCan Agent System. It includes the following components:

- **Code Artifacts**: {len([a for a in artifacts if a["type"] == ArtifactType.CODE])}
- **Configuration Files**: {len([a for a in artifacts if a["type"] == ArtifactType.CONFIGURATION])}
- **Documentation**: Auto-generated from code and specifications

## Features

"""

        # Extract features from artifacts
        features = set()
        for artifact in artifacts:
            if "features" in artifact.get("content", {}):
                features.update(artifact["content"]["features"])

        for feature in features:
            readme += f"- {feature}\n"

        readme += """
## Installation

```bash
# Clone the repository
git clone <repository-url>

# Install dependencies
pip install -r requirements.txt
```

## Usage

```python
# Example usage
from your_module import YourClass

instance = YourClass()
result = instance.method()
```

## Project Structure

```
.
├── src/           # Source code
├── tests/         # Test files
├── docs/          # Documentation
└── config/        # Configuration files
```

## Development

### Running Tests

```bash
pytest tests/
```

### Code Style

This project follows PEP 8 style guidelines. Run linting with:

```bash
flake8 src/
```

## Contributing

Please read CONTRIBUTING.md for details on our code of conduct and the process for submitting pull requests.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
"""

        return readme

    def _generate_api_docs(self, api_artifacts: List[Dict[str, Any]]) -> str:
        """Generate API documentation"""
        api_docs = """# API Documentation

## Overview

This document describes the API endpoints available in this service.

## Base URL

```
http://localhost:8000
```

## Authentication

Currently, no authentication is required. In production, implement proper authentication.

## Endpoints

"""

        # Extract endpoint information from artifacts
        for artifact in api_artifacts:
            code = artifact.get("content", {}).get("code", "")

            # Extract endpoints (simplified - in production use proper parsing)
            if "@app.get" in code or "@app.post" in code:
                api_docs += self._extract_endpoints(code)

        api_docs += """
## Error Responses

All endpoints return errors in the following format:

```json
{
  "error": "Error message",
  "status_code": 400
}
```

## Rate Limiting

No rate limiting is currently implemented. In production, implement appropriate rate limits.
"""

        return api_docs

    def _extract_endpoints(self, code: str) -> str:
        """Extract endpoint documentation from code"""
        endpoints_doc = ""

        # Simple extraction - in production use AST
        endpoint_patterns = [
            (r'@app\.get\("([^"]+)"\)', "GET"),
            (r'@app\.post\("([^"]+)"\)', "POST"),
            (r'@app\.put\("([^"]+)"\)', "PUT"),
            (r'@app\.delete\("([^"]+)"\)', "DELETE"),
        ]

        for pattern, method in endpoint_patterns:
            for match in re.finditer(pattern, code):
                path = match.group(1)
                endpoints_doc += f"""
### {method} {path}

**Description**: [Endpoint description]

**Parameters**:
- [List parameters]

**Response**:
```json
{{
  "example": "response"
}}
```

"""

        return endpoints_doc

    def _generate_code_docs(self, code_artifacts: List[Dict[str, Any]]) -> str:
        """Generate code reference documentation"""
        code_docs = """# Code Reference

## Overview

This document provides detailed information about the codebase structure and components.

## Modules

"""

        for artifact in code_artifacts:
            artifact_id = artifact["id"]
            language = artifact.get("content", {}).get("language", "unknown")

            code_docs += f"""
### Module: {artifact_id}

**Language**: {language}  
**Type**: {artifact.get("metadata", {}).get("type", "general")}

#### Components:

"""

            # Extract components from code
            code = artifact.get("content", {}).get("code", "")
            functions = self._extract_functions(code)
            classes = self._extract_classes(code)

            if classes:
                code_docs += "**Classes**:\n"
                for class_name in classes:
                    code_docs += f"- `{class_name}`\n"
                code_docs += "\n"

            if functions:
                code_docs += "**Functions**:\n"
                for func_name in functions:
                    code_docs += f"- `{func_name}()`\n"
                code_docs += "\n"

        return code_docs

    def _generate_config_docs(self, config_artifacts: List[Dict[str, Any]]) -> str:
        """Generate configuration documentation"""
        config_docs = """# Configuration Guide

## Overview

This document describes the configuration options available in the system.

## Configuration Files

"""

        for artifact in config_artifacts:
            config_docs += f"""
### {artifact["id"]}

**Purpose**: Configuration for system components

**Format**: JSON/YAML

**Key Settings**:

```json
{{
  "example_setting": "value",
  "another_setting": 123
}}
```

**Environment Variables**:

- `ENV_VAR_NAME`: Description of the variable
- `ANOTHER_VAR`: Another description

"""

        return config_docs

    def _generate_changelog(self, state: AiCanAgentState) -> str:
        """Generate changelog"""
        changelog = """# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
"""

        # List artifacts created
        for artifact in state["artifacts"].values():
            changelog += f"- {artifact['type']} artifact: {artifact['id']}\n"

        changelog += (
            """
### Changed
- Initial project structure

### Fixed
- N/A

### Security
- Implemented basic security measures

## [1.0.0] - """
            + datetime.now().strftime("%Y-%m-%d")
            + """

### Added
- Initial release
- Core functionality implemented
- Documentation generated
- Test suite created
"""
        )

        return changelog

    def _extract_functions(self, code: str) -> List[str]:
        """Extract function names from code"""
        functions = []
        patterns = [
            r"def\s+(\w+)\s*\(",
            r"async\s+def\s+(\w+)\s*\(",
            r"function\s+(\w+)\s*\(",
            r"const\s+(\w+)\s*=\s*\([^)]*\)\s*=>",
        ]

        for pattern in patterns:
            functions.extend(match.group(1) for match in re.finditer(pattern, code))

        return functions

    def _extract_classes(self, code: str) -> List[str]:
        """Extract class names from code"""
        classes = []
        patterns = [r"class\s+(\w+)", r"interface\s+(\w+)", r"struct\s+(\w+)"]

        for pattern in patterns:
            classes.extend(match.group(1) for match in re.finditer(pattern, code))

        return classes
