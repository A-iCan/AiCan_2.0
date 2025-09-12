
        -- AiCan UI Automation Helper - Evidence-Based Security Model
        -- Safe AppleScript for ChatGPT Desktop integration
        
        on run
            try
                -- Check if ChatGPT Desktop is running
                tell application "System Events"
                    if exists (process "ChatGPT") then
                        return "ChatGPT Desktop: Running"
                    else
                        return "ChatGPT Desktop: Not Running"
                    end if
                end tell
            on error errorMessage
                return "Error: " & errorMessage
            end try
        end run
        