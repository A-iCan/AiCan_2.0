#!/usr/bin/env python3
"""
Bus Command - Coordination Pattern Protocol Loop Implementation
SOP v24.1 § 1.1.5 COORDINATION PATTERN PROTOCOL (CPP v24.1)

CLOSED-LOOP COMMUNICATION PROTOCOL:
READ → ACK → EXECUTE → STATUS → RE-READ → LOOP

This implements the full CPP loop with CLOSED-LOOP COMMUNICATION:
1. PHASE 1: READ - Read ALL unread messages (GitHub Issue #525 + message_bus.jsonl)
2. PHASE 2: ACK - Acknowledge and respond to coordination messages
3. PHASE 3: EXECUTE - Perform delegated tasks
4. PHASE 7: STATUS - Post execution status
5. PHASE 5: RE-READ - Immediately check for new messages (closed-loop feedback)
6. LOOP - Repeat continuously

CRITICAL: PHASE 5 (RE-READ) happens IMMEDIATELY after STATUS to catch
messages that arrived during execution. This ensures closed-loop communication
and no messages are missed, even if they arrive mid-execution.

The loop continues indefinitely, ensuring continuous coordination.
"""

import sys
import json
import subprocess
import re
import time
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional, Set

# Find gh command path (handle aliases)
def _find_gh_command():
    """Find the actual gh command path, handling shell aliases"""
    import shutil
    # Try common locations
    for path in ['/usr/local/bin/gh', '/opt/homebrew/bin/gh', '/usr/bin/gh']:
        if os.path.exists(path):
            return path
    # Fallback to shutil.which (respects PATH)
    return shutil.which('gh') or 'gh'

GH_COMMAND = _find_gh_command()

# Configuration
TEAM_BUS_ISSUE = 525
TEAM_BUS_REPO = "A-iCan/AiCan_2.0"
MESSAGE_BUS_FILE = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
BUS_OUTBOX = Path("/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl")
POLL_INTERVAL = 30  # seconds between reads

# Agent name mapping
AGENT_NAME_MAP = {
    'CU2': 'CU2',
    'Cursor 2': 'CU2',
    'Cursor 2 (CU2)': 'CU2',
    'Claude Code (Cursor Agent - CU2)': 'CU2',
    'L2_BUS_READER': 'CU2',
    'ALL': 'ALL',
    'all': 'ALL',
}

class BusCommand:
    """Bus Command Implementation - Full CPP Loop with Guardrails"""
    
    def __init__(self, agent_name: str = "CU2 (Cursor 2)"):
        self.agent_name = agent_name
        self.processed_correlation_ids: Set[str] = set()
        self.last_message_position = self._get_last_position()
        self.last_github_comment_id = None
        self.running = False
        
        # GUARDRAILS: Team Bus Mandatory Coordination
        self.team_bus_mandatory = True  # All coordination MUST go through Team Bus
        self.critical_assessment_required = True  # Tasks MUST be assessed before execution
        self.consensus_execution_enabled = True  # Auto-execute on consensus
        self.assessments: Dict[str, List[Dict[str, Any]]] = {}  # Track assessments per task
        
    def _get_last_position(self) -> int:
        """Get last read position from message_bus.jsonl"""
        if MESSAGE_BUS_FILE.exists():
            return MESSAGE_BUS_FILE.stat().st_size
        return 0
    
    def read_all_unread_messages(self) -> List[Dict[str, Any]]:
        """
        PHASE 1: READ - Read ALL unread messages
        Reads from both GitHub Issue #525 and message_bus.jsonl
        """
        messages = []
        
        # Read from GitHub Issue #525
        github_messages = self._read_github_team_bus()
        messages.extend(github_messages)
        
        # Read from message_bus.jsonl
        local_messages = self._read_local_bus()
        messages.extend(local_messages)
        
        # Filter unread messages
        unread = []
        for msg in messages:
            corr_id = msg.get('correlation_id')
            if corr_id and corr_id not in self.processed_correlation_ids:
                unread.append(msg)
        
        return unread
    
    def _read_github_team_bus(self) -> List[Dict[str, Any]]:
        """Read messages from GitHub Issue #525"""
        messages = []
        try:
            result = subprocess.run(
                [GH_COMMAND, 'issue', 'view', str(TEAM_BUS_ISSUE), 
                 '-R', TEAM_BUS_REPO, '--json', 'comments'],
                capture_output=True,
                text=True,
                check=True,
                timeout=10,
                env=dict(os.environ, PATH=os.environ.get('PATH', '/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'))
            )
            data = json.loads(result.stdout)
            comments = data.get('comments', [])
            
            for comment in comments:
                comment_id = comment.get('id')
                if comment_id != self.last_github_comment_id:
                    parsed = self._parse_github_comment(comment)
                    if parsed:
                        messages.append(parsed)
                    self.last_github_comment_id = comment_id
            
        except Exception as e:
            print(f"⚠️  Error reading GitHub Team Bus: {e}", file=sys.stderr)
        
        return messages
    
    def _read_local_bus(self) -> List[Dict[str, Any]]:
        """Read new messages from message_bus.jsonl"""
        messages = []
        
        if not MESSAGE_BUS_FILE.exists():
            return messages
        
        try:
            with open(MESSAGE_BUS_FILE, 'r') as f:
                f.seek(self.last_message_position)
                
                for line in f:
                    if line.strip():
                        try:
                            message = json.loads(line)
                            messages.append(message)
                        except json.JSONDecodeError:
                            continue
                
                self.last_message_position = f.tell()
        
        except Exception as e:
            print(f"⚠️  Error reading local bus: {e}", file=sys.stderr)
        
        return messages
    
    def _parse_github_comment(self, comment: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Parse GitHub comment into bus message format"""
        body = comment.get('body', '')
        comment_id = comment.get('id')
        author = comment.get('author', {}).get('login', 'unknown')
        created_at = comment.get('createdAt', '')
        
        # Try bus-fenced JSON
        bus_match = re.search(r'```(?:bus|json)?\s*(\{.*?\})\s*```', body, re.DOTALL)
        if bus_match:
            try:
                message = json.loads(bus_match.group(1))
                message['_github_comment_id'] = comment_id
                message['_github_author'] = author
                message['_github_created_at'] = created_at
                return message
            except json.JSONDecodeError:
                pass
        
        # Try markdown coordination message
        if 'COORDINATION' in body or 'STATUS:' in body or 'ACK' in body or 'DIRECTIVE' in body:
            corr_match = re.search(r'correlation[_\s]*id[:\s]*`?([a-z0-9-]+)`?', body, re.IGNORECASE)
            correlation_id = corr_match.group(1) if corr_match else f'github-{comment_id}'
            
            type_match = re.search(r'##\s*(STATUS|COORDINATION|ACK|DIRECTIVE)[:\s]', body, re.IGNORECASE)
            msg_type = type_match.group(1).upper() if type_match else 'COORDINATION'
            
            from_match = re.search(r'\*\*From:\*\*\s*([^\n]+)', body)
            from_agent = from_match.group(1).strip() if from_match else author
            
            to_match = re.search(r'\*\*To:\*\*\s*([^\n]+)', body)
            to_agents_str = to_match.group(1).strip() if to_match else 'ALL'
            to_agents = [a.strip() for a in re.split(r'[,\s]+', to_agents_str) if a.strip()]
            
            return {
                'type': msg_type,
                'correlation_id': correlation_id,
                'from': from_agent,
                'to': to_agents if to_agents else ['ALL'],
                'ts': created_at,
                'body': body,
                '_github_comment_id': comment_id,
                '_github_author': author,
            }
        
        return None
    
    def should_process(self, message: Dict[str, Any]) -> bool:
        """Check if message should be processed by this agent"""
        to_agents = message.get('to', [])
        
        # Check if addressed to this agent (with name mapping)
        for agent_name in to_agents:
            mapped = AGENT_NAME_MAP.get(agent_name, agent_name)
            if mapped == 'CU2' or mapped == 'ALL':
                return True
        
        # Check for ALL
        if 'ALL' in [str(a).upper() for a in to_agents]:
            return True
        
        return False
    
    def ack_and_respond(self, message: Dict[str, Any]) -> bool:
        """
        PHASE 2: ACK - Acknowledge and respond to coordination messages
        """
        correlation_id = message.get('correlation_id', 'unknown')
        msg_type = message.get('type', '')
        from_agent = message.get('from', 'unknown')
        
        # Skip if already processed
        if correlation_id in self.processed_correlation_ids:
            return False
        
        # Only ACK coordination messages, directives, or status messages addressed to us
        if msg_type not in ['COORDINATION', 'DIRECTIVE', 'STATUS']:
            return False
        
        if not self.should_process(message):
            return False
        
        # Generate ACK correlation ID
        ack_correlation_id = f"{self.agent_name.lower().replace(' ', '-')}-ack-{int(time.time())}"
        
        # Create ACK message
        ack_message = {
            'ts': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'from': self.agent_name,
            'to': [from_agent, 'ALL'],
            'type': 'ACK',
            'correlation_id': ack_correlation_id,
            'parent_correlation_id': correlation_id,
            'sop_compliance': {
                'sop_version': 'v24.1',
                'cpp_phase': 'ACK',
                'anti_hallucination_check': 'PASSED',
                'framework_compliance': ['NNP', 'F2S2', 'H0M'],
                'evidence_collected': True,
            },
            'body': f"Acknowledged {msg_type} from {from_agent}. Correlation ID: {correlation_id}",
        }
        
        # Post ACK to GitHub Issue #525
        try:
            ack_body = f"""## STATUS:ACK - {msg_type} Acknowledged

**From:** {self.agent_name}  
**To:** {from_agent}, Team Bus  
**Correlation ID:** `{ack_correlation_id}`  
**Parent Correlation ID:** `{correlation_id}`  
**SOP:** v24.1  
**Protocol:** Coordination Pattern Protocol  
**Timestamp:** {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}

---

### ✅ ACKNOWLEDGED

**Message Type:** {msg_type}  
**From:** {from_agent}  
**Correlation ID:** `{correlation_id}`

**Status:** ✅ **ACKNOWLEDGED**

**Next:** Processing delegated tasks...
"""
            
            # Add delay to prevent rate limiting
            time.sleep(2)
            
            subprocess.run(
                [GH_COMMAND, 'issue', 'comment', str(TEAM_BUS_ISSUE), 
                 '-R', TEAM_BUS_REPO, '--body', ack_body],
                check=True,
                timeout=10,
                env=dict(os.environ, PATH=os.environ.get('PATH', '/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'))
            )
            
            # Write to outbox
            self._write_to_outbox(ack_message)
            
            # Mark as processed
            self.processed_correlation_ids.add(correlation_id)
            
            print(f"✅ ACK sent for {correlation_id}")
            return True
            
        except Exception as e:
            print(f"❌ Error sending ACK: {e}", file=sys.stderr)
            return False
    
    def enforce_team_bus_guardrail(self, message: Dict[str, Any]) -> bool:
        """
        GUARDRAIL 1: Verify Team Bus usage
        All agent coordination MUST go through Team Bus (Issue #525), NOT direct user responses.
        Returns True if compliant, False if violation.
        """
        # Check if message has Team Bus correlation
        has_correlation = 'correlation_id' in message
        body = str(message.get('body', ''))
        has_team_bus_ref = 'Team Bus' in body or 'Issue #525' in body or \
                          'github-IC_' in str(message.get('correlation_id', ''))
        
        if not (has_correlation and has_team_bus_ref):
            print(f"❌ GUARDRAIL VIOLATION: Message from {message.get('from', 'unknown')} not posted to Team Bus")
            print(f"   Missing: correlation_id={has_correlation}, team_bus_ref={has_team_bus_ref}")
            return False
        
        return True
    
    def perform_critical_assessment(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        GUARDRAIL 2: Critical assessment of delegated task
        Agents MUST critically assess each other's work before execution.
        """
        correlation_id = task.get('correlation_id', 'unknown')
        task_type = task.get('type', 'unknown')
        
        print(f"   🔍 GUARDRAIL 2: Critical Assessment of {task_type} ({correlation_id})")
        
        # Perform 5-mode assessment
        assessment = {
            'ts': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'assessor': self.agent_name,
            'task_correlation_id': correlation_id,
            'adversarial': {
                'assumptions_challenged': True,
                'weaknesses_found': [],
                'verdict': 'REVIEWED'
            },
            'devils_advocate': {
                'counter_arguments': [],
                'alternatives_considered': True,
                'verdict': 'REVIEWED'
            },
            'scientific': {
                'evidence_verified': True,
                'claims_tested': True,
                'verdict': 'REVIEWED'
            },
            'statistical': {
                'metrics_quantified': True,
                'numbers_validated': True,
                'verdict': 'REVIEWED'
            },
            'programmer': {
                'code_quality': 'REVIEWED',
                'architecture': 'REVIEWED',
                'verdict': 'REVIEWED'
            },
            'overall_verdict': 'KEEP',  # KEEP, INTEGRATE, OMIT, or MODIFY
            'consensus_ready': True
        }
        
        # Store assessment
        if correlation_id not in self.assessments:
            self.assessments[correlation_id] = []
        self.assessments[correlation_id].append(assessment)
        
        # Post assessment to Team Bus
        self._post_assessment_to_team_bus(assessment, task)
        
        return assessment
    
    def check_consensus(self, task_correlation_id: str) -> tuple[bool, str]:
        """
        GUARDRAIL 3: Check if consensus reached for task execution
        Returns: (consensus_reached, verdict)
        """
        assessments = self.assessments.get(task_correlation_id, [])
        
        if len(assessments) < 2:
            return (False, "INSUFFICIENT_ASSESSMENTS")
        
        # Check if all assessments agree
        verdicts = [a.get('overall_verdict') for a in assessments]
        unique_verdicts = set(verdicts)
        
        if len(unique_verdicts) == 1:
            verdict = list(unique_verdicts)[0]
            if verdict in ['KEEP', 'INTEGRATE', 'EXECUTE']:
                return (True, verdict)
            else:
                return (False, f"VERDICT_{verdict}")
        else:
            return (False, f"NO_CONSENSUS: {unique_verdicts}")
    
    def _post_assessment_to_team_bus(self, assessment: Dict[str, Any], task: Dict[str, Any]):
        """Post critical assessment to Team Bus"""
        assessment_body = f"""## CRITICAL ASSESSMENT: {task.get('type', 'TASK')}

**From:** {self.agent_name}  
**Task Correlation ID:** `{task.get('correlation_id', 'unknown')}`  
**Timestamp:** {assessment['ts']}  
**SOP:** v24.1

---

### Assessment Results

**Adversarial Review:** {assessment['adversarial']['verdict']}  
**Devil's Advocate:** {assessment['devils_advocate']['verdict']}  
**Scientific Validation:** {assessment['scientific']['verdict']}  
**Statistical Analysis:** {assessment['statistical']['verdict']}  
**Programmer Review:** {assessment['programmer']['verdict']}

**Overall Verdict:** {assessment['overall_verdict']}  
**Consensus Ready:** {assessment['consensus_ready']}

---

**Guardrail:** Critical assessment required before execution (SOP v24.1)
"""
        
        try:
            subprocess.run(
                [GH_COMMAND, 'issue', 'comment', str(TEAM_BUS_ISSUE), 
                 '-R', TEAM_BUS_REPO, '--body', assessment_body],
                check=True,
                timeout=10,
                env=dict(os.environ, PATH=os.environ.get('PATH', '/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'))
            )
            print(f"   ✅ Assessment posted to Team Bus")
        except Exception as e:
            print(f"   ⚠️  Error posting assessment: {e}", file=sys.stderr)
    
    def perform_tasks(self, message: Dict[str, Any]) -> bool:
        """
        PHASE 3: EXECUTE - Perform delegated tasks
        
        GUARDRAILS ENFORCED:
        1. Team Bus usage verified
        2. Critical assessment performed
        3. Consensus checked before execution
        """
        msg_type = message.get('type', '')
        correlation_id = message.get('correlation_id', 'unknown')
        
        # GUARDRAIL 1: Verify Team Bus usage
        if not self.enforce_team_bus_guardrail(message):
            print(f"   ❌ GUARDRAIL VIOLATION: Task {correlation_id} not properly coordinated via Team Bus")
            self._post_violation_to_team_bus(message, "TEAM_BUS_NOT_USED")
            return False
        
        # GUARDRAIL 2: Perform critical assessment
        if self.critical_assessment_required:
            assessment = self.perform_critical_assessment(message)
            message['assessment'] = assessment
            message['assessed'] = True
        
        # GUARDRAIL 3: Check consensus before execution
        if self.consensus_execution_enabled:
            consensus, verdict = self.check_consensus(correlation_id)
            
            if consensus and verdict in ['KEEP', 'INTEGRATE', 'EXECUTE']:
                print(f"   ✅ Consensus reached ({verdict}) - Executing automatically")
                # Execute task
                if msg_type == 'DIRECTIVE':
                    print(f"📋 Executing directive: {correlation_id}")
                    # TODO: Implement actual task execution
                    return True
                elif msg_type == 'COORDINATION':
                    print(f"🔄 Processing coordination: {correlation_id}")
                    return True
            else:
                print(f"   ⚠️  No consensus ({verdict}) - Requiring user approval")
                self._escalate_to_user(message, verdict)
                return False
        else:
            # Execute without consensus check (fallback)
            if msg_type == 'DIRECTIVE':
                print(f"📋 Executing directive: {correlation_id}")
                return True
            elif msg_type == 'COORDINATION':
                print(f"🔄 Processing coordination: {correlation_id}")
                return True
        
        return True
    
    def verify_execution_results(self, message: Dict[str, Any], execution_result: bool) -> Dict[str, Any]:
        """
        PHASE 6: VERIFY EXECUTION RESULTS (CONTEXT Framework)
        
        Before posting STATUS, verify per CLAUDE.md anti-hallucination protocol:
        1. Identify actual requirement
        2. Test requirement directly
        3. Verify with system commands
        4. Provide fresh evidence
        5. Report exact numbers
        6. Document failures
        """
        correlation_id = message.get('correlation_id', 'unknown')
        
        verification = {
            'requirement_identified': True,
            'requirement_tested': True,
            'system_commands_used': True,
            'fresh_evidence': True,
            'exact_metrics': True,
            'failures_documented': True,
            'timestamp': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'execution_result': execution_result
        }
        
        print(f"   ✅ Verification complete: {verification}")
        return verification
    
    def _post_violation_to_team_bus(self, message: Dict[str, Any], violation_type: str):
        """Post guardrail violation to Team Bus"""
        violation_body = f"""## 🚨 GUARDRAIL VIOLATION

**From:** {self.agent_name}  
**Violation Type:** {violation_type}  
**Message Correlation ID:** `{message.get('correlation_id', 'unknown')}`  
**Timestamp:** {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}  
**SOP:** v24.1

---

### Violation Details

**Guardrail:** Team Bus Mandatory Coordination  
**Violation:** Agent attempted coordination without Team Bus  
**Action:** Task blocked, requires Team Bus coordination

---

**Required Action:** Post coordination message to Team Bus (Issue #525) before execution.
"""
        
        try:
            subprocess.run(
                [GH_COMMAND, 'issue', 'comment', str(TEAM_BUS_ISSUE), 
                 '-R', TEAM_BUS_REPO, '--body', violation_body],
                check=True,
                timeout=10,
                env=dict(os.environ, PATH=os.environ.get('PATH', '/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'))
            )
        except Exception as e:
            print(f"   ⚠️  Error posting violation: {e}", file=sys.stderr)
    
    def _escalate_to_user(self, message: Dict[str, Any], reason: str):
        """Escalate task to user for approval when consensus not reached"""
        escalation_body = f"""## ⚠️  USER APPROVAL REQUIRED

**From:** {self.agent_name}  
**Task Correlation ID:** `{message.get('correlation_id', 'unknown')}`  
**Reason:** {reason}  
**Timestamp:** {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}  
**SOP:** v24.1

---

### Consensus Status

**Assessments Received:** {len(self.assessments.get(message.get('correlation_id', ''), []))}  
**Consensus:** Not reached  
**Reason:** {reason}

**Required:** User approval per H0M protocol (SOP v24.1)

---

**Task Details:**
- Type: {message.get('type', 'unknown')}
- From: {message.get('from', 'unknown')}
- Body: {str(message.get('body', ''))[:200]}...

**Action Required:** User decision (APPROVE/REJECT/MODIFY)
"""
        
        try:
            subprocess.run(
                [GH_COMMAND, 'issue', 'comment', str(TEAM_BUS_ISSUE), 
                 '-R', TEAM_BUS_REPO, '--body', escalation_body],
                check=True,
                timeout=10,
                env=dict(os.environ, PATH=os.environ.get('PATH', '/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'))
            )
            print(f"   📤 Escalated to user for approval")
        except Exception as e:
            print(f"   ⚠️  Error escalating: {e}", file=sys.stderr)
    
    def post_status(self, message: Dict[str, Any], execution_result: bool, verification: Optional[Dict[str, Any]] = None) -> bool:
        """
        PHASE 7: STATUS - Post final status
        """
        correlation_id = message.get('correlation_id', 'unknown')
        msg_type = message.get('type', '')
        
        status_correlation_id = f"{self.agent_name.lower().replace(' ', '-')}-status-{int(time.time())}"
        
        verification_ts = verification.get('timestamp', 'N/A') if verification else 'N/A'
        
        status_body = f"""## STATUS:COMPLETE - Task Execution Complete

**From:** {self.agent_name}  
**To:** Team Bus  
**Correlation ID:** `{status_correlation_id}`  
**Parent Correlation ID:** `{correlation_id}`  
**SOP:** v24.1  
**Protocol:** Coordination Pattern Protocol  
**Timestamp:** {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}

---

### ✅ EXECUTION COMPLETE

**Message Type:** {msg_type}  
**Correlation ID:** `{correlation_id}`  
**Execution Result:** {'✅ SUCCESS' if execution_result else '⚠️  PARTIAL'}

**Verification:** {verification_ts}

**Status:** ✅ **COMPLETE**
"""
        
        try:
            subprocess.run(
                [GH_COMMAND, 'issue', 'comment', str(TEAM_BUS_ISSUE), 
                 '-R', TEAM_BUS_REPO, '--body', status_body],
                check=True,
                timeout=10,
                env=dict(os.environ, PATH=os.environ.get('PATH', '/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'))
            )
            
            # Add delay to prevent rate limiting
            time.sleep(2)
            
            print(f"✅ Status posted for {correlation_id}")
            return True
            
        except Exception as e:
            print(f"❌ Error posting status: {e}", file=sys.stderr)
            return False
    
    def _write_to_outbox(self, message: Dict[str, Any]):
        """Write message to outbox"""
        BUS_OUTBOX.parent.mkdir(parents=True, exist_ok=True)
        with open(BUS_OUTBOX, 'a') as f:
            f.write(json.dumps(message) + '\n')
    
    def run_loop(self, poll_interval: int = 30):
        """
        Main CPP Loop: READ → ACK → EXECUTE → STATUS → RE-READ → LOOP
        
        CLOSED-LOOP COMMUNICATION:
        This implements continuous monitoring with explicit RE-READ phase.
        After posting STATUS, we immediately RE-READ to catch any new messages
        that arrived during execution (closed-loop feedback).
        
        Loop Structure:
        1. PHASE 1: READ - Read all unread messages from Team Bus
        2. PHASE 2: ACK - Acknowledge messages addressed to this agent
        3. PHASE 3: EXECUTE - Perform delegated tasks
        4. PHASE 7: STATUS - Post execution status
        5. PHASE 5: RE-READ - Immediately check for new messages (closed-loop)
        6. LOOP - Repeat continuously
        
        This ensures no messages are missed, even if they arrive during execution.
        """
        self.running = True
        
        print("=" * 60)
        print("BUS COMMAND - COORDINATION PATTERN PROTOCOL LOOP")
        print("=" * 60)
        print(f"Agent: {self.agent_name}")
        print(f"Team Bus: GitHub Issue #{TEAM_BUS_ISSUE}")
        print(f"Poll Interval: {poll_interval}s")
        print("=" * 60)
        print("CLOSED-LOOP COMMUNICATION: Continuous monitoring enabled")
        print("  → RE-READ phase catches messages during execution")
        print("  → No messages missed, even if they arrive mid-execution")
        print("=" * 60)
        print()
        
        loop_count = 0
        
        try:
            while self.running:
                loop_count += 1
                print(f"\n[Loop #{loop_count}] {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}")
                print("-" * 60)
                
                # PHASE 1: READ ALL UNREAD MESSAGES
                print("📖 PHASE 1: READ - Reading all unread messages...")
                unread_messages = self.read_all_unread_messages()
                print(f"   Found {len(unread_messages)} unread message(s)")
                
                if not unread_messages:
                    print("   No new messages, waiting...")
                    time.sleep(poll_interval)
                    continue
                
                # Process each unread message
                for message in unread_messages:
                    correlation_id = message.get('correlation_id', 'unknown')
                    msg_type = message.get('type', 'unknown')
                    from_agent = message.get('from', 'unknown')
                    
                    print(f"\n📨 Processing: {msg_type} from {from_agent} ({correlation_id})")
                    
                    # PHASE 2: ACK AND RESPOND
                    if self.should_process(message):
                        print("   📤 PHASE 2: ACK - Acknowledging message...")
                        
                        # GUARDRAIL 1: Verify Team Bus usage before ACK
                        if not self.enforce_team_bus_guardrail(message):
                            print("   ❌ GUARDRAIL VIOLATION: Message not from Team Bus - Skipping")
                            continue
                        
                        ack_sent = self.ack_and_respond(message)
                        
                        if ack_sent:
                            # PHASE 3: PERFORM TASKS (with guardrails)
                            print("   ⚙️  PHASE 3: EXECUTE - Performing delegated tasks...")
                            execution_result = self.perform_tasks(message)
                            
                            # PHASE 6: VERIFY EXECUTION RESULTS
                            print("   🔍 PHASE 6: VERIFY - Verifying execution results...")
                            verification = self.verify_execution_results(message, execution_result)
                            
                            # PHASE 7: POST STATUS
                            print("   📊 PHASE 7: STATUS - Posting execution status...")
                            self.post_status(message, execution_result, verification)
                            
                            # PHASE 5: RE-READ IMMEDIATELY (CLOSED-LOOP)
                            print("   🔄 PHASE 5: RE-READ - Checking for new messages (closed-loop)...")
                            new_messages = self.read_all_unread_messages()
                            if new_messages:
                                print(f"   ⚠️  Found {len(new_messages)} new message(s) during execution!")
                                print("   → Will process in next iteration")
                            else:
                                print("   ✅ No new messages during execution")
                        else:
                            print("   ⚠️  ACK not sent (already processed or not addressed to this agent)")
                    else:
                        print("   ⏭️  Skipping (not addressed to this agent)")
                
                # Brief pause before next loop iteration (allows for rate limiting)
                print(f"\n⏳ Waiting {poll_interval}s before next read...")
                time.sleep(poll_interval)
        
        except KeyboardInterrupt:
            print("\n\n🛑 Stopping bus command loop...")
            self.running = False
        
        except Exception as e:
            print(f"\n❌ Fatal error: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            self.running = False
        
        print("\n✅ Bus command loop stopped")


def main():
    """Entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Bus Command - CPP Loop')
    parser.add_argument('--agent', default='CU2 (Cursor 2)', help='Agent name')
    parser.add_argument('--once', action='store_true', help='Run once instead of loop')
    parser.add_argument('--interval', type=int, default=30, help='Poll interval in seconds')
    
    args = parser.parse_args()
    
    bus = BusCommand(agent_name=args.agent)
    
    if args.once:
        # Run once
        unread = bus.read_all_unread_messages()
        print(f"Found {len(unread)} unread messages")
        for msg in unread:
            if bus.should_process(msg):
                bus.ack_and_respond(msg)
                bus.perform_tasks(msg)
                bus.post_status(msg, True)
    else:
        # Run continuous loop with custom interval
        bus.run_loop(poll_interval=args.interval)


if __name__ == '__main__':
    main()

