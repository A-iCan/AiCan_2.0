#!/bin/bash

# AiOS Orchestrator Deployment Script
# Implements 10/80/10 methodology with full workflow automation

set -e  # Exit on error

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  AiOS Orchestrator Deployment System  ${NC}"
echo -e "${GREEN}  10/80/10 Methodology Implementation   ${NC}"
echo -e "${GREEN}========================================${NC}"

# Check Python version
echo -e "\n${YELLOW}Checking Python version...${NC}"
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $PYTHON_VERSION"

# Set environment variables if not already set
echo -e "\n${YELLOW}Configuring environment variables...${NC}"

# N8N Configuration
export N8N_BASE_URL="${N8N_BASE_URL:-http://localhost:5678}"
export N8N_API_KEY="${N8N_API_KEY:-your-n8n-api-key}"

# Azure Configuration
export AZURE_SUBSCRIPTION_ID="${AZURE_SUBSCRIPTION_ID:-your-subscription-id}"
export AZURE_GPT4O_ENDPOINT="${AZURE_GPT4O_ENDPOINT:-https://your-endpoint.openai.azure.com}"
export AZURE_CLAUDE_ENDPOINT="${AZURE_CLAUDE_ENDPOINT:-https://your-endpoint.anthropic.azure.com}"

# GitHub Configuration
export GITHUB_ORG="${GITHUB_ORG:-your-org}"

# Notion Configuration
export NOTION_WORKSPACE_ID="${NOTION_WORKSPACE_ID:-your-workspace-id}"
export NOTION_PROJECT_DB="${NOTION_PROJECT_DB:-your-project-db-id}"
export NOTION_KB_DB="${NOTION_KB_DB:-your-kb-db-id}"

# Create necessary directories
echo -e "\n${YELLOW}Creating directory structure...${NC}"
mkdir -p logs/aios
mkdir -p data/workflows
mkdir -p artifacts/aios

# Function to run the orchestrator
run_orchestrator() {
    echo -e "\n${GREEN}Starting AiOS Orchestrator...${NC}"
    
    # Check if config file exists
    if [ ! -f "configs/aios_workflow_config.yaml" ]; then
        echo -e "${RED}Error: Configuration file not found!${NC}"
        echo "Please ensure configs/aios_workflow_config.yaml exists"
        exit 1
    fi
    
    # Run the orchestrator
    python3 -c "
import asyncio
import json
from aican.workflows.aios_orchestrator import AiOSOrchestrator, WorkflowPhase

async def main():
    print('Initializing AiOS Orchestrator...')
    orchestrator = AiOSOrchestrator()
    
    # Create a sample workflow
    workflow_id = await orchestrator.create_workflow(
        name='AiOS Development Pipeline',
        description='Automated workflow with 10/80/10 methodology'
    )
    print(f'Created workflow: {workflow_id}')
    
    # Execute planning phase (10%)
    print('\\nExecuting Planning Phase (10%)...')
    planning_result = await orchestrator.execute_phase(workflow_id, WorkflowPhase.PLANNING)
    print(f'Planning phase completed in {planning_result.get(\"duration\", 0):.2f} seconds')
    
    # Execute execution phase (80%)
    print('\\nExecuting Execution Phase (80%)...')
    execution_result = await orchestrator.execute_phase(workflow_id, WorkflowPhase.EXECUTION)
    print(f'Execution phase completed in {execution_result.get(\"duration\", 0):.2f} seconds')
    
    # Execute refinement phase (10%)
    print('\\nExecuting Refinement Phase (10%)...')
    refinement_result = await orchestrator.execute_phase(workflow_id, WorkflowPhase.REFINEMENT)
    print(f'Refinement phase completed in {refinement_result.get(\"duration\", 0):.2f} seconds')
    
    # Get workflow status
    status = await orchestrator.get_workflow_status(workflow_id)
    print('\\n========== Workflow Status ==========')
    print(f'Current Phase: {status[\"current_phase\"]}')
    print(f'Tools Used: {list(status[\"metrics\"][\"tool_usage\"].keys())}')
    print(f'Artifacts Created: {status[\"artifacts_count\"]}')
    print(f'Errors: {status[\"errors_count\"]}')
    
    # Complete workflow
    final_result = await orchestrator.complete_workflow(workflow_id)
    
    # Display final metrics
    print('\\n========== Final Metrics ==========')
    print(f'Total Time: {final_result[\"total_time\"]:.2f} seconds')
    print(f'Total Cost: \${final_result[\"total_cost\"]:.2f}')
    print(f'Student Savings: \${final_result[\"metrics\"][\"student_savings\"]:.2f}')
    print(f'Scalability Score: {final_result[\"metrics\"][\"scalability_score\"]:.2f}')
    print(f'Compliance Score: {final_result[\"metrics\"][\"compliance_score\"]:.2f}')
    
    # Save results to file
    with open('logs/aios/workflow_result.json', 'w') as f:
        json.dump(final_result, f, indent=2, default=str)
    
    print('\\n✅ Workflow completed successfully!')
    print('Results saved to logs/aios/workflow_result.json')
    
    return final_result

if __name__ == '__main__':
    result = asyncio.run(main())
    " 2>&1 | tee logs/aios/orchestrator_$(date +%Y%m%d_%H%M%S).log
}

# Function to test n8n integration
test_n8n_integration() {
    echo -e "\n${YELLOW}Testing n8n integration...${NC}"
    
    # Check if n8n is accessible
    if curl -s -o /dev/null -w "%{http_code}" "$N8N_BASE_URL/healthz" | grep -q "200"; then
        echo -e "${GREEN}✓ n8n is accessible at $N8N_BASE_URL${NC}"
    else
        echo -e "${YELLOW}⚠ n8n is not accessible at $N8N_BASE_URL${NC}"
        echo "  Continuing with simulated n8n mode..."
    fi
}

# Function to test Azure integration
test_azure_integration() {
    echo -e "\n${YELLOW}Testing Azure AI Foundry integration...${NC}"
    
    # Check if Azure credentials are configured
    if [ "$AZURE_SUBSCRIPTION_ID" = "your-subscription-id" ]; then
        echo -e "${YELLOW}⚠ Azure credentials not configured${NC}"
        echo "  Using simulated Azure mode..."
        echo "  To enable Azure integration, set environment variables:"
        echo "    - AZURE_SUBSCRIPTION_ID"
        echo "    - AZURE_GPT4O_ENDPOINT"
        echo "    - AZURE_CLAUDE_ENDPOINT"
    else
        echo -e "${GREEN}✓ Azure credentials configured${NC}"
        echo "  Subscription: $AZURE_SUBSCRIPTION_ID"
    fi
}

# Function to display tool status
display_tool_status() {
    echo -e "\n${GREEN}========== Tool Status ===========${NC}"
    
    # Planning Phase Tools (10%)
    echo -e "\n${YELLOW}Planning Phase Tools (10%):${NC}"
    echo "  • Perplexity Pro - Search & Research"
    echo "  • Notion AI - Planning & Organization"
    echo "  • Figma - UI/UX Design"
    
    # Execution Phase Tools (80%)
    echo -e "\n${YELLOW}Execution Phase Tools (80%):${NC}"
    echo "  • ChatGPT - Deep Analysis"
    echo "  • Gemini - Multimodal Processing"
    echo "  • Grok - Live Sentiment Analysis"
    echo "  • VS Code + Copilot - Code Generation"
    echo "  • LangGraph - Agent Orchestration"
    echo "  • Streamlit - Interactive Demos"
    echo "  • n8n - Workflow Automation"
    echo "  • Azure AI Foundry - Scaling & Orchestration"
    
    # Refinement Phase Tools (10%)
    echo -e "\n${YELLOW}Refinement Phase Tools (10%):${NC}"
    echo "  • MLflow - Metrics Tracking"
    echo "  • Teams - Notifications & Alerts"
}

# Function to show student benefits
show_student_benefits() {
    echo -e "\n${GREEN}========== Student Benefits ===========${NC}"
    echo "  • Azure Credits: \$100/month"
    echo "  • GitHub Copilot: Free via Student Pack"
    echo "  • GitHub Codespaces: Free hours"
    echo "  • Visual Studio: Free license"
    echo "  • Notion: Free education plan"
    echo "  • Figma: Free education plan"
    echo -e "\n${YELLOW}Estimated Monthly Savings: \$50-100${NC}"
}

# Function to monitor workflow
monitor_workflow() {
    echo -e "\n${GREEN}========== Workflow Monitor ===========${NC}"
    
    while true; do
        if [ -f "logs/aios/workflow_result.json" ]; then
            echo -e "\n${YELLOW}Latest Workflow Metrics:${NC}"
            python3 -c "
import json
with open('logs/aios/workflow_result.json', 'r') as f:
    data = json.load(f)
    metrics = data.get('metrics', {})
    print(f'  Phase Times: {metrics.get(\"phase_times\", {})}')
    print(f'  Tool Usage: {metrics.get(\"tool_usage\", {})}')
    print(f'  Total Cost: \${data.get(\"total_cost\", 0):.2f}')
    print(f'  Student Savings: \${metrics.get(\"student_savings\", 0):.2f}')
"
        fi
        
        echo -e "\n${YELLOW}Press Ctrl+C to stop monitoring${NC}"
        sleep 5
    done
}

# Main menu
main_menu() {
    while true; do
        echo -e "\n${GREEN}========== AiOS Orchestrator Menu ===========${NC}"
        echo "1) Run Orchestrator"
        echo "2) Test Integrations"
        echo "3) Display Tool Status"
        echo "4) Show Student Benefits"
        echo "5) Monitor Workflow"
        echo "6) View Logs"
        echo "7) Exit"
        echo -n "Select option: "
        read option
        
        case $option in
            1)
                run_orchestrator
                ;;
            2)
                test_n8n_integration
                test_azure_integration
                ;;
            3)
                display_tool_status
                ;;
            4)
                show_student_benefits
                ;;
            5)
                monitor_workflow
                ;;
            6)
                echo -e "\n${YELLOW}Recent logs:${NC}"
                ls -lt logs/aios/ | head -10
                ;;
            7)
                echo -e "${GREEN}Exiting AiOS Orchestrator${NC}"
                exit 0
                ;;
            *)
                echo -e "${RED}Invalid option${NC}"
                ;;
        esac
    done
}

# Parse command line arguments
if [ "$1" = "--run" ]; then
    # Direct run mode
    run_orchestrator
elif [ "$1" = "--test" ]; then
    # Test mode
    test_n8n_integration
    test_azure_integration
    display_tool_status
elif [ "$1" = "--monitor" ]; then
    # Monitor mode
    monitor_workflow
elif [ "$1" = "--help" ]; then
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  --run      Run the orchestrator directly"
    echo "  --test     Test all integrations"
    echo "  --monitor  Monitor workflow execution"
    echo "  --help     Show this help message"
    echo ""
    echo "Without options, launches interactive menu"
else
    # Interactive menu mode
    main_menu
fi