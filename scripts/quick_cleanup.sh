#!/bin/zsh

echo "🚀 Quick Repository Cleanup"

# Quick cleanup function
quick_clean() {
  local dir="$1"
  echo "🧹 Quick cleaning: $dir"
  
  if [[ ! -d "$dir" ]]; then
    echo "  ⚠️  Directory not found, skipping..."
    return
  fi
  
  cd "$dir" || return
  
  # Count before
  BEFORE=$(find . -name '__pycache__' -o -name '*.pyc' -o -name '*.log' -o -name '.DS_Store' | wc -l)
  
  # Quick cleanup
  find . -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true
  find . -name '*.pyc' -delete 2>/dev/null || true
  find . -name '*.log' -mtime +7 -delete 2>/dev/null || true
  find . -name '.DS_Store' -delete 2>/dev/null || true
  
  # Count after
  AFTER=$(find . -name '__pycache__' -o -name '*.pyc' -o -name '*.log' -o -name '.DS_Store' | wc -l)
  CLEANED=$((BEFORE - AFTER))
  
  echo "  ✨ Cleaned $CLEANED items"
}

# Clean main repositories
quick_clean "/Users/nguythe/AiCan_2.0"
quick_clean "/Users/nguythe/Documents/DSPy_N8N_Workflows"
quick_clean "/Users/nguythe/ag06-controller"
quick_clean "/Users/nguythe/karaoke-app"
quick_clean "/Users/nguythe/n8n-langgraph-integration"
quick_clean "/Users/nguythe/youtube-karaoke-app"
quick_clean "/Users/nguythe/aios-project"

echo "🎉 Quick cleanup completed!"