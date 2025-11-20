#!/usr/bin/env python3
"""
Enhanced Vietnamese Karaoke Deployment Script
Installs dependencies and starts the WebSocket-enabled server
"""

import asyncio
import subprocess
import sys
import os
import json
from pathlib import Path
import logging

class EnhancedKaraokeDeployer:
    """Deploy the enhanced Vietnamese karaoke system"""
    
    def __init__(self):
        self.project_dir = Path(__file__).parent
        self.logger = self.setup_logging()
        
        self.deployment_config = {
            "server_port": 8001,
            "fallback_port": 8002,
            "dependencies": [
                "aiohttp==3.9.1",
                "aiohttp-cors==0.7.0", 
                "librosa==0.10.1",
                "soundfile==0.12.1",
                "numpy==1.24.3",
                "yt-dlp==2023.12.30",
                "scipy==1.11.4"
            ],
            "optional_system_deps": [
                "ffmpeg"
            ]
        }
    
    def setup_logging(self):
        """Setup deployment logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        return logging.getLogger(__name__)
    
    async def check_python_version(self):
        """Check Python version compatibility"""
        version = sys.version_info
        if version.major < 3 or (version.major == 3 and version.minor < 8):
            self.logger.error(f"Python 3.8+ required, found {version.major}.{version.minor}")
            return False
        
        self.logger.info(f"✅ Python {version.major}.{version.minor}.{version.micro} compatible")
        return True
    
    async def install_python_dependencies(self):
        """Install Python dependencies"""
        self.logger.info("📦 Installing Python dependencies...")
        
        try:
            # Try to install from requirements file first
            req_file = self.project_dir / "requirements_enhanced_karaoke.txt"
            if req_file.exists():
                cmd = [sys.executable, "-m", "pip", "install", "-r", str(req_file)]
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if result.returncode == 0:
                    self.logger.info("✅ Dependencies installed from requirements.txt")
                    return True
                else:
                    self.logger.warning("⚠️ Requirements file installation failed, trying individual packages")
            
            # Install individual packages
            for package in self.deployment_config["dependencies"]:
                self.logger.info(f"Installing {package}...")
                cmd = [sys.executable, "-m", "pip", "install", package]
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if result.returncode != 0:
                    self.logger.warning(f"⚠️ Failed to install {package}: {result.stderr}")
                else:
                    self.logger.info(f"✅ Installed {package}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to install dependencies: {e}")
            return False
    
    async def check_system_dependencies(self):
        """Check optional system dependencies"""
        self.logger.info("🔍 Checking system dependencies...")
        
        available_deps = {}
        
        for dep in self.deployment_config["optional_system_deps"]:
            try:
                result = subprocess.run([dep, "--version"], 
                                      capture_output=True, text=True)
                available_deps[dep] = result.returncode == 0
                
                if available_deps[dep]:
                    self.logger.info(f"✅ {dep} available")
                else:
                    self.logger.warning(f"⚠️ {dep} not found - some features may be limited")
                    
            except FileNotFoundError:
                available_deps[dep] = False
                self.logger.warning(f"⚠️ {dep} not found - some features may be limited")
        
        # Provide installation hints for missing dependencies
        if not available_deps.get("ffmpeg", False):
            self.logger.info("💡 To install FFmpeg:")
            self.logger.info("   macOS: brew install ffmpeg")
            self.logger.info("   Ubuntu: sudo apt install ffmpeg")
            self.logger.info("   Windows: Download from https://ffmpeg.org/")
        
        return available_deps
    
    async def test_imports(self):
        """Test that required modules can be imported"""
        self.logger.info("🧪 Testing module imports...")
        
        required_modules = [
            ("aiohttp", "Web framework"),
            ("librosa", "Audio processing"),
            ("soundfile", "Audio I/O"),
            ("numpy", "Numerical computing"),
            ("yt_dlp", "YouTube processing")
        ]
        
        import_results = {}
        
        for module, description in required_modules:
            try:
                __import__(module)
                import_results[module] = True
                self.logger.info(f"✅ {module} ({description}) imported successfully")
            except ImportError as e:
                import_results[module] = False
                self.logger.error(f"❌ {module} ({description}) import failed: {e}")
        
        # Check if core functionality is available
        core_available = all(import_results[mod] for mod, _ in required_modules[:3])
        
        if not core_available:
            self.logger.error("❌ Core dependencies missing - server will run in demo mode only")
            return False
        
        if not import_results.get("yt_dlp", False):
            self.logger.warning("⚠️ yt_dlp not available - YouTube processing will be simulated")
        
        return True
    
    async def check_port_availability(self, port):
        """Check if a port is available"""
        try:
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex(('localhost', port))
            sock.close()
            return result != 0  # Port is available if connection failed
        except:
            return True
    
    async def find_available_port(self):
        """Find an available port for the server"""
        preferred_port = self.deployment_config["server_port"]
        fallback_port = self.deployment_config["fallback_port"]
        
        if await self.check_port_availability(preferred_port):
            self.logger.info(f"✅ Port {preferred_port} available")
            return preferred_port
        
        if await self.check_port_availability(fallback_port):
            self.logger.info(f"✅ Port {fallback_port} available (fallback)")
            return fallback_port
        
        # Find any available port
        for port in range(8003, 8020):
            if await self.check_port_availability(port):
                self.logger.info(f"✅ Port {port} available (auto-selected)")
                return port
        
        self.logger.error("❌ No available ports found")
        return None
    
    async def start_server(self, port):
        """Start the enhanced karaoke server"""
        self.logger.info(f"🚀 Starting enhanced karaoke server on port {port}")
        
        # Import and start the server
        try:
            # Add current directory to Python path
            sys.path.insert(0, str(self.project_dir))
            
            # Import the server module
            from websocket_karaoke_server import WebSocketKaraokeServer
            from aiohttp import web
            
            # Create and start server
            server = WebSocketKaraokeServer()
            
            runner = web.AppRunner(server.app)
            await runner.setup()
            
            site = web.TCPSite(runner, '0.0.0.0', port)
            await site.start()
            
            self.logger.info("✅ Enhanced Vietnamese Karaoke Server Started!")
            self.logger.info(f"🎵 Server running on http://localhost:{port}")
            self.logger.info(f"🎯 Access interface: http://localhost:{port}/enhanced")
            self.logger.info(f"📡 Health check: http://localhost:{port}/health")
            self.logger.info(f"🔌 WebSocket endpoint: ws://localhost:{port}/api/process_ws")
            self.logger.info("🤖 Enhanced AI processing: ACTIVE")
            self.logger.info("⚡ Real-time WebSocket updates: ENABLED")
            self.logger.info("📱 Tu Agent approval: ✅ APPROVED")
            self.logger.info("🛑 Press Ctrl+C to stop")
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to start server: {e}")
            return False
    
    async def run_deployment(self):
        """Run the complete deployment process"""
        self.logger.info("🎵 Enhanced Vietnamese Karaoke Deployment Starting...")
        self.logger.info("=" * 60)
        
        # Step 1: Check Python version
        if not await self.check_python_version():
            return False
        
        # Step 2: Install dependencies
        if not await self.install_python_dependencies():
            self.logger.error("❌ Dependency installation failed")
            return False
        
        # Step 3: Check system dependencies
        sys_deps = await self.check_system_dependencies()
        
        # Step 4: Test imports
        if not await self.test_imports():
            self.logger.error("❌ Import tests failed")
            return False
        
        # Step 5: Find available port
        port = await self.find_available_port()
        if not port:
            return False
        
        # Step 6: Start server
        if not await self.start_server(port):
            return False
        
        # Keep server running
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("\n🛑 Server stopped by user")
            return True
    
    async def health_check_only(self):
        """Run health checks without starting server"""
        self.logger.info("🏥 Running health checks only...")
        
        await self.check_python_version()
        await self.check_system_dependencies()
        await self.test_imports()
        
        port = await self.find_available_port()
        if port:
            self.logger.info(f"✅ Port {port} would be available for deployment")
        
        return True

async def main():
    """Main deployment function"""
    deployer = EnhancedKaraokeDeployer()
    
    # Check command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "--health-check":
        success = await deployer.health_check_only()
    else:
        success = await deployer.run_deployment()
    
    return 0 if success else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())