#!/bin/bash
echo "Stopping AiKara System..."
pkill -f aikara_karaoke_integration.py
pkill -f aikara_simple_server.py
echo "✅ AiKara System stopped"
