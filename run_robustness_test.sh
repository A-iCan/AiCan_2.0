#!/bin/bash
# Phase 3 Robustness Test Runner

set -e

# --- Configuration ---
# Standard (1x) success criteria
readonly STANDARD_LATENCY_MAX_MS=423.5
readonly STANDARD_VERIFICATION_RATE_MIN=0.98

# Betting unit variations (multipliers)
readonly BETTING_UNITS=("0.5" "1.0" "1.5" "2.0")

# Output file
readonly OUTPUT_FILE="phase3-robustness-betting-units.json"
readonly MOCK_TEST_RUNNER="./execute_phase3_test.sh"

# --- Main Logic ---
main() {
  echo "Starting Phase 3 Robustness Test with Betting Unit Variations..."
  echo "Standard Latency Max: $STANDARD_LATENCY_MAX_MS ms"
  echo "Standard Verification Min Rate: $STANDARD_VERIFICATION_RATE_MIN"
  echo "Betting Units: ${BETTING_UNITS[*]}"
  echo ""

  local all_results=()

  for unit in "${BETTING_UNITS[@]}"; do
    echo "--- Running Test for Betting Unit: ${unit}x ---"

    # 1. Calculate modified success criteria
    local modified_latency_max
    local modified_verification_min
    modified_latency_max=$(echo "$STANDARD_LATENCY_MAX_MS * $unit" | bc -l)
    modified_verification_min=$(echo "$STANDARD_VERIFICATION_RATE_MIN / $unit" | bc -l)

    echo "Modified Latency Max: $modified_latency_max ms"
    echo "Modified Verification Min Rate: $modified_verification_min"

    # 2. Create a temporary .env.phase3 file for the test run
    cat > .env.phase3 <<EOF
# Temporary config for robustness test (Betting Unit: ${unit}x)
CRITERION_2_VERIFICATION_RATE_MIN=${modified_verification_min}
CRITERION_4_LATENCY_P95_MAX_MS=${modified_latency_max}
EOF

    # 3. Execute the mock test and capture the result
    local result
    result=$(bash "$MOCK_TEST_RUNNER")

    # 4. Add betting unit info to the result JSON
    local final_result
    final_result=$(echo "$result" | jq --arg unit "$unit" '. + {betting_unit: ($unit + "x")}')

    all_results+=("$final_result")

    echo "Result: $(echo "$final_result" | jq -c .)"
    echo "------------------------------------------------"
    echo ""

    # Clean up the temporary env file
    rm .env.phase3
  done

  # 5. Aggregate all results into a single JSON array
  local final_json
  final_json=$(echo "${all_results[@]}" | jq -s '.')

  # 6. Write to the output file
  echo "$final_json" > "$OUTPUT_FILE"

  echo "Robustness test complete."
  echo "Results saved to: $OUTPUT_FILE"
  echo "Final Content:"
  jq . "$OUTPUT_FILE"
}

# --- Entrypoint ---
main
