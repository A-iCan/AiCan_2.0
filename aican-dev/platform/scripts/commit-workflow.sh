#!/usr/bin/env bash
# 🚀 Streamlined Git Workflow for AiCan Dev Platform
# Token-efficient commit and push with enterprise standards

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if we're in a git repository
if ! git rev-parse --git-dir > /dev/null 2>&1; then
    echo -e "${RED}❌ Not in a git repository${NC}"
    exit 1
fi

# Function to show current status
show_status() {
    echo -e "${BLUE}📊 Current Git Status:${NC}"
    echo "==================="
    git status --short
    echo
}

# Function to create optimized commit
create_commit() {
    local commit_message="$1"

    echo -e "${YELLOW}📝 Staging all changes...${NC}"
    git add -A

    if git diff --cached --quiet; then
        echo -e "${YELLOW}⚠️  No changes to commit${NC}"
        return 1
    fi

    echo -e "${YELLOW}💾 Creating commit...${NC}"
    git commit -m "$commit_message"

    return 0
}

# Function to push changes
push_changes() {
    echo -e "${YELLOW}🚀 Pushing to remote...${NC}"

    # Get current branch
    local current_branch
    current_branch=$(git branch --show-current)

    # Push with upstream tracking
    if git push -u origin "$current_branch" 2>/dev/null; then
        echo -e "${GREEN}✅ Successfully pushed to origin/$current_branch${NC}"
        return 0
    else
        echo -e "${RED}❌ Push failed. Trying simple push...${NC}"
        if git push; then
            echo -e "${GREEN}✅ Successfully pushed${NC}"
            return 0
        else
            echo -e "${RED}❌ Push failed. Manual intervention required.${NC}"
            return 1
        fi
    fi
}

# Function to create PR with GitHub CLI
create_pr() {
    if command -v gh >/dev/null 2>&1; then
        echo -e "${YELLOW}🔗 Creating Pull Request...${NC}"

        if gh pr create --fill --draft; then
            echo -e "${GREEN}✅ Draft PR created successfully${NC}"

            # Show PR URL
            local pr_url
            pr_url=$(gh pr view --json url --jq .url)
            if [[ -n "$pr_url" ]]; then
                echo -e "${BLUE}🔗 PR URL: $pr_url${NC}"
            fi
        else
            echo -e "${YELLOW}⚠️  PR creation failed or PR already exists${NC}"
        fi
    else
        echo -e "${YELLOW}💡 Install 'gh' CLI for automatic PR creation${NC}"
        echo -e "   ${BLUE}https://cli.github.com/${NC}"
    fi
}

# Main workflow function
main() {
    local commit_message="$1"

    # Default commit message if not provided
    if [[ -z "$commit_message" ]]; then
        commit_message="feat: update AiCan Dev Platform with resource-aware monitoring

- Add enterprise tmux cockpit with GPU/CPU monitoring
- Implement ML task scheduler with intelligent queuing
- Create Notion integration blocks for team coordination
- Following Code Agent assessment recommendations

🤖 Generated with [Claude Code](https://claude.ai/code)

Co-Authored-By: Claude <noreply@anthropic.com>"
    fi

    echo -e "${BLUE}🚀 AiCan Dev Platform - Streamlined Git Workflow${NC}"
    echo "============================================="

    # Show current status
    show_status

    # Create commit
    if create_commit "$commit_message"; then
        echo -e "${GREEN}✅ Commit created successfully${NC}"
    else
        exit 1
    fi

    # Push changes
    if push_changes; then
        echo -e "${GREEN}✅ Changes pushed successfully${NC}"
    else
        echo -e "${RED}❌ Push failed - stopping workflow${NC}"
        exit 1
    fi

    # Create PR if requested
    if [[ "$2" == "--pr" ]] || [[ "$2" == "-p" ]]; then
        create_pr
    fi

    echo
    echo -e "${GREEN}🎉 Workflow completed successfully!${NC}"
    echo -e "${BLUE}Next steps:${NC}"
    echo -e "  • Review changes in your Git provider"
    echo -e "  • Merge PR when ready"
    echo -e "  • Monitor system with: ${YELLOW}./platform/scripts/tmux-optimize.sh${NC}"
}

# Usage information
usage() {
    echo "Usage: $0 [commit_message] [--pr]"
    echo
    echo "Examples:"
    echo "  $0                                    # Use default commit message"
    echo "  $0 \"Add new feature\"                 # Custom commit message"
    echo "  $0 \"Fix bug\" --pr                   # Commit, push, and create PR"
    echo "  $0 \"Update docs\" -p                 # Short form for PR creation"
    echo
    echo "Aliases for efficiency:"
    echo "  alias gcp='./platform/scripts/commit-workflow.sh'"
    echo "  alias gcpr='./platform/scripts/commit-workflow.sh \"\" --pr'"
}

# Handle arguments
case "$1" in
    -h|--help)
        usage
        exit 0
        ;;
    *)
        main "$1" "$2"
        ;;
esac
