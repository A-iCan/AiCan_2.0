# Coordination Runner Workflow

## Purpose
This workflow provides a one-off coordination loop runner that can be manually dispatched from GitHub Actions.

## Files
- `coordination-runner.yml` - The workflow definition
- `../scripts/run_coordination_loop.sh` - The runner script

## Usage
1. Go to Actions tab
2. Select "Coordination Runner (One-off)" workflow
3. Click "Run workflow"
4. Enter parameters (defaults are provided):
   - OWNER: Repository owner (default: teano-uTTu-9788)
   - REPO: Repository name (default: AiCan_2.0)
   - BRANCH: Branch to monitor (default: main)
   - ISSUE: Issue number for coordination (default: 216)
   - RUN_MODE: Execution mode (default: run)
5. Click "Run workflow" button

## What it does
1. Reads last 20 lines from DevAge/bus/message_bus.jsonl
2. Posts ACK comment to the specified issue
3. Runs scripts/sopv22_repo_guard.sh if present
4. Marks draft PRs authored by Copilot ready for review
5. Enables auto-merge (squash) for those PRs
6. Collects branch protection settings
7. Collects repository actions settings
8. Collects PR auto-merge summary
9. Posts COMPLETE comment to issue with summary
10. Re-reads bus and includes last 5 lines in comment

## Outputs
- `coordination_run_<run_id>.log` - Execution log
- `coordination_run_<run_id>.json` - Structured JSON output

Both files are uploaded as workflow artifacts.

## Token Selection
The script prefers `GH_APP_TOKEN` if available, otherwise falls back to `GITHUB_TOKEN`.

## Permissions Required
- contents: read
- issues: write
- pull-requests: write
- actions: write
