# Project Structure

This document describes the organized directory structure of the AiCan 2.0 repository, following best practices from top tech companies like GitHub, Google, and Microsoft.

## Root Directory (Clean & Essential Files Only)

The root directory contains only essential project files:

- `README.md` - Project overview and quick start guide
- `LICENSE` - Project license 
- `pyproject.toml` - Python project configuration and dependencies
- `Makefile` - Build and development commands
- `CONTRIBUTING.md` - Contribution guidelines
- `.gitignore` - Files to exclude from version control

## Directory Structure

### Source Code
- `aican/` - Main source code package with organized modules
  - Well-structured Python package with clear module separation
  - Contains agents, workflows, orchestration, and core functionality

### Testing
- `tests/` - Complete test suite
  - `unit/` - Unit tests
  - `integration/` - Integration tests
  - `performance/` - Performance tests

### Documentation
- `docs/` - All project documentation
  - `guides/` - User and developer guides
  - `api/` - API documentation  
  - `deployment/` - Deployment guides
  - `architecture/` - System architecture documentation
  - `reports/` - Analysis and performance reports

### Configuration
- `config/` - All configuration files
  - Environment templates (`.env.*`)
  - Application configurations (`*.json`, `*.yaml`)
  - Deployment configurations

### Scripts & Automation
- `scripts/` - Build, deployment, and utility scripts
  - Shell scripts for automation
  - Setup and deployment scripts
  - Maintenance scripts

### Applications
- `apps/` - Standalone applications and demos
  - `karaoke/` - Karaoke processing applications
  - `agents/` - Agent demonstration applications
  - `deployment/` - Deployment applications
  - `automation/` - Automation applications

### Examples & Demos
- `examples/` - Usage examples and demonstrations
  - Code examples showing how to use the system
  - Demo applications
  - Tutorial code

### Development Tools
- `tools/` - Development and monitoring tools
  - Monitoring dashboards
  - Utility scripts
  - Development helpers

### Workflows
- `workflows/` - Workflow definitions and templates
  - Workflow templates
  - Workflow integration code
  - CI/CD workflow definitions

### Infrastructure
- `docker/` - Docker configurations
  - Dockerfiles for different environments
  - Docker Compose configurations

### Assets
- `assets/` - Static assets and resources
  - HTML files
  - JavaScript files
  - Images and media
  - Workspace configurations

### Legacy/Archive
- `archive/` - Archived files and legacy code
  - `legacy/` - Old files with timestamps
  - Historical artifacts
  - Deprecated code

## Benefits of This Structure

1. **Clean Root Directory**: Easy to navigate and understand project at a glance
2. **Logical Organization**: Files grouped by function, not scattered randomly
3. **Scalability**: Structure can grow with the project without becoming cluttered
4. **Developer Experience**: Easy to find what you're looking for
5. **Best Practices**: Follows conventions used by major tech companies
6. **Maintainability**: Reduces technical debt and improves code quality

## File Naming Conventions

- Use clear, descriptive names
- Avoid timestamps in filenames (use git history instead)
- Group related files in subdirectories
- Use consistent naming patterns within directories

## Prevention of Future Clutter

The `.gitignore` file has been updated to prevent common sources of clutter:
- Timestamped files
- Temporary files
- Build artifacts
- Log files in root directory

## Migration Notes

All files have been preserved and moved to appropriate locations. The functionality of the system remains unchanged - only the organization has been improved.

For questions about the new structure or to suggest improvements, please see the contribution guidelines in `CONTRIBUTING.md`.