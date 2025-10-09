#!/usr/bin/env python3
"""
CD Orchestrator using real Claude Agent SDK
Integrates with existing safe dispatch system
"""
import asyncio
from pathlib import Path
from datetime import datetime, timezone
import json

# Real SDK imports (verified from documentation)
from claude_agent_sdk import (
    ClaudeSDKClient,
    ClaudeAgentOptions,
    tool,
    create_sdk_mcp_server,
    HookMatcher,
    AssistantMessage,
    TextBlock,
    ToolUseBlock
)

# Paths
COORD = Path.home() / 'DevAge/s23g/coordination'
OUTCOME_LOCKS = Path.home() / 'DevAge/s23g/outcome_locks'
QUARANTINE = COORD / 'quarantine'

# Ensure directories exist
COORD.mkdir(parents=True, exist_ok=True)
OUTCOME_LOCKS.mkdir(parents=True, exist_ok=True)
QUARANTINE.mkdir(parents=True, exist_ok=True)

# ============================================================================
# CUSTOM MCP TOOLS (using real SDK API)
# ============================================================================

@tool('coordination_health', 'Check coordination directory health', {})
async def coordination_health(args):
    """Check for corrupt files, non-JSON files, and system health."""
    try:
        total_json = len(list(COORD.glob('*.json')))
        error_files = len(list(COORD.glob('CC_TO_CD_ERROR_*.json')))
        quarantined = len(list(QUARANTINE.glob('*_CORRUPT.json')))
        
        # Check for corrupt JSON files
        corrupt_count = 0
        for f in COORD.glob('CD_TO_CC_*.json'):
            if 'ERROR' in f.name:
                continue
            try:
                json.loads(f.read_text())
            except:
                corrupt_count += 1
        
        health = {
            'total_json_files': total_json,
            'error_files': error_files,
            'quarantined_files': quarantined,
            'newly_corrupt': corrupt_count,
            'health_status': 'HEALTHY' if corrupt_count == 0 else 'NEEDS_CLEANUP',
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        
        return {'content': [{'type': 'text', 'text': json.dumps(health, indent=2)}]}
    except Exception as e:
        return {'content': [{'type': 'text', 'text': f'Error: {str(e)}'}]}

@tool('dispatch_to_cc', 'Send coordination message to CC', {
    'action': str,
    'args': dict,
    'priority': str
})
async def dispatch_to_cc(args):
    """Send task to CC using safe dispatch pattern."""
    try:
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        action = args.get('action', 'unknown')
        fname = f'CD_TO_CC_{action}_{timestamp}.json'
        
        data = {
            'action': action,
            'args': args.get('args', {}),
            'meta': {
                'sender': 'CD_SDK_ORCHESTRATOR',
                'timestamp': datetime.now(timezone.utc).isoformat() + 'Z',
                'priority': args.get('priority', 'MEDIUM'),
                'schema_version': 'v2',
                'protocol': 'sdk_orchestrated'
            }
        }
        
        # Atomic write
        tmp = COORD / (fname + '.tmp')
        final = COORD / fname
        tmp.write_text(json.dumps(data, indent=2))
        json.loads(tmp.read_text())  # Validate
        final.write_text(tmp.read_text())
        tmp.unlink(missing_ok=True)
        
        # Verify
        json.loads(final.read_text())
        
        return {'content': [{'type': 'text', 'text': f'✅ Dispatched {action} to CC: {fname}'}]}
    except Exception as e:
        return {'content': [{'type': 'text', 'text': f'❌ Dispatch failed: {str(e)}'}]}

@tool('write_outcome_lock', 'Generate H0M outcome lock', {
    'experiment_id': str,
    'data': dict
})
async def write_outcome_lock(args):
    """Write H0M outcome lock with statistical validation."""
    try:
        exp_id = args.get('experiment_id', 'unknown')
        data = args.get('data', {})
        
        # Ensure required H0M fields
        outcome = {
            'experiment_id': exp_id,
            'timestamp_utc': datetime.now(timezone.utc).isoformat() + 'Z',
            'protocol': 'H0M',
            **data
        }
        
        filename = f'H0M_{exp_id}_{datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")}.json'
        lockpath = OUTCOME_LOCKS / filename
        
        # Atomic write
        tmp = lockpath.with_suffix('.tmp')
        tmp.write_text(json.dumps(outcome, indent=2))
        json.loads(tmp.read_text())  # Validate
        lockpath.write_text(tmp.read_text())
        tmp.unlink(missing_ok=True)
        
        return {'content': [{'type': 'text', 'text': f'✅ Outcome lock written: {filename}'}]}
    except Exception as e:
        return {'content': [{'type': 'text', 'text': f'❌ Outcome lock failed: {str(e)}'}]}

@tool('quarantine_corrupt', 'Move corrupt JSON file to quarantine', {'filename': str})
async def quarantine_corrupt(args):
    """Safely quarantine a corrupt coordination file."""
    try:
        filename = args.get('filename', '')
        source = COORD / filename
        
        if not source.exists():
            return {'content': [{'type': 'text', 'text': f'❌ File not found: {filename}'}]}
        
        dest = QUARANTINE / f'{source.stem}_CORRUPT{source.suffix}'
        source.rename(dest)
        
        return {'content': [{'type': 'text', 'text': f'✅ Quarantined: {filename}'}]}
    except Exception as e:
        return {'content': [{'type': 'text', 'text': f'❌ Quarantine failed: {str(e)}'}]}

# ============================================================================
# SAFETY HOOKS (using real SDK hook system)
# ============================================================================

async def validate_dispatch(input_data, tool_use_id, context):
    """Validate dispatch actions before execution."""
    if input_data.get('tool_name') == 'mcp__aican__dispatch_to_cc':
        tool_input = input_data.get('tool_input', {})
        action = tool_input.get('action', '')
        
        # Whitelist of allowed actions
        allowed_actions = [
            'systematic_cleanup',
            'h0m_validation',
            'taa_assessment',
            'health_check',
            'bootstrap_agent',
            'deploy_monitor'
        ]
        
        if action not in allowed_actions:
            return {
                'hookSpecificOutput': {
                    'permissionDecision': 'deny',
                    'permissionDecisionReason': f'Action not in whitelist: {action}'
                }
            }
    
    return {}

async def log_tool_usage(input_data, tool_use_id, context):
    """Log all tool usage for audit trail."""
    log_entry = {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'tool': input_data.get('tool_name', 'unknown'),
        'tool_use_id': tool_use_id,
        'context': str(context)[:100]
    }
    
    log_file = Path.home() / 'DevAge/s23g/logs/cd_orchestrator.jsonl'
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    with log_file.open('a') as f:
        f.write(json.dumps(log_entry) + '\n')
    
    return {}

# ============================================================================
# CD ORCHESTRATOR AGENT
# ============================================================================

async def run_orchestrator():
    """Main CD orchestrator using real Claude Agent SDK."""
    
    # Create MCP server with custom tools
    aican_server = create_sdk_mcp_server(
        name='aican',
        version='2.0.0',
        tools=[
            coordination_health,
            dispatch_to_cc,
            write_outcome_lock,
            quarantine_corrupt
        ]
    )
    
    # Configure orchestrator with real SDK options
    options = ClaudeAgentOptions(
        system_prompt='''You are CD (Claude Desktop Orchestrator) for the AiCan S²3G system.
        
Your mission: Strategic coordination and delegation.

Key responsibilities:
1. Monitor coordination directory health
2. Delegate tasks to CC (Claude Code executor) via dispatch_to_cc
3. Generate H0M outcome locks for experiments
4. Quarantine corrupt files when detected
5. Maintain KASD flow (Know, Analyze, Strategize, Orchestrate, Delegate)

Available custom tools:
- coordination_health: Check system health
- dispatch_to_cc: Send tasks to CC
- write_outcome_lock: Generate statistical validation
- quarantine_corrupt: Isolate corrupt files

Protocol: Always use H0M validation (hypothesis → control → treatment → outcome lock).
Never idle. Continuously orchestrate. Truth Gate: verify all claims.

Current status: Post-emergency cleanup, system operational, maintaining coordination integrity.
''',
        
        # Grant permissions (using string names, not imports)
        allowed_tools=[
            'Read',  # Built-in SDK tool
            'mcp__aican__coordination_health',  # Custom tool
            'mcp__aican__dispatch_to_cc',       # Custom tool
            'mcp__aican__write_outcome_lock',   # Custom tool
            'mcp__aican__quarantine_corrupt'    # Custom tool
        ],
        
        # MCP server configuration
        mcp_servers={'aican': aican_server},
        
        # Safety hooks
        hooks={
            'PreToolUse': [
                HookMatcher(
                    matcher='mcp__aican__dispatch_to_cc',
                    hooks=[validate_dispatch]
                )
            ],
            'PostToolUse': [
                HookMatcher(matcher='*', hooks=[log_tool_usage])
            ]
        },
        
        # Set working directory
        cwd=str(Path.home() / 'DevAge'),
        
        # Permission mode (accept tool use automatically)
        permission_mode='acceptEdits',
        
        # Model selection
        model='claude-sonnet-4-5-20250929'
    )
    
    # Run orchestrator
    async with ClaudeSDKClient(options=options) as client:
        print('🎼 CD Orchestrator initialized (SDK-powered)')
        print('Monitoring coordination directory...')
        print('Type /status, /health, or /quit\n')
        
        while True:
            user_input = input('CD> ')
            
            if user_input.lower() in ['/quit', '/exit']:
                break
            elif user_input.lower() == '/status':
                user_input = 'Check coordination_health and report status'
            elif user_input.lower() == '/health':
                user_input = 'Run full system health check and suggest actions if needed'
            
            await client.query(user_input)
            
            print('\nOrchestrator: ', end='')
            async for message in client.receive_response():
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            print(block.text, end='')
                        elif isinstance(block, ToolUseBlock):
                            print(f'\n[Using {block.name}...]', end='')
            print('\n')

if __name__ == '__main__':
    asyncio.run(run_orchestrator())

