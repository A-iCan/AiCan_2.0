# AiCan Dotfiles - Modular Shell Configuration

Industry-leader pattern implementation using GNU Stow for dotfiles management, inspired by Google, Meta, and Netflix development practices.

## Architecture

```
dotfiles/
├── git/          # Git configuration and aliases
├── shell/        # Shell configuration (zsh/bash)
├── tmux/         # Terminal multiplexer configuration
├── vscode/       # VS Code settings and extensions
└── system/       # System-level configurations
```

## Quick Start

```bash
# Install dependencies
brew install stow

# Apply all configurations
cd dotfiles && stow --target="$HOME" */

# Apply specific configuration
stow --target="$HOME" git
stow --target="$HOME" tmux
```

## Features

### GPS Context Integration
- Shell prompt shows current GPS context (`AICAN_DEV`, `AICAN_FLY`)
- Environment isolation per context
- Project-aware shell configurations

### Tmux GPS Sessions
- GPS context in status bar
- Automated session management
- Development-optimized key bindings

### Git Enterprise Configuration
- VS Code integration as default editor and merge tool
- Industry-standard aliases and workflow
- Security-focused settings

### Shell Enhancement
- FZF integration for fuzzy finding
- Enhanced history and completion
- Development aliases and shortcuts

## Usage

### Individual Component Management
```bash
# Remove specific config (safe unstow)
stow --target="$HOME" --delete git

# Reinstall with updates
stow --target="$HOME" --restow shell
```

### Conflict Resolution
```bash
# Preview changes without applying
stow --target="$HOME" --simulate git

# Force overwrite (use with caution)
stow --target="$HOME" --adopt git
```

## Security Notes

- No sensitive information stored in dotfiles
- API keys and secrets managed via `.env` files
- Git configuration excludes personal information
- Safe to version control and share

## Integration with AiCan CLI

The dotfiles integrate seamlessly with the AiCan CLI:
- `aican init` automatically applies dotfiles
- GPS context switching updates shell environment
- Development aliases point to AiCan tools
