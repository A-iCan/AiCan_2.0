# TypeScript LLM Notion Agent

A TypeScript twin of the Python agent system with OpenAI tool-calling, Langfuse tracing, and Notion sync capabilities.

## Features

- **OpenAI Tool-Calling Terminal Agent**: Safe tools for shell commands, Kubernetes, GCloud, Git, and Terraform operations
- **Langfuse Integration**: Comprehensive tracing with tool call events and metrics
- **Notion Sync**: Automatic page creation with links back to Langfuse traces
- **CLI Interface**: Multiple interaction modes (REPL, chat, save-notion, save-clipboard)

## Quick Start

### 1. Install Dependencies

```bash
cd ts-llm-notion-agent
npm install
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys and settings
```

Required environment variables:
- `OPENAI_API_KEY`: Your OpenAI API key
- `NOTION_API_KEY`: Your Notion integration API key
- `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`: Langfuse credentials (optional)

### 3. Usage

#### REPL Mode
Interactive terminal agent session:
```bash
npm run repl
# or
npm run dev repl
```

#### Chat Mode
Single question/command:
```bash
npm run chat "list files in current directory"
# or
npm run dev chat "help me deploy this app"
```

#### Save to Notion
Save content to Notion:
```bash
# Save clipboard to Notion
npm run save-notion --clipboard --title "My Notes"

# Save file to Notion
npm run save-notion --file ./README.md --tags "documentation,readme"

# Save last session to Notion
npm run save-notion
```

#### Save to Clipboard
Copy content to clipboard:
```bash
# Copy file to clipboard
npm run save-clipboard --file ./output.txt

# Copy last session to clipboard
npm run save-clipboard
```

## Available Tools

The agent has access to safe, non-destructive tools:

### File Operations
- `read_file`: Read text files
- `write_file`: Create/modify files (with confirmation)
- `list_dir`: List directory contents

### Shell Commands
- `run_shell_command`: Execute shell commands (with safety checks and confirmation)

### Kubernetes
- `kubectl_get`: List/get Kubernetes resources
- `kubectl_describe`: Describe Kubernetes resources
- `kubectl_apply_dry_run`: Preview manifests with dry-run

### Google Cloud
- `gcloud_config_list`: List gcloud configuration
- `gcloud_projects_list`: List GCP projects

### Git
- `git_status`: Check repository status
- `git_branches`: List branches
- `git_log`: View commit history
- `git_diff`: Show file differences
- `git_show`: Show commit details
- `git_commit_guarded`: Create commits (with confirmation)

### Terraform
- `terraform_init`: Initialize Terraform
- `terraform_plan`: Generate execution plans

## Safety Features

- **Destructive Command Protection**: Blacklisted dangerous commands and patterns
- **Confirmation Prompts**: User confirmation required for potentially destructive operations
- **Whitelisting**: Only allows safe, non-destructive commands by default
- **Timeout Protection**: Commands timeout after 3 minutes
- **Safe Tool Wrappers**: Specialized safe wrappers for cloud/infrastructure tools

## Configuration

### Environment Variables

See `.env.example` for all available configuration options:

- **OpenAI**: API key and model selection
- **Notion**: API key, database/page configuration, property mapping
- **Langfuse**: Tracing configuration and URL prefix
- **Routing**: Repository-specific Notion routing via JSON mapping

### Notion Setup

You can configure Notion in two ways:

1. **Database Mode**: Set `NOTION_DATABASE_ID` to save to a database
2. **Page Mode**: Set `NOTION_PAGE_ID` to save as child pages

### Langfuse Tracing

When configured, all sessions are automatically traced with:
- Tool call events and timings
- Error tracking and metrics
- Clickable trace URLs in Notion pages

## Development

```bash
# Development mode with hot reload
npm run dev

# Build for production
npm run build

# Run built version
npm start
```

## Integration with AiCan 2.0

This TypeScript agent is designed to work alongside the existing Python AiCan system, providing:

- **Language Diversity**: TypeScript/Node.js environment alongside Python
- **Tool Compatibility**: Similar safe tool patterns as Python agents
- **Shared Infrastructure**: Compatible with existing Notion and Langfuse setups
- **Complementary Features**: TypeScript-specific capabilities and ecosystem integration

## Examples

### Interactive Development Session
```bash
npm run repl -- --goal "Debug deployment issues" --repo "/path/to/project"
```

### Automated Documentation
```bash
npm run chat "analyze this codebase and create documentation" --no-confirm
npm run save-notion --title "Codebase Analysis" --tags "documentation,analysis"
```

### Infrastructure Management
```bash
npm run chat "check kubernetes cluster status and suggest optimizations"
```

The agent will safely explore your cluster using `kubectl_get` and `kubectl_describe` commands, then provide insights and recommendations.
