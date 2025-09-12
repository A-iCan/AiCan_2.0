#!/bin/bash
# Claude Code ↔ ChatGPT-5 Canvas Automation Bridge
# Monitors Claude Code TodoWrite completions/failures and triggers ChatGPT automation

set -e

# Configuration
CLAUDE_LOG_FILE=".claude/logs/claude-code.log"
CHATGPT_QUEUE_DIR=".claude/queues/chatgpt"
HANDOFF_LOG=".claude/logs/claude-chatgpt-handoffs.log"
MONITORING_INTERVAL=10  # seconds
MAX_RETRIES=3

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a "$HANDOFF_LOG"
}

log_colored() {
    local color=$1
    shift
    echo -e "${color}$(date '+%Y-%m-%d %H:%M:%S') - $*${NC}" | tee -a "$HANDOFF_LOG"
}

# Create necessary directories
mkdir -p "$(dirname "$CLAUDE_LOG_FILE")"
mkdir -p "$CHATGPT_QUEUE_DIR"
mkdir -p "$(dirname "$HANDOFF_LOG")"

# Monitor Claude Code TodoWrite events
monitor_claude_code() {
    log_colored "$BLUE" "🚀 Starting Claude Code ↔ ChatGPT-5 Canvas Bridge"
    
    # Track last processed line to avoid reprocessing
    local last_line=0
    if [[ -f ".claude/state/last_processed_line" ]]; then
        last_line=$(cat ".claude/state/last_processed_line")
    fi
    
    while true; do
        if [[ -f "$CLAUDE_LOG_FILE" ]]; then
            # Get new lines since last check
            local current_lines=$(wc -l < "$CLAUDE_LOG_FILE")
            
            if [[ $current_lines -gt $last_line ]]; then
                # Process new lines
                tail -n +$((last_line + 1)) "$CLAUDE_LOG_FILE" | while IFS= read -r line; do
                    check_line_for_triggers "$line"
                done
                
                # Update last processed line
                echo "$current_lines" > ".claude/state/last_processed_line"
                last_line=$current_lines
            fi
        fi
        
        # Process any queued ChatGPT requests
        process_chatgpt_queue
        
        sleep "$MONITORING_INTERVAL"
    done
}

# Check log line for trigger conditions
check_line_for_triggers() {
    local line="$1"
    
    # Trigger conditions for ChatGPT handoff
    if echo "$line" | grep -E "(TodoWrite.*failed|Task.*status.*failed|ERROR.*todo|FAILED.*task)" > /dev/null; then
        log_colored "$YELLOW" "⚠️  DETECTED: Claude Code task failure - triggering ChatGPT handoff"
        queue_chatgpt_request "failure" "$line"
        
    elif echo "$line" | grep -E "(TodoWrite.*completed.*all|88/88.*complete|All tasks.*completed)" > /dev/null; then
        log_colored "$GREEN" "✅ DETECTED: Claude Code completion - routing for review"
        queue_chatgpt_request "completion" "$line"
        
    elif echo "$line" | grep -E "(SOLID.*violation|Quality.*gate.*failed|Review.*required)" > /dev/null; then
        log_colored "$YELLOW" "🔍 DETECTED: Quality gate failure - triggering expert review"
        queue_chatgpt_request "quality_review" "$line"
        
    elif echo "$line" | grep -E "(Escalation.*required|User.*review.*needed|Tu.*approval)" > /dev/null; then
        log_colored "$RED" "🚨 DETECTED: Escalation trigger - preparing user handoff"
        queue_chatgpt_request "escalation" "$line"
    fi
}

# Queue ChatGPT request for processing
queue_chatgpt_request() {
    local request_type="$1"
    local trigger_line="$2"
    local request_id="chatgpt_$(date +%s)_$(head /dev/urandom | tr -dc a-z0-9 | head -c 8)"
    
    # Extract Claude context
    local claude_context=$(extract_claude_context "$trigger_line")
    
    # Create request payload
    cat > "$CHATGPT_QUEUE_DIR/$request_id.json" << EOF
{
    "request_id": "$request_id",
    "request_type": "$request_type",
    "trigger_line": "$trigger_line",
    "claude_context": $claude_context,
    "created_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
    "priority": $(get_request_priority "$request_type"),
    "max_retries": $MAX_RETRIES,
    "retry_count": 0,
    "status": "queued"
}
EOF
    
    log_colored "$BLUE" "📋 Queued ChatGPT request: $request_id ($request_type)"
}

# Extract Claude context from logs and state
extract_claude_context() {
    local trigger_line="$1"
    
    # Get recent Claude logs
    local recent_logs=""
    if [[ -f "$CLAUDE_LOG_FILE" ]]; then
        recent_logs=$(tail -n 50 "$CLAUDE_LOG_FILE" | jq -R -s -c 'split("\n")')
    else
        recent_logs="[]"
    fi
    
    # Get current project state
    local project_state="{}"
    if [[ -f ".claude/state/project.json" ]]; then
        project_state=$(cat ".claude/state/project.json")
    fi
    
    # Get current TodoWrite state
    local todo_state="[]"
    if [[ -f ".claude/state/todos.json" ]]; then
        todo_state=$(cat ".claude/state/todos.json")
    fi
    
    # Get git status
    local git_status=$(git status --porcelain 2>/dev/null | jq -R -s -c 'split("\n")' || echo "[]")
    
    # Build comprehensive context
    cat << EOF
{
    "trigger_line": "$trigger_line",
    "recent_logs": $recent_logs,
    "project_state": $project_state,
    "todo_state": $todo_state,
    "git_status": $git_status,
    "working_directory": "$(pwd)",
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
    "claude_version": "$(claude --version 2>/dev/null || echo 'unknown')",
    "system_info": {
        "os": "$(uname -s)",
        "arch": "$(uname -m)",
        "load_average": "$(uptime | awk '{print \$10, \$11, \$12}')"
    }
}
EOF
}

# Get request priority based on type
get_request_priority() {
    local request_type="$1"
    case "$request_type" in
        "escalation") echo "1" ;;
        "failure") echo "2" ;;
        "quality_review") echo "3" ;;
        "completion") echo "4" ;;
        *) echo "5" ;;
    esac
}

# Process queued ChatGPT requests
process_chatgpt_queue() {
    # Process requests by priority (lower numbers = higher priority)
    for request_file in $(ls "$CHATGPT_QUEUE_DIR"/*.json 2>/dev/null | sort); do
        if [[ -f "$request_file" ]]; then
            local request_id=$(basename "$request_file" .json)
            
            # Check if request is ready for processing
            local status=$(jq -r '.status' "$request_file")
            local retry_count=$(jq -r '.retry_count' "$request_file")
            local max_retries=$(jq -r '.max_retries' "$request_file")
            
            if [[ "$status" == "queued" ]] || [[ "$status" == "retry" && $retry_count -lt $max_retries ]]; then
                log_colored "$BLUE" "🔄 Processing ChatGPT request: $request_id"
                
                if execute_chatgpt_automation "$request_file"; then
                    log_colored "$GREEN" "✅ ChatGPT automation successful: $request_id"
                    # Move to completed
                    mv "$request_file" "$CHATGPT_QUEUE_DIR/completed/"
                else
                    log_colored "$RED" "❌ ChatGPT automation failed: $request_id"
                    # Increment retry count or move to failed
                    if [[ $retry_count -lt $max_retries ]]; then
                        jq '.retry_count += 1 | .status = "retry"' "$request_file" > "$request_file.tmp"
                        mv "$request_file.tmp" "$request_file"
                    else
                        mkdir -p "$CHATGPT_QUEUE_DIR/failed"
                        mv "$request_file" "$CHATGPT_QUEUE_DIR/failed/"
                    fi
                fi
                
                # Process one at a time to avoid overwhelming
                break
            fi
        fi
    done
}

# Execute ChatGPT automation
execute_chatgpt_automation() {
    local request_file="$1"
    local request_id=$(basename "$request_file" .json)
    
    # Update status to processing
    jq '.status = "processing"' "$request_file" > "$request_file.tmp"
    mv "$request_file.tmp" "$request_file"
    
    # Extract request data
    local request_type=$(jq -r '.request_type' "$request_file")
    local claude_context=$(jq '.claude_context' "$request_file")
    
    # Create ChatGPT automation based on request type
    local automation_script="$CHATGPT_QUEUE_DIR/automation_$request_id.py"
    
    create_chatgpt_automation_script "$automation_script" "$request_type" "$claude_context"
    
    # Execute automation with timeout
    local timeout_duration=300  # 5 minutes
    
    if timeout "$timeout_duration" python3 "$automation_script" > "$CHATGPT_QUEUE_DIR/output_$request_id.json" 2>&1; then
        # Process successful response
        local output_file="$CHATGPT_QUEUE_DIR/output_$request_id.json"
        
        if [[ -f "$output_file" ]]; then
            # Route response back to Claude Code
            route_chatgpt_response_to_claude "$request_type" "$output_file"
            return 0
        else
            log_colored "$RED" "❌ No output file generated for $request_id"
            return 1
        fi
    else
        log_colored "$RED" "❌ ChatGPT automation timed out or failed for $request_id"
        return 1
    fi
}

# Create ChatGPT automation script based on request type
create_chatgpt_automation_script() {
    local script_file="$1"
    local request_type="$2"
    local claude_context="$3"
    
    cat > "$script_file" << 'EOF'
#!/usr/bin/env python3
"""
Automated ChatGPT-5 Canvas interaction script
Generated by Claude-ChatGPT Bridge
"""

import json
import time
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys

def main():
    # Request configuration
    request_type = """$request_type"""
    claude_context = """$claude_context"""
    
    # Parse claude context
    try:
        context_data = json.loads(claude_context)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid claude context JSON: {e}"}))
        sys.exit(1)
    
    # Setup Chrome options for automation
    options = Options()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    # For debugging, comment out headless mode
    # options.add_argument("--headless")
    
    driver = webdriver.Chrome(options=options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    try:
        # Navigate to ChatGPT
        driver.get("https://chat.openai.com")
        
        # Wait for page load
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        
        # Check if user is logged in
        if "login" in driver.current_url.lower():
            result = {
                "error": "User not logged into ChatGPT",
                "requires_manual_login": True,
                "login_url": driver.current_url
            }
            print(json.dumps(result))
            return
        
        # Start new conversation
        try:
            new_chat_btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(@href, 'chat.openai.com')][@role='menuitem']"))
            )
            new_chat_btn.click()
        except:
            # Alternative selector
            try:
                new_chat_btn = driver.find_element(By.XPATH, "//button[contains(text(), 'New') or contains(@aria-label, 'New')]")
                new_chat_btn.click()
            except:
                pass  # Continue if new chat button not found
        
        # Create prompt based on request type
        prompt = create_prompt_for_request_type(request_type, context_data)
        
        # Find text input area
        text_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "textarea"))
        )
        
        # Clear and input prompt
        text_input.clear()
        text_input.send_keys(prompt)
        
        # Submit prompt
        text_input.send_keys(Keys.RETURN)
        
        # Wait for response (extended for thinking mode)
        time.sleep(60)  # Allow processing time
        
        # Extract response
        response_elements = driver.find_elements(By.XPATH, "//div[contains(@class, 'markdown') or contains(@data-testid, 'conversation-turn')]")
        
        if response_elements:
            latest_response = response_elements[-1].text
            
            # Try to extract structured data if JSON format
            structured_response = None
            try:
                # Look for JSON blocks in the response
                import re
                json_matches = re.findall(r'```json\s*(\{.*?\})\s*```', latest_response, re.DOTALL)
                if json_matches:
                    structured_response = json.loads(json_matches[-1])
            except:
                pass
            
            result = {
                "success": True,
                "request_type": request_type,
                "chatgpt_response": latest_response,
                "structured_response": structured_response,
                "session_url": driver.current_url,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "claude_context": context_data
            }
            
            print(json.dumps(result, indent=2))
        else:
            result = {
                "error": "No response received from ChatGPT",
                "session_url": driver.current_url,
                "page_source_length": len(driver.page_source)
            }
            print(json.dumps(result))
    
    except Exception as e:
        result = {
            "error": f"ChatGPT automation failed: {str(e)}",
            "request_type": request_type
        }
        print(json.dumps(result))
    
    finally:
        driver.quit()

def create_prompt_for_request_type(request_type, context_data):
    """Create specialized prompts for different request types"""
    
    base_context = f"""
# AiCan Dev Context Import
- Working Directory: {context_data.get('working_directory', 'unknown')}
- Trigger: {context_data.get('trigger_line', 'unknown')}
- System: {context_data.get('system_info', {})}

## Claude Code Logs (Recent)
{json.dumps(context_data.get('recent_logs', [])[-10:], indent=2)}

## Project State
{json.dumps(context_data.get('project_state', {}), indent=2)}

## Current Tasks
{json.dumps(context_data.get('todo_state', []), indent=2)}
"""
    
    if request_type == "failure":
        return f"""
{base_context}

# CLAUDE CODE TASK FAILURE - EXPERT ANALYSIS REQUIRED

You are now acting as the expert AI architect for AiCan Dev. Claude Code has encountered a task failure and needs your thinking mode analysis.

## Request
Please analyze this failure using your advanced reasoning and provide:

1. **Root Cause Analysis** - systematic debugging approach
2. **Alternative Solutions** - at least 3 different approaches
3. **Recommended Implementation** - step-by-step plan with validation
4. **Prevention Strategy** - how to avoid similar failures

## Required Output Format
Please provide your response as structured JSON for automated processing:

```json
{{
    "root_cause": "detailed technical analysis",
    "alternative_solutions": [
        {{"approach": "solution1", "pros": ["pro1"], "cons": ["con1"]}},
        {{"approach": "solution2", "pros": ["pro2"], "cons": ["con2"]}},
        {{"approach": "solution3", "pros": ["pro3"], "cons": ["con3"]}}
    ],
    "recommended_approach": "best solution with rationale",
    "implementation_steps": [
        "step 1 with validation check",
        "step 2 with validation check",
        "step 3 with validation check"
    ],
    "prevention_measures": ["measure1", "measure2", "measure3"],
    "confidence_score": 0.85,
    "estimated_implementation_time": "2 hours",
    "risk_assessment": "low/medium/high"
}}
```

Use your thinking mode to work through this systematically.
"""
    
    elif request_type == "completion":
        return f"""
{base_context}

# CLAUDE CODE COMPLETION REVIEW

Claude Code has completed its TodoWrite tasks. Please review for:

1. **Code Quality Assessment**
2. **SOLID Principles Compliance** 
3. **Deployment Readiness**
4. **Next Steps Recommendation**

Provide structured review in JSON format:

```json
{{
    "quality_assessment": "detailed review",
    "solid_compliance": "pass/fail with details",
    "deployment_ready": true/false,
    "recommended_next_steps": ["step1", "step2"],
    "approval_status": "approved/requires_changes",
    "reviewer_confidence": 0.9
}}
```
"""
    
    elif request_type == "quality_review":
        return f"""
{base_context}

# CODE QUALITY GATE FAILURE

Please perform expert code review focusing on:

1. **SOLID Principles Violations**
2. **Security Vulnerabilities**  
3. **Performance Issues**
4. **Refactoring Recommendations**

Provide structured quality report in JSON format.
"""
    
    elif request_type == "escalation":
        return f"""
{base_context}

# ESCALATION TO EXPERT LEVEL

This task requires expert-level analysis and decision making. Please provide:

1. **Situation Assessment**
2. **Strategic Recommendations**
3. **User Communication Strategy**
4. **Escalation Decision**

Format as structured JSON with clear recommendations.
"""
    
    return f"{base_context}\n\nPlease analyze this context and provide expert guidance."

if __name__ == "__main__":
    main()
EOF
    
    chmod +x "$script_file"
}

# Route ChatGPT response back to Claude Code
route_chatgpt_response_to_claude() {
    local request_type="$1"
    local output_file="$2"
    
    if [[ ! -f "$output_file" ]]; then
        log_colored "$RED" "❌ Output file not found: $output_file"
        return 1
    fi
    
    local success=$(jq -r '.success // false' "$output_file")
    
    if [[ "$success" == "true" ]]; then
        # Extract structured response
        local structured_response=$(jq '.structured_response' "$output_file")
        local chatgpt_text=$(jq -r '.chatgpt_response' "$output_file")
        
        # Create Claude Code integration file
        local integration_file=".claude/integrations/chatgpt_response_$(date +%s).json"
        mkdir -p "$(dirname "$integration_file")"
        
        cat > "$integration_file" << EOF
{
    "source": "chatgpt_5_canvas",
    "request_type": "$request_type",
    "response_data": $structured_response,
    "full_response": "$chatgpt_text",
    "integration_actions": $(generate_integration_actions "$request_type" "$structured_response"),
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
    "status": "ready_for_claude_processing"
}
EOF
        
        log_colored "$GREEN" "✅ ChatGPT response integrated: $integration_file"
        
        # Trigger Claude Code to process the response
        trigger_claude_processing "$integration_file"
        
    else
        local error=$(jq -r '.error // "Unknown error"' "$output_file")
        log_colored "$RED" "❌ ChatGPT response failed: $error"
        
        # Create failure notification
        local failure_file=".claude/failures/chatgpt_failure_$(date +%s).json"
        mkdir -p "$(dirname "$failure_file")"
        
        cp "$output_file" "$failure_file"
        
        # Escalate to Tu or user if needed
        escalate_chatgpt_failure "$failure_file"
    fi
}

# Generate integration actions based on response type
generate_integration_actions() {
    local request_type="$1"
    local structured_response="$2"
    
    case "$request_type" in
        "failure")
            echo '[
                "apply_recommended_solution",
                "execute_implementation_steps", 
                "validate_fix",
                "update_prevention_measures"
            ]'
            ;;
        "completion")
            echo '[
                "execute_quality_checks",
                "validate_solid_compliance",
                "prepare_deployment",
                "update_documentation"
            ]'
            ;;
        "quality_review")
            echo '[
                "apply_refactoring_suggestions",
                "fix_security_vulnerabilities",
                "optimize_performance",
                "validate_improvements"
            ]'
            ;;
        "escalation")
            echo '[
                "implement_strategic_recommendations",
                "prepare_user_communication",
                "execute_escalation_decision"
            ]'
            ;;
        *)
            echo '["process_general_recommendations"]'
            ;;
    esac
}

# Trigger Claude Code to process ChatGPT response
trigger_claude_processing() {
    local integration_file="$1"
    
    # Create a trigger file that Claude Code monitors
    local trigger_file=".claude/triggers/chatgpt_response_ready.trigger"
    mkdir -p "$(dirname "$trigger_file")"
    
    cat > "$trigger_file" << EOF
{
    "trigger_type": "chatgpt_response_ready",
    "integration_file": "$integration_file",
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
    "requires_processing": true
}
EOF
    
    log_colored "$BLUE" "🔔 Triggered Claude Code processing: $trigger_file"
}

# Escalate ChatGPT failure
escalate_chatgpt_failure() {
    local failure_file="$1"
    
    # Create escalation trigger
    local escalation_file=".claude/escalations/chatgpt_failure_$(date +%s).json"
    mkdir -p "$(dirname "$escalation_file")"
    
    cat > "$escalation_file" << EOF
{
    "escalation_type": "chatgpt_automation_failure",
    "failure_file": "$failure_file",
    "requires_manual_intervention": true,
    "escalation_level": "tu_review",
    "created_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
    
    log_colored "$RED" "🚨 Escalated ChatGPT failure: $escalation_file"
}

# Cleanup function
cleanup() {
    log_colored "$YELLOW" "🛑 Shutting down Claude-ChatGPT Bridge..."
    
    # Kill any running automation processes
    pkill -f "chatgpt_automation" || true
    
    # Save final state
    echo "0" > ".claude/state/last_processed_line"
    
    exit 0
}

# Setup signal handlers
trap cleanup SIGINT SIGTERM

# Main execution
case "${1:-monitor}" in
    "monitor")
        monitor_claude_code
        ;;
    "test")
        log_colored "$BLUE" "🧪 Testing ChatGPT automation..."
        # Create test request
        test_context='{"trigger_line": "TEST: TodoWrite failed", "test_mode": true}'
        queue_chatgpt_request "failure" "TEST: TodoWrite failed"
        process_chatgpt_queue
        ;;
    "status")
        echo "Claude-ChatGPT Bridge Status:"
        echo "Queue: $(ls "$CHATGPT_QUEUE_DIR"/*.json 2>/dev/null | wc -l) requests"
        echo "Completed: $(ls "$CHATGPT_QUEUE_DIR/completed/"*.json 2>/dev/null | wc -l)"
        echo "Failed: $(ls "$CHATGPT_QUEUE_DIR/failed/"*.json 2>/dev/null | wc -l)"
        ;;
    "help"|*)
        echo "Usage: $0 {monitor|test|status|help}"
        echo "  monitor - Start continuous monitoring (default)"
        echo "  test    - Run test automation"
        echo "  status  - Show current status"
        echo "  help    - Show this help"
        ;;
esac