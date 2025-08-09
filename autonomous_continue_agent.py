#!/usr/bin/env python3
"""
Autonomous Continue Agent System
Automatically prompts AI models to continue without human intervention
Supports both web-based UIs and API-based usage
"""

import asyncio
import json
import logging
import signal
import sys
import time
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
import threading
from concurrent.futures import ThreadPoolExecutor

# Browser automation imports
try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.firefox.options import Options as FirefoxOptions
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

# API client imports
import openai
import requests
from bs4 import BeautifulSoup

# Setup logging
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(log_dir / 'autonomous_continue_agent.log'),
        logging.FileHandler(log_dir / f'continue_agent_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    ]
)

logger = logging.getLogger(__name__)

@dataclass
class ContinueTask:
    """Task for autonomous continuation"""
    task_id: str
    description: str
    platform: str  # "claude_web", "chatgpt_web", "openai_api", "claude_api", etc.
    initial_prompt: str
    completion_criteria: List[str]
    max_iterations: int = 50
    continue_phrase: str = "continue"
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "pending"  # pending, running, completed, failed, stopped
    iterations: int = 0
    outputs: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

@dataclass
class ContinueConfig:
    """Configuration for continue operations"""
    timeout_seconds: int = 30
    retry_attempts: int = 3
    wait_between_continues: float = 2.0
    detection_patterns: Dict[str, List[str]] = field(default_factory=dict)
    completion_patterns: Dict[str, List[str]] = field(default_factory=dict)
    safety_checks: bool = True
    max_cost_usd: float = 10.0
    
    def __post_init__(self):
        if not self.detection_patterns:
            self.detection_patterns = {
                "truncation_indicators": [
                    r"\.\.\.+$",
                    r"continues?\.?\.\.$",
                    r"more\.?\.\.$", 
                    r"\[truncated\]",
                    r"\[continue\]",
                    r"output limit reached",
                    r"character limit",
                    r"token limit"
                ],
                "continue_buttons": [
                    "continue",
                    "continue generating", 
                    "generate more",
                    "keep going",
                    "continue response"
                ]
            }
        
        if not self.completion_patterns:
            self.completion_patterns = {
                "task_complete": [
                    r"task complete",
                    r"completed successfully",
                    r"finished",
                    r"done\.",
                    r"final result",
                    r"conclusion:",
                    r"summary:"
                ],
                "error_indicators": [
                    r"error:",
                    r"failed",
                    r"unable to",
                    r"cannot continue",
                    r"limit exceeded"
                ]
            }

class ContinueDetector:
    """Detects when AI models need to continue"""
    
    def __init__(self, config: ContinueConfig):
        self.config = config
        
    def needs_continue(self, text: str, platform: str) -> bool:
        """Check if text indicates model stopped and needs continuation"""
        if not text:
            return False
            
        text_lower = text.lower().strip()
        
        # Check for truncation indicators
        for pattern in self.config.detection_patterns["truncation_indicators"]:
            if re.search(pattern, text_lower, re.IGNORECASE | re.MULTILINE):
                logger.info(f"Detected truncation pattern: {pattern}")
                return True
                
        # Platform-specific detection
        if platform == "openai_api":
            return self._check_openai_truncation(text)
        elif platform.endswith("_web"):
            return self._check_web_truncation(text)
            
        return False
        
    def _check_openai_truncation(self, text: str) -> bool:
        """Check OpenAI API response for truncation"""
        # Check if text ends abruptly
        if len(text) > 100 and not text.strip().endswith(('.', '!', '?', ':', ';')):
            return True
        return False
        
    def _check_web_truncation(self, text: str) -> bool:
        """Check web interface for truncation"""
        # Look for incomplete sentences or code blocks
        if text.count('```') % 2 != 0:  # Unmatched code blocks
            return True
        if re.search(r'\w+$', text.strip()):  # Ends with incomplete word
            return True
        return False
        
    def is_task_complete(self, text: str, completion_criteria: List[str]) -> bool:
        """Check if task is complete based on criteria"""
        text_lower = text.lower()
        
        # Check custom completion criteria
        for criterion in completion_criteria:
            if criterion.lower() in text_lower:
                logger.info(f"Task completion detected: {criterion}")
                return True
                
        # Check general completion patterns
        for pattern in self.config.completion_patterns["task_complete"]:
            if re.search(pattern, text_lower, re.IGNORECASE):
                logger.info(f"General completion detected: {pattern}")
                return True
        
        # Additional completion indicators
        completion_indicators = [
            r"\bcomplete\b",
            r"\bfinished\b", 
            r"\bdone\b",
            r"\bready\b",
            r"final version",
            r"final result",
            r"that concludes",
            r"in conclusion"
        ]
        
        for indicator in completion_indicators:
            if re.search(indicator, text_lower, re.IGNORECASE):
                logger.info(f"Completion indicator detected: {indicator}")
                return True
                
        return False

class BaseContinueHandler(ABC):
    """Base class for platform-specific continue handlers"""
    
    def __init__(self, config: ContinueConfig):
        self.config = config
        self.detector = ContinueDetector(config)
        
    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize the handler"""
        pass
        
    @abstractmethod
    async def send_initial_prompt(self, prompt: str) -> str:
        """Send initial prompt and get response"""
        pass
        
    @abstractmethod
    async def send_continue(self, continue_phrase: str = "continue") -> str:
        """Send continue command and get response"""
        pass
        
    @abstractmethod
    async def cleanup(self):
        """Cleanup resources"""
        pass

class OpenAIAPIHandler(BaseContinueHandler):
    """Handler for OpenAI API"""
    
    def __init__(self, config: ContinueConfig, api_key: str, model: str = "gpt-4"):
        super().__init__(config)
        self.api_key = api_key
        self.model = model
        self.client = None
        self.conversation_history = []
        self.total_cost = 0.0
        
    async def initialize(self) -> bool:
        """Initialize OpenAI client"""
        try:
            self.client = openai.AsyncOpenAI(api_key=self.api_key)
            logger.info("OpenAI API handler initialized")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI API: {e}")
            return False
            
    async def send_initial_prompt(self, prompt: str) -> str:
        """Send initial prompt"""
        try:
            self.conversation_history = [{"role": "user", "content": prompt}]
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=self.conversation_history,
                max_tokens=4000,
                temperature=0.7
            )
            
            assistant_message = response.choices[0].message.content
            self.conversation_history.append({"role": "assistant", "content": assistant_message})
            
            # Track costs (approximate)
            self.total_cost += self._estimate_cost(response.usage.total_tokens)
            
            logger.info(f"Initial prompt sent, response length: {len(assistant_message)} chars")
            return assistant_message
            
        except Exception as e:
            logger.error(f"Error sending initial prompt: {e}")
            return ""
            
    async def send_continue(self, continue_phrase: str = "continue") -> str:
        """Send continue command"""
        try:
            # Check cost limits
            if self.total_cost > self.config.max_cost_usd:
                logger.warning(f"Cost limit exceeded: ${self.total_cost:.2f}")
                return ""
                
            self.conversation_history.append({"role": "user", "content": continue_phrase})
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=self.conversation_history,
                max_tokens=4000,
                temperature=0.7
            )
            
            assistant_message = response.choices[0].message.content
            self.conversation_history.append({"role": "assistant", "content": assistant_message})
            
            # Track costs
            self.total_cost += self._estimate_cost(response.usage.total_tokens)
            
            logger.info(f"Continue sent, response length: {len(assistant_message)} chars, cost: ${self.total_cost:.3f}")
            return assistant_message
            
        except Exception as e:
            logger.error(f"Error sending continue: {e}")
            return ""
            
    def _estimate_cost(self, tokens: int) -> float:
        """Estimate cost based on token usage"""
        # GPT-4 pricing (approximate)
        cost_per_1k_tokens = 0.03  # $0.03 per 1K tokens
        return (tokens / 1000) * cost_per_1k_tokens
        
    async def cleanup(self):
        """Cleanup resources"""
        logger.info(f"OpenAI session cleanup, total cost: ${self.total_cost:.3f}")

class WebUIHandler(BaseContinueHandler):
    """Handler for web-based UIs using Selenium"""
    
    def __init__(self, config: ContinueConfig, platform: str, url: str):
        super().__init__(config)
        self.platform = platform
        self.url = url
        self.driver = None
        self.wait = None
        
    async def initialize(self) -> bool:
        """Initialize web driver"""
        if not SELENIUM_AVAILABLE:
            logger.error("Selenium not available for web automation")
            return False
            
        try:
            # Setup Chrome options for headless operation
            chrome_options = ChromeOptions()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            
            self.driver = webdriver.Chrome(options=chrome_options)
            self.wait = WebDriverWait(self.driver, self.config.timeout_seconds)
            
            # Navigate to platform
            self.driver.get(self.url)
            await asyncio.sleep(2)  # Wait for page load
            
            logger.info(f"Web UI handler initialized for {self.platform}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize web driver: {e}")
            return False
            
    async def send_initial_prompt(self, prompt: str) -> str:
        """Send initial prompt via web UI"""
        try:
            # Platform-specific selectors
            if "claude" in self.platform.lower():
                return await self._handle_claude_web(prompt, is_initial=True)
            elif "chatgpt" in self.platform.lower():
                return await self._handle_chatgpt_web(prompt, is_initial=True)
            else:
                logger.error(f"Unsupported platform: {self.platform}")
                return ""
                
        except Exception as e:
            logger.error(f"Error sending initial prompt to web UI: {e}")
            return ""
            
    async def send_continue(self, continue_phrase: str = "continue") -> str:
        """Send continue command via web UI"""
        try:
            # Platform-specific continue handling
            if "claude" in self.platform.lower():
                return await self._handle_claude_web(continue_phrase, is_initial=False)
            elif "chatgpt" in self.platform.lower():
                return await self._handle_chatgpt_web(continue_phrase, is_initial=False)
            else:
                logger.error(f"Unsupported platform: {self.platform}")
                return ""
                
        except Exception as e:
            logger.error(f"Error sending continue to web UI: {e}")
            return ""
            
    async def _handle_claude_web(self, text: str, is_initial: bool) -> str:
        """Handle Claude web interface"""
        try:
            # Find input field (Claude uses a contenteditable div)
            input_selectors = [
                "div[contenteditable='true']",
                "textarea[placeholder*='message']", 
                ".ProseMirror",
                "[data-testid='chat-input']"
            ]
            
            input_element = None
            for selector in input_selectors:
                try:
                    input_element = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))
                    break
                except TimeoutException:
                    continue
                    
            if not input_element:
                logger.error("Could not find Claude input field")
                return ""
                
            # Clear and enter text
            input_element.clear()
            input_element.send_keys(text)
            await asyncio.sleep(1)
            
            # Find and click send button
            send_selectors = [
                "button[aria-label*='Send']",
                "button[data-testid='send-button']",
                "button:has(svg[data-icon='send'])",
                ".send-button"
            ]
            
            send_button = None
            for selector in send_selectors:
                try:
                    send_button = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if send_button.is_enabled():
                        break
                except NoSuchElementException:
                    continue
                    
            if send_button and send_button.is_enabled():
                send_button.click()
                logger.info("Message sent to Claude")
                
                # Wait for response
                await asyncio.sleep(3)
                return await self._get_latest_response()
            else:
                logger.error("Could not find enabled send button")
                return ""
                
        except Exception as e:
            logger.error(f"Error handling Claude web interface: {e}")
            return ""
            
    async def _handle_chatgpt_web(self, text: str, is_initial: bool) -> str:
        """Handle ChatGPT web interface"""
        try:
            # Find input field
            input_selectors = [
                "textarea[data-id='root']",
                "#prompt-textarea",
                "textarea[placeholder*='Message']"
            ]
            
            input_element = None
            for selector in input_selectors:
                try:
                    input_element = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))
                    break
                except TimeoutException:
                    continue
                    
            if not input_element:
                logger.error("Could not find ChatGPT input field")
                return ""
                
            # Enter text
            input_element.clear()
            input_element.send_keys(text)
            await asyncio.sleep(1)
            
            # Find and click send button
            send_selectors = [
                "button[data-testid='send-button']",
                "button[aria-label='Send prompt']",
                "button:has(svg[data-icon='arrow-up'])"
            ]
            
            for selector in send_selectors:
                try:
                    send_button = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))
                    send_button.click()
                    logger.info("Message sent to ChatGPT")
                    
                    # Wait for response
                    await asyncio.sleep(3)
                    return await self._get_latest_response()
                except TimeoutException:
                    continue
                    
            logger.error("Could not find ChatGPT send button")
            return ""
            
        except Exception as e:
            logger.error(f"Error handling ChatGPT web interface: {e}")
            return ""
            
    async def _get_latest_response(self) -> str:
        """Get the latest response from the web interface"""
        try:
            # Wait for response to appear
            await asyncio.sleep(2)
            
            # Common response selectors
            response_selectors = [
                ".markdown",
                ".message-content",
                "[data-message-author-role='assistant']",
                ".prose",
                ".response-text"
            ]
            
            for selector in response_selectors:
                try:
                    response_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if response_elements:
                        # Get the last (most recent) response
                        latest_response = response_elements[-1].text
                        logger.info(f"Got response: {len(latest_response)} characters")
                        return latest_response
                except Exception as e:
                    continue
                    
            # Fallback: get page text
            page_text = self.driver.find_element(By.TAG_NAME, "body").text
            lines = page_text.split('\n')
            
            # Try to extract the last meaningful response
            for i in range(len(lines) - 1, -1, -1):
                line = lines[i].strip()
                if line and len(line) > 50:  # Meaningful content
                    return line
                    
            return ""
            
        except Exception as e:
            logger.error(f"Error getting latest response: {e}")
            return ""
            
    async def cleanup(self):
        """Cleanup web driver"""
        if self.driver:
            self.driver.quit()
            logger.info("Web driver cleanup completed")

class AutonomousContinueAgent:
    """Main autonomous continue agent"""
    
    def __init__(self, config: ContinueConfig):
        self.config = config
        self.tasks: Dict[str, ContinueTask] = {}
        self.handlers: Dict[str, BaseContinueHandler] = {}
        self.running = False
        self.executor = ThreadPoolExecutor(max_workers=4)
        
    def add_task(self, task: ContinueTask):
        """Add a task for autonomous continuation"""
        self.tasks[task.task_id] = task
        logger.info(f"Added task: {task.task_id} - {task.description}")
        
    async def execute_task(self, task_id: str) -> bool:
        """Execute a single continue task"""
        if task_id not in self.tasks:
            logger.error(f"Task not found: {task_id}")
            return False
            
        task = self.tasks[task_id]
        task.status = "running"
        
        logger.info(f"🚀 Starting autonomous continue task: {task.description}")
        
        # Create appropriate handler
        handler = await self._create_handler(task)
        if not handler:
            task.status = "failed"
            task.errors.append("Failed to create handler")
            return False
            
        try:
            # Initialize handler
            if not await handler.initialize():
                task.status = "failed"
                task.errors.append("Failed to initialize handler")
                return False
                
            # Send initial prompt
            response = await handler.send_initial_prompt(task.initial_prompt)
            if not response:
                task.status = "failed"
                task.errors.append("Failed to get initial response")
                return False
                
            task.outputs.append(response)
            
            # Continue loop
            while task.iterations < task.max_iterations:
                # Check if task is complete
                if handler.detector.is_task_complete(response, task.completion_criteria):
                    task.status = "completed"
                    logger.info(f"✅ Task completed: {task.description}")
                    break
                    
                # Check if needs continue
                if handler.detector.needs_continue(response, task.platform):
                    logger.info(f"🔄 Continuing task iteration {task.iterations + 1}")
                    
                    # Wait before continuing
                    await asyncio.sleep(self.config.wait_between_continues)
                    
                    # Send continue
                    response = await handler.send_continue(task.continue_phrase)
                    if not response:
                        task.errors.append(f"Failed to continue at iteration {task.iterations}")
                        break
                        
                    task.outputs.append(response)
                    task.iterations += 1
                else:
                    # No continuation needed, task might be complete
                    if task.outputs:  # Has some output
                        task.status = "completed"
                        logger.info(f"✅ Task naturally completed: {task.description}")
                    else:
                        task.status = "failed"
                        task.errors.append("No output received")
                    break
                    
            # Check if max iterations reached
            if task.iterations >= task.max_iterations:
                task.status = "failed"
                task.errors.append("Maximum iterations reached")
                logger.warning(f"⚠️ Task reached max iterations: {task.description}")
                
            return task.status == "completed"
            
        except Exception as e:
            task.status = "failed"
            task.errors.append(f"Execution error: {str(e)}")
            logger.error(f"Error executing task {task_id}: {e}")
            return False
            
        finally:
            await handler.cleanup()
            
    async def _create_handler(self, task: ContinueTask) -> Optional[BaseContinueHandler]:
        """Create appropriate handler for the task platform"""
        platform = task.platform.lower()
        
        if "openai_api" in platform:
            api_key = self._get_api_key("OPENAI_API_KEY")
            if not api_key:
                logger.error("OpenAI API key not found")
                return None
            return OpenAIAPIHandler(self.config, api_key)
            
        elif "claude_web" in platform:
            return WebUIHandler(self.config, "claude_web", "https://claude.ai")
            
        elif "chatgpt_web" in platform:
            return WebUIHandler(self.config, "chatgpt_web", "https://chat.openai.com")
            
        else:
            logger.error(f"Unsupported platform: {platform}")
            return None
            
    def _get_api_key(self, env_var: str) -> Optional[str]:
        """Get API key from environment"""
        import os
        from dotenv import load_dotenv
        
        load_dotenv()
        return os.getenv(env_var)
        
    async def run_all_tasks(self):
        """Run all pending tasks"""
        self.running = True
        logger.info(f"🤖 Starting autonomous continue agent with {len(self.tasks)} tasks")
        
        pending_tasks = [task_id for task_id, task in self.tasks.items() if task.status == "pending"]
        
        # Execute tasks concurrently
        results = await asyncio.gather(
            *[self.execute_task(task_id) for task_id in pending_tasks],
            return_exceptions=True
        )
        
        # Report results
        completed = sum(1 for result in results if result is True)
        failed = len(results) - completed
        
        logger.info(f"📊 Task execution complete: {completed} completed, {failed} failed")
        
        return results
        
    def get_status_report(self) -> Dict[str, Any]:
        """Get status report of all tasks"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "total_tasks": len(self.tasks),
            "task_status": {},
            "summary": {}
        }
        
        status_counts = {}
        for task in self.tasks.values():
            status_counts[task.status] = status_counts.get(task.status, 0) + 1
            
            report["task_status"][task.task_id] = {
                "description": task.description,
                "platform": task.platform,
                "status": task.status,
                "iterations": task.iterations,
                "outputs_count": len(task.outputs),
                "errors_count": len(task.errors),
                "created_at": task.created_at.isoformat()
            }
            
        report["summary"] = status_counts
        return report

# Example usage and testing functions
async def demo_openai_continue():
    """Demo autonomous continue with OpenAI API"""
    config = ContinueConfig(max_cost_usd=1.0, max_iterations=5)
    agent = AutonomousContinueAgent(config)
    
    # Create a task that will likely require continuation
    task = ContinueTask(
        task_id="openai_demo",
        description="Write a comprehensive guide about Python async programming",
        platform="openai_api", 
        initial_prompt="""Write a comprehensive, detailed guide about Python async programming. 
        Cover asyncio, coroutines, tasks, event loops, concurrent programming patterns, 
        best practices, common pitfalls, and real-world examples. Make it very detailed 
        and thorough.""",
        completion_criteria=["comprehensive guide complete", "conclusion", "summary"],
        max_iterations=10,
        continue_phrase="Please continue writing the guide in detail."
    )
    
    agent.add_task(task)
    
    # Execute
    results = await agent.run_all_tasks()
    
    # Report
    report = agent.get_status_report()
    print("\n" + "="*60)
    print("AUTONOMOUS CONTINUE AGENT - DEMO RESULTS")
    print("="*60)
    print(f"Total tasks: {report['total_tasks']}")
    print(f"Status summary: {report['summary']}")
    
    task_result = report["task_status"]["openai_demo"]
    print(f"\nTask: {task_result['description']}")
    print(f"Status: {task_result['status']}")
    print(f"Iterations: {task_result['iterations']}")
    print(f"Outputs: {task_result['outputs_count']}")
    
    # Show first output snippet
    if task.outputs:
        print(f"\nFirst output preview:")
        print(task.outputs[0][:300] + "..." if len(task.outputs[0]) > 300 else task.outputs[0])

async def demo_web_continue():
    """Demo autonomous continue with web UI (requires browser)"""
    print("\n⚠️  Web demo requires a browser and may need manual setup for login/access")
    print("This demo shows the framework - actual execution depends on web access")
    
    config = ContinueConfig(timeout_seconds=60)
    agent = AutonomousContinueAgent(config)
    
    task = ContinueTask(
        task_id="claude_web_demo",
        description="Get help writing a Python script",
        platform="claude_web",
        initial_prompt="Help me write a Python script that processes CSV files and generates reports. Please provide a complete, working example with error handling.",
        completion_criteria=["complete script", "final version", "here's the complete"],
        max_iterations=5
    )
    
    agent.add_task(task)
    print(f"Created web demo task: {task.description}")
    print("(Execution would require browser access and login)")

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════╗
║            🤖 Autonomous Continue Agent System               ║
║        Automatically Continue AI Model Conversations         ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    async def main():
        print("🔧 Available demos:")
        print("1. OpenAI API Demo (requires OPENAI_API_KEY)")
        print("2. Web UI Framework Demo")
        print("3. Both demos")
        
        choice = input("\nSelect demo (1-3, or Enter for framework demo): ").strip()
        
        if choice == "1":
            print("\n🚀 Running OpenAI API demo...")
            await demo_openai_continue()
        elif choice == "2":
            print("\n🌐 Running Web UI framework demo...")
            await demo_web_continue()
        elif choice == "3":
            print("\n🚀 Running OpenAI API demo...")
            await demo_openai_continue()
            print("\n🌐 Running Web UI framework demo...")
            await demo_web_continue()
        else:
            print("\n🌐 Running Web UI framework demo...")
            await demo_web_continue()
            
        print("\n✅ Demo completed!")
        print("📝 Check logs/ directory for detailed execution logs")
        
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Demo interrupted by user")
    except Exception as e:
        logger.error(f"Demo error: {e}")
        print(f"\n❌ Demo error: {e}")