#!/bin/bash

# Terminal Integration Script for Universal Todo System
# Integrates todo management into bash/zsh shells across all terminals

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Todo system integration functions
todo_init() {
    # Set terminal session ID based on current session
    export TERMINAL_SESSION="${USER}-$(date +%s)-$$"
    export TODO_PROJECT="${PWD##*/}"
    
    echo -e "${GREEN}🖥️  Terminal Session: ${TERMINAL_SESSION}${NC}"
    echo -e "${BLUE}📁 Project: ${TODO_PROJECT}${NC}"
    
    # Create initial session
    node -e "
    const { universalTodos } = require('./lib/terminal-orchestration/universal-todo-system.ts');
    universalTodos.createTerminalSession('${TERMINAL_SESSION}', '${TODO_PROJECT}');
    " 2>/dev/null || echo -e "${YELLOW}⚠️  Todo system not available in this directory${NC}"
}

# Quick todo commands
alias t='todo'
alias tl='todo list'
alias ta='todo add'
alias ts='todo start'
alias td='todo done'
alias tstats='todo stats'

# Enhanced todo functions
todo_quick_add() {
    if [ -z "$1" ]; then
        echo -e "${RED}Usage: tq <todo content>${NC}"
        return 1
    fi
    
    todo add "$*"
    todo list pending | head -5
}

todo_quick_start() {
    if [ -z "$1" ]; then
        echo -e "${YELLOW}Available pending todos:${NC}"
        todo list pending | head -5
        return 0
    fi
    
    todo start "$1"
}

todo_status_bar() {
    # Display todo stats in terminal prompt
    local stats=$(todo stats 2>/dev/null | grep "Total Todos" | awk '{print $3}' || echo "0")
    local active=$(todo list in_progress 2>/dev/null | grep -c "⚡" || echo "0")
    
    if [ "$active" -gt 0 ]; then
        echo -e "${GREEN}📋${stats} ⚡${active}${NC}"
    elif [ "$stats" -gt 0 ]; then
        echo -e "${BLUE}📋${stats}${NC}"
    fi
}

# Aliases for quick access
alias tq='todo_quick_add'
alias tqs='todo_quick_start'

# Integration with common development commands
todo_git_integration() {
    # Hook into git commands to update todos
    alias git_orig=$(which git)
    
    git() {
        case "$1" in
            commit)
                # Auto-complete todos based on commit messages
                local message=""
                for arg in "$@"; do
                    if [[ $arg == -m* ]]; then
                        message=${arg#-m}
                        break
                    fi
                done
                
                if [[ $message == *"fix"* ]] || [[ $message == *"complete"* ]]; then
                    echo -e "${GREEN}🔍 Checking for related todos to mark complete...${NC}"
                    todo list in_progress
                fi
                ;;
        esac
        
        git_orig "$@"
    }
}

# Development workflow integration
todo_dev_workflow() {
    # Common development workflow commands with todo integration
    
    # Start development session
    dev_start() {
        local project=${1:-${PWD##*/}}
        echo -e "${GREEN}🚀 Starting development session for: $project${NC}"
        
        # Initialize todo session
        todo_init
        
        # Show current todos
        echo -e "\n${YELLOW}📋 Current todos:${NC}"
        todo list | head -10
        
        # Ask if user wants to start a specific todo
        echo -e "\n${BLUE}💡 Want to start working on a specific todo? Use: tqs <todo-id>${NC}"
    }
    
    # End development session
    dev_end() {
        echo -e "${GREEN}📊 Development session summary:${NC}"
        todo stats
        
        # Show completed todos from this session
        echo -e "\n${GREEN}✅ Completed this session:${NC}"
        todo list completed | grep "$(date +%Y-%m-%d)" | head -5
        
        echo -e "\n${BLUE}👋 Session ended. Great work!${NC}"
    }
    
    alias devstart='dev_start'
    alias devend='dev_end'
}

# Tmux integration
todo_tmux_integration() {
    if command -v tmux >/dev/null 2>&1; then
        # Set tmux session name based on todo project
        alias tmux_todo='tmux new-session -s "${TODO_PROJECT:-default}" -c "${PWD}"'
        
        # Display todo status in tmux status bar
        export TMUX_TODO_STATUS='#(todo_status_bar)'
    fi
}

# PM2 integration for process management
todo_pm2_integration() {
    if command -v pm2 >/dev/null 2>&1; then
        # Start processes with todo tracking
        pm2_todo_start() {
            local app_name=$1
            local script=$2
            
            # Create todo for monitoring this process
            todo add "Monitor PM2 process: $app_name"
            
            pm2 start "$script" --name "$app_name"
            pm2 logs "$app_name" &
            
            echo -e "${GREEN}🚀 Started $app_name with todo tracking${NC}"
        }
        
        alias pm2todo='pm2_todo_start'
    fi
}

# Shell prompt integration
todo_prompt_integration() {
    # Add todo status to PS1 prompt
    if [ -n "$BASH_VERSION" ]; then
        # Bash prompt
        export PS1="\[\033[01;32m\]\u@\h\[\033[00m\]:\[\033[01;34m\]\w\[\033[00m\] \$(todo_status_bar)\$ "
    elif [ -n "$ZSH_VERSION" ]; then
        # Zsh prompt
        autoload -U add-zsh-hook
        add-zsh-hook precmd todo_status_bar
        export PROMPT="%{$fg[green]%}%n@%m%{$reset_color%}:%{$fg[blue]%}%~%{$reset_color%} $(todo_status_bar)$ "
    fi
}

# Main initialization function
init_todo_terminal() {
    echo -e "${GREEN}🚀 Initializing Universal Todo Terminal Integration${NC}"
    
    # Core initialization
    todo_init
    
    # Feature integrations
    todo_git_integration
    todo_dev_workflow
    todo_tmux_integration
    todo_pm2_integration
    todo_prompt_integration
    
    echo -e "${GREEN}✅ Todo system integrated with terminal${NC}"
    echo -e "${BLUE}💡 Available commands: t, tl, ta, ts, td, tq, devstart, devend${NC}"
    echo -e "${YELLOW}📖 Type 'todo' for help and current status${NC}"
}

# Auto-initialize if sourced
if [[ "${BASH_SOURCE[0]}" != "${0}" ]]; then
    init_todo_terminal
fi

# Export functions for use in other scripts
export -f todo_init todo_quick_add todo_quick_start todo_status_bar
export -f dev_start dev_end init_todo_terminal