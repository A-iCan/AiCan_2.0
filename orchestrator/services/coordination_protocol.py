#!/usr/bin/env python3
"""
Coordination Pattern Protocol (CPP) Enforcement

MANDATE (SOP v13):
- No abbreviations in coordination messages
- All autonomous work MUST be registered on Issue #216
- Correlation IDs required for all coordinated work
- Zero-Fake policy: Never fabricate metrics

EVIDENCE-BASED:
- Built on Phase One Validation (Run 19090334903)
- Gemini API verified working in GitHub Actions
- Distributed quota store with compare-and-swap

This module enforces the Coordination Pattern Protocol to prevent siloed agent work.
"""

import os
import json
import hashlib
from datetime import datetime, timezone
from typing import Dict, List, Optional
from pathlib import Path

try:
    from orchestrator.services.github_client import GitHubClient
    _HAS_GITHUB_CLIENT = True
except ImportError:
    _HAS_GITHUB_CLIENT = False


class CoordinationProtocolEnforcer:
    """
    Enforces Coordination Pattern Protocol (CPP) compliance.
    
    Prevents siloed agent work by requiring all tasks to be registered
    on the coordination bus (Issue #216).
    """
    
    def __init__(self, gh_client: Optional['GitHubClient'] = None):
        """
        Initialize CPP enforcer.
        
        Args:
            gh_client: GitHub client for posting to coordination bus
        """
        self.gh_client = gh_client
        self.owner = os.environ.get("GITHUB_REPO_OWNER", "teano-uTTu-9788")
        self.repo = os.environ.get("GITHUB_REPO_NAME", "AiCan_2.0")
        self.coordination_issue = os.environ.get("COORDINATION_ISSUE", "216")
        
        # Local message bus for telemetry
        # Use temp directory if /Users/nguythe is not accessible
        default_bus_path = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
        if not default_bus_path.parent.exists() and not os.access("/Users", os.W_OK):
            # Fallback to temp directory
            default_bus_path = Path("/tmp/aican/bus/message_bus.jsonl")
        self.bus_path = default_bus_path
        
        # SOP v13 compliance rules
        self.banned_abbreviations = [
            "CG", "CU", "SOP", "CPP", "GH", "CC",  # Agent/protocol abbreviations
            "LGTM", "WIP", "ASAP"  # Common abbreviations to avoid
        ]
    
    def generate_correlation_id(self, task_type: str, agent: str) -> str:
        """
        Generate unique correlation ID for coordinated work.
        
        Format: {agent}-{task_type}-{timestamp}-{hash}
        
        Args:
            task_type: Type of task being coordinated
            agent: Agent identifier (full name, no abbreviations)
            
        Returns:
            Correlation ID string
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        hash_input = f"{agent}{task_type}{timestamp}".encode()
        hash_short = hashlib.md5(hash_input).hexdigest()[:8]
        
        return f"{agent}-{task_type}-{timestamp}-{hash_short}"
    
    def validate_message_compliance(self, message: str) -> Dict:
        """
        Validate message for SOP v13 compliance.
        
        Checks:
        - No banned abbreviations
        - Contains correlation_id
        - Properly formatted JSON block (if structured)
        
        Returns:
            {
                "compliant": bool,
                "violations": List[str],
                "warnings": List[str]
            }
        """
        violations = []
        warnings = []
        
        # Check for banned abbreviations
        for abbrev in self.banned_abbreviations:
            # Look for abbreviation as standalone word
            if f" {abbrev} " in message or f" {abbrev}," in message or f" {abbrev}." in message:
                violations.append(f"Banned abbreviation detected: {abbrev}")
        
        # Check for correlation_id
        if "correlation_id" not in message and "correlation-id" not in message:
            warnings.append("No correlation_id found in message")
        
        # Check for proper agent names (not abbreviated)
        if any(abbrev in message for abbrev in ["CG:", "CU:", "GH:", "CC:"]):
            violations.append("Agent abbreviations detected (use full names: ChatGPT, Cursor, GitHub Copilot, Claude Code)")
        
        return {
            "compliant": len(violations) == 0,
            "violations": violations,
            "warnings": warnings
        }
    
    def create_coordination_message(
        self,
        from_agent: str,
        to_agents: List[str],
        message_type: str,
        correlation_id: str,
        body: Dict
    ) -> str:
        """
        Create a properly formatted coordination message.
        
        Args:
            from_agent: Full agent name (no abbreviations)
            to_agents: List of target agent names
            message_type: COORDINATION, STATUS, RESULT, etc.
            correlation_id: Unique correlation ID
            body: Message body dict
            
        Returns:
            Formatted markdown message with JSON block
        """
        timestamp = datetime.now(timezone.utc).isoformat()
        
        message = {
            "timestamp": timestamp,
            "from": from_agent,
            "to": to_agents,
            "type": message_type,
            "correlation_id": correlation_id,
            "body": body
        }
        
        # Create markdown-formatted message
        markdown = f"""## 🔄 Coordination Pattern Protocol Message

```json
{json.dumps(message, indent=2)}
```

**Compliance:** ✅ SOP v13 (No abbreviations)
**Evidence URL:** https://github.com/{self.owner}/{self.repo}/issues/{self.coordination_issue}
"""
        
        return markdown
    
    def post_to_coordination_bus(self, message: str, correlation_id: str) -> bool:
        """
        Post message to coordination bus (Issue #216).
        
        Args:
            message: Formatted coordination message
            correlation_id: Correlation ID for tracking
            
        Returns:
            True if posted successfully, False otherwise
        """
        if not self.gh_client:
            print("⚠️ No GitHub client available, cannot post to coordination bus")
            return False
        
        # Validate compliance before posting
        validation = self.validate_message_compliance(message)
        if not validation["compliant"]:
            raise ValueError(f"Message violates SOP v13: {validation['violations']}")
        
        try:
            # Post comment to coordination issue
            url = f"https://api.github.com/repos/{self.owner}/{self.repo}/issues/{self.coordination_issue}/comments"
            
            response = self.gh_client.session.post(url, json={"body": message})
            response.raise_for_status()
            
            # Log to local bus for telemetry
            self._log_to_local_bus({
                "type": "coordination_posted",
                "correlation_id": correlation_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "issue": self.coordination_issue
            })
            
            return True
            
        except Exception as e:
            print(f"❌ Failed to post to coordination bus: {e}")
            return False
    
    def register_task(
        self,
        task_type: str,
        description: str,
        agent: str,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Register a new task on the coordination bus.
        
        This MUST be called before any agent begins autonomous work
        to prevent siloed execution.
        
        Args:
            task_type: Type of task (code, research, review, etc.)
            description: Human-readable task description
            agent: Full agent name (no abbreviations)
            metadata: Additional task metadata
            
        Returns:
            correlation_id for the registered task
        """
        # Generate correlation ID
        correlation_id = self.generate_correlation_id(task_type, agent)
        
        # Create coordination message
        body = {
            "action": "REGISTER_TASK",
            "task_type": task_type,
            "description": description,
            "agent": agent,
            "status": "INITIATED",
            "metadata": metadata or {}
        }
        
        message = self.create_coordination_message(
            from_agent=agent,
            to_agents=["Coordination Pattern Protocol", "All Agents"],
            message_type="COORDINATION",
            correlation_id=correlation_id,
            body=body
        )
        
        # Post to coordination bus
        if self.gh_client:
            self.post_to_coordination_bus(message, correlation_id)
        else:
            # Fallback: log locally
            print(f"⚠️ Task registered locally only (no GitHub client): {correlation_id}")
            self._log_to_local_bus({
                "type": "task_registered",
                "correlation_id": correlation_id,
                "task_type": task_type,
                "agent": agent,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        
        return correlation_id
    
    def post_status(
        self,
        correlation_id: str,
        status: str,
        agent: str,
        details: Optional[Dict] = None
    ) -> bool:
        """
        Post status update for a coordinated task.
        
        Args:
            correlation_id: Correlation ID of the task
            status: Status (IN_PROGRESS, COMPLETED, FAILED, etc.)
            agent: Agent posting the status
            details: Additional status details
            
        Returns:
            True if posted successfully
        """
        body = {
            "status": status,
            "agent": agent,
            "details": details or {}
        }
        
        message = self.create_coordination_message(
            from_agent=agent,
            to_agents=["Coordination Pattern Protocol"],
            message_type="STATUS",
            correlation_id=correlation_id,
            body=body
        )
        
        if self.gh_client:
            return self.post_to_coordination_bus(message, correlation_id)
        else:
            self._log_to_local_bus({
                "type": "status_update",
                "correlation_id": correlation_id,
                "status": status,
                "agent": agent,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            return True
    
    def _log_to_local_bus(self, event: Dict):
        """Log event to local message bus for telemetry"""
        try:
            self.bus_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.bus_path, "a") as f:
                f.write(json.dumps(event) + "\n")
        except Exception as e:
            print(f"Warning: Failed to log to local bus: {e}")


# Example usage
if __name__ == "__main__":
    enforcer = CoordinationProtocolEnforcer()
    
    # Register a task
    correlation_id = enforcer.register_task(
        task_type="code_refactor",
        description="Refactor variable and function names for clarity",
        agent="GitHub Copilot",
        metadata={
            "pr_number": 383,
            "files_affected": ["src/utils.js", "src/api.js"]
        }
    )
    
    print(f"✅ Task registered with correlation ID: {correlation_id}")
    
    # Post status update
    enforcer.post_status(
        correlation_id=correlation_id,
        status="IN_PROGRESS",
        agent="GitHub Copilot",
        details={"progress": "50%", "files_completed": 1}
    )
    
    print("✅ Status posted")
