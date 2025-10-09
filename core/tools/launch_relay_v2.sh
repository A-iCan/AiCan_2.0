#!/bin/bash
cd ~/DevAge/s23g
python3 tools/cc_command_relay_v2.py > logs/cc_relay_v2.log 2>&1 &
echo $!
