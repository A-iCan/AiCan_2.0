"""OpenAI Integration Agent for AiCan - Updated for OpenAI v1.99.1"""

import asyncio
import logging
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from openai import AsyncOpenAI


class OpenAIIntegrationAgent:
    """Agent for integrating OpenAI capabilities into AiCan workflows"""

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        temperature: float = 0.7,
        max_tokens: int = 4000,
    ):
        self.name = "OpenAI Integration Agent"
        self.description = "Integrates OpenAI GPT models with AiCan workflows"
        self.client = None
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.logger = logging.getLogger(__name__)
        self.request_count = 0
        self.last_request_time = None

        # Supported models for different use cases
        self.models = {
            "fast": "gpt-4o-mini",
            "balanced": "gpt-4o",
            "powerful": "gpt-4-turbo",
            "legacy": "gpt-3.5-turbo",
        }

        self._load_env_variables()

    def _load_env_variables(self):
        """Load environment variables from .env file"""
        # Load .env file from project root
        load_dotenv()

    async def initialize(self) -> bool:
        """Initialize OpenAI client with enhanced error handling"""
        try:
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                self.logger.error("OPENAI_API_KEY not found in environment variables")
                return False

            # Validate API key format (basic check)
            if len(api_key) < 20 or not api_key.startswith("sk-"):
                self.logger.warning("API key format appears invalid")

            self.client = AsyncOpenAI(api_key=api_key)

            # Test connection with a simple request
            try:
                await self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": "Hello"}],
                    max_tokens=5,
                )
                self.logger.info(
                    f"OpenAI client initialized successfully with model: {self.model}"
                )
                return True
            except Exception as e:
                self.logger.error(f"Failed to test OpenAI connection: {e}")
                return False

        except Exception as e:
            self.logger.error(f"Failed to initialize OpenAI client: {e}")
            return False

    async def _make_request(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        retries: int = 3,
    ) -> str:
        """Make OpenAI API request with retry logic and rate limiting"""
        if not self.client:
            if not await self.initialize():
                raise Exception("Failed to initialize OpenAI client")

        # Rate limiting - simple implementation
        if self.last_request_time:
            time_since_last = time.time() - self.last_request_time
            if time_since_last < 0.1:  # 100ms between requests
                await asyncio.sleep(0.1 - time_since_last)

        model = model or self.model
        temperature = temperature or self.temperature
        max_tokens = max_tokens or self.max_tokens

        for attempt in range(retries):
            try:
                self.last_request_time = time.time()
                self.request_count += 1

                response = await self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=30.0,  # 30 second timeout
                )

                return response.choices[0].message.content

            except Exception as e:
                self.logger.warning(
                    f"OpenAI request failed (attempt {attempt + 1}/{retries}): {e}"
                )
                if attempt == retries - 1:
                    raise e
                await asyncio.sleep(2**attempt)  # Exponential backoff

    async def generate_code(
        self, prompt: str, language: str = "python", model: Optional[str] = None
    ) -> str:
        """Generate code using OpenAI with enhanced prompting"""
        system_prompt = f"""You are an expert {language} developer. Generate clean, efficient, and well-documented code.

Requirements:
- Use best practices for {language}
- Include proper error handling
- Add meaningful comments
- Follow PEP 8 style guidelines (for Python)
- Make the code production-ready

Generate only the code without explanations unless specifically requested."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        return await self._make_request(messages, model=model, temperature=0.3)

    async def refactor_code(
        self, code: str, instructions: str, model: Optional[str] = None
    ) -> str:
        """Refactor code using OpenAI with analysis"""
        system_prompt = """You are a code refactoring expert. Analyze the provided code and refactor it according to the instructions.

Focus on:
- Improving readability and maintainability
- Optimizing performance where possible
- Following best practices
- Maintaining functionality
- Adding proper error handling

Provide only the refactored code without explanations."""

        prompt = f"""Refactor the following code according to these instructions:
{instructions}

Code to refactor:
```{code}```

Provide the refactored code:"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        return await self._make_request(messages, model=model, temperature=0.2)

    async def generate_tests(
        self, code: str, framework: str = "pytest", model: Optional[str] = None
    ) -> str:
        """Generate comprehensive tests for code using OpenAI"""
        system_prompt = f"""You are a {framework} testing expert. Generate comprehensive, well-structured tests.

Requirements:
- Cover all code paths and edge cases
- Include positive and negative test cases
- Test error conditions and exceptions
- Use proper test naming conventions
- Include setup and teardown if needed
- Aim for high test coverage
- Use mocking where appropriate

Generate only the test code with minimal comments."""

        prompt = f"""Generate comprehensive {framework} tests for the following code:

```{code}```

Include tests for:
- Normal operation
- Edge cases
- Error conditions
- Boundary values
- Invalid inputs"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        return await self._make_request(messages, model=model, temperature=0.4)

    async def document_code(
        self, code: str, style: str = "google", model: Optional[str] = None
    ) -> str:
        """Generate documentation for code using OpenAI"""
        system_prompt = f"""You are a documentation expert. Add comprehensive {style}-style documentation to the provided code.

Requirements:
- Add detailed docstrings for all functions and classes
- Include type hints where appropriate
- Add inline comments for complex logic
- Follow {style} documentation style
- Include parameter descriptions
- Document return values and exceptions
- Add usage examples where helpful

Provide the documented code with all improvements."""

        prompt = f"""Add comprehensive {style}-style documentation to the following code:

```{code}```

Include:
- Function/class docstrings
- Type hints
- Inline comments
- Parameter documentation
- Return value documentation
- Usage examples where appropriate"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        return await self._make_request(messages, model=model, temperature=0.2)

    async def analyze_code(
        self, code: str, analysis_type: str = "security", model: Optional[str] = None
    ) -> str:
        """Analyze code for various aspects (security, performance, etc.)"""
        analysis_prompts = {
            "security": "Analyze this code for security vulnerabilities, potential exploits, and security best practices.",
            "performance": "Analyze this code for performance issues, bottlenecks, and optimization opportunities.",
            "maintainability": "Analyze this code for maintainability issues, code smells, and refactoring opportunities.",
            "accessibility": "Analyze this code for accessibility issues and compliance with accessibility standards.",
            "comprehensive": "Provide a comprehensive analysis covering security, performance, maintainability, and best practices.",
        }

        system_prompt = """You are a code analysis expert. Provide detailed, actionable analysis of the provided code.

Focus on:
- Identifying specific issues
- Providing concrete recommendations
- Explaining the impact of issues
- Suggesting specific fixes
- Rating severity of issues

Provide a structured analysis with clear sections."""

        prompt = f"""{analysis_prompts.get(analysis_type, analysis_prompts['comprehensive'])}

Code to analyze:
```{code}```

Provide a detailed analysis:"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        return await self._make_request(messages, model=model, temperature=0.3)

    async def generate_api_docs(
        self, code: str, format_type: str = "openapi", model: Optional[str] = None
    ) -> str:
        """Generate API documentation from code"""
        system_prompt = f"""You are an API documentation expert. Generate {format_type.upper()} documentation from the provided code.

Requirements:
- Identify all API endpoints
- Document request/response schemas
- Include authentication requirements
- Add usage examples
- Document error responses
- Follow {format_type.upper()} specification standards

Generate complete, production-ready documentation."""

        prompt = f"""Generate {format_type.upper()} documentation for the following API code:

```{code}```

Include:
- All endpoints with HTTP methods
- Request/response schemas
- Authentication details
- Error codes and responses
- Usage examples
- Complete specification"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]

        return await self._make_request(messages, model=model, temperature=0.2)

    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process OpenAI-related tasks with enhanced error handling"""
        start_time = time.time()

        try:
            task_type = task.get("type")
            model = task.get("model")

            if task_type == "generate_code":
                result = await self.generate_code(
                    task.get("prompt"), task.get("language", "python"), model=model
                )
            elif task_type == "refactor":
                result = await self.refactor_code(
                    task.get("code"), task.get("instructions"), model=model
                )
            elif task_type == "generate_tests":
                result = await self.generate_tests(
                    task.get("code"), task.get("framework", "pytest"), model=model
                )
            elif task_type == "document":
                result = await self.document_code(
                    task.get("code"), task.get("style", "google"), model=model
                )
            elif task_type == "analyze":
                result = await self.analyze_code(
                    task.get("code"),
                    task.get("analysis_type", "comprehensive"),
                    model=model,
                )
            elif task_type == "generate_api_docs":
                result = await self.generate_api_docs(
                    task.get("code"), task.get("format_type", "openapi"), model=model
                )
            else:
                raise ValueError(f"Unknown task type: {task_type}")

            execution_time = time.time() - start_time

            return {
                "status": "completed",
                "result": result,
                "task_type": task_type,
                "execution_time": execution_time,
                "model_used": model or self.model,
                "request_count": self.request_count,
            }

        except Exception as e:
            execution_time = time.time() - start_time
            self.logger.error(f"Task failed: {e}")

            return {
                "status": "failed",
                "error": str(e),
                "task_type": task.get("type"),
                "execution_time": execution_time,
                "model_used": model or self.model,
                "request_count": self.request_count,
            }

    def get_stats(self) -> Dict[str, Any]:
        """Get agent statistics"""
        return {
            "name": self.name,
            "model": self.model,
            "request_count": self.request_count,
            "last_request_time": self.last_request_time,
            "supported_models": list(self.models.keys()),
        }

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on OpenAI integration"""
        try:
            if not self.client:
                await self.initialize()

            # Test with a simple request
            response = await self._make_request(
                [{"role": "user", "content": "Health check"}], max_tokens=5
            )

            return {
                "status": "healthy",
                "model": self.model,
                "request_count": self.request_count,
                "response_received": bool(response),
            }

        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "model": self.model,
                "request_count": self.request_count,
            }
