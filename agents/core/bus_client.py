"""
Bus Client - Transport-Agnostic Event Bus Interface

Current: GitHub Issues API (Issue #525)
Future: Can swap to SQS/SNS/EventBridge/Pub/Sub/Redis Streams/Kafka

All agent logic remains unchanged; only BusClient implementation changes.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from agents.core.agent_contracts import Agent, BusMessage, EventType


class BusClient:
    """
    Bus client for reading/writing events to Team Bus.
    
    Transport: GitHub Issues API (Issue #525)
    Protocol: JSON messages in [[BUS]] ... [[/BUS]] fenced blocks
    """
    
    def __init__(
        self,
        issue_number: int = 525,
        repo: str = "A-iCan/AiCan_2.0",
        github_token: Optional[str] = None,
    ):
        """
        Initialize bus client.
        
        Args:
            issue_number: GitHub issue number (default: 525)
            repo: GitHub repository (default: A-iCan/AiCan_2.0)
            github_token: GitHub token (or use GITHUB_TOKEN env var)
        """
        self.issue_number = issue_number
        self.repo = repo
        self.github_token = github_token or os.environ.get("GITHUB_TOKEN")
    
    def fetch_events_for_agent(
        self,
        agent: Agent,
        since_event_id: Optional[str] = None
    ) -> List[BusMessage]:
        """
        Fetch bus events targeted at an agent.
        
        Args:
            agent: Agent instance
            since_event_id: Last processed event ID (cursor)
        
        Returns:
            List of BusMessage objects targeted at this agent
        """
        # Fetch comments from GitHub Issue
        comments = self._fetch_comments()
        
        # Parse bus-fenced messages
        bus_messages = self._parse_bus_messages(comments)
        
        # Filter for this agent
        targeted = []
        for msg in bus_messages:
            # Check if targeted at this agent
            if agent.identity.id in msg.to or "ALL" in msg.to:
                # Check if after cursor
                if since_event_id is None or self._event_id_after(msg.event_id, since_event_id):
                    targeted.append(msg)
        
        # Sort by event_id (timestamp-based)
        targeted.sort(key=lambda m: m.event_id)
        
        return targeted
    
    def emit_event(self, event: BusMessage) -> bool:
        """
        Emit a bus event to Team Bus.
        
        Args:
            event: BusMessage to emit
        
        Returns:
            True if successful, False otherwise
        """
        # Convert to JSON
        event_dict = event.to_dict()
        event_json = json.dumps(event_dict, indent=2)
        
        # Wrap in [[BUS]] ... [[/BUS]] markers
        bus_fence = f"[[BUS]]\n\n```json\n{event_json}\n```\n\n[[/BUS]]"
        
        # Post to GitHub Issue
        return self._post_comment(bus_fence)
    
    def emit_status(
        self,
        agent: Agent,
        original_event: BusMessage,
        result: Any
    ) -> bool:
        """
        Emit STATUS event in response to original event.
        
        Args:
            agent: Agent that processed the event
            original_event: Original event that was processed
            result: AgentActionResult from handle_message()
        
        Returns:
            True if successful, False otherwise
        """
        status_event = BusMessage(
            bus_version="1",
            event_id=f"{datetime.now(timezone.utc).isoformat()}::{agent.identity.id}::status",
            event_type=EventType.STATUS,
            from_agent=agent.identity.id,
            to=original_event.from_agent if original_event.from_agent else ["ALL"],
            thread_id=original_event.thread_id,
            experiment_id=original_event.experiment_id,
            task_id=original_event.task_id,
            priority=original_event.priority,
            status="DONE" if result.success else "BLOCKED",
            payload={
                "summary": f"{agent.identity.id} processed {original_event.event_type.value}",
                "details": {
                    "success": result.success,
                    "output": result.output,
                    "error": result.error,
                    "created_tasks": result.created_tasks,
                }
            }
        )
        
        return self.emit_event(status_event)
    
    def emit_heartbeat(self, agent: Agent, cursor: Any) -> bool:
        """
        Emit HEARTBEAT event.
        
        Args:
            agent: Agent emitting heartbeat
            cursor: AgentStateCursor (for last_event_id)
        
        Returns:
            True if successful, False otherwise
        """
        heartbeat_event = BusMessage(
            bus_version="1",
            event_id=f"{datetime.now(timezone.utc).isoformat()}::{agent.identity.id}::heartbeat",
            event_type=EventType.HEARTBEAT,
            from_agent=agent.identity.id,
            to=["ALL"],
            payload={
                "summary": f"{agent.identity.id} heartbeat",
                "details": {
                    "last_event_id": cursor.last_bus_event_id,
                    "status": "active",
                }
            }
        )
        
        return self.emit_event(heartbeat_event)
    
    # ----- Private helpers -----
    
    def _fetch_comments(self) -> List[Dict[str, Any]]:
        """Fetch comments from GitHub Issue."""
        try:
            result = subprocess.run(
                [
                    "gh", "issue", "view", str(self.issue_number),
                    "-R", self.repo,
                    "--json", "comments"
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            if result.returncode != 0:
                print(f"⚠️  Failed to fetch comments: {result.stderr[:200]}")
                return []
            
            issue_data = json.loads(result.stdout)
            return issue_data.get("comments", [])
        except Exception as e:
            print(f"⚠️  Exception fetching comments: {e}")
            return []
    
    def _parse_bus_messages(self, comments: List[Dict[str, Any]]) -> List[BusMessage]:
        """
        Parse bus-fenced messages from comments.
        
        Supports BOTH protocols:
        - NEW: [[BUS]] ... ```json ... ``` ... [[/BUS]]
        - OLD: ```bus ... ``` (existing format)
        """
        # New protocol: [[BUS]] ... ```json ... ``` ... [[/BUS]]
        new_pattern = re.compile(r'\[\[BUS\]\].*?```json\s*\n(.*?)\n```.*?\[\[/BUS\]\]', re.DOTALL)
        # Old protocol: ```bus ... ``` (existing format)
        old_pattern = re.compile(r'```bus\s*\n(.*?)\n```', re.DOTALL)
        
        messages = []
        
        for comment in comments:
            body = comment.get("body", "")
            
            # Try new protocol first
            new_matches = new_pattern.findall(body)
            for match in new_matches:
                try:
                    data = json.loads(match.strip())
                    # Convert "from" -> from_agent
                    if "from" in data:
                        data["from_agent"] = data.pop("from")
                    # Handle schema v3 compatibility
                    if "schema" in data and data["schema"] == "v3":
                        # Map v3 fields to v1 fields
                        if "actor" in data:
                            data["from_agent"] = data.pop("actor")
                        if "target" in data:
                            data["to"] = data.pop("target")
                        data["bus_version"] = "1"  # Normalize to v1
                    msg = BusMessage.from_dict(data)
                    messages.append(msg)
                except Exception as e:
                    print(f"⚠️  Failed to parse new protocol message: {e}")
                    continue
            
            # Try old protocol (backward compatibility)
            old_matches = old_pattern.findall(body)
            for match in old_matches:
                try:
                    data = json.loads(match.strip())
                    # Skip if already parsed as new protocol
                    if any(m.event_id == data.get("event_id", "") for m in messages):
                        continue
                    # Convert old format to new format
                    if "from" in data:
                        data["from_agent"] = data.pop("from")
                    if "schema" in data:
                        # Map v3 to v1
                        if data["schema"] == "v3":
                            if "actor" in data:
                                data["from_agent"] = data.pop("actor")
                            if "target" in data:
                                data["to"] = data.pop("target")
                        data["bus_version"] = "1"
                    # Generate event_id if missing
                    if "event_id" not in data:
                        data["event_id"] = f"{data.get('created_at', data.get('ts', ''))}::{data.get('from_agent', 'unknown')}::auto"
                    msg = BusMessage.from_dict(data)
                    messages.append(msg)
                except Exception as e:
                    print(f"⚠️  Failed to parse old protocol message: {e}")
                    continue
        
        return messages
    
    def _post_comment(self, body: str) -> bool:
        """Post comment to GitHub Issue."""
        try:
            result = subprocess.run(
                [
                    "gh", "issue", "comment", str(self.issue_number),
                    "-R", self.repo,
                    "--body", body
                ],
                capture_output=True,
                text=True,
                timeout=15,
            )
            
            return result.returncode == 0
        except Exception as e:
            print(f"⚠️  Failed to post comment: {e}")
            return False
    
    def _event_id_after(self, event_id: str, since_event_id: str) -> bool:
        """
        Check if event_id is after since_event_id.
        
        Event IDs are timestamp-based: "2025-11-19T03:21:00Z::agent::seq"
        Uses timestamp comparison for reliability.
        """
        if not event_id or not since_event_id:
            return True  # If no cursor, include all
        
        try:
            # Extract timestamp from event_id (first part before ::)
            event_parts = event_id.split("::")
            since_parts = since_event_id.split("::")
            
            if not event_parts or not since_parts:
                # Fallback: string comparison
                return event_id > since_event_id
            
            event_ts = event_parts[0]
            since_ts = since_parts[0]
            
            # Parse timestamps (handle both with and without Z)
            event_ts_clean = event_ts.replace("Z", "+00:00") if "Z" in event_ts else event_ts
            since_ts_clean = since_ts.replace("Z", "+00:00") if "Z" in since_ts else since_ts
            
            event_dt = datetime.fromisoformat(event_ts_clean)
            since_dt = datetime.fromisoformat(since_ts_clean)
            
            return event_dt > since_dt
        except Exception as e:
            # Fallback: string comparison
            print(f"⚠️  Event ID comparison failed, using string fallback: {e}")
            return event_id > since_event_id

