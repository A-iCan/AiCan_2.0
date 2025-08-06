#!/bin/bash

# Emergency fix for VSCode Copilot 128 tools limit error
# Disables tool-heavy extensions temporarily

echo "╔══════════════════════════════════════════════════════════╗"
echo "║     VSCode Copilot Tool Limit Fix                       ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Create backup of disabled extensions
BACKUP_FILE="$HOME/.vscode_disabled_for_claude.txt"
> "$BACKUP_FILE"

# Extensions to disable (major tool contributors)
EXTENSIONS_TO_DISABLE=(
    "ms-azuretools.vscode-apimanagement"
    "ms-azuretools.vscode-azure-mcp-server"
    "ms-azuretools.vscode-azureappservice"
    "ms-azuretools.vscode-azurecontainerapps"
    "ms-azuretools.vscode-azurefunctions"
    "ms-azuretools.vscode-azureresourcegroups"
    "ms-azuretools.vscode-azurestaticwebapps"
    "ms-azuretools.vscode-azurestorage"
    "ms-azuretools.vscode-azureterraform"
    "ms-azuretools.vscode-azurevirtualmachines"
    "ms-azuretools.vscode-cosmosdb"
    "ms-azuretools.vscode-docker"
    "ms-kubernetes-tools.vscode-aks-tools"
    "ms-kubernetes-tools.vscode-kubernetes-tools"
    "mongodb.mongodb-vscode"
    "ms-vscode.vscode-postgresql"
    "redhat.vscode-openshift-connector"
    "hashicorp.terraform"
)

echo "Disabling tool-heavy extensions..."
echo ""

disabled_count=0
for ext in "${EXTENSIONS_TO_DISABLE[@]}"; do
    if code --list-extensions 2>/dev/null | grep -q "^$ext$"; then
        echo "  ✗ Disabling: $ext"
        code --disable-extension "$ext" 2>/dev/null
        echo "$ext" >> "$BACKUP_FILE"
        ((disabled_count++))
    fi
done

echo ""
echo "✓ Disabled $disabled_count extensions"
echo "✓ Backup saved to: $BACKUP_FILE"
echo ""
echo "The 128 tools limit error should now be resolved!"
echo ""
echo "To re-enable these extensions later, run:"
echo "  while read ext; do code --enable-extension \"\$ext\"; done < $BACKUP_FILE"
echo ""