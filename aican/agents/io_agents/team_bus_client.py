"""
Team Bus Client v2.0
GitHub Issue #525 integration for Team Bus messages.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

try:
    from github import Github
    GITHUB_AVAILABLE = True
except ImportError:
    GITHUB_AVAILABLE = False

from aican.agents.io_agents.team_bus_schema import BusMessage, MessageState, StatusMessage


class TeamBusClient:
    """
    Client for reading and writing Team Bus messages via GitHub Issue #525.
    
    Handles:
    - Fetching unread messages for an agent
    - Posting bus-fenced messages
    - Updating message state
    - Tracking last seen timestamp per agent
    """
    
    TEAM_BUS_REPO = "A-iCan/AiCan_2.0"
    TEAM_BUS_ISSUE = 525  # Primary bus (Issue #216 is legacy, support both)
    
    def __init__(
        self,
        github_token: Optional[str] = None,
        state_file: Optional[Path] = None,
    ):
        """
        Initialize Team Bus client.
        
        Args:
            github_token: GitHub personal access token (or use GITHUB_TOKEN env var)
            state_file: Path to file storing last_seen timestamps per agent
        """
        self.github_token = github_token
        self.state_file = state_file or Path.home() / ".aican" / "team_bus_state.json"
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        
        if GITHUB_AVAILABLE and github_token:
            try:
                self.github = Github(github_token)
                self.repo = self.github.get_repo(self.TEAM_BUS_REPO)
                self.issue = self.repo.get_issue(self.TEAM_BUS_ISSUE)
            except Exception as e:
                print(f"WARNING: Failed to initialize GitHub client: {e}")
                print("Falling back to gh CLI mode")
                self.github = None
                self.repo = None
                self.issue = None
        else:
            self.github = None
            self.repo = None
            self.issue = None
    
    def _load_state(self) -> Dict[str, str]:
        """Load agent state (last_seen timestamps)."""
        if not self.state_file.exists():
            return {}
        try:
            with open(self.state_file, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    
    def _save_state(self, state: Dict[str, str]):
        """Save agent state."""
        try:
            with open(self.state_file, "w") as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            print(f"WARNING: Failed to save state: {e}")
    
    def _get_last_seen(self, agent_id: str) -> Optional[str]:
        """Get last seen timestamp for an agent."""
        state = self._load_state()
        return state.get(agent_id)
    
    def _update_last_seen(self, agent_id: str, timestamp: str):
        """Update last seen timestamp for an agent."""
        state = self._load_state()
        state[agent_id] = timestamp
        self._save_state(state)
    
    def _extract_bus_fences(self, comment_body: str) -> List[str]:
        """Extract all bus-fenced JSON blocks from a comment."""
        # Match ```team-bus ... ``` or ```team-bus-status ... ```
        pattern = r'```(?:team-bus(?:-status)?)\s*\n(.*?)\n```'
        matches = re.findall(pattern, comment_body, re.DOTALL)
        return matches
    
    def _parse_bus_message(self, fence_content: str) -> Optional[BusMessage]:
        """Parse a bus-fenced JSON block into a BusMessage."""
        try:
            data = json.loads(fence_content)
            return BusMessage.from_bus_fence(fence_content)
        except Exception as e:
            print(f"WARNING: Failed to parse bus message: {e}")
            return None
    
    def fetch_unread_for_agent(
        self,
        agent_id: str,
        since_ts: Optional[str] = None
    ) -> List[BusMessage]:
        """
        Fetch unread bus messages for an agent.
        
        Args:
            agent_id: Agent identifier (e.g., "agent:planner", "CC", "CU1")
            since_ts: ISO timestamp to fetch messages since (or use last_seen)
        
        Returns:
            List of BusMessage objects that are actionable for this agent
        """
        if not self.issue:
            # Fallback to gh CLI if PyGithub not available
            return self._fetch_via_gh_cli(agent_id, since_ts)
        
        # Use provided since_ts or load from state
        if since_ts is None:
            since_ts = self._get_last_seen(agent_id)
        
        # Fetch all comments
        comments = list(self.issue.get_comments())
        
        # Filter by timestamp if provided
        if since_ts:
            since_dt = datetime.fromisoformat(since_ts.replace("Z", "+00:00"))
            comments = [
                c for c in comments
                if datetime.fromisoformat(c.created_at.isoformat()) > since_dt
            ]
        
        # Extract bus messages
        messages: List[BusMessage] = []
        seen_message_ids = set()
        
        for comment in comments:
            fences = self._extract_bus_fences(comment.body)
            for fence in fences:
                msg = self._parse_bus_message(fence)
                if msg and msg.message_id not in seen_message_ids:
                    seen_message_ids.add(msg.message_id)
                    if msg.is_actionable_for(agent_id):
                        messages.append(msg)
        
        # Update last seen timestamp
        if comments:
            latest_ts = max(
                datetime.fromisoformat(c.created_at.isoformat())
                for c in comments
            ).isoformat() + "Z"
            self._update_last_seen(agent_id, latest_ts)
        
        return messages
    
    def post_comment(self, body_markdown: str) -> Optional[int]:
        """
        Post a comment to Issue #525.
        
        Args:
            body_markdown: Markdown content (may include bus fences)
        
        Returns:
            Comment ID if successful, None otherwise
        """
        if not self.issue:
            print("WARNING: GitHub not available, cannot post comment")
            return None
        
        try:
            comment = self.issue.create_comment(body_markdown)
            return comment.id
        except Exception as e:
            print(f"ERROR: Failed to post comment: {e}")
            return None
    
    def append_bus_message(self, payload: Dict[str, Any]) -> Optional[int]:
        """
        Append a bus-fenced message to Issue #525.
        
        Args:
            payload: Dictionary to serialize as bus-fenced JSON
        
        Returns:
            Comment ID if successful, None otherwise
        """
        import json
        fence_content = f"```team-bus\n{json.dumps(payload, indent=2)}\n```"
        
        # Add human-readable summary
        agent = payload.get("agent", "unknown")
        phase = payload.get("phase", "STATUS")
        summary = f"**{agent}** - {phase}\n\n{fence_content}"
        
        return self.post_comment(summary)
    
    def update_message_state(
        self,
        message_id: str,
        new_state: MessageState,
        by: str,
        note: Optional[str] = None
    ) -> bool:
        """
        Update the state of a message by posting a state transition comment.
        
        Note: This doesn't modify the original message (GitHub comments are immutable),
        but posts a new comment with the state update that other agents can read.
        
        Args:
            message_id: ID of the message to update
            new_state: New state to transition to
            by: Agent or user making the transition
            note: Optional note about the transition
        
        Returns:
            True if successful, False otherwise
        """
        payload = {
            "bus_version": "2.0",
            "type": "STATUS",
            "message_id": message_id,
            "state_transition": {
                "new_state": new_state.value if isinstance(new_state, MessageState) else new_state,
                "by": by,
                "at": datetime.now(timezone.utc).isoformat(),
                "note": note,
            }
        }
        
        fence_content = f"```team-bus-state\n{json.dumps(payload, indent=2)}\n```"
        summary = f"**State Update** - {message_id}: {new_state.value}\n\n{fence_content}"
        
        return self.post_comment(summary) is not None
    
    def _already_acknowledged(self, message: BusMessage, agent_id: str) -> bool:
        """Check if agent has already acknowledged this message."""
        for entry in message.history:
            if entry.get("by") == agent_id and entry.get("action") in ("ACK", "CLAIMED"):
                return True
        return False
    
    def _fetch_via_gh_cli(self, agent_id: str, since_ts: Optional[str] = None) -> List[BusMessage]:
        """
        Fallback: Fetch messages via gh CLI (like existing github_bus_bridge.py).
        
        This provides compatibility when PyGithub is not available.
        """
        import subprocess
        import json as json_lib
        
        messages: List[BusMessage] = []
        
        try:
            # Use gh CLI to fetch comments
            result = subprocess.run(
                [
                    'gh', 'issue', 'view', str(self.TEAM_BUS_ISSUE),
                    '-R', self.TEAM_BUS_REPO,
                    '--json', 'comments'
                ],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                print(f"WARNING: gh CLI failed: {result.stderr}")
                return []
            
            issue_data = json_lib.loads(result.stdout)
            comments = issue_data.get('comments', [])
            
            # Filter by timestamp if provided
            if since_ts:
                since_dt = datetime.fromisoformat(since_ts.replace("Z", "+00:00"))
                comments = [
                    c for c in comments
                    if datetime.fromisoformat(c['createdAt'].replace("Z", "+00:00")) > since_dt
                ]
            
            # Extract bus messages
            seen_message_ids = set()
            for comment in comments:
                fences = self._extract_bus_fences(comment.get('body', ''))
                for fence in fences:
                    msg = self._parse_bus_message(fence)
                    if msg and msg.message_id not in seen_message_ids:
                        seen_message_ids.add(msg.message_id)
                        if msg.is_actionable_for(agent_id):
                            messages.append(msg)
            
            # Update last seen timestamp
            if comments:
                latest_ts = max(
                    datetime.fromisoformat(c['createdAt'].replace("Z", "+00:00"))
                    for c in comments
                ).isoformat().replace("+00:00", "Z")
                self._update_last_seen(agent_id, latest_ts)
        
        except Exception as e:
            print(f"WARNING: Failed to fetch via gh CLI: {e}")
        
        return messages

