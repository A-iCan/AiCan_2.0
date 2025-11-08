# 🔧 AiCan 2.0 API Documentation

## 📚 **Developer API Reference**

Complete API documentation for integrating with AiCan 2.0 system components, workflow engines, and enterprise features.

---

## 🎯 **API Overview**

### 🏗️ **Core Architecture**
```
AiCan 2.0 API Architecture
┌─────────────────────────────────────────────┐
│                REST API                     │
├─────────────────────────────────────────────┤
│  Tu Agent   │  Workflow    │  Monitoring   │
│  API        │  Engine API  │  API          │
├─────────────────────────────────────────────┤
│  Notion     │  Performance │  Security     │
│  API        │  API         │  API          │
└─────────────────────────────────────────────┘
```

### 🚀 **Base URL**
```
Production:  https://api.aican.dev/v2
Staging:     https://staging-api.aican.dev/v2
Development: http://localhost:8000/v2
```

### 🔐 **Authentication**
All API endpoints require authentication via Bearer token:

```bash
Authorization: Bearer <your_api_token>
Content-Type: application/json
AiCan-Version: 2.0
```

---

## 🤖 **Tu Agent API**

### **POST /tu-agent/execute**
Execute workflow using Tu Agent orchestrator

**Request:**
```json
{
  "workflow_type": "8_phase_workflow",
  "request": "Build AI-powered customer support system",
  "context": {
    "priority": "high",
    "deadline": "2025-08-15",
    "budget": "enterprise"
  },
  "options": {
    "create_notion_docs": true,
    "real_time_monitoring": true,
    "auto_optimization": true
  }
}
```

**Response:**
```json
{
  "status": "success",
  "execution_id": "exec_123456789",
  "workflow_type": "8_phase_workflow",
  "confidence_score": 0.95,
  "estimated_duration": "45 minutes",
  "notion_documentation": "https://notion.so/page_id",
  "phases": [
    {
      "phase": "ideation",
      "status": "completed",
      "duration": "5 minutes",
      "confidence": 0.92
    }
  ],
  "metadata": {
    "agent_id": "tu_001",
    "created_at": "2025-08-02T13:30:00Z",
    "updated_at": "2025-08-02T14:15:00Z"
  }
}
```

### **GET /tu-agent/status/{execution_id}**
Get workflow execution status

**Response:**
```json
{
  "execution_id": "exec_123456789",
  "status": "in_progress",
  "current_phase": "planning",
  "progress_percentage": 65,
  "estimated_completion": "2025-08-02T14:45:00Z",
  "phases_completed": 3,
  "total_phases": 8,
  "performance_metrics": {
    "response_time": "0.85s",
    "cpu_usage": "23%",
    "memory_usage": "45%"
  }
}
```

### **POST /tu-agent/delegate**
Delegate task to specialized sub-agent

**Request:**
```json
{
  "task_type": "code_generation",
  "specification": {
    "language": "python",
    "framework": "fastapi",
    "requirements": ["authentication", "database", "api_docs"]
  },
  "agent_preferences": {
    "expertise_level": "expert",
    "code_style": "enterprise",
    "documentation": "comprehensive"
  }
}
```

---

## ⚡ **Workflow Engine API**

### **GET /workflows/templates**
List available workflow templates

**Response:**
```json
{
  "templates": [
    {
      "id": "8_phase_workflow",
      "name": "8-Phase AI Workflow",
      "description": "Comprehensive AI system development",
      "complexity": "high",
      "estimated_duration": "45-60 minutes",
      "success_rate": 0.93,
      "phases": 8
    },
    {
      "id": "enterprise_remote_dev",
      "name": "Enterprise Remote Development",
      "description": "Distributed team development workflow",
      "complexity": "medium",
      "estimated_duration": "20-30 minutes",
      "success_rate": 0.95,
      "phases": 6
    }
  ],
  "total_templates": 15,
  "categories": ["development", "research", "deployment", "optimization"]
}
```

### **POST /workflows/execute**
Execute workflow with custom parameters

**Request:**
```json
{
  "template_id": "comprehensive_development",
  "parameters": {
    "project_name": "Customer Portal",
    "technology_stack": ["react", "node.js", "postgresql"],
    "deployment_target": "aws",
    "compliance_requirements": ["SOC2", "GDPR"]
  },
  "execution_options": {
    "parallel_execution": true,
    "auto_rollback": true,
    "monitoring_level": "comprehensive"
  }
}
```

### **POST /workflows/custom**
Create custom workflow template

**Request:**
```json
{
  "name": "Custom ML Pipeline",
  "description": "Machine learning model training and deployment",
  "phases": [
    {
      "name": "data_preparation",
      "duration_estimate": "10 minutes",
      "dependencies": [],
      "tools": ["pandas", "scikit-learn"]
    },
    {
      "name": "model_training",
      "duration_estimate": "20 minutes",
      "dependencies": ["data_preparation"],
      "tools": ["tensorflow", "pytorch"]
    }
  ],
  "success_criteria": {
    "accuracy_threshold": 0.85,
    "performance_target": "<2s inference"
  }
}
```

---

## 📊 **Monitoring & Performance API**

### **GET /monitoring/health**
System health check

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-08-02T13:30:00Z",
  "components": {
    "tu_agent": {
      "status": "operational",
      "response_time": "0.12s",
      "success_rate": 0.98
    },
    "workflow_engine": {
      "status": "operational",
      "active_workflows": 15,
      "queue_length": 3
    },
    "notion_integration": {
      "status": "operational",
      "api_calls_per_minute": 45,
      "rate_limit_remaining": 955
    }
  },
  "performance_metrics": {
    "cpu_usage": 0.34,
    "memory_usage": 0.67,
    "disk_usage": 0.23,
    "network_latency": "5ms"
  }
}
```

### **GET /monitoring/metrics**
Detailed performance metrics

**Query Parameters:**
- `timeframe`: 1h, 24h, 7d, 30d
- `component`: tu_agent, workflow_engine, notion_api
- `metric_type`: performance, usage, errors

**Response:**
```json
{
  "timeframe": "24h",
  "metrics": {
    "response_times": {
      "average": "1.23s",
      "p95": "2.1s",
      "p99": "3.8s"
    },
    "throughput": {
      "workflows_per_hour": 45,
      "api_calls_per_minute": 120
    },
    "error_rates": {
      "http_4xx": 0.02,
      "http_5xx": 0.001,
      "workflow_failures": 0.05
    }
  },
  "trends": {
    "performance": "improving",
    "usage": "stable",
    "errors": "decreasing"
  }
}
```

### **POST /monitoring/alerts**
Configure monitoring alerts

**Request:**
```json
{
  "alert_name": "High Error Rate",
  "conditions": {
    "metric": "error_rate",
    "threshold": 0.05,
    "duration": "5 minutes"
  },
  "notifications": {
    "channels": ["email", "slack"],
    "escalation_delay": 10,
    "max_escalations": 3
  },
  "actions": {
    "auto_scale": true,
    "restart_services": false,
    "create_incident": true
  }
}
```

---

## 🔗 **Notion Integration API**

### **POST /notion/sync**
Synchronize data with Notion workspace

**Request:**
```json
{
  "workspace_id": "workspace_123",
  "sync_type": "bidirectional",
  "content_types": ["workflows", "documentation", "metrics"],
  "options": {
    "real_time": true,
    "conflict_resolution": "server_wins",
    "backup_before_sync": true
  }
}
```

### **POST /notion/create-page**
Create new Notion page with structured content

**Request:**
```json
{
  "parent_page_id": "page_parent_123",
  "title": "System Architecture Documentation",
  "content": {
    "type": "structured",
    "sections": [
      {
        "heading": "Overview",
        "content": "System architecture overview...",
        "type": "text"
      },
      {
        "heading": "Components",
        "content": [
          {"name": "Tu Agent", "description": "Master orchestrator"},
          {"name": "Workflow Engine", "description": "Execution engine"}
        ],
        "type": "table"
      }
    ]
  },
  "metadata": {
    "tags": ["architecture", "documentation"],
    "created_by": "tu_agent",
    "workflow_id": "exec_123456789"
  }
}
```

### **GET /notion/pages/{page_id}/content**
Retrieve Notion page content

**Response:**
```json
{
  "page_id": "page_123",
  "title": "System Architecture Documentation",
  "last_modified": "2025-08-02T13:30:00Z",
  "content": {
    "raw_text": "Full page content...",
    "structured_data": {
      "sections": 5,
      "tables": 2,
      "code_blocks": 3
    }
  },
  "metadata": {
    "word_count": 2847,
    "reading_time": "11 minutes",
    "tags": ["architecture", "documentation"]
  }
}
```

---

## 🔒 **Security & Authentication API**

### **POST /auth/token**
Obtain authentication token

**Request:**
```json
{
  "grant_type": "client_credentials",
  "client_id": "your_client_id",
  "client_secret": "your_client_secret",
  "scope": "workflow.execute monitoring.read notion.write"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "scope": "workflow.execute monitoring.read notion.write",
  "refresh_token": "refresh_token_here"
}
```

### **GET /auth/permissions**
Get current user permissions

**Response:**
```json
{
  "user_id": "user_123",
  "permissions": [
    "workflow.execute",
    "workflow.read",
    "monitoring.read",
    "notion.write"
  ],
  "role": "developer",
  "team": "engineering",
  "limits": {
    "workflows_per_hour": 100,
    "api_calls_per_minute": 1000,
    "storage_gb": 50
  }
}
```

### **POST /security/audit-log**
Query security audit logs

**Request:**
```json
{
  "date_range": {
    "start": "2025-08-01T00:00:00Z",
    "end": "2025-08-02T23:59:59Z"
  },
  "event_types": ["login", "api_call", "workflow_execution"],
  "user_id": "user_123",
  "severity": ["warning", "error", "critical"]
}
```

---

## 🚀 **Automation & CI/CD API**

### **POST /automation/rules**
Create automation rule

**Request:**
```json
{
  "name": "Auto Backup Trigger",
  "trigger": {
    "type": "schedule",
    "schedule": "0 2 * * *",
    "timezone": "UTC"
  },
  "conditions": [
    {
      "metric": "data_changes",
      "operator": "greater_than",
      "value": 100
    }
  ],
  "actions": [
    {
      "type": "execute_workflow",
      "workflow_id": "intelligent_backup",
      "parameters": {
        "backup_type": "incremental",
        "compression": true
      }
    }
  ]
}
```

### **GET /automation/rules/{rule_id}/executions**
Get automation rule execution history

**Response:**
```json
{
  "rule_id": "rule_123",
  "executions": [
    {
      "execution_id": "auto_exec_456",
      "triggered_at": "2025-08-02T02:00:00Z",
      "status": "completed",
      "duration": "15 minutes",
      "result": {
        "success": true,
        "message": "Backup completed successfully",
        "data_backed_up": "2.3 GB"
      }
    }
  ],
  "statistics": {
    "total_executions": 45,
    "success_rate": 0.98,
    "average_duration": "12 minutes"
  }
}
```

### **POST /cicd/pipeline**
Trigger CI/CD pipeline

**Request:**
```json
{
  "pipeline_name": "aican_deployment",
  "branch": "main",
  "environment": "production",
  "stages": [
    "quality_analysis",
    "testing",
    "security_scan",
    "build",
    "deploy"
  ],
  "options": {
    "parallel_stages": true,
    "auto_rollback": true,
    "approval_required": true
  }
}
```

---

## 📈 **Performance Optimization API**

### **POST /optimization/analyze**
Analyze system performance and get optimization recommendations

**Request:**
```json
{
  "analysis_type": "comprehensive",
  "timeframe": "7d",
  "components": ["workflow_engine", "tu_agent", "notion_api"],
  "optimization_goals": [
    "reduce_response_time",
    "increase_throughput",
    "optimize_resource_usage"
  ]
}
```

**Response:**
```json
{
  "analysis_id": "analysis_789",
  "performance_score": 0.87,
  "grade": "B+",
  "recommendations": [
    {
      "component": "workflow_engine",
      "issue": "High memory usage during peak hours",
      "recommendation": "Implement intelligent caching",
      "impact": "20% memory reduction",
      "effort": "medium"
    }
  ],
  "optimization_plan": {
    "immediate_actions": 3,
    "short_term_improvements": 5,
    "long_term_enhancements": 2
  }
}
```

### **POST /optimization/apply**
Apply optimization recommendations

**Request:**
```json
{
  "analysis_id": "analysis_789",
  "optimizations": [
    {
      "id": "opt_001",
      "type": "caching_implementation",
      "apply": true
    },
    {
      "id": "opt_002", 
      "type": "resource_scaling",
      "apply": false
    }
  ],
  "options": {
    "dry_run": false,
    "backup_before_apply": true,
    "monitor_changes": true
  }
}
```

---

## 🔧 **Enterprise Management API**

### **POST /enterprise/tenants**
Create new enterprise tenant

**Request:**
```json
{
  "tenant_name": "Acme Corporation",
  "admin_email": "admin@acme.com",
  "deployment_model": "dedicated",
  "resource_allocation": {
    "cpu_cores": 16,
    "memory_gb": 64,
    "storage_gb": 1000
  },
  "features": [
    "advanced_workflows",
    "enterprise_security",
    "premium_support"
  ]
}
```

### **GET /enterprise/usage**
Get enterprise usage analytics

**Response:**
```json
{
  "tenant_id": "tenant_123",
  "billing_period": "2025-08",
  "usage": {
    "workflows_executed": 1250,
    "api_calls": 45000,
    "storage_used_gb": 78.5,
    "compute_hours": 234
  },
  "costs": {
    "total": 1450.00,
    "breakdown": {
      "compute": 890.00,
      "storage": 180.00,
      "api_calls": 225.00,
      "support": 155.00
    }
  },
  "recommendations": {
    "cost_optimization": "Consider reserved instances for 25% savings",
    "usage_optimization": "Implement caching to reduce API calls"
  }
}
```

---

## 🛠️ **SDK & Integration Examples**

### **Python SDK**
```python
from aican_sdk import AiCanClient

# Initialize client
client = AiCanClient(
    api_token="your_api_token",
    base_url="https://api.aican.dev/v2"
)

# Execute workflow
result = await client.tu_agent.execute(
    workflow_type="8_phase_workflow",
    request="Build customer support chatbot",
    options={
        "create_notion_docs": True,
        "real_time_monitoring": True
    }
)

print(f"Execution ID: {result.execution_id}")
print(f"Confidence: {result.confidence_score:.0%}")
```

### **JavaScript/Node.js SDK**
```javascript
const { AiCanClient } = require('aican-sdk');

const client = new AiCanClient({
    apiToken: 'your_api_token',
    baseUrl: 'https://api.aican.dev/v2'
});

// Execute workflow
const result = await client.tuAgent.execute({
    workflowType: '8_phase_workflow',
    request: 'Build customer support chatbot',
    options: {
        createNotionDocs: true,
        realTimeMonitoring: true
    }
});

console.log(`Execution ID: ${result.executionId}`);
console.log(`Confidence: ${(result.confidenceScore * 100).toFixed(0)}%`);
```

### **cURL Examples**
```bash
# Execute workflow
curl -X POST https://api.aican.dev/v2/tu-agent/execute \
  -H "Authorization: Bearer your_api_token" \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_type": "8_phase_workflow",
    "request": "Build customer support chatbot",
    "options": {
      "create_notion_docs": true,
      "real_time_monitoring": true
    }
  }'

# Check system health
curl -X GET https://api.aican.dev/v2/monitoring/health \
  -H "Authorization: Bearer your_api_token"
```

---

## 📋 **Rate Limits & Quotas**

### **API Rate Limits**
| Endpoint | Free Tier | Pro Tier | Enterprise |
|----------|-----------|----------|------------|
| /tu-agent/* | 100/hour | 1000/hour | Unlimited |
| /workflows/* | 50/hour | 500/hour | Unlimited |
| /monitoring/* | 1000/hour | 10000/hour | Unlimited |
| /notion/* | 100/hour | 1000/hour | Unlimited |

### **Resource Quotas**
| Resource | Free Tier | Pro Tier | Enterprise |
|----------|-----------|----------|------------|
| Concurrent Workflows | 5 | 50 | 500 |
| Storage | 1 GB | 100 GB | 10 TB |
| Notion Pages | 100 | 10,000 | Unlimited |
| API Calls/Month | 10,000 | 1,000,000 | Unlimited |

---

## 🚨 **Error Codes & Handling**

### **HTTP Status Codes**
| Code | Description | Common Causes |
|------|-------------|---------------|
| 200 | Success | Request completed successfully |
| 201 | Created | Resource created successfully |
| 400 | Bad Request | Invalid request parameters |
| 401 | Unauthorized | Invalid or missing API token |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 429 | Rate Limited | Too many requests |
| 500 | Server Error | Internal system error |
| 503 | Service Unavailable | System maintenance |

### **Error Response Format**
```json
{
  "error": {
    "code": "WORKFLOW_EXECUTION_FAILED",
    "message": "Workflow execution failed due to invalid parameters",
    "details": {
      "validation_errors": [
        {
          "field": "workflow_type",
          "message": "Invalid workflow type specified"
        }
      ],
      "request_id": "req_123456789",
      "timestamp": "2025-08-02T13:30:00Z"
    },
    "suggestions": [
      "Check available workflow types using GET /workflows/templates",
      "Verify request parameters match API specification"
    ]
  }
}
```

---

## 🔄 **Webhooks & Events**

### **Webhook Configuration**
```json
{
  "webhook_url": "https://your-app.com/webhooks/aican",
  "events": [
    "workflow.completed",
    "workflow.failed", 
    "monitoring.alert",
    "notion.sync.completed"
  ],
  "secret": "webhook_secret_key",
  "retry_policy": {
    "max_retries": 3,
    "backoff": "exponential"
  }
}
```

### **Webhook Payload Example**
```json
{
  "event": "workflow.completed",
  "timestamp": "2025-08-02T13:30:00Z",
  "data": {
    "execution_id": "exec_123456789",
    "workflow_type": "8_phase_workflow",
    "status": "success",
    "confidence_score": 0.95,
    "duration": "42 minutes",
    "notion_documentation": "https://notion.so/page_id"
  },
  "metadata": {
    "tenant_id": "tenant_123",
    "user_id": "user_456",
    "signature": "sha256=signature_hash"
  }
}
```

---

## 📊 **Performance Benchmarks**

### **Response Time Targets**
| Endpoint | Target | P95 | P99 |
|----------|--------|-----|-----|
| /tu-agent/execute | <2s | <3s | <5s |
| /workflows/execute | <1s | <2s | <3s |
| /monitoring/health | <100ms | <200ms | <500ms |
| /notion/sync | <500ms | <1s | <2s |

### **Throughput Capacity**
- **Concurrent Workflows**: 500+ (Enterprise)
- **API Requests/Second**: 1000+ (Enterprise)  
- **Data Processing**: 100GB+/day
- **Notion Sync Rate**: 1000 pages/hour

---

**Ready to integrate with AiCan 2.0? Start building with our powerful APIs today!** 🚀

*🤖 API documentation generated by Tu Agent v2.0*  
*Last updated: 2025-08-02*  
*API Version: 2.0 🟢 STABLE*