#!/bin/bash
# Shell Functions for Claude Code Director Workflow
# Add these to your ~/.zshrc or ~/.bashrc

# ============================================
# FUNCTION 1: fix - Auto-fix the last failed command
# ============================================
fix() {
  # Get the last command from history
  local last_command=$(fc -ln -1)
  
  # Execute and capture output
  local output
  output=$(eval "$last_command" 2>&1)
  local exit_code=$?
  
  # Create prompt for Claude
  local prompt="The following command failed with exit code $exit_code:

COMMAND:
\`\`\`sh
$last_command
\`\`\`

OUTPUT:
\`\`\`
$output
\`\`\`

Please analyze the command and its output, then provide the corrected command with a brief explanation."

  # Send to Claude
  echo "$prompt" | claude -p --append-system-prompt "You are a shell debugging expert. Provide the corrected command and explain the fix briefly."
}

# ============================================
# FUNCTION 2: x - Natural language command generation
# ============================================
x() {
  local prompt="$*"
  
  if [ -z "$prompt" ]; then
    echo "Usage: x <natural language description of command>"
    echo "Example: x 'find all files over 50MB created in the last week'"
    return 1
  fi
  
  claude -p "$prompt" \
    --allowedTools "Read" \
    --append-system-prompt "You are a command-line expert. Output ONLY the raw command(s), with no Markdown, no backticks, and no explanation. If multiple commands are needed, separate them with && or use a pipeline."
}

# ============================================
# FUNCTION 3: explain - Explain the last command
# ============================================
explain() {
  local last_command=$(fc -ln -1)
  
  echo "Explaining: $last_command"
  echo ""
  
  echo "$last_command" | claude -p "Explain this command in detail" \
    --append-system-prompt "You are a command-line tutor. Explain what this command does, breaking down each part and flag. Use simple language."
}

# ============================================
# FUNCTION 4: claudify - Run any command through Claude
# ============================================
claudify() {
  local cmd="$1"
  shift
  local args="$*"
  
  # Execute command and capture output
  local output
  output=$($cmd $args 2>&1)
  local exit_code=$?
  
  # Send to Claude for analysis
  local prompt="Command: $cmd $args
Exit Code: $exit_code

Output:
$output

Please analyze this output and provide insights or suggestions."
  
  echo "$prompt" | claude -p
}

# ============================================
# FUNCTION 5: commit_smart - AI-generated commit message
# ============================================
commit_smart() {
  local message="$*"
  
  # Get staged changes
  local diff=$(git diff --cached)
  
  if [ -z "$diff" ]; then
    echo "No staged changes. Stage files with 'git add' first."
    return 1
  fi
  
  if [ -z "$message" ]; then
    # Generate commit message with Claude
    echo "Generating commit message..."
    message=$(echo "$diff" | claude -p "Analyze these git changes and generate a concise, conventional commit message. Output ONLY the commit message, no explanation." --output-format text)
  fi
  
  echo "Commit message: $message"
  echo ""
  read -p "Proceed with commit? (y/n) " -n 1 -r
  echo
  
  if [[ $REPLY =~ ^[Yy]$ ]]; then
    git commit -m "$message"
  fi
}

# ============================================
# FUNCTION 6: review_pr - Review a PR with Claude
# ============================================
review_pr() {
  local pr_number="$1"
  
  if [ -z "$pr_number" ]; then
    echo "Usage: review_pr <pr-number>"
    return 1
  fi
  
  # Get PR diff using gh CLI
  local pr_diff=$(gh pr diff $pr_number)
  
  if [ -z "$pr_diff" ]; then
    echo "Failed to get PR diff. Make sure gh CLI is authenticated."
    return 1
  fi
  
  echo "Reviewing PR #$pr_number..."
  echo ""
  
  echo "$pr_diff" | claude -p "Review this pull request. Focus on: 1) Security issues, 2) Performance problems, 3) Code quality, 4) Best practices violations. Provide actionable feedback." \
    --append-system-prompt "You are a senior code reviewer. Be thorough but constructive."
}

# ============================================
# FUNCTION 7: analyze_logs - Analyze log files with Claude
# ============================================
analyze_logs() {
  local log_file="$1"
  local query="${2:-Find any errors or anomalies}"
  
  if [ -z "$log_file" ]; then
    echo "Usage: analyze_logs <log-file> [query]"
    return 1
  fi
  
  if [ ! -f "$log_file" ]; then
    echo "Log file not found: $log_file"
    return 1
  fi
  
  cat "$log_file" | claude -p "$query" \
    --append-system-prompt "You are a log analysis expert. Identify patterns, errors, and anomalies. Provide clear, actionable insights."
}

# ============================================
# FUNCTION 8: test_coverage - Check test coverage and suggest improvements
# ============================================
test_coverage() {
  local file="$1"
  
  if [ -z "$file" ]; then
    echo "Usage: test_coverage <file-path>"
    return 1
  fi
  
  if [ ! -f "$file" ]; then
    echo "File not found: $file"
    return 1
  fi
  
  cat "$file" | claude -p "Analyze this code and suggest test cases that should be added to improve coverage. Focus on edge cases, error scenarios, and critical paths." \
    --append-system-prompt "You are a testing expert. Suggest specific, actionable test cases."
}

# ============================================
# FUNCTION 9: refactor_suggest - Get refactoring suggestions
# ============================================
refactor_suggest() {
  local file="$1"
  
  if [ -z "$file" ]; then
    echo "Usage: refactor_suggest <file-path>"
    return 1
  fi
  
  if [ ! -f "$file" ]; then
    echo "File not found: $file"
    return 1
  fi
  
  cat "$file" | claude -p "Analyze this code and suggest refactorings to improve: 1) Readability, 2) Maintainability, 3) Performance, 4) Testability. Prioritize the most impactful changes." \
    --append-system-prompt "You are a refactoring expert. Provide specific, actionable suggestions with code examples."
}

# ============================================
# FUNCTION 10: debug_help - Get debugging help
# ============================================
debug_help() {
  local error_msg="$*"
  
  if [ -z "$error_msg" ]; then
    echo "Usage: debug_help <error message>"
    echo "Or: <command> 2>&1 | debug_help"
    
    # Check if stdin has data
    if [ -t 0 ]; then
      return 1
    fi
    
    # Read from stdin
    error_msg=$(cat)
  fi
  
  echo "$error_msg" | claude -p "Help me debug this error. Explain what's wrong and how to fix it." \
    --append-system-prompt "You are a debugging expert. Provide clear explanations and actionable solutions."
}

# ============================================
# ALIASES for convenience
# ============================================
alias cfix='fix'
alias cexplain='explain'
alias ccommit='commit_smart'
alias creview='review_pr'
alias clogs='analyze_logs'
alias cdebug='debug_help'

# ============================================
# USAGE EXAMPLES
# ============================================
# 
# 1. Auto-fix failed command:
#    $ npm test
#    (fails)
#    $ fix
#
# 2. Natural language command generation:
#    $ x "find all Python files modified in the last 24 hours"
#
# 3. Explain a command:
#    $ explain
#
# 4. Smart commit:
#    $ git add .
#    $ commit_smart
#
# 5. Review PR:
#    $ review_pr 123
#
# 6. Analyze logs:
#    $ analyze_logs app.log "find authentication failures"
#
# 7. Debug error:
#    $ npm run build 2>&1 | debug_help
#
# ============================================

echo "Claude Code shell functions loaded!"
echo "Available functions: fix, x, explain, claudify, commit_smart, review_pr, analyze_logs, test_coverage, refactor_suggest, debug_help"
