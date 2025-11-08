#!/bin/zsh

# Git repositories to clean
GIT_REPOS=(
  "/Users/nguythe/AiCan_2.0"
  "/Users/nguythe/.nvm"
)

# Project directories to clean (non-git)
PROJECT_DIRS=(
  "/Users/nguythe/AgentsToolkitProjects/[A]iCan"
  "/Users/nguythe/Documents/DSPy_N8N_Workflows"
  "/Users/nguythe/ag06-controller"
  "/Users/nguythe/karaoke-app"
  "/Users/nguythe/n8n-langgraph-integration"
  "/Users/nguythe/youtube-karaoke-app"
  "/Users/nguythe/aios-project"
)

# Safety check function
check_repo_safety() {
  local repo="$1"
  
  # Check if directory exists
  if [[ ! -d "$repo" ]]; then
    echo "⚠️  Warning: Directory $repo does not exist, skipping..."
    return 1
  fi
  
  # Check if it's a git repository
  if [[ ! -d "$repo/.git" ]]; then
    echo "⚠️  Warning: $repo is not a git repository, skipping..."
    return 1
  fi
  
  # Check for uncommitted changes
  cd "$repo" || return 1
  if ! git diff --quiet || ! git diff --cached --quiet; then
    echo "⚠️  Warning: $repo has uncommitted changes, skipping cleanup..."
    return 1
  fi
  
  return 0
}

# Cleanup function for any directory
cleanup_directory() {
  local dir="$1"
  local is_git="$2"
  
  cd "$dir" || return 1
  echo "✅ Cleaning $dir"
  
  # Count files before cleanup
  if [[ "$is_git" == "true" ]]; then
    BEFORE_COUNT=$(find . -type f -not -path './.git/*' | wc -l)
  else
    BEFORE_COUNT=$(find . -type f | wc -l)
  fi
  
  # Remove Python cache files (safe to delete)
  echo "  🐍 Removing Python cache..."
  find . -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
  find . -type f -name '*.pyc' -delete 2>/dev/null || true
  find . -type f -name '*.pyo' -delete 2>/dev/null || true
  
  # Remove Node.js cache and dependencies (if package.json exists and node_modules is large)
  if [[ -f "package.json" && -d "node_modules" ]]; then
    NODE_SIZE=$(du -sm node_modules 2>/dev/null | cut -f1 || echo "0")
    if [[ $NODE_SIZE -gt 100 ]]; then
      echo "  📦 Large node_modules detected (${NODE_SIZE}MB), removing..."
      rm -rf node_modules
    fi
  fi
  
  # Remove common cache directories
  echo "  🗑️  Removing cache directories..."
  find . -type d -name '.pytest_cache' -exec rm -rf {} + 2>/dev/null || true
  find . -type d -name '.coverage' -exec rm -rf {} + 2>/dev/null || true
  find . -type d -name 'htmlcov' -exec rm -rf {} + 2>/dev/null || true
  find . -type d -name '.next' -exec rm -rf {} + 2>/dev/null || true
  find . -type d -name 'dist' -exec rm -rf {} + 2>/dev/null || true
  find . -type d -name 'build' -exec rm -rf {} + 2>/dev/null || true
  
  # Remove log files older than 7 days
  echo "  📝 Removing old log files..."
  if [[ "$is_git" == "true" ]]; then
    find . -name '*.log' -type f -mtime +7 -not -path './.git/*' -delete 2>/dev/null || true
  else
    find . -name '*.log' -type f -mtime +7 -delete 2>/dev/null || true
  fi
  
  # Remove temporary files
  echo "  🗂️  Removing temporary files..."
  find . -name '*.tmp' -type f -delete 2>/dev/null || true
  find . -name '*~' -type f -delete 2>/dev/null || true
  find . -name '.DS_Store' -type f -delete 2>/dev/null || true
  
  # Remove empty directories (but not .git)
  echo "  📁 Removing empty directories..."
  if [[ "$is_git" == "true" ]]; then
    find . -type d -empty -not -path './.git*' -delete 2>/dev/null || true
  else
    find . -type d -empty -delete 2>/dev/null || true
  fi
  
  # Count files after cleanup
  if [[ "$is_git" == "true" ]]; then
    AFTER_COUNT=$(find . -type f -not -path './.git/*' | wc -l)
  else
    AFTER_COUNT=$(find . -type f | wc -l)
  fi
  FILES_REMOVED=$((BEFORE_COUNT - AFTER_COUNT))
  
  echo "  ✨ Cleanup complete: $FILES_REMOVED files removed"
  echo ""
}

# Clean Git repositories
echo "🚀 Cleaning Git repositories..."
for REPO in "${GIT_REPOS[@]}"; do
  echo "🧹 Checking Git repo: $REPO"
  
  # Safety checks
  if ! check_repo_safety "$REPO"; then
    continue
  fi
  
  cleanup_directory "$REPO" "true"
done

# Clean project directories
echo "🚀 Cleaning project directories..."
for DIR in "${PROJECT_DIRS[@]}"; do
  echo "🧹 Checking project dir: $DIR"
  
  # Check if directory exists
  if [[ ! -d "$DIR" ]]; then
    echo "  ⚠️  Warning: Directory $DIR does not exist, skipping..."
    continue
  fi
  
  cleanup_directory "$DIR" "false"
done

# Clean specific directories in home folder (avoiding system directories)
echo "🚀 Cleaning specific home directory projects..."
HOME_PROJECTS=(
  "/Users/nguythe/ag06-controller"
  "/Users/nguythe/karaoke-app" 
  "/Users/nguythe/n8n-langgraph-integration"
  "/Users/nguythe/youtube-karaoke-app"
  "/Users/nguythe/aios-project"
  "/Users/nguythe/cloud"
  "/Users/nguythe/k8s"
)

for DIR in "${HOME_PROJECTS[@]}"; do
  if [[ -d "$DIR" ]]; then
    echo "🧹 Cleaning home project: $DIR"
    cleanup_directory "$DIR" "false"
  fi
done

# Clean home directory Python/Node cache without deep traversal
echo "🧹 Quick home directory cache cleanup..."
cd "/Users/nguythe" || exit 1
echo "  🐍 Removing Python cache in home..."
find . -maxdepth 3 -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
find . -maxdepth 3 -name '*.pyc' -delete 2>/dev/null || true
find . -maxdepth 2 -name '*.log' -mtime +7 -delete 2>/dev/null || true
find . -maxdepth 2 -name '.DS_Store' -delete 2>/dev/null || true

echo "🎉 All cleanup completed!"
