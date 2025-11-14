"""
Development Workflow Examples

This module demonstrates how to use the AiCan development agents, workflows, and tools
to build complete applications from specification to deployment.
"""

import asyncio
from typing import Dict, Any, List
import json
from datetime import datetime
from pathlib import Path

# Import development components
from aican.agents.development_agents import (
    CodeGenerationAgent, CodeAnalysisAgent,
    TestGenerationAgent, DocumentationAgent
)
from aican.workflows.development_workflow import (
    DevelopmentWorkflow, develop_from_spec, create_rapid_prototype,
    review_code, fix_bug, refactor_code, develop_api
)
from aican.tools.development_tools import (
    CodeManipulationTools, TestingTools, DeploymentTools,
    MonitoringTools, SecurityTools, CodeLanguage
)
from aican.orchestrator.core import AiCanOrchestrator


class DevelopmentExamples:
    """Collection of development workflow examples"""
    
    @staticmethod
    async def example_1_full_project_development():
        """Example 1: Develop a complete project from specification"""
        print("\n" + "="*60)
        print("Example 1: Full Project Development")
        print("="*60)
        
        # Define project specification
        project_spec = {
            "name": "Task Management API",
            "description": "RESTful API for task management with user authentication",
            "type": "api",
            "requirements": {
                "features": [
                    "User registration and authentication",
                    "CRUD operations for tasks",
                    "Task assignment and status tracking",
                    "Due date reminders",
                    "RESTful API design"
                ],
                "technology": {
                    "language": "python",
                    "framework": "fastapi",
                    "database": "postgresql",
                    "authentication": "jwt"
                },
                "quality": {
                    "test_coverage": 80,
                    "documentation": "comprehensive",
                    "security": "enterprise"
                }
            }
        }
        
        # Execute full development workflow
        orchestrator = AiCanOrchestrator()
        result = await develop_from_spec(project_spec, orchestrator)
        
        if result["success"]:
            print(f"\n✅ Project developed successfully!")
            print(f"Phases completed: {len(result['phases_completed'])}")
            print(f"Total artifacts: {len(result['deliverables']['source_code'])}")
            
            # Display deliverables
            print("\nDeliverables:")
            for category, items in result["deliverables"].items():
                if items:
                    print(f"  - {category}: {len(items)} items")
        else:
            print(f"\n❌ Development failed: {result.get('error')}")
        
        return result
    
    @staticmethod
    async def example_2_rapid_prototyping():
        """Example 2: Create a rapid prototype"""
        print("\n" + "="*60)
        print("Example 2: Rapid Prototyping")
        print("="*60)
        
        idea = "A web scraper that monitors product prices and sends alerts when prices drop"
        
        # Create rapid prototype
        result = await create_rapid_prototype(idea)
        
        if result["success"]:
            print(f"\n✅ Prototype created!")
            print(f"Time taken: {result['time_taken']:.2f} seconds")
            print(f"Code files generated: {len(result['prototype']['code'])}")
            
            # Show next steps
            print("\nNext steps:")
            for step in result["next_steps"]:
                print(f"  - {step}")
        
        return result
    
    @staticmethod
    async def example_3_code_review():
        """Example 3: Comprehensive code review"""
        print("\n" + "="*60)
        print("Example 3: Code Review")
        print("="*60)
        
        # Sample code to review
        sample_code = '''
import requests
import json

class DataFetcher:
    def __init__(self, api_key="my-secret-key"):
        self.api_key = api_key
        self.base_url = "https://api.example.com"
    
    def fetch_data(self, endpoint):
        try:
            response = requests.get(f"{self.base_url}/{endpoint}")
            return response.json()
        except:
            return None
    
    def process_data(self, data):
        results = []
        for item in data:
            # Implement basic data processing and validation
            if isinstance(item, dict):
                # Clean and validate data
                processed_item = {}
                for key, value in item.items():
                    # Remove empty values and standardize keys
                    if value is not None and value != "":
                        clean_key = key.strip().lower().replace(" ", "_")
                        processed_item[clean_key] = value
                if processed_item:  # Only add non-empty items
                    results.append(processed_item)
            elif item is not None:
                # For non-dict items, just include if not None
                results.append(item)
        return results
'''
        
        # Save sample code to file
        code_file = Path("sample_code.py")
        code_file.write_text(sample_code)
        
        # Run code review
        result = await review_code(str(code_file))
        
        if result["success"]:
            print(f"\n✅ Code review completed!")
            print(f"Overall score: {result['overall_score']:.2f}/1.0")
            print(f"Critical issues: {len(result['critical_issues'])}")
            
            # Show recommendations
            print("\nRecommendations:")
            for rec in result["recommendations"]:
                print(f"  - {rec}")
        
        # Clean up
        code_file.unlink()
        
        return result
    
    @staticmethod
    async def example_4_bug_fix_workflow():
        """Example 4: Bug fixing workflow"""
        print("\n" + "="*60)
        print("Example 4: Bug Fix Workflow")
        print("="*60)
        
        bug_description = "API returns 500 error when user tries to update task with empty description"
        affected_files = ["api/tasks.py", "models/task.py"]
        
        # Execute bug fix workflow
        result = await fix_bug(bug_description, affected_files)
        
        if result["success"]:
            print(f"\n✅ Bug fixed!")
            print(f"Tests passed: {result['tests_passed']}")
            print(f"Confidence: {result['confidence']:.2f}")
            
            # Show fix details
            fix_package = result["fix_package"]
            print("\nFix package includes:")
            for component in ["analysis", "fix", "tests", "verification"]:
                if component in fix_package:
                    print(f"  - {component}: ✓")
        
        return result
    
    @staticmethod
    async def example_5_api_development():
        """Example 5: API development from specification"""
        print("\n" + "="*60)
        print("Example 5: API Development")
        print("="*60)
        
        api_spec = {
            "name": "User Management API",
            "version": "1.0.0",
            "endpoints": [
                {
                    "path": "/users",
                    "method": "GET",
                    "description": "List all users with pagination"
                },
                {
                    "path": "/users",
                    "method": "POST",
                    "description": "Create a new user"
                },
                {
                    "path": "/users/{id}",
                    "method": "GET",
                    "description": "Get user by ID"
                },
                {
                    "path": "/users/{id}",
                    "method": "PUT",
                    "description": "Update user"
                },
                {
                    "path": "/users/{id}",
                    "method": "DELETE",
                    "description": "Delete user"
                }
            ],
            "authentication": "Bearer token",
            "data_validation": True,
            "error_handling": "comprehensive"
        }
        
        # Develop API
        result = await develop_api(api_spec)
        
        if result["success"]:
            print(f"\n✅ API developed successfully!")
            print(f"Endpoints created: {len(result['endpoints'])}")
            print(f"Documentation: {result['documentation_url']}")
            print(f"Deployment ready: {result['deployment_ready']}")
            
            # Show endpoints
            print("\nAPI Endpoints:")
            for endpoint in result["endpoints"]:
                print(f"  - {endpoint['method']} {endpoint['path']}")
        
        return result
    
    @staticmethod
    async def example_6_using_development_tools():
        """Example 6: Direct usage of development tools"""
        print("\n" + "="*60)
        print("Example 6: Using Development Tools")
        print("="*60)
        
        # Sample code for tool demonstration
        sample_code = '''
def calculate_fibonacci(n):
    """Calculate nth Fibonacci number"""
    if n <= 0:
        return 0
    elif n == 1:
        return 1
    else:
        return calculate_fibonacci(n-1) + calculate_fibonacci(n-2)

def main():
    for i in range(10):
        print(f"Fibonacci({i}) = {calculate_fibonacci(i)}")

if __name__ == "__main__":
    main()
'''
        
        # 1. Parse code
        print("\n1. Parsing code...")
        parse_result = await CodeManipulationTools.parse_code(sample_code, CodeLanguage.PYTHON)
        if parse_result.success:
            print(f"  Functions found: {[f['name'] for f in parse_result.data['functions']]}")
        
        # 2. Format code
        print("\n2. Formatting code...")
        format_result = await CodeManipulationTools.format_code(sample_code, CodeLanguage.PYTHON)
        if format_result.success:
            print("  ✓ Code formatted")
        
        # 3. Lint code
        print("\n3. Linting code...")
        lint_result = await CodeManipulationTools.lint_code(sample_code, CodeLanguage.PYTHON)
        if lint_result.success:
            print(f"  Issues found: {lint_result.data['total']}")
            for issue in lint_result.data['issues']:
                print(f"    - {issue['type']}: {issue['message']}")
        
        # 4. Generate tests
        print("\n4. Generating tests...")
        test_result = await TestingTools.generate_test_template(sample_code, CodeLanguage.PYTHON)
        if test_result.success:
            print("  ✓ Test template generated")
            print(f"  Test code preview: {test_result.data[:200]}...")
        
        # 5. Security scan
        print("\n5. Security scanning...")
        security_result = await SecurityTools.scan_for_secrets(sample_code)
        if security_result.success:
            print(f"  Secrets found: {security_result.data['secrets_found']}")
            print(f"  Secure: {security_result.data['secure']}")
        
        # 6. Generate Dockerfile
        print("\n6. Generating Dockerfile...")
        docker_result = await DeploymentTools.generate_dockerfile(
            CodeLanguage.PYTHON,
            ["fastapi", "uvicorn"],
            "main.py"
        )
        if docker_result.success:
            print("  ✓ Dockerfile generated")
            print(f"  Preview: {docker_result.data[:150]}...")
        
        return {
            "parse": parse_result,
            "format": format_result,
            "lint": lint_result,
            "test": test_result,
            "security": security_result,
            "docker": docker_result
        }
    
    @staticmethod
    async def example_7_complete_deployment_pipeline():
        """Example 7: Complete deployment pipeline"""
        print("\n" + "="*60)
        print("Example 7: Complete Deployment Pipeline")
        print("="*60)
        
        app_name = "task-api"
        
        # 1. Generate deployment artifacts
        print("\n1. Generating deployment artifacts...")
        
        # Docker Compose
        compose_result = await DeploymentTools.generate_docker_compose([
            {
                "name": app_name,
                "build": ".",
                "port": 8000,
                "environment": {
                    "DATABASE_URL": "postgresql://user:pass@db:5432/tasks"
                },
                "depends_on": ["db"]
            },
            {
                "name": "db",
                "image": "postgres:14",
                "environment": {
                    "POSTGRES_DB": "tasks",
                    "POSTGRES_USER": "user",
                    "POSTGRES_PASSWORD": "pass"
                },
                "volumes": ["db_data:/var/lib/postgresql/data"]
            }
        ])
        
        # Kubernetes manifests
        k8s_result = await DeploymentTools.generate_kubernetes_manifests(
            app_name, f"registry.example.com/{app_name}:latest"
        )
        
        # CI/CD pipeline
        cicd_result = await DeploymentTools.generate_ci_cd_pipeline(
            "github", CodeLanguage.PYTHON
        )
        
        # 2. Generate monitoring configuration
        print("\n2. Generating monitoring configuration...")
        
        # Prometheus config
        prom_result = await MonitoringTools.generate_prometheus_config([
            {"name": app_name, "host": "localhost", "port": 8000, "metrics_path": "/metrics"}
        ])
        
        # Grafana dashboard
        grafana_result = await MonitoringTools.generate_grafana_dashboard([
            {"title": "Request Rate", "query": "rate(http_requests_total[5m])"},
            {"title": "Response Time", "query": "histogram_quantile(0.95, http_request_duration_seconds_bucket)"},
            {"title": "Error Rate", "query": "rate(http_requests_total{status=~'5..'}[5m])"}
        ])
        
        # Alert rules
        alert_result = await MonitoringTools.generate_alerts([
            {
                "name": "HighErrorRate",
                "condition": "rate(http_requests_total{status=~'5..'}[5m]) > 0.05",
                "severity": "critical",
                "summary": "High error rate detected"
            },
            {
                "name": "HighResponseTime",
                "condition": "histogram_quantile(0.95, http_request_duration_seconds_bucket) > 1",
                "severity": "warning",
                "summary": "High response time"
            }
        ])
        
        print("\n✅ Deployment pipeline generated!")
        print("\nGenerated artifacts:")
        print("  - docker-compose.yml")
        print("  - kubernetes/deployment.yaml")
        print("  - kubernetes/service.yaml") 
        print("  - .github/workflows/ci-cd.yml")
        print("  - prometheus/config.yml")
        print("  - grafana/dashboard.json")
        print("  - prometheus/alerts.yml")
        
        return {
            "compose": compose_result,
            "kubernetes": k8s_result,
            "cicd": cicd_result,
            "prometheus": prom_result,
            "grafana": grafana_result,
            "alerts": alert_result
        }
    
    @staticmethod
    async def example_8_refactoring_workflow():
        """Example 8: Code refactoring workflow"""
        print("\n" + "="*60)
        print("Example 8: Code Refactoring")
        print("="*60)
        
        # Files to refactor
        target_files = ["services/data_processor.py", "utils/helpers.py"]
        
        # Refactoring goals
        goals = [
            "Reduce cyclomatic complexity",
            "Extract common functionality into reusable functions",
            "Improve error handling",
            "Add type hints",
            "Optimize performance"
        ]
        
        # Execute refactoring
        result = await refactor_code(target_files, goals)
        
        if result["success"]:
            print(f"\n✅ Refactoring completed!")
            print(f"Files modified: {result['files_modified']}")
            print(f"Test status: {result['tests_status']}")
            
            # Show improvements
            print("\nImprovements achieved:")
            for improvement in result["improvements"]:
                print(f"  - {improvement['metric']}: {improvement['improvement_percentage']:.1f}%")
        
        return result


async def run_all_examples():
    """Run all development examples"""
    examples = DevelopmentExamples()
    
    print("🚀 AiCan Development Workflow Examples")
    print("=" * 60)
    
    # Note: Some examples require actual file operations or external services
    # For demonstration, we'll run the examples that work standalone
    
    try:
        # Example 2: Rapid prototyping
        await examples.example_2_rapid_prototyping()
        await asyncio.sleep(1)
        
        # Example 6: Using development tools
        await examples.example_6_using_development_tools()
        await asyncio.sleep(1)
        
        # Example 7: Deployment pipeline
        await examples.example_7_complete_deployment_pipeline()
        
        print("\n" + "="*60)
        print("✅ Examples completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Error running examples: {str(e)}")


async def interactive_development():
    """Interactive development session"""
    print("🎯 Interactive Development Session")
    print("="*60)
    
    print("\nChoose a development task:")
    print("1. Generate code from description")
    print("2. Analyze existing code")
    print("3. Generate tests")
    print("4. Create documentation")
    print("5. Setup deployment")
    
    choice = input("\nEnter choice (1-5): ").strip()
    
    if choice == "1":
        description = input("\nDescribe what you want to build: ").strip()
        
        # Use code generation agent
        agent = CodeGenerationAgent("code_gen")
        state = {
            "tasks": [{
                "description": description
            }],
            "artifacts": {}
        }
        
        result = await agent.execute(state)
        if result["success"]:
            print("\n✅ Code generated!")
            print("\nGenerated code:")
            print(result["artifact"]["content"]["code"])
    
    elif choice == "2":
        code = input("\nPaste your code (or press Enter for sample): ").strip()
        if not code:
            code = '''
def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n-i-1):
            if arr[j] > arr[j+1]:
                arr[j], arr[j+1] = arr[j+1], arr[j]
    return arr
'''
        
        # Analyze code
        result = await CodeManipulationTools.lint_code(code, CodeLanguage.PYTHON)
        if result.success:
            print(f"\n✅ Analysis complete!")
            print(f"Issues found: {result.data['total']}")
            for issue in result.data['issues']:
                print(f"  - {issue['type']}: {issue['message']}")
    
    elif choice == "3":
        code = input("\nPaste code to generate tests for (or press Enter for sample): ").strip()
        if not code:
            code = "def add(a, b): return a + b"
        
        # Generate tests
        result = await TestingTools.generate_test_template(code, CodeLanguage.PYTHON)
        if result.success:
            print("\n✅ Tests generated!")
            print("\nTest code:")
            print(result.data)
    
    elif choice == "4":
        print("\nDocumentation generation selected")
        agent = DocumentationAgent("doc_gen")
        print("✅ Documentation agent ready")
    
    elif choice == "5":
        app_name = input("\nEnter application name: ").strip() or "my-app"
        
        # Generate Dockerfile
        result = await DeploymentTools.generate_dockerfile(
            CodeLanguage.PYTHON,
            ["fastapi", "uvicorn"],
            "main.py"
        )
        
        if result.success:
            print("\n✅ Deployment configuration generated!")
            print("\nDockerfile:")
            print(result.data)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        asyncio.run(interactive_development())
    else:
        asyncio.run(run_all_examples())