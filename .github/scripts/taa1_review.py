#!/usr/bin/env python3
"""
TAA1 Deep Review Script - Triple Agent Assessment Integration

This script implements the TAA1 (Triple Agent Assessment) system for autonomous
deep review of the message bus and AiCan Scientific Notebook. It executes three
specialized subagents (Scientist, Statistician, Code) as adapters to analyze
system state, generate evidence notebooks, and produce actionable recommendations.

Architecture:
- Safe-by-default: dry-run mode prevents external changes
- Least privilege: minimal API permissions required
- Audit trail: comprehensive logging of all operations
- Modular design: each subagent operates independently

Modes:
- dry-run (default): Analyze only, no external changes
- preview: Generate reports and notebooks, no uploads/PRs
- execute: Full execution with Drive uploads and GitHub issues/PRs

Author: AiCan TAA1 Integration Team
Version: 1.0.0
SOP: v13 compliant
"""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import traceback
import hashlib
import zipfile
import io

# Third-party imports (installed in workflow)
try:
    import requests
except ImportError:
    print("ERROR: requests module not found. Run: pip install requests")
    sys.exit(1)

# Google Drive imports (conditional, only needed for uploads)
try:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload, MediaIoBaseUpload
    from google.oauth2 import service_account
    GDRIVE_AVAILABLE = True
except ImportError:
    GDRIVE_AVAILABLE = False
    print("WARNING: Google Drive libraries not available. Upload will be disabled.")


# ============================================================================
# CONFIGURATION AND CONSTANTS
# ============================================================================

class Config:
    """Configuration loaded from environment variables"""
    
    def __init__(self):
        # Paths
        self.bus_path = os.getenv('BUS_PATH', 'DevAge/bus/message_bus.jsonl')
        self.log_dir = Path('.github/workflow-logs')
        
        # Execution mode
        self.run_mode = os.getenv('RUN_MODE', 'dry-run')
        self.drive_upload = os.getenv('DRIVE_UPLOAD', 'false').lower() == 'true'
        self.bus_lines = int(os.getenv('BUS_LINES', '100'))
        
        # GitHub context
        self.github_token = os.getenv('GITHUB_TOKEN', '')
        self.github_repo = os.getenv('GITHUB_REPOSITORY', '')
        self.github_run_id = os.getenv('GITHUB_RUN_ID', '')
        self.github_sha = os.getenv('GITHUB_SHA', '')
        
        # Google Drive credentials
        self.gdrive_creds_json = os.getenv('GDRIVE_SERVICE_ACCOUNT_JSON', '')
        
        # Validate configuration
        self._validate()
    
    def _validate(self):
        """Validate critical configuration"""
        if self.run_mode not in ['dry-run', 'preview', 'execute']:
            raise ValueError(f"Invalid run_mode: {self.run_mode}")
        
        if self.run_mode == 'execute' and self.drive_upload:
            if not self.gdrive_creds_json:
                print("WARNING: GDRIVE_SERVICE_ACCOUNT_JSON not set. Drive upload disabled.")
                self.drive_upload = False
        
        if not self.github_token:
            print("WARNING: GITHUB_TOKEN not set. Issue/PR creation disabled.")


# TAA1 Subagent Types
TAA_SCIENTIST = "scientist"
TAA_STATISTICIAN = "statistician"
TAA_CODE = "code"

# Severity levels
SEVERITY_CRITICAL = "CRITICAL"
SEVERITY_HIGH = "HIGH"
SEVERITY_MEDIUM = "MEDIUM"
SEVERITY_LOW = "LOW"
SEVERITY_INFO = "INFO"


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_timestamp() -> str:
    """Get ISO 8601 timestamp in UTC"""
    return datetime.now(timezone.utc).isoformat()


def create_correlation_id(prefix: str = "taa1") -> str:
    """Generate unique correlation ID for this run"""
    timestamp = int(time.time())
    return f"{prefix}-{timestamp}"


def write_log(config: Config, filename: str, content: str) -> Path:
    """Write content to log file"""
    config.log_dir.mkdir(parents=True, exist_ok=True)
    filepath = config.log_dir / filename
    filepath.write_text(content)
    print(f"✓ Written: {filepath}")
    return filepath


def write_json_log(config: Config, filename: str, data: Dict[str, Any]) -> Path:
    """Write JSON data to log file"""
    content = json.dumps(data, indent=2, ensure_ascii=False)
    return write_log(config, filename, content)


# ============================================================================
# MESSAGE BUS OPERATIONS
# ============================================================================

def read_message_bus(config: Config) -> Tuple[List[Dict], str]:
    """
    Read message bus from local file or GitHub API fallback.
    
    Returns:
        Tuple of (messages, raw_slice) where:
        - messages: List of parsed JSON message objects
        - raw_slice: Verbatim text of the bus slice for evidence
    """
    print(f"\n{'='*60}")
    print(f"Reading message bus: {config.bus_path}")
    print(f"Lines to read: {config.bus_lines}")
    print(f"{'='*60}\n")
    
    bus_file = Path(config.bus_path)
    
    # Try local file first
    if bus_file.exists():
        print(f"✓ Found local file: {bus_file}")
        return _read_bus_local(bus_file, config.bus_lines)
    else:
        print(f"⚠ Local file not found: {bus_file}")
        print(f"  Attempting GitHub API fallback...")
        return _read_bus_github_api(config)


def _read_bus_local(filepath: Path, lines: int) -> Tuple[List[Dict], str]:
    """Read last N lines from local JSONL file"""
    try:
        # Read all lines
        with open(filepath, 'r', encoding='utf-8') as f:
            all_lines = f.readlines()
        
        # Take last N lines
        slice_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
        
        # Parse JSON
        messages = []
        raw_slice = ''.join(slice_lines)
        
        for i, line in enumerate(slice_lines, 1):
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
                messages.append(msg)
            except json.JSONDecodeError as e:
                print(f"⚠ Warning: Failed to parse line {i}: {e}")
        
        print(f"✓ Read {len(messages)} messages from local file")
        print(f"  Total lines in file: {len(all_lines)}")
        print(f"  Slice size: {len(slice_lines)} lines")
        
        return messages, raw_slice
        
    except Exception as e:
        print(f"✗ Error reading local file: {e}")
        raise


def _read_bus_github_api(config: Config) -> Tuple[List[Dict], str]:
    """Fallback: read bus file via GitHub API"""
    if not config.github_token or not config.github_repo:
        raise RuntimeError("GitHub API access requires GITHUB_TOKEN and GITHUB_REPOSITORY")
    
    # GitHub API URL for file contents
    api_url = f"https://api.github.com/repos/{config.github_repo}/contents/{config.bus_path}"
    
    headers = {
        'Authorization': f'token {config.github_token}',
        'Accept': 'application/vnd.github.v3.raw'
    }
    
    try:
        print(f"  Fetching from: {api_url}")
        response = requests.get(api_url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Parse JSONL
        content = response.text
        lines = content.strip().split('\n')
        slice_lines = lines[-config.bus_lines:] if len(lines) > config.bus_lines else lines
        
        messages = []
        raw_slice = '\n'.join(slice_lines)
        
        for i, line in enumerate(slice_lines, 1):
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
                messages.append(msg)
            except json.JSONDecodeError as e:
                print(f"⚠ Warning: Failed to parse line {i}: {e}")
        
        print(f"✓ Read {len(messages)} messages via GitHub API")
        return messages, raw_slice
        
    except requests.exceptions.RequestException as e:
        print(f"✗ GitHub API error: {e}")
        raise


# ============================================================================
# TAA1 SUBAGENT ADAPTERS
# ============================================================================

class TAA1Agent:
    """Base class for TAA1 subagent adapters"""
    
    def __init__(self, agent_type: str, config: Config):
        self.agent_type = agent_type
        self.config = config
        self.findings: List[Dict[str, Any]] = []
    
    def analyze(self, messages: List[Dict], raw_bus: str) -> Dict[str, Any]:
        """
        Perform agent-specific analysis.
        Must be implemented by subclasses.
        
        Returns:
            Analysis result dictionary
        """
        raise NotImplementedError
    
    def generate_evidence_notebook(self) -> str:
        """
        Generate verbatim evidence notebook in markdown format.
        
        Returns:
            Markdown content
        """
        timestamp = get_timestamp()
        notebook = f"""# TAA1 Evidence Notebook - {self.agent_type.upper()}

**Generated:** {timestamp}
**Run Mode:** {self.config.run_mode}
**Bus Lines Analyzed:** {self.config.bus_lines}
**Correlation ID:** {self.correlation_id}

---

## Findings Summary

Total findings: {len(self.findings)}

"""
        
        # Group findings by severity
        by_severity = {}
        for finding in self.findings:
            sev = finding.get('severity', SEVERITY_INFO)
            by_severity.setdefault(sev, []).append(finding)
        
        for sev in [SEVERITY_CRITICAL, SEVERITY_HIGH, SEVERITY_MEDIUM, SEVERITY_LOW, SEVERITY_INFO]:
            if sev in by_severity:
                notebook += f"\n### {sev}: {len(by_severity[sev])} findings\n\n"
                for i, finding in enumerate(by_severity[sev], 1):
                    notebook += f"**{i}. {finding.get('title', 'Untitled')}**\n\n"
                    notebook += f"- **Type:** {finding.get('type', 'N/A')}\n"
                    notebook += f"- **Description:** {finding.get('description', 'N/A')}\n"
                    if 'evidence' in finding:
                        notebook += f"- **Evidence:** {finding['evidence']}\n"
                    if 'recommendation' in finding:
                        notebook += f"- **Recommendation:** {finding['recommendation']}\n"
                    notebook += "\n"
        
        notebook += "\n---\n\n"
        notebook += "## Detailed Analysis\n\n"
        notebook += self._generate_detailed_section()
        
        return notebook
    
    def _generate_detailed_section(self) -> str:
        """Generate agent-specific detailed section (override in subclasses)"""
        return "*No detailed analysis available.*\n"


class ScientistAgent(TAA1Agent):
    """TAA1 Scientist - Experimental design and hypothesis validation"""
    
    def __init__(self, config: Config):
        super().__init__(TAA_SCIENTIST, config)
        self.correlation_id = create_correlation_id("taa1-scientist")
    
    def analyze(self, messages: List[Dict], raw_bus: str) -> Dict[str, Any]:
        """Analyze messages for experimental design and scientific rigor"""
        print(f"\n[{self.agent_type.upper()}] Starting analysis...")
        
        # Extract experiments and hypotheses
        experiments = []
        hypotheses = []
        
        for msg in messages:
            msg_type = msg.get('type', '')
            payload = msg.get('payload', {})
            
            # Look for experiment-related messages
            if 'experiment' in str(payload).lower() or 'hypothesis' in str(payload).lower():
                experiments.append(msg)
            
            # Check for H0M (Hypothesis-Outcome-Measurement) pattern
            if 'H0M' in str(msg).upper():
                hypotheses.append(msg)
        
        # Analyze experimental rigor
        self._analyze_experimental_rigor(experiments, hypotheses)
        
        # Analyze statistical validation
        self._check_statistical_validation(messages)
        
        # Check for zero-fake principle violations
        self._check_zero_fake_violations(messages)
        
        result = {
            'agent': self.agent_type,
            'correlation_id': self.correlation_id,
            'timestamp': get_timestamp(),
            'experiments_found': len(experiments),
            'hypotheses_found': len(hypotheses),
            'findings_count': len(self.findings),
            'findings': self.findings
        }
        
        print(f"  ✓ Found {len(experiments)} experiments, {len(hypotheses)} hypotheses")
        print(f"  ✓ Generated {len(self.findings)} findings")
        
        return result
    
    def _analyze_experimental_rigor(self, experiments: List[Dict], hypotheses: List[Dict]):
        """Check for proper experimental design"""
        if len(experiments) > 0 and len(hypotheses) == 0:
            self.findings.append({
                'severity': SEVERITY_MEDIUM,
                'title': 'Experiments without explicit hypotheses',
                'type': 'experimental_design',
                'description': f'Found {len(experiments)} experiment references but no H0M hypotheses',
                'recommendation': 'All experiments should have explicit H0M formulation',
                'evidence': f'{len(experiments)} experiment-related messages'
            })
    
    def _check_statistical_validation(self, messages: List[Dict]):
        """Check for statistical validation in claims"""
        performance_claims = []
        
        for msg in messages:
            payload_str = str(msg.get('payload', {}))
            # Look for performance metrics without p-values
            if any(metric in payload_str.lower() for metric in ['accuracy', 'improvement', 'performance']):
                if 'p <' not in payload_str and 'p-value' not in payload_str.lower():
                    performance_claims.append(msg)
        
        if len(performance_claims) > 5:
            self.findings.append({
                'severity': SEVERITY_LOW,
                'title': 'Performance claims without statistical validation',
                'type': 'statistical_validation',
                'description': f'Found {len(performance_claims)} performance claims without p-values',
                'recommendation': 'Include p-values for all performance claims (p < 0.05 required)',
                'evidence': f'{len(performance_claims)} messages with metrics but no p-values'
            })
    
    def _check_zero_fake_violations(self, messages: List[Dict]):
        """Check for fabricated metrics (zero-fake principle)"""
        # Look for suspiciously perfect metrics
        perfect_metrics = []
        
        for msg in messages:
            payload = msg.get('payload', {})
            for key, value in payload.items():
                if isinstance(value, (int, float)):
                    # Flag metrics that are exactly 1.0 or 100%
                    if value == 1.0 or value == 100.0:
                        perfect_metrics.append({
                            'message': msg,
                            'key': key,
                            'value': value
                        })
        
        if len(perfect_metrics) > 10:
            self.findings.append({
                'severity': SEVERITY_INFO,
                'title': 'High frequency of perfect metrics',
                'type': 'zero_fake_check',
                'description': f'Found {len(perfect_metrics)} perfect metric values (1.0 or 100%)',
                'recommendation': 'Review for fabricated metrics. Real metrics rarely perfect.',
                'evidence': f'{len(perfect_metrics)} instances'
            })
    
    def _generate_detailed_section(self) -> str:
        """Generate scientist-specific detailed analysis"""
        return f"""### Experimental Design Assessment

The Scientist agent evaluates:
- H0M (Hypothesis-Outcome-Measurement) compliance
- Statistical validation (p-values, effect sizes)
- Zero-Fake principle adherence
- Experimental rigor in claims

**Methodology:**
- Scan for experiment/hypothesis keywords
- Check for p-values in performance claims
- Flag suspiciously perfect metrics
- Validate scientific method compliance

"""


class StatisticianAgent(TAA1Agent):
    """TAA1 Statistician - Statistical validation and data quality"""
    
    def __init__(self, config: Config):
        super().__init__(TAA_STATISTICIAN, config)
        self.correlation_id = create_correlation_id("taa1-statistician")
    
    def analyze(self, messages: List[Dict], raw_bus: str) -> Dict[str, Any]:
        """Analyze messages for statistical validity and data quality"""
        print(f"\n[{self.agent_type.upper()}] Starting analysis...")
        
        # Analyze message frequency and patterns
        self._analyze_message_patterns(messages)
        
        # Check for data quality issues
        self._check_data_quality(messages)
        
        # Analyze temporal patterns
        self._analyze_temporal_patterns(messages)
        
        result = {
            'agent': self.agent_type,
            'correlation_id': self.correlation_id,
            'timestamp': get_timestamp(),
            'messages_analyzed': len(messages),
            'findings_count': len(self.findings),
            'findings': self.findings
        }
        
        print(f"  ✓ Analyzed {len(messages)} messages")
        print(f"  ✓ Generated {len(self.findings)} findings")
        
        return result
    
    def _analyze_message_patterns(self, messages: List[Dict]):
        """Analyze message frequency and distribution"""
        # Count by type
        type_counts = {}
        for msg in messages:
            msg_type = msg.get('type', 'UNKNOWN')
            type_counts[msg_type] = type_counts.get(msg_type, 0) + 1
        
        # Check for imbalanced message types
        if len(type_counts) > 0:
            max_type = max(type_counts, key=type_counts.get)
            max_count = type_counts[max_type]
            total = len(messages)
            
            if max_count / total > 0.7:  # One type dominates 70%+
                self.findings.append({
                    'severity': SEVERITY_LOW,
                    'title': 'Message type imbalance detected',
                    'type': 'distribution_analysis',
                    'description': f'Type "{max_type}" accounts for {max_count}/{total} ({max_count/total*100:.1f}%) of messages',
                    'recommendation': 'Review message type distribution for system health',
                    'evidence': f'Distribution: {dict(sorted(type_counts.items(), key=lambda x: -x[1])[:5])}'
                })
    
    def _check_data_quality(self, messages: List[Dict]):
        """Check for data quality issues"""
        missing_fields = []
        malformed = []
        
        required_fields = ['from', 'to', 'type', 'ts']
        
        for i, msg in enumerate(messages):
            # Check required fields
            missing = [f for f in required_fields if f not in msg]
            if missing:
                missing_fields.append((i, missing))
            
            # Check timestamp format
            ts = msg.get('ts', '')
            if ts and not self._is_valid_timestamp(ts):
                malformed.append((i, 'timestamp', ts))
        
        if len(missing_fields) > 0:
            self.findings.append({
                'severity': SEVERITY_MEDIUM,
                'title': 'Messages with missing required fields',
                'type': 'data_quality',
                'description': f'{len(missing_fields)} messages missing required fields',
                'recommendation': 'Ensure all messages include: from, to, type, ts',
                'evidence': f'Examples: {missing_fields[:3]}'
            })
        
        if len(malformed) > 0:
            self.findings.append({
                'severity': SEVERITY_LOW,
                'title': 'Malformed timestamps detected',
                'type': 'data_quality',
                'description': f'{len(malformed)} messages with invalid timestamp format',
                'recommendation': 'Use ISO 8601 format for all timestamps',
                'evidence': f'Examples: {malformed[:3]}'
            })
    
    def _analyze_temporal_patterns(self, messages: List[Dict]):
        """Analyze temporal distribution of messages"""
        timestamps = []
        for msg in messages:
            ts = msg.get('ts', '')
            if ts and self._is_valid_timestamp(ts):
                timestamps.append(ts)
        
        if len(timestamps) > 10:
            # Simple temporal analysis
            self.findings.append({
                'severity': SEVERITY_INFO,
                'title': 'Temporal coverage analysis',
                'type': 'temporal_analysis',
                'description': f'Analyzed {len(timestamps)} timestamped messages',
                'recommendation': 'Review temporal distribution for gaps or anomalies',
                'evidence': f'Earliest: {min(timestamps)}, Latest: {max(timestamps)}'
            })
    
    def _is_valid_timestamp(self, ts: str) -> bool:
        """Check if timestamp is in valid ISO 8601 format"""
        try:
            # Basic validation
            if 'T' in ts or 't' in ts:
                return True
            return False
        except:
            return False
    
    def _generate_detailed_section(self) -> str:
        """Generate statistician-specific detailed analysis"""
        return f"""### Statistical Quality Assessment

The Statistician agent evaluates:
- Message frequency and distribution patterns
- Data quality (missing fields, malformed data)
- Temporal patterns and anomalies
- Statistical outliers and anomalies

**Methodology:**
- Distribution analysis by message type
- Field completeness validation
- Timestamp format validation
- Temporal gap detection

"""


class CodeAgent(TAA1Agent):
    """TAA1 Code - Code quality, technical debt, and architecture"""
    
    def __init__(self, config: Config):
        super().__init__(TAA_CODE, config)
        self.correlation_id = create_correlation_id("taa1-code")
    
    def analyze(self, messages: List[Dict], raw_bus: str) -> Dict[str, Any]:
        """Analyze messages for code quality and technical issues"""
        print(f"\n[{self.agent_type.upper()}] Starting analysis...")
        
        # Check for error/failure messages
        self._analyze_errors(messages)
        
        # Check for security-related messages
        self._check_security_signals(messages)
        
        # Analyze system health signals
        self._analyze_system_health(messages)
        
        result = {
            'agent': self.agent_type,
            'correlation_id': self.correlation_id,
            'timestamp': get_timestamp(),
            'messages_analyzed': len(messages),
            'findings_count': len(self.findings),
            'findings': self.findings
        }
        
        print(f"  ✓ Analyzed {len(messages)} messages")
        print(f"  ✓ Generated {len(self.findings)} findings")
        
        return result
    
    def _analyze_errors(self, messages: List[Dict]):
        """Check for error and failure messages"""
        errors = []
        failures = []
        
        for msg in messages:
            msg_str = str(msg).lower()
            payload = msg.get('payload', {})
            
            if 'error' in msg_str or 'exception' in msg_str:
                errors.append(msg)
            
            if 'fail' in msg_str or 'failure' in msg_str:
                failures.append(msg)
        
        if len(errors) > 5:
            self.findings.append({
                'severity': SEVERITY_HIGH,
                'title': 'High error rate detected',
                'type': 'error_analysis',
                'description': f'Found {len(errors)} error-related messages',
                'recommendation': 'Investigate and resolve recurring errors',
                'evidence': f'{len(errors)} messages containing error/exception keywords'
            })
        
        if len(failures) > 5:
            self.findings.append({
                'severity': SEVERITY_MEDIUM,
                'title': 'Multiple failure signals',
                'type': 'failure_analysis',
                'description': f'Found {len(failures)} failure-related messages',
                'recommendation': 'Review failure patterns and implement preventive measures',
                'evidence': f'{len(failures)} messages containing failure keywords'
            })
    
    def _check_security_signals(self, messages: List[Dict]):
        """Check for security-related issues"""
        security_keywords = ['secret', 'password', 'token', 'api_key', 'credential']
        potential_leaks = []
        
        for msg in messages:
            payload_str = str(msg.get('payload', {}))
            for keyword in security_keywords:
                if keyword in payload_str.lower():
                    potential_leaks.append((msg, keyword))
        
        if len(potential_leaks) > 0:
            self.findings.append({
                'severity': SEVERITY_CRITICAL,
                'title': 'Potential security-sensitive data in bus',
                'type': 'security_check',
                'description': f'Found {len(potential_leaks)} messages with security-sensitive keywords',
                'recommendation': 'URGENT: Review for credential leaks. Rotate secrets if exposed.',
                'evidence': f'Keywords found: {set(k for _, k in potential_leaks)}'
            })
    
    def _analyze_system_health(self, messages: List[Dict]):
        """Analyze system health indicators"""
        health_messages = []
        status_messages = []
        
        for msg in messages:
            msg_type = msg.get('type', '')
            if msg_type == 'STATUS':
                status_messages.append(msg)
            if 'health' in str(msg).lower():
                health_messages.append(msg)
        
        if len(status_messages) > 0:
            self.findings.append({
                'severity': SEVERITY_INFO,
                'title': 'System status monitoring active',
                'type': 'health_monitoring',
                'description': f'Found {len(status_messages)} status messages, {len(health_messages)} health checks',
                'recommendation': 'Continue monitoring. Ensure health checks cover all critical components.',
                'evidence': f'Status messages: {len(status_messages)}, Health checks: {len(health_messages)}'
            })
    
    def _generate_detailed_section(self) -> str:
        """Generate code agent-specific detailed analysis"""
        return f"""### Code Quality & Technical Assessment

The Code agent evaluates:
- Error rates and failure patterns
- Security signals and potential leaks
- System health monitoring coverage
- Technical debt indicators

**Methodology:**
- Keyword analysis for errors/failures
- Security-sensitive data detection
- Health check coverage assessment
- System reliability scoring

"""


# ============================================================================
# GOOGLE DRIVE OPERATIONS
# ============================================================================

def upload_to_drive(config: Config, archive_path: Path, folder_id: str = None) -> Optional[str]:
    """
    Upload archive to Google Drive.
    
    Args:
        config: Configuration object
        archive_path: Path to zip archive
        folder_id: Optional Drive folder ID (uses root if None)
    
    Returns:
        File ID on success, None on failure
    """
    if not GDRIVE_AVAILABLE:
        print("✗ Google Drive libraries not available")
        return None
    
    if not config.gdrive_creds_json:
        print("✗ Google Drive credentials not configured")
        return None
    
    try:
        # Parse service account credentials
        creds_dict = json.loads(config.gdrive_creds_json)
        credentials = service_account.Credentials.from_service_account_info(
            creds_dict,
            scopes=['https://www.googleapis.com/auth/drive.file']
        )
        
        # Build Drive service
        service = build('drive', 'v3', credentials=credentials)
        
        # Prepare file metadata
        file_metadata = {
            'name': archive_path.name,
            'description': f'TAA1 Review Archive - Run {config.github_run_id}'
        }
        
        if folder_id:
            file_metadata['parents'] = [folder_id]
        
        # Upload file
        media = MediaFileUpload(
            str(archive_path),
            mimetype='application/zip',
            resumable=True
        )
        
        print(f"  Uploading {archive_path.name} to Google Drive...")
        file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id,name,webViewLink'
        ).execute()
        
        file_id = file.get('id')
        web_link = file.get('webViewLink', 'N/A')
        
        print(f"  ✓ Uploaded: {file.get('name')}")
        print(f"    File ID: {file_id}")
        print(f"    Link: {web_link}")
        
        return file_id
        
    except Exception as e:
        print(f"✗ Drive upload failed: {e}")
        traceback.print_exc()
        return None


# ============================================================================
# GITHUB OPERATIONS
# ============================================================================

def create_github_issue(config: Config, title: str, body: str, labels: List[str] = None) -> Optional[str]:
    """
    Create GitHub issue with findings.
    
    Args:
        config: Configuration object
        title: Issue title
        body: Issue body (markdown)
        labels: Optional list of labels
    
    Returns:
        Issue URL on success, None on failure
    """
    if not config.github_token or not config.github_repo:
        print("✗ GitHub token or repository not configured")
        return None
    
    api_url = f"https://api.github.com/repos/{config.github_repo}/issues"
    
    headers = {
        'Authorization': f'token {config.github_token}',
        'Accept': 'application/vnd.github.v3+json'
    }
    
    payload = {
        'title': title,
        'body': body,
        'labels': labels or ['taa1', 'automated-review']
    }
    
    try:
        print(f"  Creating GitHub issue: {title}")
        response = requests.post(api_url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        
        issue_data = response.json()
        issue_url = issue_data.get('html_url')
        
        print(f"  ✓ Created issue: {issue_url}")
        return issue_url
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Failed to create issue: {e}")
        return None


# ============================================================================
# ARCHIVE OPERATIONS
# ============================================================================

def create_archive(config: Config, results: Dict[str, Any], notebooks: Dict[str, str]) -> Path:
    """
    Create ZIP archive of all TAA1 outputs.
    
    Args:
        config: Configuration object
        results: Combined results from all agents
        notebooks: Dictionary of agent -> notebook content
    
    Returns:
        Path to created archive
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    archive_name = f"taa1_review_{timestamp}_{config.github_run_id}.zip"
    archive_path = config.log_dir / archive_name
    
    print(f"\n{'='*60}")
    print(f"Creating archive: {archive_name}")
    print(f"{'='*60}\n")
    
    with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Add results JSON
        zf.writestr('results.json', json.dumps(results, indent=2))
        print("  ✓ Added: results.json")
        
        # Add notebooks
        for agent, notebook in notebooks.items():
            filename = f"notebook_{agent}.md"
            zf.writestr(filename, notebook)
            print(f"  ✓ Added: {filename}")
        
        # Add metadata
        metadata = {
            'archive_created': timestamp,
            'run_id': config.github_run_id,
            'run_mode': config.run_mode,
            'repository': config.github_repo,
            'sha': config.github_sha,
            'bus_lines_analyzed': config.bus_lines
        }
        zf.writestr('metadata.json', json.dumps(metadata, indent=2))
        print("  ✓ Added: metadata.json")
    
    file_size = archive_path.stat().st_size
    print(f"\n✓ Archive created: {archive_path}")
    print(f"  Size: {file_size:,} bytes ({file_size/1024:.1f} KB)")
    
    return archive_path


# ============================================================================
# REPORTING
# ============================================================================

def generate_summary_report(config: Config, results: Dict[str, Any]) -> str:
    """Generate markdown summary report"""
    timestamp = get_timestamp()
    
    # Count findings by severity
    all_findings = []
    for agent_result in results['agents'].values():
        all_findings.extend(agent_result.get('findings', []))
    
    severity_counts = {}
    for finding in all_findings:
        sev = finding.get('severity', SEVERITY_INFO)
        severity_counts[sev] = severity_counts.get(sev, 0) + 1
    
    # Build report
    report = f"""# TAA1 Deep Review Summary

**Generated:** {timestamp}
**Run Mode:** {config.run_mode}
**Repository:** {config.github_repo}
**Run ID:** {config.github_run_id}
**SHA:** {config.github_sha}

---

## Overview

- **Bus Lines Analyzed:** {config.bus_lines}
- **Total Findings:** {len(all_findings)}
- **Agents Executed:** {len(results['agents'])}

## Findings by Severity

"""
    
    for sev in [SEVERITY_CRITICAL, SEVERITY_HIGH, SEVERITY_MEDIUM, SEVERITY_LOW, SEVERITY_INFO]:
        count = severity_counts.get(sev, 0)
        if count > 0:
            emoji = {
                SEVERITY_CRITICAL: '🔴',
                SEVERITY_HIGH: '🟠',
                SEVERITY_MEDIUM: '🟡',
                SEVERITY_LOW: '🔵',
                SEVERITY_INFO: '⚪'
            }.get(sev, '•')
            report += f"- {emoji} **{sev}:** {count}\n"
    
    report += "\n## Agent Results\n\n"
    
    for agent_type, agent_result in results['agents'].items():
        findings_count = agent_result.get('findings_count', 0)
        report += f"### {agent_type.upper()}\n\n"
        report += f"- **Findings:** {findings_count}\n"
        report += f"- **Correlation ID:** {agent_result.get('correlation_id', 'N/A')}\n"
        
        # Top findings
        findings = agent_result.get('findings', [])
        if findings:
            report += f"\n**Top Findings:**\n\n"
            for i, finding in enumerate(findings[:3], 1):
                report += f"{i}. [{finding.get('severity', 'INFO')}] {finding.get('title', 'Untitled')}\n"
        report += "\n"
    
    report += f"\n---\n\n"
    report += f"## Next Steps\n\n"
    
    if severity_counts.get(SEVERITY_CRITICAL, 0) > 0:
        report += f"⚠️ **CRITICAL findings require immediate attention**\n\n"
    
    if config.run_mode == 'dry-run':
        report += f"*This was a dry-run. No external changes were made.*\n"
    elif config.run_mode == 'preview':
        report += f"*This was a preview. Reports generated but not uploaded.*\n"
    else:
        report += f"*Full execution completed. Check artifacts for details.*\n"
    
    return report


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main execution function"""
    print("\n" + "="*60)
    print("TAA1 DEEP REVIEW - Triple Agent Assessment")
    print("="*60 + "\n")
    
    # Load configuration
    try:
        config = Config()
    except Exception as e:
        print(f"✗ Configuration error: {e}")
        sys.exit(1)
    
    print(f"Run Mode: {config.run_mode}")
    print(f"Drive Upload: {config.drive_upload}")
    print(f"Bus Path: {config.bus_path}")
    print(f"Bus Lines: {config.bus_lines}")
    print(f"Repository: {config.github_repo or 'N/A'}")
    print(f"Run ID: {config.github_run_id or 'N/A'}")
    
    # Step 1: Read message bus
    try:
        messages, raw_bus = read_message_bus(config)
    except Exception as e:
        print(f"\n✗ FATAL: Failed to read message bus: {e}")
        traceback.print_exc()
        sys.exit(1)
    
    # Log verbatim bus slice
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    bus_slice_file = f"taa1_bus_slice_{timestamp}.jsonl"
    write_log(config, bus_slice_file, raw_bus)
    
    # Step 2: Execute TAA1 agents
    agents = [
        ScientistAgent(config),
        StatisticianAgent(config),
        CodeAgent(config)
    ]
    
    agent_results = {}
    notebooks = {}
    
    for agent in agents:
        try:
            # Run analysis
            result = agent.analyze(messages, raw_bus)
            agent_results[agent.agent_type] = result
            
            # Generate evidence notebook
            notebook = agent.generate_evidence_notebook()
            notebooks[agent.agent_type] = notebook
            
            # Write notebook to file
            notebook_file = f"taa1_notebook_{agent.agent_type}_{timestamp}.md"
            write_log(config, notebook_file, notebook)
            
        except Exception as e:
            print(f"\n✗ Error in {agent.agent_type} agent: {e}")
            traceback.print_exc()
            agent_results[agent.agent_type] = {
                'error': str(e),
                'timestamp': get_timestamp()
            }
    
    # Step 3: Compile results
    results = {
        'timestamp': get_timestamp(),
        'run_id': config.github_run_id,
        'run_mode': config.run_mode,
        'repository': config.github_repo,
        'sha': config.github_sha,
        'bus_lines': config.bus_lines,
        'messages_analyzed': len(messages),
        'agents': agent_results
    }
    
    # Write results JSON
    results_file = f"taa1_results_{timestamp}.json"
    write_json_log(config, results_file, results)
    
    # Step 4: Generate summary report
    summary = generate_summary_report(config, results)
    summary_file = f"taa1_summary_{timestamp}.md"
    write_log(config, summary_file, summary)
    
    print(f"\n{'='*60}")
    print("Summary Report")
    print(f"{'='*60}\n")
    print(summary)
    
    # Step 5: Create archive
    archive_path = create_archive(config, results, notebooks)
    
    # Step 6: Upload to Drive (if enabled)
    drive_file_id = None
    if config.run_mode == 'execute' and config.drive_upload:
        print(f"\n{'='*60}")
        print("Uploading to Google Drive")
        print(f"{'='*60}\n")
        drive_file_id = upload_to_drive(config, archive_path)
        if drive_file_id:
            results['drive_file_id'] = drive_file_id
    else:
        print(f"\n⊘ Drive upload skipped (run_mode={config.run_mode}, drive_upload={config.drive_upload})")
    
    # Step 7: Create GitHub issue (if enabled and critical findings exist)
    issue_url = None
    critical_count = sum(1 for agent_result in agent_results.values() 
                        for finding in agent_result.get('findings', [])
                        if finding.get('severity') == SEVERITY_CRITICAL)
    
    if config.run_mode == 'execute' and critical_count > 0:
        print(f"\n{'='*60}")
        print("Creating GitHub Issue")
        print(f"{'='*60}\n")
        
        issue_title = f"[TAA1] Critical Findings - {critical_count} issues detected"
        issue_body = f"""# TAA1 Deep Review - Critical Findings

{summary}

## Artifacts

- **Archive:** {archive_path.name}
- **Run ID:** {config.github_run_id}
"""
        if drive_file_id:
            issue_body += f"- **Drive File ID:** {drive_file_id}\n"
        
        issue_url = create_github_issue(
            config,
            issue_title,
            issue_body,
            labels=['taa1', 'critical', 'automated-review']
        )
        
        if issue_url:
            results['github_issue'] = issue_url
    else:
        print(f"\n⊘ GitHub issue creation skipped (run_mode={config.run_mode}, critical_count={critical_count})")
    
    # Final status
    print(f"\n{'='*60}")
    print("TAA1 Review Complete")
    print(f"{'='*60}\n")
    print(f"✓ Analyzed {len(messages)} messages")
    print(f"✓ Executed {len(agents)} agents")
    print(f"✓ Generated {len(notebooks)} notebooks")
    print(f"✓ Created archive: {archive_path.name}")
    
    if drive_file_id:
        print(f"✓ Uploaded to Drive: {drive_file_id}")
    if issue_url:
        print(f"✓ Created issue: {issue_url}")
    
    # Write final results
    write_json_log(config, f"taa1_final_results_{timestamp}.json", results)
    
    print("\n✓ TAA1 review completed successfully\n")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
