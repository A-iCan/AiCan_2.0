#!/bin/bash

# VSCode Extension Manager for Claude Code
# Temporarily disables tool-heavy extensions to prevent 128 tool limit error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Extensions known to contribute many tools
HEAVY_EXTENSIONS=(
    "ms-vscode.azure-account"
    "ms-azuretools.vscode-azurefunctions"
    "ms-azuretools.vscode-azureresourcegroups"
    "ms-azuretools.vscode-azurestorage"
    "amazonwebservices.aws-toolkit-vscode"
    "mongodb.mongodb-vscode"
    "ms-vscode.vscode-postgresql"
    "ms-vscode-remote.remote-containers"
    "ms-vscode-remote.remote-ssh"
    "ms-vscode-remote.remote-wsl"
    "hashicorp.terraform"
    "ms-kubernetes-tools.vscode-kubernetes-tools"
    "redhat.vscode-yaml"
    "ms-vscode.powershell"
)

# Backup file for disabled extensions
BACKUP_FILE="$HOME/.vscode_disabled_extensions.txt"

show_menu() {
    echo -e "${GREEN}╔══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║     VSCode Extension Manager for Claude Code            ║${NC}"
    echo -e "${GREEN}╚══════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo "1) Disable tool-heavy extensions (for Claude Code)"
    echo "2) Re-enable all extensions"
    echo "3) Show current extension count"
    echo "4) List all installed extensions"
    echo "5) Create minimal profile for Claude Code"
    echo "6) Exit"
    echo ""
    echo -n "Select an option: "
}

disable_heavy_extensions() {
    echo -e "${YELLOW}Disabling tool-heavy extensions...${NC}"
    
    # Clear backup file
    > "$BACKUP_FILE"
    
    disabled_count=0
    for ext in "${HEAVY_EXTENSIONS[@]}"; do
        # Check if extension is installed
        if code --list-extensions 2>/dev/null | grep -q "^$ext$"; then
            echo -e "  Disabling: $ext"
            code --disable-extension "$ext" 2>/dev/null
            echo "$ext" >> "$BACKUP_FILE"
            ((disabled_count++))
        fi
    done
    
    echo -e "${GREEN}✓ Disabled $disabled_count extensions${NC}"
    echo -e "${GREEN}You should now have fewer than 128 tools available${NC}"
}

enable_all_extensions() {
    echo -e "${YELLOW}Re-enabling extensions...${NC}"
    
    if [ -f "$BACKUP_FILE" ]; then
        enabled_count=0
        while IFS= read -r ext; do
            echo -e "  Enabling: $ext"
            code --enable-extension "$ext" 2>/dev/null
            ((enabled_count++))
        done < "$BACKUP_FILE"
        
        echo -e "${GREEN}✓ Re-enabled $enabled_count extensions${NC}"
        rm "$BACKUP_FILE"
    else
        echo -e "${RED}No backup file found. Nothing to restore.${NC}"
    fi
}

show_extension_count() {
    total=$(code --list-extensions 2>/dev/null | wc -l)
    echo -e "${GREEN}Total installed extensions: $total${NC}"
    
    # Estimate tool count (rough approximation)
    estimated_tools=$((total * 3))  # Assume average 3 tools per extension
    
    if [ $estimated_tools -gt 128 ]; then
        echo -e "${RED}⚠️  Estimated tools: ~$estimated_tools (OVER LIMIT)${NC}"
        echo -e "${YELLOW}   You may encounter the 128 tools limit error${NC}"
    else
        echo -e "${GREEN}✓  Estimated tools: ~$estimated_tools (within limit)${NC}"
    fi
}

list_all_extensions() {
    echo -e "${GREEN}Installed Extensions:${NC}"
    code --list-extensions 2>/dev/null | sort | nl
}

create_minimal_profile() {
    echo -e "${YELLOW}Creating minimal profile for Claude Code...${NC}"
    
    # This would need to be done manually in VSCode
    echo ""
    echo "To create a minimal profile:"
    echo "1. Open VSCode"
    echo "2. Press Cmd+Shift+P (Mac) or Ctrl+Shift+P (Windows/Linux)"
    echo "3. Type: 'Profiles: Create Profile'"
    echo "4. Name it: 'Claude Code Minimal'"
    echo "5. Deselect unnecessary extensions"
    echo "6. Save the profile"
    echo ""
    echo "To switch profiles:"
    echo "1. Press Cmd+Shift+P"
    echo "2. Type: 'Profiles: Switch Profile'"
    echo "3. Select 'Claude Code Minimal'"
}

# Main loop
while true; do
    show_menu
    read -r choice
    
    case $choice in
        1)
            disable_heavy_extensions
            ;;
        2)
            enable_all_extensions
            ;;
        3)
            show_extension_count
            ;;
        4)
            list_all_extensions
            ;;
        5)
            create_minimal_profile
            ;;
        6)
            echo -e "${GREEN}Goodbye!${NC}"
            exit 0
            ;;
        *)
            echo -e "${RED}Invalid option${NC}"
            ;;
    esac
    
    echo ""
    echo "Press Enter to continue..."
    read -r
    clear
done