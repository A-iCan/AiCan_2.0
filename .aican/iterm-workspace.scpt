#!/usr/bin/env osascript
-- AiCan S2 4-Lane Workspace (Research-validated for cognitive load)
-- Based on Miller's Rule: 7±2 optimal working memory capacity

tell application "iTerm2"
    activate
    
    set mainWindow to (create window with default profile)
    
    tell mainWindow
        -- Lane 1: Control Plane (Tu/S2 Core)
        tell current session
            set name to "S2-Control"
            write text "cd ~/AiCan_2.0 && echo '=== S2 Control Plane ===' && ./bin/aican-s2-enhanced status"
        end tell
        
        -- Lane 2: Development/Copilot
        create tab with default profile
        tell current session of second tab
            set name to "Development"
            write text "cd ~/AiCan_2.0 && echo '=== Development + Copilot ===' && code ."
        end tell
        
        -- Lane 3: SRE Monitoring
        create tab with default profile
        tell current session of third tab
            set name to "SRE-Monitor"
            write text "cd ~/AiCan_2.0 && echo '=== SRE Golden Signals ===' && ./scripts/monitoring/health-monitor.sh"
        end tell
        
        -- Lane 4: AI/LLM Operations
        create tab with default profile
        tell current session of fourth tab
            set name to "AI-Ops"
            write text "cd ~/AiCan_2.0 && echo '=== AI Operations ===' && ./bin/aican-llama health"
        end tell
        
        select first tab
    end tell
end tell
