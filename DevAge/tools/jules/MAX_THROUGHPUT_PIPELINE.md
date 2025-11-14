# Maximum Throughput Pipeline v2.1

## Overview

This document describes the production-grade automation pipeline for high-volume Jules Bot task execution. This version eliminates fragile external dependencies (like `gh` CLI) in favor of robust, API-first implementations.

## Architecture

### Components

1. **Issue Creator (`create_jules_issues_v2.py`)**
   - API-first implementation using GitHub REST API
   - No external CLI dependencies
   - Robust error handling and rate limiting
   - Creates 60 hypothesis issues (H01-H60) for Jules parallel execution

2. **Auto-PR Script (`auto_create_pr.sh`)**
   - One-command PR creation
   - Automatic label assignment for auto-merge
   - API-based (no `gh` CLI required)

3. **Jules Bot Integration**
   - Monitors GitHub Issues with `jules:auto` label
   - Executes tasks in parallel
   - Auto-creates PRs with validation

## Usage

### Phase 1: Create Issues

```bash
export GITHUB_TOKEN="ghp_YOUR_TOKEN"
python3 DevAge/tools/jules/create_jules_issues_v2.py
```

This creates all 60 hypothesis issues in the repository.

### Phase 2: Queue in Jules

1. Navigate to Jules Ultra panel
2. Queue all issues H01-H60 for parallel execution
3. Jules will create PRs automatically as tasks complete

### Phase 3: Monitor Pipeline

- GitHub Issues: Track task status
- GitHub PRs: Review auto-created PRs
- Cloud Build: Monitor CI/CD pipeline

## Advantages Over v1.0

- ✅ **No `gh` CLI dependency**: Pure Python/API implementation
- ✅ **Better error handling**: Detailed error messages and retry logic
- ✅ **Rate limiting**: Respects GitHub API limits
- ✅ **Production-grade**: Suitable for CI/CD integration
- ✅ **Cross-platform**: Works on any system with Python and `requests`

## Requirements

- Python 3.7+
- `requests` library: `pip install requests`
- GitHub Personal Access Token with `repo` scope
- Environment variable: `GITHUB_TOKEN` or `GH_TOKEN`

## Validation

See `FUNCTIONAL_VALIDATION_REPORT.md` for test results and validation proof.

