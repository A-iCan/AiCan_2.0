# AiCan 2.0 Workflow System Deployment

## Deployment Information
- **Deployment ID**: workflow_deploy_1754250651
- **Date**: 2025-08-03 12:50:52
- **Version**: 2.0.0
- **Status**: DEPLOYED ✅

## Quick Start

### Start the Workflow System
```bash
cd /Users/nguythe/AiCan_2.0
python3 start_workflow_services.py
```

### Run a Test Workflow
```python
from aican.workflows.workflow_templates import WorkflowTemplateRegistry
from aican.workflows.event_driven_workflow import create_event_driven_workflow_system

# Initialize system
system = await create_event_driven_workflow_system()

# Create workflow from template
registry = WorkflowTemplateRegistry()
workflow = registry.create_workflow_from_template(
    template_id="data_etl_pipeline",
    name="Test ETL",
    parameters={"source": "test", "destination": "output"}
)

# Execute workflow
result = await system.execute_workflow(workflow)
```

## System Components
- **12 Tools**: Data processing, code analysis, monitoring, etc.
- **4 Agents**: Planning, execution, monitoring, synthesis
- **20+ Events**: Complete event-driven architecture
- **11 Templates**: Pre-configured workflow templates

## Configuration
Configuration file: `workflow_config.json`
Environment file: `.env`

## Monitoring
- Real-time metrics: Enabled
- Alert system: Active
- Performance tracking: Enabled

## Support
For issues or questions, consult the documentation or logs in the `logs/` directory.
