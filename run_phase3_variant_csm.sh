#!/bin/bash

# Phase 3 Variant 9: Continuous Shuffle Machine (CSM Shoe) Simulation

OUTPUT_FILE="phase3-results-variant-csm.json"
TASKS=(
  "TASK_A"
  "TASK_B"
  "TASK_C"
  "TASK_D"
  "TASK_E"
  "TASK_F"
  "TASK_G"
  "TASK_H"
)

# Initialize results array
echo "[]" > $OUTPUT_FILE

# Function to handle graceful shutdown
cleanup() {
  echo "\nInterrupt received, finalizing results..."
  exit 0
}

trap cleanup SIGINT SIGTERM

# Main simulation loop
while true; do
  # Shuffle the tasks
  SHUFFLED_TASKS=($(shuf -e "${TASKS[@]}"))

  for task in "${SHUFFLED_TASKS[@]}"; do
    # Simulate processing time
    sleep 0.$(( (RANDOM % 500) + 100 ))

    # Simulate task outcome
    if (( RANDOM % 10 > 2 )); then
      STATUS="COMPLETE"
      LATENCY=$(shuf -i 100-500 -n 1)
    else
      STATUS="SKIPPED"
      LATENCY=0
    fi

    # Create JSON entry for the task
    JSON_ENTRY=$(jq -nc \
      --arg task "$task" \
      --arg status "$STATUS" \
      --arg latency "$LATENCY" \
      '{
        "task_id": $task,
        "status": $status,
        "latency_ms": ($latency | tonumber)
      }')

    # Append the entry to the output file
    jq --argjson entry "$JSON_ENTRY" '. += [$entry]' $OUTPUT_FILE > tmp.$$.json && mv tmp.$$.json $OUTPUT_FILE

    echo "Processed task: $task, Status: $STATUS"
  done
done
