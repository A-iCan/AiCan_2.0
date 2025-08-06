#!/bin/bash

# Quick fix for VSCode Copilot 128 tools limit
# Removes Azure and other tool-heavy extensions

echo "🚀 Quick Fix for VSCode Copilot 128 Tools Limit"
echo "================================================"
echo ""

# Count current extensions
BEFORE_COUNT=$(code --list-extensions 2>/dev/null | wc -l | xargs)
echo "Current extensions: $BEFORE_COUNT"
echo ""

# Extensions that contribute the most tools
HEAVY_EXTENSIONS=(
    # Azure extensions (each adds 5-15 tools)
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
    "ms-azuretools.vscode-bicep"
    "ms-azuretools.vscode-cosmosdb"
    "ms-azure-devops.azure-pipelines"
    "ms-azure-load-testing.microsoft-testing"
    "ms-azuretools.azure-dev"
    
    # Kubernetes (adds 10+ tools)
    "ms-kubernetes-tools.vscode-kubernetes-tools"
    "ms-kubernetes-tools.vscode-aks-tools"
    
    # Docker (adds 5+ tools)
    "ms-azuretools.vscode-docker"
    "ms-azuretools.vscode-containers"
    
    # Database extensions (each adds 3-5 tools)
    "mongodb.mongodb-vscode"
    "ms-vscode.vscode-postgresql"
    "mtxr.sqltools"
    
    # Remote extensions (each adds 3-5 tools)
    "ms-vscode-remote.remote-containers"
    "ms-vscode-remote.remote-ssh"
    "ms-vscode-remote.remote-wsl"
    
    # Other heavy extensions
    "hashicorp.terraform"
    "redhat.vscode-openshift-connector"
    "amazonwebservices.aws-toolkit-vscode"
)

# Backup file
BACKUP_FILE="$HOME/.vscode_disabled_$(date +%Y%m%d_%H%M%S).txt"
echo "Creating backup: $BACKUP_FILE"
echo ""

# Uninstall extensions
echo "Removing tool-heavy extensions..."
echo ""

REMOVED=0
for ext in "${HEAVY_EXTENSIONS[@]}"; do
    if code --list-extensions 2>/dev/null | grep -q "^$ext$"; then
        echo "  ✗ Removing: $ext"
        code --uninstall-extension "$ext" &>/dev/null
        echo "$ext" >> "$BACKUP_FILE"
        ((REMOVED++))
    fi
done

# Count after removal
AFTER_COUNT=$(code --list-extensions 2>/dev/null | wc -l | xargs)

echo ""
echo "✅ Complete!"
echo "============"
echo "• Extensions before: $BEFORE_COUNT"
echo "• Extensions after: $AFTER_COUNT"
echo "• Removed: $REMOVED extensions"
echo "• Estimated tools removed: ~$((REMOVED * 5)) tools"
echo ""
echo "⚠️  Please restart VSCode for changes to take effect"
echo ""
echo "To restore extensions later:"
echo "  while read e; do code --install-extension \"\$e\"; done < $BACKUP_FILE"
echo ""