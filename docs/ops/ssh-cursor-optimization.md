# SSH + Cursor Optimization Guide

## OpenSSH Keep-Alive Settings (Manual Configuration)

For stable SSH connections, add to your `~/.ssh/config`:

```
Host *
  ServerAliveInterval 60
  ServerAliveCountMax 3
  TCPKeepAlive yes
  ControlMaster auto
  ControlPersist 5m
```

## Cursor SSH Remote Development

### Recommended Cursor Settings
- Install latest Cursor with robust SSH support
- Use anysphere.remote-ssh extension for best compatibility
- Configure workspace exclusions for large directories

### Performance Tips
1. **Exclude Large Directories**: Add build/, dist/, node_modules to workspace exclusions
2. **Keep-Alive Intervals**: Set remote.SSH.keepAliveInterval to 60 seconds
3. **TCP Forwarding**: Enable for development servers and debugging
4. **Workspace Optimization**: Use editor.experimental.largeWorkspaceOptimization

### Troubleshooting
- **Connection Issues**: Clean ~/.cursor-server directory if stale
- **Performance Degradation**: Check workspace exclusions and restart Cursor
- **Frequent Disconnects**: Verify SSH keep-alive settings

## Current S² Integration Status
- ✅ Basic Cursor workspace optimization active
- ✅ Performance exclusions configured
- ⏳ SSH keep-alive configuration (manual setup recommended)
- 📋 Advanced remote development features (planned for v8.0)

## Security Considerations
- Always use SSH key authentication
- Regularly rotate SSH keys
- Monitor SSH connection logs
- Use SSH agent forwarding carefully
