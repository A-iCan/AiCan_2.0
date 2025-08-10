#!/bin/bash

# ChatGPT VS Code Automation Script
# Automates common development workflows with AI assistance

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}🤖 ChatGPT VS Code Automation System${NC}"
echo "======================================"

# Function to open ChatGPT and VS Code together
start_ai_coding() {
    echo -e "${GREEN}Starting AI-powered coding environment...${NC}"
    
    # Open VS Code with project
    code "${1:-.}" &
    
    # Give VS Code time to start
    sleep 2
    
    # Open ChatGPT
    open -a ChatGPT &
    
    echo -e "${GREEN}✅ Environment ready! Press Option+Space to activate ChatGPT${NC}"
}

# Function to create AI-ready project structure
create_ai_project() {
    PROJECT_NAME="${1:-ai_project}"
    echo -e "${YELLOW}Creating AI-optimized project: $PROJECT_NAME${NC}"
    
    mkdir -p "$PROJECT_NAME"
    cd "$PROJECT_NAME"
    
    # Create project structure
    mkdir -p src tests docs .vscode
    
    # Create AI instruction file
    cat > .ai-instructions.md << 'EOF'
# AI Coding Instructions

## Project Context
This project uses AI-assisted development. When making changes:
1. Follow SOLID principles
2. Include comprehensive error handling
3. Add type hints (Python) or JSDoc (JavaScript)
4. Write unit tests for new functions
5. Optimize for performance and readability

## Common AI Commands
- "Refactor this following SOLID principles"
- "Add comprehensive error handling"
- "Generate unit tests with edge cases"
- "Optimize for performance"
- "Add detailed documentation"
- "Find and fix potential bugs"
- "Convert to async/await pattern"
- "Add input validation"

## Code Style
- Use clear, descriptive names
- Keep functions small and focused
- Comment complex logic
- Handle all error cases
- Use type hints/annotations
EOF

    # Create VS Code settings
    cat > .vscode/settings.json << 'EOF'
{
    "editor.formatOnSave": true,
    "editor.codeActionsOnSave": {
        "source.organizeImports": true
    },
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "python.formatting.provider": "black",
    "files.autoSave": "afterDelay",
    "files.autoSaveDelay": 1000,
    "editor.suggestSelection": "first",
    "editor.acceptSuggestionOnCommitCharacter": true,
    "editor.acceptSuggestionOnEnter": "on",
    "editor.quickSuggestions": {
        "other": true,
        "comments": true,
        "strings": true
    }
}
EOF

    # Create sample Python file with AI-ready structure
    cat > src/main.py << 'EOF'
#!/usr/bin/env python3
"""
Main application module.
AI: Optimize this code for production use.
"""

# TODO: Ask AI to add type hints and error handling

def process_data(data):
    """Process input data."""
    # TODO: AI - Add validation
    result = []
    for item in data:
        result.append(item * 2)
    return result

def calculate_metrics(numbers):
    """Calculate statistical metrics."""
    # TODO: AI - Optimize and add more metrics
    total = sum(numbers)
    average = total / len(numbers)
    return {"total": total, "average": average}

def main():
    """Main entry point."""
    # TODO: AI - Add CLI arguments and error handling
    data = [1, 2, 3, 4, 5]
    processed = process_data(data)
    metrics = calculate_metrics(processed)
    print(f"Results: {metrics}")

if __name__ == "__main__":
    main()
EOF

    # Create test file
    cat > tests/test_main.py << 'EOF'
"""
Test suite for main module.
AI: Generate comprehensive test cases.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

import unittest
from main import process_data, calculate_metrics

class TestMain(unittest.TestCase):
    # TODO: AI - Add more test cases with edge cases
    
    def test_process_data(self):
        """Test data processing."""
        result = process_data([1, 2, 3])
        self.assertEqual(result, [2, 4, 6])
    
    def test_calculate_metrics(self):
        """Test metrics calculation."""
        result = calculate_metrics([10, 20, 30])
        self.assertEqual(result["total"], 60)
        self.assertEqual(result["average"], 20)

if __name__ == "__main__":
    unittest.main()
EOF

    echo -e "${GREEN}✅ Project created: $PROJECT_NAME${NC}"
    echo -e "${BLUE}Opening in VS Code...${NC}"
    code .
}

# Function to setup code review workflow
setup_code_review() {
    echo -e "${YELLOW}Setting up AI code review workflow...${NC}"
    
    cat > .vscode/ai_review_template.md << 'EOF'
# AI Code Review Checklist

## Review Request
Please review this code for:

### Security
- [ ] Input validation
- [ ] SQL injection prevention
- [ ] XSS protection
- [ ] Authentication/authorization

### Performance
- [ ] Algorithm efficiency
- [ ] Database query optimization
- [ ] Memory usage
- [ ] Caching opportunities

### Code Quality
- [ ] SOLID principles adherence
- [ ] DRY principle
- [ ] Error handling
- [ ] Code readability

### Testing
- [ ] Test coverage
- [ ] Edge cases
- [ ] Integration tests
- [ ] Performance tests

## AI Commands for Review
1. "Review this code for security vulnerabilities"
2. "Suggest performance optimizations"
3. "Check SOLID principles compliance"
4. "Generate missing test cases"
5. "Identify potential bugs"
EOF

    echo -e "${GREEN}✅ Code review template created${NC}"
}

# Function to create AI snippets
create_ai_snippets() {
    echo -e "${YELLOW}Creating AI-powered code snippets...${NC}"
    
    mkdir -p ~/.config/Code/User/snippets
    
    cat > ~/.config/Code/User/snippets/ai_snippets.code-snippets << 'EOF'
{
    "AI Optimize": {
        "prefix": "ai-optimize",
        "body": [
            "// TODO: AI - Optimize this function for performance",
            "$0"
        ]
    },
    "AI Error Handling": {
        "prefix": "ai-error",
        "body": [
            "// TODO: AI - Add comprehensive error handling",
            "$0"
        ]
    },
    "AI Tests": {
        "prefix": "ai-test",
        "body": [
            "// TODO: AI - Generate unit tests with edge cases",
            "$0"
        ]
    },
    "AI Refactor": {
        "prefix": "ai-refactor",
        "body": [
            "// TODO: AI - Refactor following SOLID principles",
            "$0"
        ]
    },
    "AI Documentation": {
        "prefix": "ai-docs",
        "body": [
            "// TODO: AI - Add comprehensive documentation",
            "$0"
        ]
    }
}
EOF

    echo -e "${GREEN}✅ AI snippets installed${NC}"
}

# Main menu
show_menu() {
    echo ""
    echo "Choose an option:"
    echo "1) Start AI Coding Environment"
    echo "2) Create New AI-Optimized Project"
    echo "3) Setup Code Review Workflow"
    echo "4) Install AI Code Snippets"
    echo "5) Run All Setup Steps"
    echo "6) Exit"
    echo ""
}

# Process menu choice
case "${1:-menu}" in
    start)
        start_ai_coding "${2:-.}"
        ;;
    create)
        create_ai_project "$2"
        ;;
    review)
        setup_code_review
        ;;
    snippets)
        create_ai_snippets
        ;;
    all)
        create_ai_snippets
        setup_code_review
        echo -e "${GREEN}✅ All automation features installed!${NC}"
        ;;
    menu|*)
        while true; do
            show_menu
            read -p "Enter choice [1-6]: " choice
            case $choice in
                1) start_ai_coding; break;;
                2) 
                    read -p "Enter project name: " proj_name
                    create_ai_project "$proj_name"
                    break;;
                3) setup_code_review; break;;
                4) create_ai_snippets; break;;
                5) 
                    create_ai_snippets
                    setup_code_review
                    break;;
                6) exit 0;;
                *) echo "Invalid option";;
            esac
        done
        ;;
esac

echo ""
echo -e "${BLUE}💡 Pro Tips:${NC}"
echo "• Press Option+Space to activate ChatGPT anywhere"
echo "• Use 'ai-' prefix in VS Code to access AI snippets"
echo "• Open multiple relevant files for better AI context"
echo "• Enable auto-apply in ChatGPT settings for faster workflow"