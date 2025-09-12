# Cursor IDE Optimization Guide

## Performance Optimizations
- **File Exclusions**: Large directories excluded from indexing
- **Search Exclusions**: Logs and dependencies excluded from search
- **Workspace Optimization**: Experimental features enabled

## SSH Remote Development (Future)
When system reaches 88/88 test stability:
1. Install `anysphere.remote-ssh` extension
2. Configure SSH keepalive intervals
3. Enable TCP forwarding for development servers
4. Monitor resource usage on remote hosts

## Current Status
- Basic workspace optimizations: ✅ Active
- SSH integration: ⏳ Deferred until core stability achieved
- Resource monitoring: 📋 Planned for v8.0

## Troubleshooting
- Large file indexing issues: Check .cursor/config.json exclusions
- Performance degradation: Restart Cursor IDE
- SSH connection issues: Clean .cursor-server directory (when using SSH)
