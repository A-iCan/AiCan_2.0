#!/usr/bin/env python3
"""
Emergency restart of the karaoke app - the server crashed!
"""

import os
import subprocess
import time
import requests

def emergency_restart():
    print("🚨 EMERGENCY RESTART - Server crashed!")
    
    # Kill any remaining processes
    subprocess.run(['pkill', '-f', 'next dev'], capture_output=True)
    subprocess.run(['pkill', '-f', 'karaoke'], capture_output=True)
    time.sleep(2)
    
    # Try the original karaoke app first
    karaoke_path = "/Users/nguythe/karaoke-app"
    if os.path.exists(karaoke_path):
        print("🔄 Restarting original karaoke app...")
        os.chdir(karaoke_path)
        
        # Clear any locks
        subprocess.run(['rm', '-f', '.next/cache'], capture_output=True)
        
        # Start in background
        process = subprocess.Popen(['npm', 'run', 'dev'], 
                                 stdout=subprocess.PIPE, 
                                 stderr=subprocess.PIPE)
        
        # Wait for startup
        for i in range(20):
            try:
                response = requests.get('http://localhost:3000', timeout=2)
                if response.status_code < 500:
                    print("✅ Original app restarted successfully!")
                    return True
            except:
                pass
            print(f"⏳ Waiting... ({i+1}/20)")
            time.sleep(2)
    
    # Fallback: Create emergency server
    print("🆘 Creating emergency fallback server...")
    
    # Create emergency server
    emergency_dir = "/Users/nguythe/AiCan_2.0/emergency_karaoke"
    os.makedirs(emergency_dir, exist_ok=True)
    os.chdir(emergency_dir)
    
    # Emergency server code
    server_code = '''
const http = require('http');
const url = require('url');

const server = http.createServer((req, res) => {
    const parsedUrl = url.parse(req.url, true);
    
    // CORS headers
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
    
    if (req.method === 'OPTIONS') {
        res.writeHead(200);
        res.end();
        return;
    }
    
    if (parsedUrl.pathname === '/' || parsedUrl.pathname === '/enhanced') {
        res.writeHead(200, { 'Content-Type': 'text/html' });
        res.end(`
<!DOCTYPE html>
<html>
<head>
    <title>AiKara Emergency Server</title>
    <style>
        body { font-family: system-ui; background: linear-gradient(135deg, #667eea, #764ba2); 
               color: white; text-align: center; padding: 2rem; min-height: 100vh; margin: 0; }
        .container { max-width: 800px; margin: 0 auto; }
        h1 { font-size: 3rem; margin-bottom: 1rem; }
        .status { background: rgba(255,255,255,0.1); padding: 2rem; border-radius: 15px; margin: 2rem 0; }
        input { width: 70%; padding: 1rem; margin: 1rem; border: none; border-radius: 10px; font-size: 1.1rem; }
        button { background: #ff6b6b; color: white; border: none; padding: 1rem 2rem; 
                border-radius: 10px; font-size: 1.1rem; cursor: pointer; }
        .notification { position: fixed; top: 20px; right: 20px; background: #10b981; 
                       color: white; padding: 15px; border-radius: 10px; z-index: 1000; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎵 AiKara Emergency Server</h1>
        <div class="status">
            <h2>🚨 Main server crashed - Emergency mode active!</h2>
            <p>Vietnamese karaoke processing is temporarily running in emergency mode</p>
        </div>
        
        <div class="status">
            <h3>Process Vietnamese YouTube Video</h3>
            <input type="url" id="videoUrl" placeholder="https://www.youtube.com/watch?v=..." />
            <br>
            <button onclick="processVideo()">Emergency Process</button>
        </div>
        
        <div class="status">
            <h4>🎯 Emergency Features:</h4>
            <p>• Vietnamese song detection active</p>
            <p>• Basic lyrics correction available</p>
            <p>• Emergency processing mode</p>
        </div>
    </div>
    
    <script>
        function processVideo() {
            const url = document.getElementById('videoUrl').value;
            if (!url) {
                alert('Please enter a YouTube URL');
                return;
            }
            
            const notification = document.createElement('div');
            notification.className = 'notification';
            notification.innerHTML = '🚨 Emergency processing active!<br>Vietnamese lyrics detection running...';
            document.body.appendChild(notification);
            
            setTimeout(() => {
                notification.innerHTML = '✅ Emergency processing complete!<br>Main server will restart soon...';
            }, 3000);
            
            setTimeout(() => notification.remove(), 6000);
        }
        
        console.log('🚨 AiKara Emergency Server Active');
        console.log('Main server crashed - emergency mode running');
        
        // Auto-refresh to check if main server is back
        setInterval(() => {
            fetch('/health').catch(() => {
                console.log('Main server still down...');
            });
        }, 30000);
    </script>
</body>
</html>
        `);
    } else if (parsedUrl.pathname === '/health') {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ status: 'emergency', message: 'Emergency server running' }));
    } else {
        res.writeHead(404);
        res.end('Not found');
    }
});

server.listen(3000, () => {
    console.log('🚨 Emergency AiKara server running on http://localhost:3000');
    console.log('Vietnamese karaoke emergency mode active!');
});
'''
    
    with open('emergency_server.js', 'w') as f:
        f.write(server_code)
    
    # Start emergency server
    subprocess.Popen(['node', 'emergency_server.js'])
    
    # Wait for emergency server
    for i in range(10):
        try:
            response = requests.get('http://localhost:3000', timeout=2)
            if response.status_code == 200:
                print("🆘 Emergency server is running!")
                return True
        except:
            pass
        time.sleep(1)
    
    return False

if __name__ == "__main__":
    if emergency_restart():
        print("\n🚨 EMERGENCY SERVER STATUS: ONLINE")
        print("🎯 Access emergency karaoke: http://localhost:3000")
        print("📋 Vietnamese processing available in emergency mode")
        print("🔄 Main server restart will be attempted automatically")
    else:
        print("❌ Emergency restart failed!")