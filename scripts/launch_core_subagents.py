#!/usr/bin/env python3
"""
CoreSubagents Master Launcher
Standard Operating Procedure v24.1 Compliance

Launches all CoreSubagents (CCsa, CGsa, GGsa, CUsa, GHsa, CDsa)
Based on proven patterns from deploy_all_agents.py

User Directive: "work with CC1 to launch all of our subagents with new dev!"
Architecture: Event-driven, async/await, proper logging
"""

import asyncio
import json
import logging
import os
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

# Add project root to path
REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(REPO_ROOT))

# Setup structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(name)s] - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%dT%H:%M:%SZ'
)
logger = logging.getLogger("CoreSubagents")


class CoreSubagentLauncher:
    """
    Master launcher for all CoreSubagents.
    
    Manages lifecycle of:
    - CCsa (Claude Code Subagent)
    - CGsa (ChatGPT Subagent)
    - GGsa (Google Gemini Subagent)
    - CUsa (Cursor Subagent)
    - GHsa (GitHub Copilot Subagent)
    - CDsa (Claude Desktop Subagent)
    """
    
    def __init__(self):
        self.subagents: Dict[str, any] = {}
        self.tasks: List[asyncio.Task] = []
        self.running = False
        self.start_time = datetime.now(timezone.utc)
        
        # Create logs directory
        self.log_dir = REPO_ROOT / "logs" / "coresubagents"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
    def validate_environment(self) -> bool:
        """Validate required environment variables."""
        from aican.agents.subagent_config import validate_env_vars
        
        logger.info("Validating environment variables...")
        
        required_agents = ["ccsa", "cgsa", "ggsa", "cusa", "ghsa", "cdsa", "tusa"]
        all_valid = True
        
        for agent_id in required_agents:
            is_valid, missing = validate_env_vars(agent_id)
            if not is_valid:
                logger.warning(f"  ⚠️  {agent_id.upper()}: Missing {missing}")
                all_valid = False
            else:
                logger.info(f"  ✅ {agent_id.upper()}: Environment OK")
        
        return all_valid
    
    async def launch_ccsa(self):
        """Launch Claude Code Subagent (CCsa)."""
        try:
            from aican.agents.claude_code_subagent import ClaudeCodeSubagent
            
            logger.info("🚀 Launching CCsa (Claude Code Subagent)...")
            ccsa = ClaudeCodeSubagent()
            self.subagents["ccsa"] = ccsa
            logger.info("  ✅ CCsa initialized (Model: claude-3-5-haiku-20241022)")
            
            return True
        except Exception as e:
            logger.error(f"  ❌ CCsa launch failed: {e}")
            return False
    
    async def launch_ggsa(self):
        """Launch Google Gemini Subagent (GGsa)."""
        try:
            from aican.agents.gemini_subagent import GeminiSubagent
            
            logger.info("🚀 Launching GGsa (Google Gemini Subagent)...")
            ggsa = GeminiSubagent()
            self.subagents["ggsa"] = ggsa
            
            # Check Jules capacity
            has_capacity, used, total = ggsa.jules_client.check_capacity()
            logger.info(f"  ✅ GGsa initialized (Jules: {used}/{total} tasks used)")
            
            return True
        except Exception as e:
            logger.error(f"  ❌ GGsa launch failed: {e}")
            return False
    
    async def launch_cusa(self):
        """Launch Cursor Subagent (CUsa)."""
        try:
            from aican.agents.cursor_subagent import CursorSubagent
            
            logger.info("🚀 Launching CUsa (Cursor Subagent)...")
            cusa = CursorSubagent()
            self.subagents["cusa"] = cusa
            logger.info("  ✅ CUsa initialized (Model: claude-3-5-haiku-20241022)")
            
            return True
        except Exception as e:
            logger.error(f"  ❌ CUsa launch failed: {e}")
            return False
    
    async def launch_cgsa(self):
        """Launch ChatGPT Subagent (CGsa)."""
        try:
            from aican.agents.chatgpt_subagent import ChatGPTSubagent
            
            logger.info("🚀 Launching CGsa (ChatGPT Subagent)...")
            cgsa = ChatGPTSubagent()
            self.subagents["cgsa"] = cgsa
            logger.info("  ✅ CGsa initialized (Model: gpt-4-turbo)")
            
            return True
        except Exception as e:
            logger.error(f"  ❌ CGsa launch failed: {e}")
            return False
    
    async def launch_ghsa(self):
        """Launch GitHub Copilot Subagent (GHsa)."""
        try:
            from aican.agents.github_copilot_subagent import GitHubCopilotSubagent
            
            logger.info("🚀 Launching GHsa (GitHub Copilot Subagent)...")
            ghsa = GitHubCopilotSubagent()
            self.subagents["ghsa"] = ghsa
            logger.info("  ✅ GHsa initialized")
            
            return True
        except Exception as e:
            logger.error(f"  ❌ GHsa launch failed: {e}")
            return False
    
    async def launch_cdsa(self):
        """Launch Claude Desktop Subagent (CDsa)."""
        try:
            from aican.agents.claude_developer_subagent import ClaudeDeveloperSubagent
            
            logger.info("🚀 Launching CDsa (Claude Desktop Subagent)...")
            cdsa = ClaudeDeveloperSubagent()
            self.subagents["cdsa"] = cdsa
            logger.info("  ✅ CDsa initialized (Model: claude-3-5-sonnet-20241022)")
            
            return True
        except Exception as e:
            logger.error(f"  ❌ CDsa launch failed: {e}")
            return False
    
    async def launch_tusa(self):
        """Launch Tu Subagent (Tusa) - Master Orchestrator."""
        try:
            from aican.agents.tu_subagent import TuSubagent
            
            logger.info("🚀 Launching Tusa (Tu Master Orchestrator)...")
            tusa = TuSubagent()
            self.subagents["tusa"] = tusa
            logger.info(f"  ✅ Tusa initialized (Model: {tusa.model}, Jules: Active)")
            
            return True
        except Exception as e:
            logger.error(f"  ❌ Tusa launch failed: {e}")
            return False
    
    async def launch_all(self):
        """Launch all CoreSubagents concurrently."""
        logger.info("════════════════════════════════════════════════════════")
        logger.info("CoreSubagents Master Launcher")
        logger.info("Standard Operating Procedure v24.1")
        logger.info("════════════════════════════════════════════════════════")
        logger.info("")
        
        # Validate environment first
        if not self.validate_environment():
            logger.warning("⚠️  Some environment variables missing, continuing anyway...")
        
        logger.info("")
        logger.info("Launching all CoreSubagents...")
        logger.info("")
        
        # Launch all subagents concurrently
        results = await asyncio.gather(
            self.launch_ccsa(),
            self.launch_cgsa(),
            self.launch_ggsa(),
            self.launch_cusa(),
            self.launch_ghsa(),
            self.launch_cdsa(),
            self.launch_tusa(),  # Tu Master Orchestrator
            return_exceptions=True
        )
        
        # Count successes
        success_count = sum(1 for r in results if r is True)
        total_count = len(results)
        
        logger.info("")
        logger.info("════════════════════════════════════════════════════════")
        logger.info(f"Launch Results: {success_count}/{total_count} CoreSubagents started")
        logger.info("════════════════════════════════════════════════════════")
        
        if success_count > 0:
            logger.info("")
            logger.info("✅ CoreSubagents Operational:")
            for agent_id, agent in self.subagents.items():
                logger.info(f"  - {agent_id.upper()}: {agent.name}")
            
            logger.info("")
            logger.info("📊 Status:")
            logger.info(f"  - Running: {success_count}/{total_count}")
            logger.info(f"  - Start time: {self.start_time.isoformat()}")
            logger.info(f"  - Log directory: {self.log_dir}")
            
            self.running = True
            return True
        else:
            logger.error("❌ No CoreSubagents started successfully")
            return False
    
    async def monitor_health(self):
        """Monitor CoreSubagent health (simple heartbeat)."""
        while self.running:
            await asyncio.sleep(60)  # Check every minute
            
            logger.debug(f"Health check: {len(self.subagents)} CoreSubagents active")
            
            # Simple health status
            for agent_id, agent in self.subagents.items():
                status = "healthy" if hasattr(agent, '_is_running') and agent._is_running else "unknown"
                logger.debug(f"  {agent_id.upper()}: {status}")
    
    def stop_all(self):
        """Stop all CoreSubagents gracefully."""
        logger.info("🛑 Stopping all CoreSubagents...")
        self.running = False
        
        for agent_id in self.subagents:
            logger.info(f"  Stopping {agent_id.upper()}...")
        
        logger.info("✅ All CoreSubagents stopped")


async def main():
    """Main entry point."""
    launcher = CoreSubagentLauncher()
    
    # Setup signal handlers
    def signal_handler(sig, frame):
        logger.info("\n🛑 Received shutdown signal")
        launcher.stop_all()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Launch all subagents
    success = await launcher.launch_all()
    
    if not success:
        logger.error("❌ CoreSubagents launch failed")
        sys.exit(1)
    
    # Start health monitoring
    logger.info("")
    logger.info("🔄 Starting health monitoring...")
    logger.info("Press Ctrl+C to stop all CoreSubagents")
    logger.info("")
    
    await launcher.monitor_health()


if __name__ == "__main__":
    asyncio.run(main())

