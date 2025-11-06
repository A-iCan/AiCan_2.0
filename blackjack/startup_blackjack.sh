#!/usr/bin/env bash
#
# Blackjack Production Startup Script
#
# Purpose: Launch Blackjack application in production mode
# Usage: ./startup_blackjack.sh [OPTIONS]
#
# Options:
#   --hands N          Number of hands to play (default: 1000)
#   --enable-mvp       Enable hyp_hit_14 strategy (default: disabled)
#   --rollout PCT      Rollout percentage 1-100 (default: 1)
#   --seed N           Random seed for reproducibility
#
# Framework: AiCan Dev Scientific Method
# Authority: Standard Operating Procedure v24.1

set -euo pipefail

# Default configuration
HANDS=1000
ENABLE_MVP=false
ROLLOUT_PCT=1
SEED=""
APPROVED_BY="${USER:-system}"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --hands)
            HANDS="$2"
            shift 2
            ;;
        --enable-mvp)
            ENABLE_MVP=true
            shift
            ;;
        --rollout)
            ROLLOUT_PCT="$2"
            shift 2
            ;;
        --seed)
            SEED="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --hands N          Number of hands to play (default: 1000)"
            echo "  --enable-mvp       Enable hyp_hit_14 strategy (default: disabled)"
            echo "  --rollout PCT      Rollout percentage 1-100 (default: 1)"
            echo "  --seed N           Random seed for reproducibility"
            echo "  --help             Show this help message"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Change to project root
cd "$PROJECT_ROOT"

echo "========================================================================"
echo "BLACKJACK PRODUCTION LAUNCH"
echo "========================================================================"
echo "Configuration:"
echo "  Hands to play: $HANDS"
echo "  MVP enabled: $ENABLE_MVP"
if [ "$ENABLE_MVP" = true ]; then
    echo "  Rollout percentage: ${ROLLOUT_PCT}%"
fi
if [ -n "$SEED" ]; then
    echo "  Random seed: $SEED"
fi
echo "  Approved by: $APPROVED_BY"
echo "  Working directory: $PROJECT_ROOT"
echo ""

# Initialize database if needed
if [ ! -f "automation/deployment/phase1a_state.db" ]; then
    echo "Initializing deployment database..."
    python3 -c "
import sys
sys.path.insert(0, '$PROJECT_ROOT')
from phase1a_mvp_deployment import Phase1aMVPDeployment
deployment = Phase1aMVPDeployment()
print('✅ Database initialized')
"
fi

# Build Python command
PYTHON_CMD="
import sys
import signal
sys.path.insert(0, '$PROJECT_ROOT')

from blackjack.core.game_engine import BlackjackGame
from phase1a_mvp_deployment import Phase1aMVPDeployment

# Setup signal handlers for graceful shutdown
def signal_handler(sig, frame):
    print('\n⚠️  Received interrupt signal - shutting down gracefully...')
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# Initialize deployment
deployment = Phase1aMVPDeployment()

# Enable MVP if requested
if '$ENABLE_MVP' == 'true':
    deployment.enable_mvp(rollout_percentage=$ROLLOUT_PCT, approved_by='$APPROVED_BY')
else:
    # Ensure MVP is disabled (use basic strategy)
    deployment.disable_mvp(reason='startup_default', approved_by='$APPROVED_BY')

# Create game
game = BlackjackGame(
    num_decks=1,
    feature_flag_db_path='automation/deployment/phase1a_state.db'
)

# Play session
print('🎲 Starting Blackjack session...')
print('')

seed = ${SEED:-None}
stats = game.play_session(
    num_hands=$HANDS,
    seed=seed,
    deployment=deployment,
    monitoring_interval=10
)

# Display results
print('')
print('=' * 70)
print('SESSION COMPLETE')
print('=' * 70)
print(f'Hands Played: {stats[\"hands_played\"]}')
print(f'Wins: {stats[\"wins\"]}')
print(f'Losses: {stats[\"losses\"]}')
print(f'Pushes: {stats[\"pushes\"]}')
print(f'Win Rate: {stats[\"win_rate\"]:.2%}')
print(f'Total Payout: {stats[\"total_payout\"]:.1f}')
print(f'Average Payout: {stats[\"avg_payout\"]:.3f}')
print(f'Deck Utilization: {stats[\"deck_utilization\"]:.1%}')
print('')

# Get final state
state = deployment.get_current_state()
print('Final State:')
print(f'  Feature Flag: {state[\"feature_flag\"][\"name\"]}')
print(f'  Status: {\"enabled\" if state[\"feature_flag\"][\"enabled\"] else \"disabled\"}')
print(f'  Strategy: {state[\"feature_flag\"][\"strategy_name\"]}')
print(f'  Rollback Count: {state[\"rollback_count\"]}')
print('')
print('✅ Blackjack session completed successfully')
"

# Run the Python command
echo "Launching Blackjack application..."
echo ""
python3 -c "$PYTHON_CMD"

exit_code=$?

if [ $exit_code -eq 0 ]; then
    echo ""
    echo "✅ Blackjack application exited successfully"
else
    echo ""
    echo "❌ Blackjack application exited with error code: $exit_code"
fi

exit $exit_code
