#!/usr/bin/env python3
"""
Enhanced OpenAI Integration Agent with Performance Optimizations
Includes caching, rate limiting, error resilience, and advanced features
"""

from typing import Dict, Any, Optional, List
import asyncio
import os
import logging
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from openai import AsyncOpenAI
import hashlib
import aiofiles
from dataclasses import dataclass, asdict
from collections import defaultdict


@dataclass
class CacheEntry:
    """Cache entry for OpenAI responses"""
    content: str
    timestamp: datetime
    tokens_used: int
    model: str


class RateLimiter:
    """Simple rate limiter for API requests"""
    
    def __init__(self, max_requests: int = 60, time_window: int = 60):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = []
        
    async def acquire(self):
        """Acquire rate limit slot"""
        now = time.time()
        # Remove old requests
        self.requests = [req_time for req_time in self.requests 
                        if now - req_time < self.time_window]
        
        if len(self.requests) >= self.max_requests:
            sleep_time = self.time_window - (now - self.requests[0])
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
                
        self.requests.append(now)


class EnhancedOpenAIIntegrationAgent:
    """Enhanced OpenAI Integration Agent with performance optimizations"""
    
    def __init__(self, cache_dir: Optional[Path] = None):
        self.name = "Enhanced OpenAI Integration Agent"
        self.description = "High-performance OpenAI integration with caching, rate limiting, and resilience"
        self.client = None
        self.model = "gpt-4o-mini"  # Use faster, cheaper model by default
        self.logger = logging.getLogger(__name__)
        
        # Performance features
        self.cache_dir = cache_dir or Path(__file__).parent / "openai_cache"
        self.cache_dir.mkdir(exist_ok=True)
        self.cache = {}
        self.rate_limiter = RateLimiter(max_requests=50, time_window=60)
        
        # Statistics
        self.stats = {
            "requests_made": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "errors": 0,
            "total_tokens": 0
        }
        
        self._load_env_variables()
        
    def _load_env_variables(self):
        """Load environment variables from .env file"""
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
        """Initialize OpenAI client with error handling"""
        try:
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                self.logger.error("OPENAI_API_KEY not found")
                return False
                
            self.client = AsyncOpenAI(api_key=api_key)
            
            # Load cache from disk
            await self._load_cache()
            
            self.logger.info("Enhanced OpenAI client initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize client: {e}")
            return False
            
    def _get_cache_key(self, prompt: str, model: str, temperature: float = 0.7) -> str:
        """Generate cache key for request"""
        content = f"{prompt}:{model}:{temperature}"
        return hashlib.md5(content.encode()).hexdigest()
        
    async def _load_cache(self):
        """Load cache from disk"""
        cache_file = self.cache_dir / "cache.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    for key, entry_data in data.items():
                        entry_data['timestamp'] = datetime.fromisoformat(entry_data['timestamp'])
                        self.cache[key] = CacheEntry(**entry_data)
                self.logger.info(f"Loaded {len(self.cache)} entries from cache")
            except Exception as e:
                self.logger.warning(f"Failed to load cache: {e}")
                
    async def _save_cache(self):
        """Save cache to disk"""
        cache_file = self.cache_dir / "cache.json"
        try:
            # Convert cache entries to serializable format
            cache_data = {}
            for key, entry in self.cache.items():
                cache_data[key] = asdict(entry)
                cache_data[key]['timestamp'] = entry.timestamp.isoformat()
                
            with open(cache_file, 'w') as f:
                json.dump(cache_data, f, indent=2)
        except Exception as e:
            self.logger.warning(f"Failed to save cache: {e}")
            
    def _is_cache_valid(self, entry: CacheEntry, max_age_hours: int = 24) -> bool:
        """Check if cache entry is still valid"""
        age = datetime.now() - entry.timestamp
        return age < timedelta(hours=max_age_hours)
        
    async def _make_openai_request(self, messages: List[Dict], temperature: float = 0.7, 
                                  max_tokens: int = 2000) -> str:
        """Make OpenAI request with rate limiting and error handling"""
        if not self.client:
            await self.initialize()
            
        await self.rate_limiter.acquire()
        
        for attempt in range(3):  # Retry up to 3 times
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                
                self.stats["requests_made"] += 1
                self.stats["total_tokens"] += response.usage.total_tokens
                
                return response.choices[0].message.content
                
            except Exception as e:
                self.stats["errors"] += 1
                self.logger.warning(f"OpenAI request attempt {attempt + 1} failed: {e}")
                if attempt == 2:  # Last attempt
                    raise
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
                
    async def generate_code(self, prompt: str, language: str = "python", 
                           use_cache: bool = True, temperature: float = 0.7) -> str:
        """Generate code with caching and optimizations"""
        # Check cache first
        cache_key = self._get_cache_key(f"generate_code:{prompt}:{language}", self.model, temperature)
        
        if use_cache and cache_key in self.cache:
            entry = self.cache[cache_key]
            if self._is_cache_valid(entry):
                self.stats["cache_hits"] += 1
                self.logger.info("Cache hit for code generation")
                return entry.content
                
        self.stats["cache_misses"] += 1
        
        messages = [
            {"role": "system", "content": f"You are an expert {language} developer. Generate clean, efficient, well-documented code."},
            {"role": "user", "content": prompt}
        ]
        
        try:
            content = await self._make_openai_request(messages, temperature)
            
            # Cache the result
            if use_cache:
                self.cache[cache_key] = CacheEntry(
                    content=content,
                    timestamp=datetime.now(),
                    tokens_used=len(content.split()),  # Approximate
                    model=self.model
                )
                await self._save_cache()
                
            return content
            
        except Exception as e:
            self.logger.error(f"Code generation failed: {e}")
            raise
            
    async def generate_batch_code(self, prompts: List[Dict[str, str]], 
                                 max_concurrent: int = 3) -> List[Dict[str, Any]]:
        """Generate multiple code snippets concurrently"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def generate_single(prompt_data: Dict[str, str]) -> Dict[str, Any]:
            async with semaphore:
                try:
                    result = await self.generate_code(
                        prompt_data["prompt"], 
                        prompt_data.get("language", "python")
                    )
                    return {
                        "prompt": prompt_data["prompt"],
                        "language": prompt_data.get("language", "python"),
                        "result": result,
                        "status": "success"
                    }
                except Exception as e:
                    return {
                        "prompt": prompt_data["prompt"],
                        "language": prompt_data.get("language", "python"),
                        "error": str(e),
                        "status": "error"
                    }
                    
        tasks = [generate_single(prompt_data) for prompt_data in prompts]
        results = await asyncio.gather(*tasks)
        return results
        
    async def smart_refactor(self, code: str, instructions: str, 
                           analyze_complexity: bool = True) -> Dict[str, Any]:
        """Advanced refactoring with complexity analysis"""
        if analyze_complexity:
            # First analyze the code complexity
            analysis_prompt = f"""Analyze this code for complexity, maintainability, and potential issues:

{code}

Provide a JSON response with:
- complexity_score (1-10)
- maintainability_issues
- performance_concerns
- security_issues
- recommended_improvements
"""
            
            analysis = await self._make_openai_request([
                {"role": "system", "content": "You are a code analysis expert. Always respond in valid JSON format."},
                {"role": "user", "content": analysis_prompt}
            ])
            
            # Then refactor based on analysis
            refactor_prompt = f"""Refactor the following code according to these instructions: {instructions}

Original code:
{code}

Code analysis:
{analysis}

Provide only the refactored code, following best practices identified in the analysis."""
            
            refactored_code = await self._make_openai_request([
                {"role": "system", "content": "You are a code refactoring expert."},
                {"role": "user", "content": refactor_prompt}
            ], temperature=0.3)
            
            return {
                "refactored_code": refactored_code,
                "analysis": analysis,
                "original_code": code
            }
            
        else:
            # Simple refactoring
            refactored_code = await self.refactor_code(code, instructions)
            return {
                "refactored_code": refactored_code,
                "original_code": code
            }
            
    async def refactor_code(self, code: str, instructions: str) -> str:
        """Refactor code with caching"""
        cache_key = self._get_cache_key(f"refactor:{code}:{instructions}", self.model)
        
        if cache_key in self.cache:
            entry = self.cache[cache_key]
            if self._is_cache_valid(entry):
                self.stats["cache_hits"] += 1
                return entry.content
                
        self.stats["cache_misses"] += 1
        
        messages = [
            {"role": "system", "content": "You are a code refactoring expert. Focus on maintainability, performance, and best practices."},
            {"role": "user", "content": f"""Refactor this code according to these instructions: {instructions}

Code:
{code}

Provide only the refactored code without explanations."""}
        ]
        
        content = await self._make_openai_request(messages, temperature=0.3)
        
        # Cache result
        self.cache[cache_key] = CacheEntry(
            content=content,
            timestamp=datetime.now(),
            tokens_used=len(content.split()),
            model=self.model
        )
        await self._save_cache()
        
        return content
        
    async def generate_comprehensive_tests(self, code: str, framework: str = "pytest", 
                                         coverage_target: int = 90) -> Dict[str, str]:
        """Generate comprehensive test suite with different test types"""
        # Generate unit tests
        unit_tests = await self._make_openai_request([
            {"role": "system", "content": f"You are a {framework} expert. Create comprehensive unit tests."},
            {"role": "user", "content": f"""Generate comprehensive unit tests for this code targeting {coverage_target}% coverage:

{code}

Include:
- Happy path tests
- Edge cases
- Error conditions
- Boundary value tests"""}
        ])
        
        # Generate integration tests
        integration_tests = await self._make_openai_request([
            {"role": "system", "content": f"You are a {framework} expert. Create integration tests."},
            {"role": "user", "content": f"""Generate integration tests for this code:

{code}

Focus on how this code interacts with external systems, databases, APIs, etc."""}
        ])
        
        # Generate performance tests
        performance_tests = await self._make_openai_request([
            {"role": "system", "content": "You are a performance testing expert."},
            {"role": "user", "content": f"""Generate performance tests for this code:

{code}

Include benchmarks, load tests, and memory usage tests."""}
        ])
        
        return {
            "unit_tests": unit_tests,
            "integration_tests": integration_tests,
            "performance_tests": performance_tests
        }
        
    async def generate_api_documentation(self, code: str, format_type: str = "openapi") -> str:
        """Generate API documentation in various formats"""
        cache_key = self._get_cache_key(f"api_docs:{code}:{format_type}", self.model)
        
        if cache_key in self.cache:
            entry = self.cache[cache_key]
            if self._is_cache_valid(entry):
                self.stats["cache_hits"] += 1
                return entry.content
                
        self.stats["cache_misses"] += 1
        
        messages = [
            {"role": "system", "content": f"You are an API documentation expert. Generate {format_type} documentation."},
            {"role": "user", "content": f"""Generate comprehensive {format_type} documentation for this code:

{code}

Include:
- All endpoints/functions
- Parameters and return types  
- Examples
- Error codes
- Authentication requirements"""}
        ]
        
        content = await self._make_openai_request(messages)
        
        # Cache result
        self.cache[cache_key] = CacheEntry(
            content=content,
            timestamp=datetime.now(),
            tokens_used=len(content.split()),
            model=self.model
        )
        await self._save_cache()
        
        return content
        
    async def code_security_scan(self, code: str, language: str = "python") -> Dict[str, Any]:
        """Perform security analysis on code"""
        security_prompt = f"""Perform a comprehensive security analysis of this {language} code:

{code}

Identify:
1. Security vulnerabilities (SQL injection, XSS, etc.)
2. Input validation issues
3. Authentication/authorization problems
4. Data exposure risks
5. Cryptographic issues
6. Dependency vulnerabilities

Provide response in JSON format with:
- vulnerability_count
- critical_issues (array)
- medium_issues (array)
- recommendations (array)
- security_score (1-10)"""

        analysis = await self._make_openai_request([
            {"role": "system", "content": "You are a cybersecurity expert. Always respond in valid JSON format."},
            {"role": "user", "content": security_prompt}
        ])
        
        try:
            return json.loads(analysis)
        except json.JSONDecodeError:
            return {"error": "Failed to parse security analysis", "raw_response": analysis}
            
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics"""
        cache_hit_rate = (self.stats["cache_hits"] / 
                         (self.stats["cache_hits"] + self.stats["cache_misses"]) * 100 
                         if (self.stats["cache_hits"] + self.stats["cache_misses"]) > 0 else 0)
        
        return {
            **self.stats,
            "cache_hit_rate": f"{cache_hit_rate:.1f}%",
            "cache_size": len(self.cache),
            "uptime": datetime.now().isoformat()
        }
        
    async def cleanup_cache(self, max_age_hours: int = 168):  # 1 week
        """Clean up old cache entries"""
        before_count = len(self.cache)
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        self.cache = {key: entry for key, entry in self.cache.items()
                     if entry.timestamp > cutoff_time}
        
        after_count = len(self.cache)
        removed_count = before_count - after_count
        
        if removed_count > 0:
            await self._save_cache()
            self.logger.info(f"Cleaned up {removed_count} old cache entries")
            
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of the integration"""
        try:
            # Test basic functionality
            test_response = await self.generate_code("print('health check')", "python", use_cache=False)
            
            return {
                "status": "healthy",
                "api_connection": "ok",
                "cache_status": "ok",
                "stats": self.get_performance_stats(),
                "test_response_length": len(test_response)
            }
        except Exception as e:
            return {
                "status": "unhealthy", 
                "error": str(e),
                "stats": self.get_performance_stats()
            }


async def demo_enhanced_features():
    """Demonstrate enhanced features"""
    print("🚀 Enhanced OpenAI Integration Demo")
    print("=" * 50)
    
    agent = EnhancedOpenAIIntegrationAgent()
    await agent.initialize()
    
    # Demo 1: Cached code generation
    print("\n🎯 Demo 1: Cached Code Generation")
    start_time = time.time()
    result1 = await agent.generate_code("Create a binary search function", "python")
    first_time = time.time() - start_time
    
    start_time = time.time()
    result2 = await agent.generate_code("Create a binary search function", "python")
    cached_time = time.time() - start_time
    
    print(f"  First request: {first_time:.2f}s")
    print(f"  Cached request: {cached_time:.2f}s")
    print(f"  Speedup: {first_time/cached_time:.1f}x faster")
    
    # Demo 2: Batch processing
    print("\n🔄 Demo 2: Batch Processing")
    prompts = [
        {"prompt": "Create a sorting function", "language": "python"},
        {"prompt": "Create a hash table", "language": "python"},
        {"prompt": "Create a REST API endpoint", "language": "python"}
    ]
    
    batch_results = await agent.generate_batch_code(prompts, max_concurrent=2)
    print(f"  Generated {len(batch_results)} code snippets concurrently")
    
    # Demo 3: Security scan
    print("\n🔒 Demo 3: Security Scan")
    test_code = """
def login(username, password):
    query = f"SELECT * FROM users WHERE username='{username}' AND os.getenv("PASSWORD", "default_value")"
    return execute_query(query)
"""
    security_report = await agent.code_security_scan(test_code)
    print(f"  Security analysis completed")
    
    # Show stats
    print("\n📊 Performance Stats:")
    stats = agent.get_performance_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
        
    print("\n✅ Enhanced demo completed!")


if __name__ == "__main__":
    asyncio.run(demo_enhanced_features())