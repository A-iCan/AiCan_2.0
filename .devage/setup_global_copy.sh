#!/usr/bin/env bash
# Global Copy Setup - Deploy copy functionality across all terminals
set -Eeu

DEVAGE_ROOT="/Users/nguythe/AiCan_2.0/.devage"
SHELL_RC_FILES=(
    "$HOME/.bashrc"
    "$HOME/.zshrc" 
    "$HOME/.bash_profile"
)

echo "🔧 Setting up global copy system across all terminals..."

# Make the global copy system executable
chmod +x "$DEVAGE_ROOT/global_copy_system.py"

# Create shell function for copy command
create_copy_function() {
    cat << 'EOF'

# DevAge Global Copy System
copy() {
    python3 /Users/nguythe/AiCan_2.0/.devage/global_copy_system.py copy
}

# Extended copy commands
copy_status() {
    python3 /Users/nguythe/AiCan_2.0/.devage/global_copy_system.py status
}

copy_cleanup() {
    python3 /Users/nguythe/AiCan_2.0/.devage/global_copy_system.py cleanup
}

# Auto-register terminal on shell startup
python3 /Users/nguythe/AiCan_2.0/.devage/global_copy_system.py register 2>/dev/null || true

EOF
}

# Add copy function to shell configuration files
for rc_file in "${SHELL_RC_FILES[@]}"; do
    if [[ -f "$rc_file" ]]; then
        echo "📝 Adding copy function to $rc_file"
        
        # Remove any existing copy function
        if grep -q "# DevAge Global Copy System" "$rc_file" 2>/dev/null; then
            echo "   Updating existing copy function"
            # Remove old function (from marker to end of function)
            sed -i.backup '/# DevAge Global Copy System/,/^$/d' "$rc_file"
        else
            echo "   Adding new copy function"
        fi
        
        # Add new function
        create_copy_function >> "$rc_file"
        
    else
        echo "⚠️  Shell config file not found: $rc_file"
    fi
done

# Create user-space copy command (skip sudo for automation)
echo "🖥️  Creating user-space copy command"
mkdir -p "$HOME/bin"
cat > "$HOME/bin/copy" << EOF
#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, '/Users/nguythe/AiCan_2.0/.devage')
from global_copy_system import GlobalCopySystem

copy_system = GlobalCopySystem()
copy_system.copy_last_response()
EOF

chmod +x "$HOME/bin/copy"

# Add ~/bin to PATH if not already there
if ! echo "$PATH" | grep -q "$HOME/bin"; then
    echo 'export PATH="$HOME/bin:$PATH"' >> "$HOME/.bashrc"
    echo 'export PATH="$HOME/bin:$PATH"' >> "$HOME/.zshrc" 2>/dev/null || true
fi

# Initialize the global copy system
echo "🚀 Initializing global copy system"
python3 "$DEVAGE_ROOT/global_copy_system.py" register

# Create a response capture utility for Claude Code integration
cat > "$DEVAGE_ROOT/capture_response.sh" << 'EOF'
#!/usr/bin/env bash
# Response Capture Utility - Integrates with Claude Code responses

RESPONSE_FILE="$1"
TERMINAL_ID="${2:-$(tty | sed 's|/|_|g')}"

if [[ -f "$RESPONSE_FILE" ]]; then
    python3 /Users/nguythe/AiCan_2.0/.devage/global_copy_system.py capture "$(cat "$RESPONSE_FILE")"
    echo "Response captured for global access"
else
    echo "Error: Response file not found: $RESPONSE_FILE"
fi
EOF

chmod +x "$DEVAGE_ROOT/capture_response.sh"

echo ""
echo "✅ Global copy system deployed successfully!"
echo ""
echo "Commands available in all terminals:"
echo "  copy          - Copy last response from any terminal"
echo "  copy_status   - Show system status"
echo "  copy_cleanup  - Remove inactive terminals"
echo ""
echo "🔄 Restart your terminals or run 'source ~/.bashrc' to activate"
echo ""
echo "Terminal registration: $(python3 "$DEVAGE_ROOT/global_copy_system.py" status | grep -c "🟢")/$(python3 "$DEVAGE_ROOT/global_copy_system.py" status | grep -c "term_") terminals active"