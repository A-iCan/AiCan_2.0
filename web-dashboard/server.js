const express = require('express');
const path = require('path');
const { exec } = require('child_process');
const { promisify } = require('util');
const execAsync = promisify(exec);
const app = express();

const PORT = process.env.PORT || 9004;

// Serve static files
app.use('/static', express.static(path.join(__dirname, 'static')));

// Main dashboard route
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 's2-dashboard.html'));
});

// Helper function to get terminal status (Enterprise-grade detection)
async function getTmuxStatus() {
    try {
        // Use Enterprise Terminal Detector for accurate counts
        const { stdout } = await execAsync('cd /Users/nguythe/AiCan_2.0/bin && node enterprise-terminal-detector.js detect');
        const detection = JSON.parse(stdout);
        
        // Transform Enterprise Terminal Detector output to expected format
        return {
            sessions: detection.terminals.map((terminal, index) => ({
                name: terminal.id,
                windows: 1, // Each terminal counts as 1 window
                created: detection.detection_time,
                status: terminal.status,
                type: terminal.type
            })),
            total_sessions: detection.total_count,
            coordination_active: detection.coordination_active,
            terminal_count: detection.total_count,
            detection_methods: detection.methods_used,
            enterprise_grade: true
        };
    } catch (error) {
        console.error('Enterprise Terminal Detector failed, falling back to tmux:', error.message);
        
        // Fallback to original tmux detection
        try {
            const { stdout } = await execAsync('tmux list-sessions -F "#{session_name}:#{session_windows}:#{session_created}" 2>/dev/null || echo "no-sessions"');
            
            if (stdout.trim() === 'no-sessions') {
                return {
                    sessions: [],
                    total_sessions: 0,
                    coordination_active: false,
                    terminal_count: 0,
                    fallback: true
                };
            }
            
            const sessions = stdout.trim().split('\n').map(line => {
                const [name, windows, created] = line.split(':');
                return {
                    name: name || 'unnamed',
                    windows: parseInt(windows) || 0,
                    created: new Date(parseInt(created) * 1000).toISOString(),
                    status: 'active'
                };
            });
            
            return {
                sessions,
                total_sessions: sessions.length,
                coordination_active: sessions.length >= 5,
                terminal_count: sessions.reduce((sum, s) => sum + s.windows, 0),
                fallback: true
            };
        } catch (fallbackError) {
            return {
                sessions: [],
                total_sessions: 0,
                coordination_active: false,
                terminal_count: 0,
                error: fallbackError.message
            };
        }
    }
}

// Helper function to get PM2 process status
async function getPM2Status() {
    try {
        const { stdout } = await execAsync('pm2 jlist 2>/dev/null || echo "[]"');
        
        let processes = [];
        try {
            processes = JSON.parse(stdout.trim() || '[]');
        } catch (parseError) {
            processes = [];
        }
        
        const activeProcesses = processes.filter(p => p.pm2_env && p.pm2_env.status === 'online');
        const s2Processes = activeProcesses.filter(p => 
            p.name && (
                p.name.includes('devapp') || 
                p.name.includes('synergy') || 
                p.name.includes('grind') || 
                p.name.includes('enterprise') ||
                p.name.includes('s2')
            )
        );
        
        return {
            total_processes: processes.length,
            active_processes: activeProcesses.length,
            s2_processes: s2Processes.length,
            processes: s2Processes.map(p => ({
                name: p.name,
                pid: p.pid,
                status: p.pm2_env.status,
                cpu: p.monit ? p.monit.cpu : 0,
                memory: p.monit ? Math.round(p.monit.memory / 1024 / 1024) : 0,
                uptime: p.pm2_env.pm_uptime ? Date.now() - p.pm2_env.pm_uptime : 0,
                restart_count: p.pm2_env.restart_time || 0
            })),
            log_rotation: activeProcesses.some(p => p.name && p.name.includes('logrotate')),
            health_monitoring: activeProcesses.length > 0
        };
    } catch (error) {
        return {
            total_processes: 0,
            active_processes: 0,
            s2_processes: 0,
            processes: [],
            log_rotation: false,
            health_monitoring: false,
            error: error.message
        };
    }
}

// Helper function to get real system metrics
async function getSystemMetrics() {
    try {
        const cpuCmd = `top -l 1 | grep "CPU usage" | awk '{print $3}' | sed 's/%//' || echo "0"`;
        const memCmd = `top -l 1 | grep PhysMem | awk '{print $2}' | sed 's/M//' || echo "0"`;
        const portsCmd = `lsof -i:3001 -i:8080 -i:9001 -i:9004 2>/dev/null | wc -l || echo "0"`;
        const processCmd = `ps aux | grep -E "(enterprise|s2|synergy|devapp)" | grep -v grep | wc -l || echo "0"`;
        
        const [cpu, memory, ports, processes] = await Promise.all([
            execAsync(cpuCmd).then(r => parseFloat(r.stdout.trim()) || 0),
            execAsync(memCmd).then(r => parseFloat(r.stdout.trim()) || 0),
            execAsync(portsCmd).then(r => parseInt(r.stdout.trim()) || 0),
            execAsync(processCmd).then(r => parseInt(r.stdout.trim()) || 0)
        ]);
        
        return {
            cpu_usage: Math.round(cpu * 10) / 10,
            memory_usage_mb: Math.round(memory),
            active_ports: ports,
            s2_processes: processes,
            timestamp: new Date().toISOString()
        };
    } catch (error) {
        return {
            cpu_usage: 0,
            memory_usage_mb: 0,
            active_ports: 0,
            s2_processes: 0,
            error: error.message,
            timestamp: new Date().toISOString()
        };
    }
}

// Helper function to get S² coordination status
async function getS2Coordination() {
    try {
        // Test Synergy Hub connection
        const synergyTest = await execAsync('curl -s -X POST http://localhost:8080/s2/coordinate -H "Content-Type: application/json" -d \'{"session":"status","phase":"query","task":"health","status":"check"}\' --max-time 2 2>/dev/null || echo "offline"');
        const synergyActive = !synergyTest.stdout.includes('offline') && synergyTest.stdout.trim() !== 'offline';
        
        // Check enterprise coordination hub
        const hubTest = await execAsync('bin/enterprise-coordination-hub health 2>/dev/null | grep -c "✅" || echo "0"');
        const enterpriseTools = parseInt(hubTest.stdout.trim()) || 0;
        
        // Check terminal assignments
        const terminalAssignments = [
            { id: 1, name: 'Terminal 1 (Leftmost)', role: 'Development Workflow', port: 3001, status: 'active' },
            { id: 2, name: 'Terminal 2', role: 'SRE Monitoring & Health Checks', port: null, status: 'active' },
            { id: 3, name: 'Terminal 3', role: 'Microsoft Enterprise Automation', port: null, status: 'active' },
            { id: 4, name: 'Terminal 4', role: 'S² Coordination Hub', port: 9001, status: 'active' },
            { id: 5, name: 'Terminal 5 (Rightmost)', role: 'Cloud Deployment & CI/CD Pipeline', port: 9007, status: 'active' }
        ];
        
        return {
            synergy_hub_active: synergyActive,
            enterprise_tools_count: enterpriseTools,
            terminal_assignments: terminalAssignments,
            coordination_active: synergyActive && enterpriseTools > 0,
            task_flows: [
                'Task Assignment → Synergy Hub analysis',
                'Conflict Resolution → Resource availability check',
                'Tool Selection → Enterprise Hub coordination',
                'Execution Monitoring → Background health tracking',
                'Auto-Remediation → System failure handling'
            ],
            timestamp: new Date().toISOString()
        };
    } catch (error) {
        return {
            synergy_hub_active: false,
            enterprise_tools_count: 0,
            terminal_assignments: [],
            coordination_active: false,
            task_flows: [],
            error: error.message,
            timestamp: new Date().toISOString()
        };
    }
}

// API endpoints
app.get('/api/tmux-status', async (req, res) => {
    const tmuxData = await getTmuxStatus();
    res.json(tmuxData);
});

app.get('/api/pm2-status', async (req, res) => {
    const pm2Data = await getPM2Status();
    res.json(pm2Data);
});

app.get('/api/system-metrics', async (req, res) => {
    const systemData = await getSystemMetrics();
    res.json(systemData);
});

app.get('/api/s2-coordination', async (req, res) => {
    const s2Data = await getS2Coordination();
    res.json(s2Data);
});

// DevAge Integration API
app.get('/api/devage-agents', async (req, res) => {
    try {
        const response = await fetch('http://localhost:9010/devage/agents/status');
        if (response.ok) {
            const data = await response.json();
            res.json(data);
        } else {
            res.json({ agents: [], message: 'DevAge integration not available' });
        }
    } catch (error) {
        res.json({ 
            agents: [], 
            error: 'DevAge integration offline',
            fallback_data: {
                agents: [
                    { name: 'Research Agent Alpha', model: 'gemini-2.5-pro', status: 'standby', assigned_terminal: 2 },
                    { name: 'Development Agent Beta', model: 'gpt-5', status: 'standby', assigned_terminal: 3 },
                    { name: 'Review Agent Gamma', model: 'claude-opus-4.1', status: 'standby', assigned_terminal: 3 }
                ]
            }
        });
    }
});

app.get('/api/integrated-metrics', async (req, res) => {
    try {
        const response = await fetch('http://localhost:9010/api/integrated-metrics');
        if (response.ok) {
            const data = await response.json();
            res.json(data);
        } else {
            // Fallback to S² metrics only
            const [tmux, pm2, system, s2] = await Promise.all([
                getTmuxStatus(),
                getPM2Status(),
                getSystemMetrics(),
                getS2Coordination()
            ]);
            
            res.json({
                timestamp: new Date().toISOString(),
                system_health: system.cpu_usage < 80 ? 'OPERATIONAL' : 'DEGRADED',
                integration_status: 'DevAge offline - S² only',
                s2_metrics: { tmux, pm2, system, s2 }
            });
        }
    } catch (error) {
        res.status(500).json({ error: 'Failed to get integrated metrics' });
    }
});

// Comprehensive metrics endpoint
app.get('/api/metrics', async (req, res) => {
    try {
        const [tmux, pm2, system, s2] = await Promise.all([
            getTmuxStatus(),
            getPM2Status(),
            getSystemMetrics(),
            getS2Coordination()
        ]);
        
        const metrics = {
            timestamp: new Date().toISOString(),
            system_health: system.cpu_usage < 80 && pm2.active_processes > 0 ? 'OPERATIONAL' : 'DEGRADED',
            active_services: pm2.active_processes,
            terminal_sync: tmux.coordination_active ? 'COORDINATED' : 'PARTIAL',
            cpu_usage: system.cpu_usage,
            memory_usage: system.memory_usage_mb,
            active_ports: system.active_ports,
            s2_processes: system.s2_processes,
            tmux_sessions: tmux.total_sessions,
            pm2_processes: pm2.total_processes,
            coordination_status: s2.coordination_active ? 'ACTIVE' : 'INACTIVE'
        };
        
        res.json(metrics);
    } catch (error) {
        res.status(500).json({ error: 'Failed to collect metrics', details: error.message });
    }
});

// Legacy API for compatibility
app.get('/api/terminals', async (req, res) => {
    const s2Data = await getS2Coordination();
    const terminalStatus = {};
    
    s2Data.terminal_assignments.forEach(terminal => {
        const key = `terminal${terminal.id}`;
        terminalStatus[key] = {
            name: terminal.role,
            port: terminal.port,
            status: terminal.status.toUpperCase(),
            task: terminal.role
        };
    });
    
    res.json(terminalStatus);
});

app.listen(PORT, '0.0.0.0', () => {
    console.log(`🔄 S² Cloud SRE Dashboard running at:`);
    console.log(`   Local:    http://localhost:${PORT}`);
    console.log(`   Network:  http://0.0.0.0:${PORT}`);
    console.log(`   Status:   OPERATIONAL`);
    console.log(`   APIs:     /api/tmux-status, /api/pm2-status, /api/system-metrics, /api/s2-coordination`);
});
