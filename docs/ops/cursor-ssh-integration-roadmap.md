# Cursor SSH Integration Roadmap

## Executive Summary

Strategic plan for integrating Cursor IDE with AiCan platform via secure SSH connectivity, enabling inner-loop development efficiency while maintaining system security and stability.

## Current Understanding

### Cursor IDE vs VibeCodeApp
- **Cursor IDE**: AI-powered code editor (Anysphere) with Remote-SSH capabilities
- **VibeCodeApp**: App creation platform with "SSH to Cursor" feature
- **Our Goal**: Enable Cursor IDE to connect INTO AiCan orchestrated environment

### Current AiCan Status
- **System Health**: 73/88 tests passing (82.95% stability)
- **Services**: Dual relay services operational (5678, 5100)
- **Focus**: Achieve 88/88 test stability before SSH integration

## Three-Phase Implementation Strategy

### Phase 1: Foundation Stabilization (CURRENT PRIORITY)
**Goal**: Achieve 88/88 test reliability before SSH integration

**Tasks**:
- [ ] Analyze and fix remaining 15 failing tests
- [ ] Ensure relay service stability across reboots
- [ ] Validate all core automation workflows
- [ ] Document system architecture thoroughly

**Success Criteria**: 88/88 tests passing consistently

### Phase 2: SSH Architecture Design (POST 88/88)
**Goal**: Design secure, governed SSH integration

**Components**:
```bash
# Secure SSH User Setup
sudo useradd -m -s /bin/bash cursor-aican
sudo usermod -aG aican-developers cursor-aican

# Locked-down SSH Configuration
cat >> /etc/ssh/sshd_config << 'EOF'
Match User cursor-aican
    AllowTcpForwarding yes
    X11Forwarding no
    PermitTunnel no
    GatewayPorts no
    ForceCommand /home/cursor-aican/bin/aican-ssh-handler
EOF
```

**Security Features**:
- Dedicated SSH user with minimal privileges
- Command execution through governed handler
- Audit logging of all SSH commands
- Rate limiting and session management

### Phase 3: Production Implementation (POST ARCHITECTURE)
**Goal**: Deploy SSH integration with monitoring and rollback

**Implementation Steps**:
1. SSH user and key management
2. Cursor IDE extension configuration
3. AiCan CLI SSH command handlers
4. Comprehensive testing and validation
5. Production rollout with monitoring

## Technical Architecture

### SSH Bridge Components
```
Cursor IDE → SSH → AiCan SSH Handler → bin/tu commands → Relay API
```

### Security Model
- **Authentication**: SSH key-based (no passwords)
- **Authorization**: Command allowlist in SSH handler
- **Auditing**: All commands logged to audit system
- **Isolation**: Dedicated user with restricted permissions

### Integration Points
1. **Cursor IDE**: anysphere.remote-ssh extension
2. **SSH Server**: Dedicated user with ForceCommand
3. **AiCan CLI**: New `bin/tu ssh` command family
4. **Relay API**: Existing webhook endpoints
5. **Audit System**: Comprehensive logging and monitoring

## Configuration Examples

### Cursor IDE Settings (.cursor/config.json)
```json
{
  "remote.SSH.keepAliveInterval": 60,
  "remote.SSH.enableTCPForwarding": true,
  "remote.SSH.configFile": "~/.ssh/config",
  "files.exclude": {
    "**/node_modules": true,
    "**/logs": true,
    "**/state": true
  }
}
```

### SSH Client Config (~/.ssh/config)
```
Host aican-dev
    HostName localhost
    User cursor-aican
    Port 22
    IdentityFile ~/.ssh/aican_cursor_rsa
    ServerAliveInterval 60
    ServerAliveCountMax 3
    TCPKeepAlive yes
```

### AiCan SSH Handler
```bash
#!/usr/bin/env bash
# /home/cursor-aican/bin/aican-ssh-handler
set -euo pipefail

# Audit logging
echo "$(date -Iseconds) SSH Command: $SSH_ORIGINAL_COMMAND" >> /var/log/aican/ssh-audit.log

# Command validation and execution
case "$SSH_ORIGINAL_COMMAND" in
    "bin/tu "*)
        cd /Users/nguythe/AiCan_2.0
        exec $SSH_ORIGINAL_COMMAND
        ;;
    "ls"|"pwd"|"whoami")
        exec $SSH_ORIGINAL_COMMAND
        ;;
    *)
        echo "Command not allowed: $SSH_ORIGINAL_COMMAND"
        exit 1
        ;;
esac
```

## Development Workflow

### Inner Loop with SSH Integration
1. Developer opens AiCan project in Cursor IDE
2. Cursor connects via SSH to aican-dev host
3. Developer can run `bin/tu` commands directly in Cursor terminal
4. Flow triggers and automation work seamlessly
5. All commands audited and governed

### Typical Commands Available
```bash
# Flow management
bin/tu start prompts/my-app.txt
bin/tu status <flow-id>
bin/tu metrics dx

# Development utilities  
bin/tu deps
bin/tu system-info

# Webhook testing
scripts/local/test_webhook.sh "Create FastAPI app"
```

## Risk Mitigation

### Security Risks
- **SSH Key Management**: Automated key rotation and revocation
- **Command Injection**: Strict input validation and allowlisting
- **Privilege Escalation**: Dedicated user with minimal permissions
- **Network Security**: SSH only, no direct internet access

### Operational Risks
- **Service Stability**: Extensive testing before production
- **Rollback Plan**: Quick disable capability
- **Monitoring**: Real-time alerts for anomalous activity
- **Documentation**: Comprehensive setup and troubleshooting guides

## Success Metrics

### Phase 1 (Foundation)
- 88/88 tests passing consistently
- Zero critical system failures for 7 days
- All automation workflows validated

### Phase 2 (Architecture)
- Security review completed and approved
- SSH architecture documented and tested
- Rollback procedures validated

### Phase 3 (Implementation)
- Cursor SSH connection establishment < 10 seconds
- Command execution latency < 2 seconds
- Zero security incidents
- Developer adoption rate > 80%

## Dependencies

### Prerequisites
- 88/88 test stability achieved
- Security architecture review completed
- SSH server configuration approved
- Cursor IDE extension compatibility verified

### External Dependencies
- anysphere.remote-ssh extension
- OpenSSH server configuration access
- Network security policy approval
- User account management access

## Timeline

### Immediate (Current)
- **Focus**: Fix 15 failing tests for 88/88 stability
- **Duration**: Until 100% test reliability achieved

### Short Term (Post 88/88)
- **Phase 2 Design**: 1-2 weeks
- **Security Review**: 1 week
- **Architecture Documentation**: 1 week

### Medium Term (Post Architecture)
- **Implementation**: 2-3 weeks
- **Testing**: 1-2 weeks
- **Production Rollout**: 1 week with monitoring

## Conclusion

Cursor SSH integration represents a significant productivity enhancement for AiCan developers. However, it must be built on a foundation of system stability and security. The phased approach ensures we achieve 88/88 test reliability first, then implement SSH integration with appropriate governance and security measures.

**Next Action**: Complete the 15 failing test fixes to achieve 88/88 stability, then proceed with Phase 2 architecture design.