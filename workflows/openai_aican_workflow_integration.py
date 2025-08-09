#!/usr/bin/env python3
"""
OpenAI + AiCan Workflow Integration
Seamlessly integrates VS Code OpenAI extensions with AiCan workflow system
"""

import json
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import os
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Load environment variables from .env file
def load_env():
    """Load environment variables from .env file"""
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                if line.strip() and not line.startswith('#') and '=' in line:
                    key, value = line.strip().split('=', 1)
                    os.environ[key] = value

# Load environment variables at module level
load_env()

from aican.agents.openai_integration_agent import OpenAIIntegrationAgent
from aican.agents.enhanced_base_agent import EnhancedBaseAgent


class OpenAIAiCanIntegration:
    """Integrates OpenAI operations with AiCan workflows"""
    
    def __init__(self):
        self.project_root = Path("/Users/nguythe/AiCan_2.0")
        self.workflow_dir = self.project_root / "workflow_triggers"
        self.workflow_dir.mkdir(exist_ok=True)
        
        self.openai_agent = None
        self.active_workflows = {}
        
    async def initialize(self):
        """Initialize integration components"""
        print("🚀 Initializing OpenAI + AiCan Integration...")
        
        # Initialize OpenAI agent
        self.openai_agent = OpenAIIntegrationAgent()
        await self.openai_agent.initialize()
        
        print("✅ Integration initialized")
        return True
        
    async def process_code_generation(self, prompt: str, language: str = "python") -> Dict[str, Any]:
        """Process code generation request through full workflow"""
        print(f"\n🎯 Processing code generation request...")
        
        workflow = {
            "id": f"gen_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "type": "code_generation",
            "status": "started",
            "steps": []
        }
        
        # Step 1: Generate code with OpenAI
        print("1️⃣ Generating code with OpenAI...")
        code = await self.openai_agent.generate_code(prompt, language)
        workflow["steps"].append({
            "name": "generate",
            "status": "completed",
            "output": code[:200] + "..." if len(code) > 200 else code
        })
        
        # Step 2: Review generated code
        print("2️⃣ Reviewing generated code...")
        review_prompt = f"Review this {language} code for best practices and potential issues:\n{code}"
        review = await self.openai_agent.generate_code(review_prompt, "markdown")
        workflow["steps"].append({
            "name": "review",
            "status": "completed",
            "output": review[:200] + "..."
        })
        
        # Step 3: Generate tests
        print("3️⃣ Generating tests...")
        tests = await self.openai_agent.generate_tests(code, "pytest")
        workflow["steps"].append({
            "name": "test_generation",
            "status": "completed",
            "output": tests[:200] + "..."
        })
        
        # Step 4: Generate documentation
        print("4️⃣ Generating documentation...")
        docs = await self.openai_agent.document_code(code, "google")
        workflow["steps"].append({
            "name": "documentation",
            "status": "completed",
            "output": docs[:200] + "..."
        })
        
        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = self.project_root / "openai_outputs" / timestamp
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save all artifacts
        with open(output_dir / "code.py", 'w') as f:
            f.write(code)
        with open(output_dir / "tests.py", 'w') as f:
            f.write(tests)
        with open(output_dir / "documented.py", 'w') as f:
            f.write(docs)
        with open(output_dir / "review.md", 'w') as f:
            f.write(review)
        with open(output_dir / "workflow.json", 'w') as f:
            json.dump(workflow, f, indent=2)
            
        workflow["status"] = "completed"
        workflow["output_dir"] = str(output_dir)
        
        print(f"✅ Workflow completed! Results saved to: {output_dir}")
        return workflow
        
    async def process_refactoring(self, code: str, instructions: str) -> Dict[str, Any]:
        """Process code refactoring through workflow"""
        print(f"\n🔧 Processing refactoring request...")
        
        workflow = {
            "id": f"refactor_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "type": "refactoring",
            "status": "started",
            "steps": []
        }
        
        # Step 1: Refactor code
        print("1️⃣ Refactoring code...")
        refactored = await self.openai_agent.refactor_code(code, instructions)
        workflow["steps"].append({
            "name": "refactor",
            "status": "completed"
        })
        
        # Step 2: Compare changes
        print("2️⃣ Analyzing changes...")
        comparison_prompt = f"""Compare these two versions and list the improvements:

Original:
{code}

Refactored:
{refactored}
"""
        comparison = await self.openai_agent.generate_code(comparison_prompt, "markdown")
        workflow["steps"].append({
            "name": "comparison",
            "status": "completed"
        })
        
        # Step 3: Validate refactoring
        print("3️⃣ Validating refactoring...")
        validation_prompt = f"Check if this refactored code maintains the same functionality:\n{refactored}"
        validation = await self.openai_agent.generate_code(validation_prompt, "markdown")
        workflow["steps"].append({
            "name": "validation",
            "status": "completed"
        })
        
        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = self.project_root / "refactoring_outputs" / timestamp
        output_dir.mkdir(parents=True, exist_ok=True)
        
        with open(output_dir / "original.py", 'w') as f:
            f.write(code)
        with open(output_dir / "refactored.py", 'w') as f:
            f.write(refactored)
        with open(output_dir / "comparison.md", 'w') as f:
            f.write(comparison)
        with open(output_dir / "validation.md", 'w') as f:
            f.write(validation)
            
        workflow["status"] = "completed"
        workflow["output_dir"] = str(output_dir)
        
        print(f"✅ Refactoring completed! Results saved to: {output_dir}")
        return workflow
        
    async def create_full_stack_feature(self, feature_description: str) -> Dict[str, Any]:
        """Create a complete full-stack feature"""
        print(f"\n🏗️ Creating full-stack feature: {feature_description}")
        
        workflow = {
            "id": f"fullstack_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "type": "full_stack_feature",
            "status": "started",
            "components": {}
        }
        
        # Backend API
        print("🔙 Creating backend API...")
        backend_prompt = f"Create a Python FastAPI endpoint for: {feature_description}"
        backend_code = await self.openai_agent.generate_code(backend_prompt, "python")
        workflow["components"]["backend"] = backend_code
        
        # Frontend Component
        print("🎨 Creating frontend component...")
        frontend_prompt = f"Create a React component for: {feature_description}"
        frontend_code = await self.openai_agent.generate_code(frontend_prompt, "javascript")
        workflow["components"]["frontend"] = frontend_code
        
        # Database Schema
        print("🗄️ Creating database schema...")
        db_prompt = f"Create SQLAlchemy models for: {feature_description}"
        db_code = await self.openai_agent.generate_code(db_prompt, "python")
        workflow["components"]["database"] = db_code
        
        # API Tests
        print("🧪 Creating API tests...")
        api_tests = await self.openai_agent.generate_tests(backend_code, "pytest")
        workflow["components"]["api_tests"] = api_tests
        
        # Frontend Tests
        print("🧪 Creating frontend tests...")
        frontend_test_prompt = f"Create Jest tests for this React component:\n{frontend_code}"
        frontend_tests = await self.openai_agent.generate_code(frontend_test_prompt, "javascript")
        workflow["components"]["frontend_tests"] = frontend_tests
        
        # Documentation
        print("📚 Creating documentation...")
        doc_prompt = f"Create comprehensive documentation for this feature: {feature_description}"
        documentation = await self.openai_agent.generate_code(doc_prompt, "markdown")
        workflow["components"]["documentation"] = documentation
        
        # Save all components
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = self.project_root / "fullstack_features" / timestamp
        output_dir.mkdir(parents=True, exist_ok=True)
        
        for component_name, component_code in workflow["components"].items():
            ext = ".py" if "python" in component_name or "backend" in component_name or "database" in component_name else ".js" if "frontend" in component_name else ".md"
            with open(output_dir / f"{component_name}{ext}", 'w') as f:
                f.write(component_code)
                
        workflow["status"] = "completed"
        workflow["output_dir"] = str(output_dir)
        
        print(f"✅ Full-stack feature created! Results saved to: {output_dir}")
        return workflow
        
    async def monitor_workflow_triggers(self):
        """Monitor for workflow trigger files"""
        print("\n👀 Monitoring for workflow triggers...")
        
        while True:
            try:
                # Check for trigger files
                for trigger_file in self.workflow_dir.glob("*.json"):
                    with open(trigger_file, 'r') as f:
                        trigger = json.load(f)
                        
                    # Process trigger
                    await self.process_trigger(trigger)
                    
                    # Archive processed trigger
                    archive_dir = self.workflow_dir / "processed"
                    archive_dir.mkdir(exist_ok=True)
                    trigger_file.rename(archive_dir / trigger_file.name)
                    
            except Exception as e:
                print(f"Error processing triggers: {e}")
                
            await asyncio.sleep(2)  # Check every 2 seconds
            
    async def process_trigger(self, trigger: Dict[str, Any]):
        """Process a workflow trigger"""
        workflow_type = trigger.get("workflow")
        data = trigger.get("trigger_data", {})
        
        print(f"⚡ Processing trigger: {workflow_type}")
        
        if workflow_type == "code_review":
            # Trigger code review workflow
            code = data.get("content", "")
            review = await self.openai_agent.generate_code(
                f"Review this code:\n{code}", 
                "markdown"
            )
            print(f"  → Code review completed")
            
        elif workflow_type == "test_generation":
            # Trigger test generation
            code = data.get("content", "")
            tests = await self.openai_agent.generate_tests(code)
            print(f"  → Tests generated")
            
        elif workflow_type == "documentation":
            # Trigger documentation generation
            code = data.get("content", "")
            docs = await self.openai_agent.document_code(code)
            print(f"  → Documentation generated")


async def demo_workflows():
    """Demonstrate workflow integrations"""
    integration = OpenAIAiCanIntegration()
    await integration.initialize()
    
    print("\n" + "=" * 50)
    print("🎭 OpenAI + AiCan Workflow Demo")
    print("=" * 50)
    
    # Demo 1: Code Generation Workflow
    print("\n📝 Demo 1: Code Generation Workflow")
    result = await integration.process_code_generation(
        "Create a function to validate credit card numbers using Luhn algorithm",
        "python"
    )
    print(f"  → Workflow ID: {result['id']}")
    print(f"  → Steps completed: {len(result['steps'])}")
    
    # Demo 2: Refactoring Workflow
    print("\n🔧 Demo 2: Refactoring Workflow")
    sample_code = """
def calc(a,b,c):
    x = a + b
    y = x * c
    return y
"""
    result = await integration.process_refactoring(
        sample_code,
        "Add type hints, better naming, and docstring"
    )
    print(f"  → Workflow ID: {result['id']}")
    
    # Demo 3: Full-Stack Feature
    print("\n🏗️ Demo 3: Full-Stack Feature Creation")
    result = await integration.create_full_stack_feature(
        "User authentication with JWT tokens"
    )
    print(f"  → Workflow ID: {result['id']}")
    print(f"  → Components created: {len(result['components'])}")
    
    print("\n✅ All demos completed successfully!")
    

async def main():
    """Main entry point"""
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        await demo_workflows()
    else:
        # Run integration service
        integration = OpenAIAiCanIntegration()
        await integration.initialize()
        
        print("\n🤖 OpenAI + AiCan Integration Service")
        print("=" * 50)
        print("Service is running. Monitoring for workflow triggers...")
        print("Press Ctrl+C to stop\n")
        
        try:
            await integration.monitor_workflow_triggers()
        except KeyboardInterrupt:
            print("\n👋 Integration service stopped")


if __name__ == "__main__":
    asyncio.run(main())