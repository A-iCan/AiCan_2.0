#!/bin/bash
# Remote Terminal Setup for ChatGPT Agent Access
# This script helps set up secure remote terminal access

echo "🔧 Setting up Remote Terminal Access for ChatGPT Agent"

# Check if we're running on the target system
if [[ "$USER" != "nguythe" ]]; then
    echo "⚠️  Running on different user: $USER"
fi

echo "📍 Current location: $(pwd)"
echo "🖥️  System info: $(uname -a)"

# Option 1: SSH Setup
setup_ssh() {
    echo "🔐 Setting up SSH access..."
    
    # Check SSH service
    if command -v sshd &> /dev/null; then
        echo "✅ SSH daemon available"
        sudo systemctl status ssh 2>/dev/null || sudo service ssh status 2>/dev/null || echo "⚠️  SSH service status unknown"
    else
        echo "❌ SSH daemon not found"
    fi
    
    # Show current SSH config
    if [[ -f ~/.ssh/config ]]; then
        echo "📋 Current SSH config:"
        cat ~/.ssh/config | head -20
    fi
}

# Option 2: Web Terminal Setup  
setup_web_terminal() {
    echo "🌐 Setting up web-based terminal..."
    
    # Check for existing web terminals
    if command -v ttyd &> /dev/null; then
        echo "✅ ttyd (web terminal) available"
        echo "   Start with: ttyd -p 8888 bash"
    elif command -v gotty &> /dev/null; then
        echo "✅ gotty (web terminal) available" 
        echo "   Start with: gotty -p 8888 bash"
    else
        echo "📦 Installing web terminal (ttyd)..."
        if command -v brew &> /dev/null; then
            brew install ttyd
        elif command -v apt &> /dev/null; then
            sudo apt update && sudo apt install -y ttyd
        else
            echo "⚠️  Please install ttyd manually"
        fi
    fi
}

# Option 3: Port Forwarding Setup
setup_port_forwarding() {
    echo "🔀 Setting up port forwarding..."
    
    # Show current network setup
    echo "🌐 Network interfaces:"
    ifconfig | grep -E "inet|flags" | head -10
    
    echo "🔍 Open ports:"
    netstat -an | grep LISTEN | head -10
}

# Option 4: Secure Tunnel Setup
setup_secure_tunnel() {
    echo "🔒 Setting up secure tunnel..."
    
    # Check for ngrok or similar
    if command -v ngrok &> /dev/null; then
        echo "✅ ngrok available for secure tunneling"
        echo "   Usage: ngrok tcp 22 (for SSH) or ngrok http 8888 (for web terminal)"
    else
        echo "📦 Consider installing ngrok for secure tunneling"
        echo "   Download from: https://ngrok.com/download"
    fi
}

# Main setup menu
echo "🚀 Choose setup option:"
echo "1) SSH Access Setup"
echo "2) Web Terminal Setup"  
echo "3) Port Forwarding Info"
echo "4) Secure Tunnel Setup"
echo "5) All Options"

read -p "Enter choice (1-5): " choice

case $choice in
    1) setup_ssh ;;
    2) setup_web_terminal ;;
    3) setup_port_forwarding ;;
    4) setup_secure_tunnel ;;
    5) 
        setup_ssh
        setup_web_terminal
        setup_port_forwarding
        setup_secure_tunnel
        ;;
    *) echo "Invalid choice" ;;
esac

echo ""
echo "📋 Next Steps for ChatGPT Agent Access:"
echo "1. Choose your preferred access method above"
echo "2. Configure firewall/network access as needed"
echo "3. Share connection details with ChatGPT Agent"
echo "4. Test connection and verify access"
echo ""
echo "🔐 Security Notes:"
echo "- Use strong authentication"
echo "- Consider VPN or secure tunnels"
echo "- Monitor access logs"
echo "- Limit access scope as needed"