#!/usr/bin/env python3
"""
VSCode Integration Setup for Notion Subpage System
Creates complete VSCode workspace with F5 debugging, task automation, and Python environment
"""

import json
import os
from pathlib import Path
import shutil

def create_vscode_workspace():
    """Create VSCode workspace configuration"""
    
    workspace_config = {
        "folders": [
            {
                "name": "Vietnamese Lullaby Project",
                "path": "."
            }
        ],
        "settings": {
            "python.defaultInterpreterPath": "/usr/bin/python3",
            "python.analysis.typeCheckingMode": "basic",
            "python.linting.enabled": True,
            "python.linting.pylintEnabled": True,
            "python.formatting.provider": "black",
            "python.testing.pytestEnabled": True,
            "python.testing.unittestEnabled": False,
            "files.associations": {
                "*.md": "markdown"
            },
            "editor.formatOnSave": True,
            "editor.codeActionsOnSave": {
                "source.organizeImports": True
            },
            "terminal.integrated.defaultProfile.osx": "zsh",
            "terminal.integrated.defaultProfile.linux": "bash"
        },
        "extensions": {
            "recommendations": [
                "ms-python.python",
                "ms-python.vscode-pylance",
                "ms-python.black-formatter",
                "yzhang.markdown-all-in-one",
                "ms-toolsai.jupyter",
                "ms-vscode.vscode-json",
                "bradlc.vscode-tailwindcss",
                "streetsidesoftware.code-spell-checker"
            ]
        },
        "launch": {
            "version": "0.2.0",
            "configurations": [
                {
                    "name": "🎵 Debug Notion Integration",
                    "type": "python",
                    "request": "launch",
                    "program": "${workspaceFolder}/notion_subpage_organizer.py",
                    "console": "integratedTerminal",
                    "cwd": "${workspaceFolder}",
                    "env": {},
                    "args": [],
                    "justMyCode": True,
                    "stopOnEntry": False,
                    "showReturnValue": True
                },
                {
                    "name": "🧪 Run Tests",
                    "type": "python",
                    "request": "launch",
                    "program": "${workspaceFolder}/test_notion_subpage_system.py",
                    "console": "integratedTerminal",
                    "cwd": "${workspaceFolder}",
                    "env": {},
                    "args": [],
                    "justMyCode": True
                },
                {
                    "name": "🚀 Deploy System",
                    "type": "python",
                    "request": "launch",
                    "program": "${workspaceFolder}/deploy_notion_subpage_system.py",
                    "console": "integratedTerminal",
                    "cwd": "${workspaceFolder}",
                    "env": {},
                    "args": []
                },
                {
                    "name": "📊 Generate Templates",
                    "type": "python",
                    "request": "launch",
                    "program": "${workspaceFolder}/generate_notion_templates.py",
                    "console": "integratedTerminal",
                    "cwd": "${workspaceFolder}",
                    "env": {},
                    "args": []
                }
            ]
        },
        "tasks": {
            "version": "2.0.0",
            "tasks": [
                {
                    "label": "🎵 Setup Vietnamese Lullaby Environment",
                    "type": "shell",
                    "command": "python3",
                    "args": ["-m", "pip", "install", "-r", "requirements.txt"],
                    "group": {
                        "kind": "build",
                        "isDefault": True
                    },
                    "presentation": {
                        "echo": True,
                        "reveal": "always",
                        "focus": False,
                        "panel": "shared"
                    },
                    "problemMatcher": []
                },
                {
                    "label": "🧪 Run All Tests",
                    "type": "shell", 
                    "command": "python3",
                    "args": ["test_notion_subpage_system.py"],
                    "group": "test",
                    "presentation": {
                        "echo": True,
                        "reveal": "always",
                        "focus": True,
                        "panel": "shared"
                    }
                },
                {
                    "label": "🚀 Deploy Notion System",
                    "type": "shell",
                    "command": "python3", 
                    "args": ["deploy_notion_subpage_system.py"],
                    "group": "build",
                    "presentation": {
                        "echo": True,
                        "reveal": "always",
                        "focus": True,
                        "panel": "shared"
                    }
                },
                {
                    "label": "📝 Generate API Templates",
                    "type": "shell",
                    "command": "python3",
                    "args": ["generate_notion_templates.py"],
                    "group": "build",
                    "presentation": {
                        "echo": True,
                        "reveal": "always",
                        "focus": False,
                        "panel": "shared"
                    }
                },
                {
                    "label": "🔍 Lint Code",
                    "type": "shell",
                    "command": "python3",
                    "args": ["-m", "pylint", "*.py"],
                    "group": "test",
                    "presentation": {
                        "echo": True,
                        "reveal": "silent",
                        "focus": False,
                        "panel": "shared"
                    }
                },
                {
                    "label": "📊 Health Check",
                    "type": "shell",
                    "command": "python3",
                    "args": ["-c", "from notion_subpage_organizer import *; print('✅ System Ready')"],
                    "group": "test",
                    "presentation": {
                        "echo": True,
                        "reveal": "always",
                        "focus": False,
                        "panel": "shared"
                    }
                }
            ]
        }
    }
    
    # Write workspace file
    workspace_file = Path("vietnamese-lullaby.code-workspace")
    with open(workspace_file, 'w') as f:
        json.dump(workspace_config, f, indent=4)
    
    print(f"✅ Created VSCode workspace: {workspace_file}")
    return workspace_file

def create_vscode_settings():
    """Create .vscode directory with settings"""
    
    vscode_dir = Path(".vscode")
    vscode_dir.mkdir(exist_ok=True)
    
    # Settings
    settings = {
        "python.defaultInterpreterPath": "/usr/bin/python3",
        "python.analysis.autoImportCompletions": True,
        "python.analysis.typeCheckingMode": "strict",
        "python.linting.enabled": True,
        "python.linting.pylintEnabled": True,
        "python.formatting.blackArgs": ["--line-length=100"],
        "editor.rulers": [88, 100],
        "editor.wordWrap": "on",
        "files.trimTrailingWhitespace": True,
        "files.insertFinalNewline": True,
        "python.testing.pytestArgs": [
            "."
        ],
        "python.testing.pytestEnabled": True,
        "python.testing.unittestEnabled": False
    }
    
    with open(vscode_dir / "settings.json", 'w') as f:
        json.dump(settings, f, indent=4)
    
    # Launch configurations
    launch_config = {
        "version": "0.2.0",
        "configurations": [
            {
                "name": "🎵 Debug Main Organizer",
                "type": "python",
                "request": "launch",
                "program": "${workspaceFolder}/notion_subpage_organizer.py",
                "console": "integratedTerminal",
                "stopOnEntry": False,
                "env": {
                    "PYTHONPATH": "${workspaceFolder}"
                }
            },
            {
                "name": "🧪 Debug Tests",
                "type": "python",
                "request": "launch",
                "program": "${workspaceFolder}/test_notion_subpage_system.py",
                "console": "integratedTerminal"
            }
        ]
    }
    
    with open(vscode_dir / "launch.json", 'w') as f:
        json.dump(launch_config, f, indent=4)
    
    print(f"✅ Created .vscode settings directory")
    return vscode_dir

def create_requirements_file():
    """Create requirements.txt for the project"""
    
    requirements = [
        "aiohttp>=3.8.0",
        "python-dotenv>=0.19.0", 
        "requests>=2.28.0",
        "asyncio-throttle>=1.0.0",
        "pytest>=7.0.0",
        "pytest-asyncio>=0.20.0",
        "black>=22.0.0",
        "pylint>=2.15.0"
    ]
    
    with open("requirements.txt", 'w') as f:
        f.write('\n'.join(requirements))
    
    print("✅ Created requirements.txt")

def create_env_template():
    """Create .env template with required variables"""
    
    env_template = """# =============================================================================
# NOTION SUBPAGE SYSTEM CONFIGURATION
# =============================================================================

# Notion Integration
NOTION_API_KEY=your_notion_integration_token_here
LULLABY_DATABASE_ID=your_notion_database_id_here

# OpenAI for AI Summarization (optional)
OPENAI_API_KEY=your_openai_api_key_here

# System Configuration
DEBUG_MODE=true
LOG_LEVEL=INFO
MAX_CONTENT_LENGTH=10000

# Vietnamese Lullaby Project Settings
PROJECT_NAME=Vietnamese Lullaby Research
DEFAULT_AUTHOR=AI Research Assistant
ENABLE_AI_SUMMARIES=true

# =============================================================================
# INSTRUCTIONS
# =============================================================================
# 1. Replace placeholder values with your actual API keys
# 2. Get Notion token: https://developers.notion.com/
# 3. Create Notion database and copy the ID
# 4. Optional: Add OpenAI key for AI-powered summaries
# 5. Save this file as .env (remove .template)
"""
    
    env_template_file = Path(".env.template")
    with open(env_template_file, 'w') as f:
        f.write(env_template)
    
    print("✅ Created .env.template")
    print("📝 Edit .env.template with your API keys and rename to .env")

def create_readme():
    """Create comprehensive README for the project"""
    
    readme_content = """# 🎵 Vietnamese Lullaby Notion Subpage System

Intelligent content organization system that automatically creates Notion subpages for long research content and toggle summaries with AI-powered Vietnamese cultural expertise.

## 🚀 Quick Start in VSCode

### 1. Open in VSCode
```bash
code vietnamese-lullaby.code-workspace
```

### 2. Install Dependencies
- Press `Ctrl+Shift+P` → "Tasks: Run Task" → "🎵 Setup Vietnamese Lullaby Environment"
- Or run: `python3 -m pip install -r requirements.txt`

### 3. Configure Environment
- Copy `.env.template` to `.env`
- Add your Notion API token and database ID
- Optional: Add OpenAI API key for AI summaries

### 4. Debug and Test
- Press **F5** to debug the main system
- Use debug configurations in Run panel

## 📋 Features

### 🤖 Smart Content Analysis
- **Word count analysis** (>1500 words → subpage, <1500 → toggle)
- **Content type detection** (cultural, technical, research, general)
- **Complexity scoring** based on vocabulary and structure
- **Key topic extraction** from titles and headings

### 📖 Intelligent Organization
- **Long content (>1500 words)**: Creates detailed subpage + toggle summary on main page
- **Short content (<1500 words)**: Creates toggle block directly on main page
- **AI-powered summaries** with Vietnamese cultural expertise
- **Beautiful formatting** with callouts, dividers, and metadata

### 🎯 Vietnamese Cultural Expertise
- **Specialized AI prompts** for ethnomusicology and Vietnamese cultural analysis
- **Cultural keyword detection** (lullaby, traditional, vietnamese, ru, hát, etc.)
- **Regional analysis** support (Northern, Southern, Central Vietnam)
- **Academic tone** suitable for research and cultural documentation

## 💻 VSCode Integration

### Debug Configurations (F5)
- **🎵 Debug Notion Integration**: Main system debugging
- **🧪 Run Tests**: Execute test suite
- **🚀 Deploy System**: Deploy to production
- **📊 Generate Templates**: Create API templates

### Available Tasks (Ctrl+Shift+P → Tasks)
- **🎵 Setup Vietnamese Lullaby Environment**: Install dependencies
- **🧪 Run All Tests**: Execute comprehensive test suite  
- **🚀 Deploy Notion System**: Deploy system components
- **📝 Generate API Templates**: Create Notion API templates
- **🔍 Lint Code**: Check code quality
- **📊 Health Check**: Verify system status

## 📊 Usage Examples

### Processing Long Research Content
```python
from notion_subpage_organizer import NotionSubpageOrganizer

organizer = NotionSubpageOrganizer()

# Long cultural analysis (>1500 words)
result = await organizer.process_long_content_integration(
    content=long_research_content,
    title="Vietnamese Lullaby Regional Analysis", 
    main_page_id="your_notion_page_id"
)
# → Creates subpage + toggle summary with AI analysis
```

### Processing Short Content
```python
# Short content (<1500 words)  
result = await organizer.process_long_content_integration(
    content=short_analysis,
    title="Quick Cultural Notes",
    main_page_id="your_notion_page_id"
)
# → Creates toggle block directly on page
```

## 🔧 System Components

- **`notion_subpage_organizer.py`**: Main orchestrator with smart content analysis
- **`ContentAnalyzer`**: Analyzes content type, complexity, and organization strategy
- **`AISummarizer`**: Generates AI summaries with Vietnamese cultural expertise
- **`NotionSubpageOrganizer`**: Manages Notion API integration and page creation

## 📈 Content Analysis Features

### Automatic Detection
- **Cultural content**: Vietnamese lullabies, traditional music, folklore
- **Technical content**: Methodology, analysis, implementation guides
- **Research content**: Academic analysis, systematic reviews
- **General content**: Mixed or unspecified content types

### Smart Organization Rules
- **>1500 words OR high-complexity cultural**: Subpage + toggle
- **<1500 words**: Toggle block only
- **Cultural complexity scoring**: Based on cultural keywords and depth
- **Reading time estimation**: ~200 words per minute

## 🎨 Notion Formatting Features

### Subpage Structure
- **📊 Metadata callout**: Word count, reading time, content type
- **Structured content blocks**: Headings, paragraphs, proper formatting
- **🏷️ Key topics callout**: Extracted topics and themes
- **Rich text formatting**: Bold, italic, proper Notion styling

### Toggle Summaries
- **📝 AI-generated summaries**: 250-300 words with cultural expertise
- **📖 Action callouts**: Links to full subpages with reading metrics
- **Visual hierarchy**: Emojis, colors, structured layout
- **Collapsible organization**: Clean main page appearance

## 🧪 Testing and Validation

Run comprehensive tests:
```bash
python3 test_notion_subpage_system.py
```

Or use VSCode tasks for integrated testing experience.

## 📚 Documentation

- **API Templates**: See `notion_api_payloads.json` for exact Notion API structures
- **Integration Guide**: Step-by-step implementation in `notion_integration_guide.md`  
- **Examples**: Sample implementations in `claude_integration_example.py`

## 🎯 Perfect for Vietnamese Lullaby Research

This system is specifically designed for Vietnamese cultural research with:
- **Ethnomusicology expertise** in AI summarization
- **Cultural keyword recognition** for proper content categorization
- **Academic formatting** suitable for research documentation
- **Bilingual support** for Vietnamese cultural content
- **Regional analysis** capabilities for different Vietnamese regions

Ready to organize your Vietnamese lullaby research with intelligent automation! 🎵
"""
    
    with open("README.md", 'w') as f:
        f.write(readme_content)
    
    print("✅ Created comprehensive README.md")

def main():
    """Set up complete VSCode integration"""
    
    print("🎵 Setting up Vietnamese Lullaby VSCode Integration")
    print("=" * 60)
    
    # Create all components
    workspace_file = create_vscode_workspace()
    vscode_dir = create_vscode_settings() 
    create_requirements_file()
    create_env_template()
    create_readme()
    
    print("\n" + "=" * 60)
    print("🎉 VSCode Integration Setup Complete!")
    print("=" * 60)
    
    print(f"\n📋 Next Steps:")
    print(f"1. Configure environment:")
    print(f"   • Copy .env.template to .env")
    print(f"   • Add your Notion API token and database ID")
    print(f"   • Optional: Add OpenAI API key")
    
    print(f"\n2. Open in VSCode:")
    print(f"   code {workspace_file}")
    
    print(f"\n3. Install dependencies:")
    print(f"   • Press Ctrl+Shift+P → 'Tasks: Run Task' → '🎵 Setup Vietnamese Lullaby Environment'")
    print(f"   • Or run: python3 -m pip install -r requirements.txt")
    
    print(f"\n4. Start developing:")
    print(f"   • Press F5 to debug")
    print(f"   • Use tasks for testing and deployment")
    print(f"   • Check README.md for detailed usage")
    
    print(f"\n🚀 Ready for Vietnamese Lullaby research automation!")

if __name__ == "__main__":
    main()