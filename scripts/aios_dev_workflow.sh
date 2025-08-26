#!/bin/bash
# AiOS Workflow Development CLI
# Provides safe and interactive workflow management for the AiCan 2.0 project.
# Inspired by AG06 mixer workflow scripts, this tool helps developers run the
# 10/80/10 pipeline (planning → execution → refinement) from the terminal with
# limited output and session logging.

# Adjust the following path to point to the root of your AiCan 2.0 project
AICAN_PROJECT="$(pwd)/AiCan_2.0"
MAX_TERMINAL_OUTPUT=150

# Colour codes for pretty printing
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Initialize a development session
init_session() {
    echo -e "${BLUE}Ὠ0 Initializing AiOS Development Session${NC}"
    echo "=========================================="

    # Create a logs directory and session log
    mkdir -p "$AICAN_PROJECT/logs"
    SESSION_LOG="$AICAN_PROJECT/logs/session_$(date +%Y%m%d_%H%M%S).log"
    echo "Session started at $(date)" > "$SESSION_LOG"
    echo -e "${GREEN}✅ Session log created:${NC} $SESSION_LOG"

    # Check Python environment and dependencies
    if [ -f "$AICAN_PROJECT/requirements.txt" ]; then
        echo -e "${BLUE}📦 Checking Python dependencies...${NC}"
        python3 -m pip list 2>/dev/null | grep -E "(pytest|ruff|mypy|mlflow|streamlit|n8n)" | head -5
    fi
    echo ""
}

# Run the planning phase (10%)
run_plan() {
    echo -e "${BLUE}💡 Planning Phase (10%)${NC}"
    echo "------------------------------------------"
    # Placeholder: replace with actual planning commands
    echo "Running research and planning tasks..."
    # Example: generate research insights using Notion AI or Perplexity CLI
    if [ -f "$AICAN_PROJECT/scripts/run_planning_phase.py" ]; then
        python3 "$AICAN_PROJECT/scripts/run_planning_phase.py" 2>&1 | tee -a "$SESSION_LOG" | tail -n "$MAX_TERMINAL_OUTPUT"
    else
        echo -e "${YELLOW}⚠️  Planning script not found. Please implement run_planning_phase.py${NC}"
    fi
    echo ""
}

# Run the execution phase (80%)
run_execute() {
    echo -e "${BLUE}⚙️  Execution Phase (80%)${NC}"
    echo "------------------------------------------"
    # Placeholder: run core development and automation tasks
    echo "Executing core development tasks..."
    # Example: run tests and automation via n8n or LangGraph
    if [ -f "$AICAN_PROJECT/scripts/run_execution_phase.py" ]; then
        python3 "$AICAN_PROJECT/scripts/run_execution_phase.py" 2>&1 | tee -a "$SESSION_LOG" | tail -n "$MAX_TERMINAL_OUTPUT"
    else
        echo -e "${YELLOW}⚠️  Execution script not found. Please implement run_execution_phase.py${NC}"
    fi
    echo ""
}

# Run the refinement phase (10%)
run_refine() {
    echo -e "${BLUE}🔍 Refinement Phase (10%)${NC}"
    echo "------------------------------------------"
    # Placeholder: run evaluation, MLflow tracking, and notifications
    echo "Refining outputs and logging metrics..."
    if [ -f "$AICAN_PROJECT/scripts/run_refinement_phase.py" ]; then
        python3 "$AICAN_PROJECT/scripts/run_refinement_phase.py" 2>&1 | tee -a "$SESSION_LOG" | tail -n "$MAX_TERMINAL_OUTPUT"
    else
        echo -e "${YELLOW}⚠️  Refinement script not found. Please implement run_refinement_phase.py${NC}"
    fi
    echo ""
}

# Open Notion dashboard in the browser (requires the `notion` CLI or custom script)
open_notion_dashboard() {
    echo -e "${BLUE}📄 Opening Notion dashboard...${NC}"
    # Placeholder: implement your own dashboard opener, e.g. using `notion` CLI or `python` script
    if [ -f "$AICAN_PROJECT/scripts/open_notion_dashboard.py" ]; then
        python3 "$AICAN_PROJECT/scripts/open_notion_dashboard.py"
    else
        echo -e "${YELLOW}⚠️  Dashboard script not found. Please implement open_notion_dashboard.py${NC}"
    fi
}

# Clean up session (saves log and cleans old logs)
cleanup_session() {
    echo -e "${BLUE}🧹 Cleaning up session${NC}"
    # Clean logs, keep last 10
    if [ -d "$AICAN_PROJECT/logs" ]; then
        ls -t "$AICAN_PROJECT/logs"/*.log 2>/dev/null | tail -n +11 | xargs rm -f 2>/dev/null
        echo -e "${GREEN}✅ Old logs cleaned${NC}"
    fi
    # Append end time to session log
    if [ -n "$SESSION_LOG" ] && [ -f "$SESSION_LOG" ]; then
        echo "Session ended at $(date)" >> "$SESSION_LOG"
        echo -e "${GREEN}✅ Session log saved${NC}"
    fi
}

# Display menu options
show_menu() {
    echo -e """
${BLUE}╔═══════════════════════════════════════════════╗
║        AiOS WORKFLOW DEVELOPMENT MENU         ║
╚═══════════════════════════════════════════════╝${NC}

1) Initialize Session
2) Run Planning Phase
3) Run Execution Phase
4) Run Refinement Phase
5) Open Notion Dashboard
6) Clean Session
q) Quit

Select option: """
}

# Main loop
main_workflow() {
    # Auto-init session on start
    init_session
    while true; do
        show_menu
        read -r option
        case $option in
            1) init_session ;;
            2) run_plan ;;
            3) run_execute ;;
            4) run_refine ;;
            5) open_notion_dashboard ;;
            6) cleanup_session ;;
            q|Q)
                cleanup_session
                echo -e "${GREEN}👋 Goodbye!${NC}"
                break
                ;;
            *) echo -e "${RED}Invalid option${NC}" ;;
        esac
        echo ""
    done
}

# Entry point
main_workflow
