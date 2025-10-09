#!/usr/bin/env node
/**
 * Broadcast Agent Registry to WebSocket Dashboard
 * Reads agent_registry_live.json and broadcasts to ws://localhost:9000
 */

const fs = require('fs');
const WebSocket = require('ws');

const AGENT_REGISTRY_PATH = process.argv[2] || `${process.env.HOME}/DevAge/s23g/agent_registry_live.json`;
const DASHBOARD_WS_URL = 'ws://localhost:9000';

function log(message) {
    const timestamp = new Date().toISOString();
    console.log(`[${timestamp}] [BROADCAST] ${message}`);
}

function broadcastAgentRegistry() {
    // Read agent registry
    if (!fs.existsSync(AGENT_REGISTRY_PATH)) {
        log(`❌ Agent registry not found: ${AGENT_REGISTRY_PATH}`);
        return;
    }

    const registryData = JSON.parse(fs.readFileSync(AGENT_REGISTRY_PATH, 'utf8'));

    // Connect to dashboard WebSocket
    const ws = new WebSocket(DASHBOARD_WS_URL);

    ws.on('open', () => {
        log('✅ Connected to dashboard WebSocket');

        // Broadcast agent registry
        const message = {
            type: 'agent_registry_update',
            timestamp: new Date().toISOString(),
            data: registryData
        };

        ws.send(JSON.stringify(message));
        log(`📡 Broadcast complete: ${registryData.total_active} agents`);

        // Close connection after broadcast
        ws.close();
    });

    ws.on('error', (error) => {
        log(`❌ WebSocket error: ${error.message}`);
    });

    ws.on('close', () => {
        log('🔌 WebSocket connection closed');
    });
}

// Execute broadcast
broadcastAgentRegistry();
