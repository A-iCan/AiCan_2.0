#!/bin/bash
# Agent Management Script - Unified interface for cloud and repo agents

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

case "$1" in
    "list")
        echo "=== Repository Applications ==="
        find "$PROJECT_ROOT" -name "package.json" -o -name "pyproject.toml" | grep -v node_modules | while read -r file; do
            echo "  📦 $(basename "$(dirname "$file")") -> $file"
        done
        
        echo -e "\n=== Cloud Agents ==="
        if [ -d "$HOME/.claude/agents" ]; then
            ls -1 "$HOME/.claude/agents/"*.md 2>/dev/null | while read -r agent; do
                echo "  🤖 $(basename "$agent" .md)"
            done
        fi
        ;;
        
    "validate")
        echo "🔍 Validating agent consistency..."
        python3 "$PROJECT_ROOT/utils/agent_validator.py"
        ;;
        
    "cleanup")
        echo "🧹 Cleaning up orphaned agents..."
        python3 "$PROJECT_ROOT/utils/agent_validator.py" --cleanup
        ;;
        
    "dry-run")
        echo "🔍 Checking what would be cleaned up..."
        python3 "$PROJECT_ROOT/utils/agent_validator.py" --dry-run
        ;;
        
    "karaoke-check")
        echo "🎤 Checking for karaoke-related agents and files..."
        echo -e "\nCloud agents with 'karaoke':"
        find "$HOME/.claude/agents" -name "*karaoke*.md" 2>/dev/null || echo "  None found ✅"
        
        echo -e "\nRepository apps with 'karaoke' or 'aikara':"
        find "$PROJECT_ROOT" -name "package.json" | xargs grep -l "karaoke\|aikara" 2>/dev/null | grep -v node_modules || echo "  None found"
        
        echo -e "\nKaraoke files in project (excluding aikara-web-app):"
        find "$PROJECT_ROOT" -name "*karaoke*" -type f | grep -v aikara-web-app | grep -v node_modules | head -10
        ;;
        
    *)
        echo "Usage: $0 {list|validate|cleanup|dry-run|karaoke-check}"
        echo ""
        echo "Commands:"
        echo "  list          - List all repository apps and cloud agents"
        echo "  validate      - Check consistency between cloud and repo agents"
        echo "  cleanup       - Remove orphaned cloud agents"
        echo "  dry-run       - Show what would be cleaned up"
        echo "  karaoke-check - Check specifically for karaoke-related items"
        ;;
esac