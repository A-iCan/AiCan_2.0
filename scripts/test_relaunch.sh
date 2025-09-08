#!/bin/bash

# Test script to verify the 2am relaunch system works
echo "Testing agent relaunch system..."

# Run the relaunch script in test mode
TEST_MODE=1 /Users/nguythe/AiCan_2.0/scripts/relaunch_agents_2am.sh

echo "Test completed. Check logs at /Users/nguythe/AiCan_2.0/logs/ for results."
