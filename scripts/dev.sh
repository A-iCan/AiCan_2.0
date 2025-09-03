#!/usr/bin/env bash
# dev.sh - Unified developer CLI for all automation workflows
# Usage: ./scripts/dev.sh <command> [options]
# Copyright 2024 - AiCan Project

set -euo pipefail

# ============================================================================
# INITIALIZATION
# ============================================================================
# SCRIPT_DIR will be set by common.sh
if [[ -z "${SCRIPT_DIR:-}" ]]; then
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  readonly SCRIPT_DIR
fi

# Source common library (includes env checks)
# shellcheck source=/dev/null
source "${SCRIPT_DIR}/lib/common.sh"

# ============================================================================
# CONSTANTS
# ============================================================================
readonly VERSION="1.0.0"
readonly PROG_NAME="$(basename "$0")"

# ============================================================================
# HELP DOCUMENTATION
# ============================================================================
show_help() {
  cat <<EOF
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
  ${COLOR_MAGENTA}AiCan Developer CLI${COLOR_RESET} v${VERSION}
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}

${COLOR_YELLOW}USAGE:${COLOR_RESET}
  ${PROG_NAME} <command> [options]

${COLOR_YELLOW}COMMANDS:${COLOR_RESET}
  ${COLOR_GREEN}Core Workflows:${COLOR_RESET}
    lint [--fix]        Run linters and formatters
    test [--coverage]   Run test suite
    build              Build project artifacts
    deploy [env]       Deploy to specified environment
    
  ${COLOR_GREEN}Code Quality:${COLOR_RESET}
    format             Auto-format all code
    analyze            Run static analysis
    security           Security scanning
    
  ${COLOR_GREEN}Development:${COLOR_RESET}
    setup              Setup development environment
    clean              Clean build artifacts
    deps               Install/update dependencies
    
  ${COLOR_GREEN}CI/CD:${COLOR_RESET}
    ci                 Run full CI pipeline locally
    pr                 Pre-flight checks for PRs
    release [version]  Create a new release
    
  ${COLOR_GREEN}Utilities:${COLOR_RESET}
    doctor             Diagnose environment issues
    benchmark          Run performance benchmarks
    docs               Generate documentation
    
  ${COLOR_GREEN}Meta:${COLOR_RESET}
    help               Show this help message
    version            Show CLI version
    update             Update the CLI itself

${COLOR_YELLOW}OPTIONS:${COLOR_RESET}
  --ci               Run in CI mode (non-interactive)
  --verbose, -v      Enable verbose output
  --quiet, -q        Suppress non-error output
  --dry-run          Show what would be done without doing it
  --parallel, -p     Run tasks in parallel where possible
  --profile          Profile execution time

${COLOR_YELLOW}EXAMPLES:${COLOR_RESET}
  ${PROG_NAME} lint --fix           # Lint and auto-fix issues
  ${PROG_NAME} test --coverage       # Run tests with coverage
  ${PROG_NAME} ci                   # Run full CI pipeline
  ${PROG_NAME} deploy staging       # Deploy to staging
  ${PROG_NAME} release patch        # Create patch release

${COLOR_YELLOW}ENVIRONMENT VARIABLES:${COLOR_RESET}
  CI                 Set to 'true' in CI environments
  DEBUG              Enable debug output
  SKIP_*             Skip specific checks (e.g., SKIP_TESTS)
  PARALLEL_JOBS      Number of parallel jobs (default: CPU count)

${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
EOF
}

show_version() {
  echo "${PROG_NAME} version ${VERSION}"
  echo "Copyright 2024 - AiCan Project"
}

# ============================================================================
# COMMAND ROUTING
# ============================================================================
main() {
  local command="${1:-help}"
  shift || true
  
  # Handle flags that should bypass command routing
  case "${command}" in
    -h|--help)
      show_help
      exit 0
      ;;
    -v|--version)
      show_version
      exit 0
      ;;
  esac
  
  # Route to appropriate workflow script or function
  case "${command}" in
    # Core workflows
    lint)
      exec "${SCRIPTS_DIR}/workflows/lint.sh" "$@"
      ;;
    test)
      exec "${SCRIPTS_DIR}/workflows/test.sh" "$@"
      ;;
    build)
      exec "${SCRIPTS_DIR}/workflows/build.sh" "$@"
      ;;
    deploy)
      exec "${SCRIPTS_DIR}/workflows/deploy.sh" "$@"
      ;;
    
    # Code quality
    format)
      exec "${SCRIPTS_DIR}/workflows/format.sh" "$@"
      ;;
    analyze)
      exec "${SCRIPTS_DIR}/workflows/analyze.sh" "$@"
      ;;
    security)
      exec "${SCRIPTS_DIR}/workflows/security.sh" "$@"
      ;;
    
    # Development
    setup)
      exec "${SCRIPTS_DIR}/workflows/setup.sh" "$@"
      ;;
    clean)
      exec "${SCRIPTS_DIR}/workflows/clean.sh" "$@"
      ;;
    deps)
      exec "${SCRIPTS_DIR}/workflows/deps.sh" "$@"
      ;;
    
    # CI/CD
    ci)
      exec "${SCRIPTS_DIR}/workflows/ci.sh" "$@"
      ;;
    pr|pull-request)
      exec "${SCRIPTS_DIR}/workflows/pr.sh" "$@"
      ;;
    release)
      exec "${SCRIPTS_DIR}/workflows/release.sh" "$@"
      ;;
    
    # Utilities
    doctor)
      exec "${SCRIPTS_DIR}/workflows/doctor.sh" "$@"
      ;;
    benchmark)
      exec "${SCRIPTS_DIR}/workflows/benchmark.sh" "$@"
      ;;
    docs)
      exec "${SCRIPTS_DIR}/workflows/docs.sh" "$@"
      ;;
    
    # Meta commands
    help)
      show_help
      exit 0
      ;;
    version)
      show_version
      exit 0
      ;;
    update)
      exec "${SCRIPTS_DIR}/workflows/update.sh" "$@"
      ;;
    
    # Unknown command
    *)
      log::error "Unknown command: ${command}"
      echo ""
      echo "Run '${PROG_NAME} help' for usage information"
      exit 1
      ;;
  esac
}

# ============================================================================
# ENTRY POINT
# ============================================================================
main "$@"