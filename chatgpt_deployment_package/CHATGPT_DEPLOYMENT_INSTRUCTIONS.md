# ChatGPT Agent Deployment Instructions
## Complete Integration Guide for ChatGPT Agent Runtime

Your MANU-compliant agent system is ready for deployment to ChatGPT Agent environments. Follow these step-by-step instructions for seamless integration.

## 📦 Deployment Package Contents

✅ **Core System**: `chatgpt_agent_integration.py` (328 lines, 10,940 bytes)
✅ **Quick Start Guide**: `QUICK_START.md` 
✅ **Complete Documentation**: `README.md` and `DEPLOYMENT_GUIDE.md`
✅ **Enhanced Version**: `aican_agent_system_enhanced.py` (full AiCan integration)
✅ **Validation Suite**: `test_manu_agent_system_88.py` (88-test compliance)

## 🚀 Step-by-Step Deployment

### Step 1: Prepare ChatGPT Agent Environment

```bash
# Create agent workspace directory
mkdir -p /your/chatgpt/agent/workspace
cd /your/chatgpt/agent/workspace

# Copy the core integration file
cp /Users/nguythe/AiCan_2.0/chatgpt_deployment_package/chatgpt_agent_integration.py .
```

### Step 2: Environment Configuration

#### Option A: Direct Integration (Recommended)
```python
# In your ChatGPT agent main file, import the orchestrator:
from chatgpt_agent_integration import ChatGPTAgentOrchestrator

# Initialize in your agent startup:
async def initialize_manu_system():
    orchestrator = ChatGPTAgentOrchestrator()
    return orchestrator
```

#### Option B: Custom Directory Setup
```bash
# Set custom base directory (optional)
export CHATGPT_AGENTS_BASE_DIR="/custom/path/to/agents"
export CHATGPT_AGENTS_LOG_LEVEL="INFO"  # or DEBUG for verbose logging
```

### Step 3: Runtime Integration

#### Basic Agent Usage in ChatGPT Environment
```python
async def chatgpt_agent_handler(user_request):
    """Integration with ChatGPT agent workflow"""
    orchestrator = ChatGPTAgentOrchestrator()
    
    # Analyze user request type
    if "code" in user_request.lower():
        result = await orchestrator.execute_agent_task("code_quality", {
            "description": "Code analysis request",
            "code": extract_code_from_request(user_request)
        })
    elif "research" in user_request.lower():
        result = await orchestrator.execute_agent_task("research", {
            "description": "Research request", 
            "query": extract_query_from_request(user_request)
        })
    else:
        # Default to workflow management
        result = await orchestrator.execute_agent_task("workflow", {
            "description": "General workflow request",
            "workflow_type": "general"
        })
    
    return format_response_for_chatgpt(result)
```

#### Advanced Multi-Agent Workflow
```python
async def complex_chatgpt_workflow(user_request):
    """Handle complex requests with multiple agents"""
    orchestrator = ChatGPTAgentOrchestrator()
    
    # Define workflow steps
    workflow = {
        "id": f"chatgpt_workflow_{timestamp()}",
        "description": "Multi-agent processing for ChatGPT",
        "steps": [
            {
                "agent": "research",
                "task": {"query": "Best practices for user request"}
            },
            {
                "agent": "code_quality",
                "task": {"code": "generated_solution_code"}
            },
            {
                "agent": "workflow", 
                "task": {"workflow_type": "validation"}
            }
        ]
    }
    
    result = await orchestrator.execute_workflow(workflow)
    return process_workflow_result_for_chatgpt(result)
```

### Step 4: Validation and Testing

#### Test the Integration
```bash
# Test basic functionality
python chatgpt_agent_integration.py test

# Expected output:
# 🧪 Running system tests...
# ✅ code_quality: Success
# ✅ workflow: Success  
# ✅ research: Success
# ✅ Workflow: Success
```

#### Check System Status
```bash
python chatgpt_agent_integration.py status

# Expected JSON response:
# {
#   "system": "ChatGPT Agent System",
#   "agents_available": 3,
#   "agent_list": ["code_quality", "workflow", "research"],
#   "status": "operational",
#   "timestamp": "2025-08-21T..."
# }
```

#### Run Example Workflows
```bash
# Test code analysis
python chatgpt_agent_integration.py example_code

# Test complete workflow
python chatgpt_agent_integration.py example_workflow
```

## 🔧 ChatGPT-Specific Customizations

### Custom Agent Addition
```python
class ChatGPTSpecificAgent(ChatGPTAgent):
    """Custom agent for ChatGPT-specific functionality"""
    
    def __init__(self):
        super().__init__("chatgpt_helper", "ChatGPT-specific assistance")
    
    async def process_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        # Your ChatGPT-specific logic here
        return {
            "chatgpt_response": "Processed for ChatGPT environment",
            "suggestions": ["suggestion1", "suggestion2"],
            "confidence": 0.9
        }

# Add to orchestrator
orchestrator.agents["chatgpt_helper"] = ChatGPTSpecificAgent()
```

### Response Formatting for ChatGPT
```python
def format_response_for_chatgpt(agent_result):
    """Format agent responses for ChatGPT display"""
    if agent_result["success"]:
        return {
            "response": f"✅ {agent_result['agent']} completed successfully",
            "details": agent_result["result"],
            "timestamp": agent_result["timestamp"],
            "formatted_for": "chatgpt_display"
        }
    else:
        return {
            "response": f"❌ {agent_result['agent']} encountered an error",
            "error": agent_result["error"],
            "timestamp": agent_result["timestamp"],
            "formatted_for": "chatgpt_display"
        }
```

## 📊 Monitoring and Logs

### File Locations in ChatGPT Environment
```
~/.chatgpt_agents/
├── results/
│   ├── code_quality_latest.json
│   ├── workflow_latest.json
│   ├── research_latest.json
│   └── workflow_orchestrator_latest.json
├── logs/
│   └── chatgpt_agents.log
└── pids/
    └── (PID files for process management)
```

### Log Monitoring
```bash
# Monitor real-time logs
tail -f ~/.chatgpt_agents/logs/chatgpt_agents.log

# Check latest results
cat ~/.chatgpt_agents/results/code_quality_latest.json | python -m json.tool
```

## 🔒 Security and Best Practices

### Input Validation
```python
def validate_chatgpt_input(user_input):
    """Validate input from ChatGPT environment"""
    # Implement your security validations
    max_length = 10000
    forbidden_patterns = ["<script>", "eval(", "__import__"]
    
    if len(user_input) > max_length:
        raise ValueError("Input too long")
    
    for pattern in forbidden_patterns:
        if pattern in user_input:
            raise ValueError(f"Forbidden pattern: {pattern}")
    
    return True
```

### Error Isolation
```python
async def safe_agent_execution(agent_name, task_data):
    """Execute agent with error isolation for ChatGPT"""
    try:
        result = await orchestrator.execute_agent_task(agent_name, task_data)
        return result
    except Exception as e:
        # Log error but don't crash ChatGPT environment
        logger.error(f"Agent {agent_name} failed: {e}")
        return {
            "success": False,
            "error": f"Agent temporarily unavailable: {str(e)[:100]}",
            "fallback": True
        }
```

## 🚨 Troubleshooting

### Common Issues and Solutions

**Issue**: Module not found in ChatGPT environment
```bash
# Solution: Ensure Python path includes the agent file
export PYTHONPATH="${PYTHONPATH}:/path/to/your/agents"
```

**Issue**: Permission denied for ~/.chatgpt_agents
```bash
# Solution: Create directory with proper permissions
mkdir -p ~/.chatgpt_agents/{results,logs,pids}
chmod 755 ~/.chatgpt_agents
chmod 644 ~/.chatgpt_agents/results/*.json
```

**Issue**: Agents not responding in ChatGPT
```python
# Solution: Add timeout handling
import asyncio

async def execute_with_timeout(agent_task, timeout=30):
    try:
        return await asyncio.wait_for(agent_task, timeout=timeout)
    except asyncio.TimeoutError:
        return {"success": False, "error": "Agent timeout"}
```

**Issue**: Memory usage in ChatGPT environment
```python
# Solution: Implement resource monitoring
import psutil

def check_resource_usage():
    memory_percent = psutil.virtual_memory().percent
    if memory_percent > 80:
        logger.warning(f"High memory usage: {memory_percent}%")
        # Implement cleanup or throttling
```

## 📈 Performance Optimization

### Concurrent Agent Execution
```python
async def parallel_agent_execution(tasks):
    """Execute multiple agents concurrently"""
    semaphore = asyncio.Semaphore(3)  # Limit concurrent agents
    
    async def limited_execution(agent_name, task_data):
        async with semaphore:
            return await orchestrator.execute_agent_task(agent_name, task_data)
    
    results = await asyncio.gather(*[
        limited_execution(task["agent"], task["data"])
        for task in tasks
    ])
    
    return results
```

### Response Caching (Optional)
```python
from functools import lru_cache
import hashlib

@lru_cache(maxsize=100)
def cached_agent_response(agent_name, task_hash):
    """Cache responses for repeated queries"""
    # Implementation depends on your caching strategy
    pass

def get_task_hash(task_data):
    """Generate hash for task data"""
    return hashlib.md5(str(task_data).encode()).hexdigest()
```

## ✅ Deployment Checklist

- [ ] Core file copied to ChatGPT environment
- [ ] Basic functionality tested (`python chatgpt_agent_integration.py test`)
- [ ] System status verified (`python chatgpt_agent_integration.py status`)
- [ ] Custom integrations added (if needed)
- [ ] Response formatting implemented
- [ ] Error handling and timeouts configured
- [ ] Logging and monitoring set up
- [ ] Security validations implemented
- [ ] Performance optimizations applied
- [ ] Documentation updated for your specific environment

## 🎯 Next Steps

1. **Deploy the core system** using the instructions above
2. **Test with real ChatGPT requests** using your specific use cases
3. **Monitor performance** and adjust timeouts/limits as needed
4. **Add custom agents** for your specific ChatGPT workflows
5. **Scale up** by adding more agents or increasing concurrency limits

---

🎉 **Your MANU-compliant agent system is now ready for production use in ChatGPT Agent environments!**

For additional support or advanced configurations, refer to the complete documentation in the deployment package.