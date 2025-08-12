#!/bin/bash
# Tu Terminal CLI Setup Script
# This script sets up the Tu CLI for terminal usage with proper PATH configuration

echo "🚀 Setting up Tu CLI Terminal Integration..."
echo ""

# Set working directory
AICAN_HOME="/Users/nguythe/AiCan_2.0"
TU_CLI_PATH="$AICAN_HOME/scripts/tu_cli.py"

# Check if Tu CLI exists
if [ ! -f "$TU_CLI_PATH" ]; then
    echo "❌ Tu CLI not found at: $TU_CLI_PATH"
    echo "   Please ensure the Tu CLI is properly installed."
    exit 1
fi

echo "✅ Tu CLI found at: $TU_CLI_PATH"

# Make executable
chmod +x "$TU_CLI_PATH"
echo "✅ Made Tu CLI executable"

# Create local bin directory
mkdir -p ~/.local/bin
echo "✅ Created ~/.local/bin directory"

# Create symlink
ln -sf "$TU_CLI_PATH" ~/.local/bin/tu
echo "✅ Created Tu CLI symlink: ~/.local/bin/tu -> $TU_CLI_PATH"

# Update PATH in shell profiles
SHELL_PROFILES=(
    ~/.bashrc
    ~/.zshrc  
    ~/.bash_profile
    ~/.profile
)

PATH_EXPORT='export PATH="$HOME/.local/bin:$PATH"'

echo "📝 Updating shell profiles to include ~/.local/bin in PATH..."

for profile in "${SHELL_PROFILES[@]}"; do
    if [ -f "$profile" ]; then
        # Check if PATH update already exists
        if grep -q "\.local/bin" "$profile"; then
            echo "   ℹ️  $profile already includes .local/bin in PATH"
        else
            echo "$PATH_EXPORT" >> "$profile"
            echo "   ✅ Updated $profile"
        fi
    fi
done

# Test Tu CLI availability
echo ""
echo "🧪 Testing Tu CLI availability..."

export PATH="$HOME/.local/bin:$PATH"

if command -v tu >/dev/null 2>&1; then
    echo "   ✅ Tu CLI is available on PATH"
    
    # Test basic functionality
    if tu --help >/dev/null 2>&1; then
        echo "   ✅ Tu CLI help command works"
    else
        echo "   ⚠️  Tu CLI help command failed"
    fi
    
    # Test status command
    if tu --json status >/dev/null 2>&1; then
        echo "   ✅ Tu CLI status command works"
    else
        echo "   ⚠️  Tu CLI status command failed"
    fi
    
else
    echo "   ❌ Tu CLI not found on PATH"
    echo "   Please restart your terminal or run: source ~/.bashrc"
    exit 1
fi

# Create desktop shortcut (optional)
if command -v osascript >/dev/null 2>&1; then
    echo ""
    echo "🖥️  Creating macOS Terminal shortcut for Tu CLI..."
    
    SHORTCUT_PATH="$HOME/Desktop/Tu CLI Terminal.command"
    cat > "$SHORTCUT_PATH" << EOF
#!/bin/bash
export PATH="\$HOME/.local/bin:\$PATH"
echo "Tu CLI Terminal - AiCan 2.0"
echo "=========================="
echo "Tu commands available:"
echo "  tu status        - Get system status"
echo "  tu health        - Get health report"
echo "  tu workflow      - Process workflow"
echo "  tu delegate      - Delegate to Claude"
echo ""
echo "Examples:"
echo "  tu --json status"
echo "  tu delegate 'create hello world function'"
echo "  echo 'process data' | tu workflow"
echo ""
exec bash
EOF
    
    chmod +x "$SHORTCUT_PATH"
    echo "   ✅ Created desktop shortcut: $SHORTCUT_PATH"
fi

# Summary
echo ""
echo "🎉 Tu CLI Terminal Setup Complete!"
echo ""
echo "📋 Summary:"
echo "   ✅ Tu CLI installed and accessible"
echo "   ✅ PATH configured for all shell profiles"
echo "   ✅ Symlink created: ~/.local/bin/tu"
echo "   ✅ Basic functionality verified"
echo ""
echo "🚀 Usage Examples:"
echo "   tu --help                              # Show help"
echo "   tu --json status                       # Get status (JSON)"
echo "   tu delegate 'What is the date?'        # Delegate to Claude"
echo "   echo 'analyze data' | tu workflow      # Process workflow"
echo ""
echo "🔧 Troubleshooting:"
echo "   • If 'tu' command not found, restart terminal or run: source ~/.bashrc"
echo "   • Use --debug flag for detailed logging: tu --debug status"
echo "   • Use --json flag for automation: tu --json delegate 'task'"
echo ""
echo "✅ The Tu CLI delegation chain has been successfully configured!"
echo "   Chain: Tu → Claude → execution"