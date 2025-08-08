"""OpenAI Integration Agent for AiCan"""

from typing import Dict, Any, Optional
import asyncio
from openai import AsyncOpenAI
import os
import logging
from pathlib import Path


class OpenAIIntegrationAgent:
    """Agent for integrating OpenAI capabilities into AiCan workflows"""
    
    def __init__(self):
        self.name = "OpenAI Integration Agent"
        self.description = "Integrates OpenAI GPT models with AiCan workflows"
        self.client = None
        self.model = "gpt-4-turbo-preview"
        self.logger = logging.getLogger(__name__)
        self._load_env_variables()
    
    def _load_env_variables(self):
        """Load environment variables from .env file"""
        # Find the project root (look for .env file)
        current_path = Path(__file__).parent
        while current_path != current_path.parent:
            env_file = current_path / ".env"
            if env_file.exists():
                with open(env_file, 'r') as f:
                    for line in f:
                        if line.strip() and not line.startswith('#') and '=' in line:
                            key, value = line.strip().split('=', 1)
                            os.environ[key] = value
                break
            current_path = current_path.parent
        
    async def initialize(self) -> bool:
        """Initialize OpenAI client"""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            self.logger.error("OPENAI_API_KEY not found")
            return False
            
        self.client = AsyncOpenAI(api_key=api_key)
        self.logger.info("OpenAI client initialized")
        return True
    
    async def generate_code(self, prompt: str, language: str = "python") -> str:
        """Generate code using OpenAI"""
        if not self.client:
            await self.initialize()
            
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": f"You are a {language} code generator."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    
    async def refactor_code(self, code: str, instructions: str) -> str:
        """Refactor code using OpenAI"""
        if not self.client:
            await self.initialize()
            
        prompt = f"""Refactor the following code according to these instructions:
{instructions}

Code:
{code}

Provide only the refactored code without explanations."""
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a code refactoring expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    
    async def generate_tests(self, code: str, framework: str = "pytest") -> str:
        """Generate tests for code using OpenAI"""
        if not self.client:
            await self.initialize()
            
        prompt = f"""Generate comprehensive {framework} tests for the following code:

{code}

Include edge cases and error handling tests."""
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": f"You are a {framework} test generator."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.5,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    
    async def document_code(self, code: str, style: str = "google") -> str:
        """Generate documentation for code using OpenAI"""
        if not self.client:
            await self.initialize()
            
        prompt = f"""Add comprehensive {style}-style documentation to the following code:

{code}

Include docstrings, type hints, and inline comments where appropriate."""
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": f"You are a documentation expert using {style} style."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process OpenAI-related tasks"""
        task_type = task.get("type")
        
        if task_type == "generate_code":
            result = await self.generate_code(
                task.get("prompt"),
                task.get("language", "python")
            )
        elif task_type == "refactor":
            result = await self.refactor_code(
                task.get("code"),
                task.get("instructions")
            )
        elif task_type == "generate_tests":
            result = await self.generate_tests(
                task.get("code"),
                task.get("framework", "pytest")
            )
        elif task_type == "document":
            result = await self.document_code(
                task.get("code"),
                task.get("style", "google")
            )
        else:
            result = "Unknown task type"
        
        return {
            "status": "completed",
            "result": result,
            "task_type": task_type
        }
