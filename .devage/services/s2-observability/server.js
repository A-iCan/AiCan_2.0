const express = require('express');
const { exec } = require('child_process');
const app = express();
const PORT = process.env.PORT || 9005; // Non-conflicting port
const START_TIME = Date.now();

// Enterprise SRE endpoints
app.get('/live', (req, res) => res.status(200).json({ 
    status: 'live',
    timestamp: new Date().toISOString()
}));

app.get('/ready', (req, res) => res.status(200).json({ 
    status: 'ready',
    uptime_ms: Date.now() - START_TIME
}));

app.get('/metrics', (req, res) => {
    exec('ps aux | grep -E "(tmux|aican|s2)" | grep -v grep | wc -l', (err, stdout) => {
        res.status(200).json({
            uptime_ms: Date.now() - START_TIME,
            active_processes: parseInt(stdout.trim()),
            architecture: 'hybrid-enterprise',
            lanes: ['Tu', 'DevAge', 'DevMon', 'DevApp', 'DevOps']
        });
    });
});

app.get('/health', (req, res) => {
    // Check tmux sessions
    exec('tmux list-sessions 2>/dev/null | grep "s2-" | wc -l', (err, stdout) => {
        const tmux_sessions = parseInt(stdout.trim()) || 0;
        res.status(200).json({
            status: tmux_sessions >= 3 ? 'healthy' : 'degraded',
            tmux_backend_sessions: tmux_sessions,
            expected_sessions: 5
        });
    });
});

app.listen(PORT, () => {
    console.log(`✅ [S²-Observability] Enterprise hub listening on port ${PORT}`);
    console.log(`📊 SRE endpoints: /live, /ready, /metrics, /health`);
});
