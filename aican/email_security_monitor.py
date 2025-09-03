#!/usr/bin/env python3
"""
Email Security Monitor
Advanced security monitoring, threat detection, and audit logging for email maintenance system
"""

import json
import logging
import hashlib
import re
import time
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Any
from urllib.parse import urlparse
import sqlite3
from enum import Enum
import dns.resolver
import requests
from concurrent.futures import ThreadPoolExecutor


class ThreatLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SecurityAction(Enum):
    QUARANTINE = "quarantine"
    BLOCK = "block"
    FLAG = "flag"
    ALLOW = "allow"
    INVESTIGATE = "investigate"


class EmailSecurityMonitor:
    def __init__(self, config_path: str = None):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.config_path = (
            config_path or self.base_path / "config" / "email_maintenance_config.json"
        )

        # Directory setup
        self.data_dir = self.base_path / "data" / "email_security"
        self.logs_dir = self.base_path / "logs" / "email_security"
        self.quarantine_dir = self.data_dir / "quarantine"

        # Create directories
        for directory in [self.data_dir, self.logs_dir, self.quarantine_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        # Setup logging
        self.setup_logging()

        # Load configuration
        self.load_config()

        # Setup security database
        self.setup_security_database()

        # Initialize threat intelligence
        self.load_threat_intelligence()

        # Thread pool for concurrent security checks
        self.executor = ThreadPoolExecutor(max_workers=4)

        # Security caches
        self.domain_reputation_cache = {}
        self.url_analysis_cache = {}
        self.attachment_scan_cache = {}

        # Rate limiting for external API calls
        self.last_api_call = {}
        self.api_rate_limit = 1.0  # seconds between calls

    def setup_logging(self):
        """Setup comprehensive security logging"""
        log_file = (
            self.logs_dir / f"security_monitor_{datetime.now().strftime('%Y%m%d')}.log"
        )

        # Security-specific logger
        self.logger = logging.getLogger("EmailSecurity")
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            # File handler with detailed format
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(
                logging.Formatter(
                    "%(asctime)s - SECURITY - %(levelname)s - [%(funcName)s:%(lineno)d] - %(message)s"
                )
            )
            self.logger.addHandler(file_handler)

            # Console handler for critical alerts
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.WARNING)
            console_handler.setFormatter(
                logging.Formatter("🚨 SECURITY ALERT: %(levelname)s - %(message)s")
            )
            self.logger.addHandler(console_handler)

        # Audit logger (separate file for compliance)
        self.audit_logger = logging.getLogger("EmailSecurityAudit")
        self.audit_logger.setLevel(logging.INFO)

        if not self.audit_logger.handlers:
            audit_file = (
                self.logs_dir
                / f"security_audit_{datetime.now().strftime('%Y%m%d')}.log"
            )
            audit_handler = logging.FileHandler(audit_file)
            audit_handler.setFormatter(
                logging.Formatter("%(asctime)s - AUDIT - %(message)s")
            )
            self.audit_logger.addHandler(audit_handler)

    def load_config(self):
        """Load security configuration"""
        try:
            with open(self.config_path) as f:
                base_config = json.load(f)

            # Extract security configuration with defaults
            self.security_config = base_config.get("security", {})

            # Set default security settings
            default_security = {
                "phishing_detection": True,
                "suspicious_link_scanning": True,
                "sender_reputation_check": True,
                "attachment_safety_check": True,
                "threat_intelligence_enabled": True,
                "quarantine_suspicious_emails": True,
                "real_time_monitoring": True,
                "alert_thresholds": {
                    "phishing_score": 0.8,
                    "malware_score": 0.7,
                    "reputation_threshold": 0.3,
                },
                "blocked_domains": [],
                "blocked_senders": [],
                "whitelisted_domains": [],
                "whitelisted_senders": [],
            }

            self.security_config = {**default_security, **self.security_config}

        except FileNotFoundError:
            self.logger.error("Configuration file not found")
            raise

    def setup_security_database(self):
        """Setup security monitoring database"""
        self.db_path = self.data_dir / "security_monitor.db"
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.db_lock = threading.Lock()

        with self.db_lock:
            # Security incidents table
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS security_incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_id TEXT UNIQUE NOT NULL,
                    incident_type TEXT NOT NULL,
                    threat_level TEXT NOT NULL,
                    message_id TEXT,
                    sender TEXT,
                    recipient TEXT,
                    subject TEXT,
                    description TEXT,
                    indicators TEXT,
                    action_taken TEXT,
                    resolved BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    resolved_at TIMESTAMP NULL
                )
            """
            )

            # Threat intelligence table
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS threat_intelligence (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    indicator_type TEXT NOT NULL,
                    indicator_value TEXT NOT NULL,
                    threat_type TEXT NOT NULL,
                    confidence_score REAL NOT NULL,
                    source TEXT NOT NULL,
                    description TEXT,
                    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    active BOOLEAN DEFAULT TRUE
                )
            """
            )

            # Domain reputation table
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS domain_reputation (
                    domain TEXT PRIMARY KEY,
                    reputation_score REAL NOT NULL,
                    category TEXT,
                    last_checked TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    check_count INTEGER DEFAULT 1,
                    malicious_count INTEGER DEFAULT 0
                )
            """
            )

            # URL analysis table
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS url_analysis (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url_hash TEXT UNIQUE NOT NULL,
                    original_url TEXT NOT NULL,
                    safety_score REAL NOT NULL,
                    categories TEXT,
                    threat_types TEXT,
                    scan_results TEXT,
                    last_scanned TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # Security audit log
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS security_audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    actor_id TEXT,
                    target_resource TEXT,
                    action TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    details TEXT,
                    ip_address TEXT,
                    user_agent TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # Email quarantine table
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS quarantine_emails (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    quarantine_id TEXT UNIQUE NOT NULL,
                    message_id TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    recipient TEXT NOT NULL,
                    subject TEXT,
                    quarantine_reason TEXT NOT NULL,
                    threat_score REAL,
                    quarantine_file TEXT,
                    quarantined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    reviewed BOOLEAN DEFAULT FALSE,
                    released BOOLEAN DEFAULT FALSE,
                    deleted BOOLEAN DEFAULT FALSE
                )
            """
            )

            self.conn.commit()

    def load_threat_intelligence(self):
        """Load threat intelligence indicators"""
        # Initialize with known threat patterns
        default_threats = [
            {
                "indicator_type": "domain",
                "indicator_value": "suspicious-phishing-site.com",
                "threat_type": "phishing",
                "confidence_score": 0.9,
                "source": "internal",
                "description": "Known phishing domain",
            },
            {
                "indicator_type": "keyword",
                "indicator_value": "verify your account immediately",
                "threat_type": "phishing",
                "confidence_score": 0.8,
                "source": "pattern_analysis",
                "description": "Common phishing phrase",
            },
            {
                "indicator_type": "sender_pattern",
                "indicator_value": r".*@[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}",
                "threat_type": "suspicious",
                "confidence_score": 0.7,
                "source": "pattern_analysis",
                "description": "Email from IP address instead of domain",
            },
        ]

        with self.db_lock:
            for threat in default_threats:
                try:
                    self.conn.execute(
                        """
                        INSERT OR IGNORE INTO threat_intelligence 
                        (indicator_type, indicator_value, threat_type, confidence_score, source, description)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """,
                        (
                            threat["indicator_type"],
                            threat["indicator_value"],
                            threat["threat_type"],
                            threat["confidence_score"],
                            threat["source"],
                            threat["description"],
                        ),
                    )
                except Exception as e:
                    self.logger.error(f"Error loading threat intelligence: {e}")

            self.conn.commit()

    def analyze_email_security(self, email_data: Dict, account_type: str) -> Dict:
        """Comprehensive security analysis of email"""
        start_time = time.time()

        message_id = email_data.get("message_id", "")
        sender = email_data.get("sender", "")
        recipient = email_data.get("recipient", "")
        subject = email_data.get("subject", "")
        body = email_data.get("body", "")
        attachments = email_data.get("attachments", [])

        security_analysis = {
            "message_id": message_id,
            "analysis_timestamp": datetime.now().isoformat(),
            "threat_level": ThreatLevel.LOW.value,
            "security_score": 0.0,
            "threats_detected": [],
            "recommendations": [],
            "action_required": SecurityAction.ALLOW.value,
            "detailed_analysis": {},
        }

        try:
            # 1. Sender reputation analysis
            sender_analysis = self.analyze_sender_reputation(sender)
            security_analysis["detailed_analysis"]["sender"] = sender_analysis

            # 2. Content-based threat detection
            content_analysis = self.analyze_content_threats(subject, body)
            security_analysis["detailed_analysis"]["content"] = content_analysis

            # 3. URL and link analysis
            url_analysis = self.analyze_urls_in_content(body)
            security_analysis["detailed_analysis"]["urls"] = url_analysis

            # 4. Attachment security scan
            if attachments:
                attachment_analysis = self.analyze_attachments(attachments)
                security_analysis["detailed_analysis"][
                    "attachments"
                ] = attachment_analysis

            # 5. Header analysis
            header_analysis = self.analyze_email_headers(email_data)
            security_analysis["detailed_analysis"]["headers"] = header_analysis

            # 6. Domain reputation check
            sender_domain = self.extract_domain(sender)
            domain_analysis = self.analyze_domain_reputation(sender_domain)
            security_analysis["detailed_analysis"]["domain"] = domain_analysis

            # Calculate overall security score
            security_score = self.calculate_security_score(
                sender_analysis,
                content_analysis,
                url_analysis,
                attachment_analysis if attachments else {},
                header_analysis,
                domain_analysis,
            )

            security_analysis["security_score"] = security_score

            # Determine threat level and action
            threat_level, action_required = self.determine_threat_level_and_action(
                security_score
            )
            security_analysis["threat_level"] = threat_level.value
            security_analysis["action_required"] = action_required.value

            # Generate recommendations
            security_analysis["recommendations"] = (
                self.generate_security_recommendations(
                    security_analysis["detailed_analysis"]
                )
            )

            # Log security incident if necessary
            if threat_level in [ThreatLevel.HIGH, ThreatLevel.CRITICAL]:
                self.log_security_incident(email_data, security_analysis, account_type)

            # Take automatic action if configured
            if self.security_config.get("real_time_monitoring", True):
                self.take_security_action(email_data, security_analysis, account_type)

        except Exception as e:
            self.logger.error(f"Error during security analysis of {message_id}: {e}")
            security_analysis["error"] = str(e)

        finally:
            analysis_time = time.time() - start_time
            security_analysis["analysis_duration_seconds"] = round(analysis_time, 3)

        # Log audit trail
        self.log_security_audit(
            "email_security_analysis",
            account_type,
            message_id,
            "security_scan_completed",
            "success",
            security_analysis,
        )

        return security_analysis

    def analyze_sender_reputation(self, sender: str) -> Dict:
        """Analyze sender reputation and trustworthiness"""
        analysis = {
            "sender": sender,
            "reputation_score": 0.5,  # Neutral
            "is_whitelisted": False,
            "is_blacklisted": False,
            "risk_factors": [],
            "trust_indicators": [],
        }

        try:
            # Check whitelist/blacklist
            if sender in self.security_config.get("whitelisted_senders", []):
                analysis["is_whitelisted"] = True
                analysis["reputation_score"] = 1.0
                analysis["trust_indicators"].append("Sender is whitelisted")
                return analysis

            if sender in self.security_config.get("blocked_senders", []):
                analysis["is_blacklisted"] = True
                analysis["reputation_score"] = 0.0
                analysis["risk_factors"].append("Sender is blacklisted")
                return analysis

            # Extract domain for analysis
            domain = self.extract_domain(sender)

            # Check for suspicious patterns
            # IP address instead of domain
            if re.match(r".*@[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}", sender):
                analysis["risk_factors"].append(
                    "Sender uses IP address instead of domain"
                )
                analysis["reputation_score"] -= 0.3

            # Suspicious domain patterns
            suspicious_patterns = [
                r".*[0-9]{5,}.*",  # Long sequences of numbers
                r".*-[a-z]{1,2}-.*",  # Suspicious dashes
                r".*[a-z]{1}[0-9]{5,}.*",  # Letter followed by many numbers
            ]

            for pattern in suspicious_patterns:
                if re.match(pattern, domain, re.IGNORECASE):
                    analysis["risk_factors"].append(
                        f"Suspicious domain pattern: {pattern}"
                    )
                    analysis["reputation_score"] -= 0.2

            # Check domain age and reputation (simplified)
            domain_rep = self.get_domain_reputation(domain)
            analysis["reputation_score"] = (
                analysis["reputation_score"] + domain_rep
            ) / 2

            # Normalize score
            analysis["reputation_score"] = max(
                0.0, min(1.0, analysis["reputation_score"])
            )

        except Exception as e:
            self.logger.error(f"Error analyzing sender reputation for {sender}: {e}")
            analysis["error"] = str(e)

        return analysis

    def analyze_content_threats(self, subject: str, body: str) -> Dict:
        """Analyze email content for threats"""
        analysis = {
            "phishing_score": 0.0,
            "spam_score": 0.0,
            "malware_indicators": [],
            "social_engineering_indicators": [],
            "urgency_indicators": [],
            "content_risks": [],
        }

        try:
            text = f"{subject} {body}".lower()

            # Phishing detection patterns
            phishing_patterns = [
                (r"verify.*account.*immediately", 0.8, "Account verification urgency"),
                (r"suspended.*account.*click", 0.9, "Account suspension threat"),
                (
                    r"click.*here.*confirm.*identity",
                    0.8,
                    "Identity confirmation request",
                ),
                (r"urgent.*action.*required.*account", 0.7, "Urgent account action"),
                (r"security.*alert.*verify", 0.7, "Security alert verification"),
                (r"winner.*lottery.*claim.*prize", 0.9, "Lottery/prize scam"),
                (r"inheritance.*claim.*money", 0.9, "Inheritance scam"),
                (r"tax.*refund.*pending.*click", 0.8, "Tax refund scam"),
            ]

            for pattern, score, description in phishing_patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    analysis["phishing_score"] = max(analysis["phishing_score"], score)
                    analysis["social_engineering_indicators"].append(description)

            # Urgency indicators
            urgency_patterns = [
                "immediate",
                "urgent",
                "asap",
                "act now",
                "expires today",
                "limited time",
                "deadline",
                "hurry",
                "don't wait",
            ]

            urgency_count = sum(1 for pattern in urgency_patterns if pattern in text)
            if urgency_count > 2:
                analysis["urgency_indicators"].append(
                    f"Multiple urgency indicators: {urgency_count}"
                )
                analysis["phishing_score"] += 0.2

            # Suspicious links and attachments mentions
            if "click here" in text and "verify" in text:
                analysis["content_risks"].append("Verification link request")
                analysis["phishing_score"] += 0.3

            # Financial/credential harvesting
            financial_patterns = [
                "bank account",
                "credit card",
                "ssn",
                "social security",
                "password",
                "pin",
                "login",
                "payment",
            ]

            financial_count = sum(
                1 for pattern in financial_patterns if pattern in text
            )
            if financial_count > 2:
                analysis["content_risks"].append(
                    "Multiple financial/credential references"
                )
                analysis["phishing_score"] += 0.25

            # Check against threat intelligence
            threat_matches = self.check_threat_intelligence_content(text)
            for match in threat_matches:
                analysis["malware_indicators"].append(match["description"])
                analysis["phishing_score"] = max(
                    analysis["phishing_score"], match["confidence_score"]
                )

        except Exception as e:
            self.logger.error(f"Error analyzing content threats: {e}")
            analysis["error"] = str(e)

        return analysis

    def analyze_urls_in_content(self, body: str) -> Dict:
        """Analyze URLs in email content for threats"""
        analysis = {
            "urls_found": [],
            "suspicious_urls": [],
            "malicious_urls": [],
            "url_safety_scores": {},
            "redirect_chains": {},
            "overall_url_risk": 0.0,
        }

        try:
            # Extract URLs
            url_pattern = r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
            urls = re.findall(url_pattern, body)

            analysis["urls_found"] = urls

            for url in urls[:10]:  # Limit analysis to first 10 URLs
                try:
                    # Generate URL hash for caching
                    url_hash = hashlib.sha256(url.encode()).hexdigest()

                    # Check cache first
                    if url_hash in self.url_analysis_cache:
                        cached_result = self.url_analysis_cache[url_hash]
                        analysis["url_safety_scores"][url] = cached_result[
                            "safety_score"
                        ]
                        continue

                    # Analyze URL
                    url_safety = self.analyze_single_url(url)
                    analysis["url_safety_scores"][url] = url_safety["safety_score"]

                    if url_safety["safety_score"] < 0.5:
                        analysis["suspicious_urls"].append(url)

                    if url_safety["safety_score"] < 0.3:
                        analysis["malicious_urls"].append(url)

                    # Cache result
                    self.url_analysis_cache[url_hash] = url_safety

                    # Store in database
                    self.store_url_analysis(url_hash, url, url_safety)

                except Exception as e:
                    self.logger.error(f"Error analyzing URL {url}: {e}")
                    continue

            # Calculate overall URL risk
            if analysis["url_safety_scores"]:
                analysis["overall_url_risk"] = 1.0 - (
                    sum(analysis["url_safety_scores"].values())
                    / len(analysis["url_safety_scores"])
                )

        except Exception as e:
            self.logger.error(f"Error analyzing URLs in content: {e}")
            analysis["error"] = str(e)

        return analysis

    def analyze_single_url(self, url: str) -> Dict:
        """Analyze a single URL for safety"""
        safety_analysis = {
            "url": url,
            "safety_score": 0.5,  # Neutral
            "risk_factors": [],
            "categories": [],
            "domain_reputation": 0.5,
        }

        try:
            parsed_url = urlparse(url)
            domain = parsed_url.netloc

            # Domain-based analysis
            domain_rep = self.get_domain_reputation(domain)
            safety_analysis["domain_reputation"] = domain_rep
            safety_analysis["safety_score"] = domain_rep

            # Suspicious URL patterns
            suspicious_patterns = [
                (r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}", "IP address URL"),
                (r"[a-z0-9]{20,}", "Randomly generated domain"),
                (r".*-[0-9]{5,}.*", "Suspicious numbering pattern"),
                (r".*\.tk|\.ml|\.ga|\.cf", "Suspicious TLD"),
            ]

            for pattern, description in suspicious_patterns:
                if re.search(pattern, domain, re.IGNORECASE):
                    safety_analysis["risk_factors"].append(description)
                    safety_analysis["safety_score"] -= 0.2

            # URL shortener detection
            shorteners = ["bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly"]
            if any(shortener in domain for shortener in shorteners):
                safety_analysis["categories"].append("URL shortener")
                safety_analysis["safety_score"] -= 0.1

            # Normalize score
            safety_analysis["safety_score"] = max(
                0.0, min(1.0, safety_analysis["safety_score"])
            )

        except Exception as e:
            self.logger.error(f"Error analyzing URL {url}: {e}")
            safety_analysis["error"] = str(e)

        return safety_analysis

    def analyze_attachments(self, attachments: List[Dict]) -> Dict:
        """Analyze email attachments for security threats"""
        analysis = {
            "attachment_count": len(attachments),
            "suspicious_attachments": [],
            "malicious_attachments": [],
            "overall_attachment_risk": 0.0,
            "file_type_analysis": {},
        }

        try:
            dangerous_extensions = [
                ".exe",
                ".scr",
                ".bat",
                ".cmd",
                ".com",
                ".pif",
                ".vbs",
                ".js",
                ".jar",
                ".zip",
                ".rar",
                ".7z",
            ]

            suspicious_extensions = [
                ".doc",
                ".docx",
                ".xls",
                ".xlsx",
                ".ppt",
                ".pptx",
                ".pdf",
            ]

            total_risk = 0.0

            for attachment in attachments:
                filename = attachment.get("filename", "")
                file_size = attachment.get("size", 0)

                attachment_risk = 0.0

                # Check file extension
                file_ext = Path(filename).suffix.lower()

                if file_ext in dangerous_extensions:
                    attachment_risk = 0.9
                    analysis["malicious_attachments"].append(
                        {
                            "filename": filename,
                            "reason": f"Dangerous file type: {file_ext}",
                        }
                    )
                elif file_ext in suspicious_extensions:
                    attachment_risk = 0.4
                    analysis["suspicious_attachments"].append(
                        {
                            "filename": filename,
                            "reason": f"Potentially risky file type: {file_ext}",
                        }
                    )

                # Check file size (very large or very small files)
                if file_size > 50 * 1024 * 1024:  # > 50MB
                    attachment_risk += 0.2
                    analysis["suspicious_attachments"].append(
                        {"filename": filename, "reason": "Unusually large file size"}
                    )
                elif (
                    file_size < 100 and file_ext in dangerous_extensions
                ):  # < 100 bytes
                    attachment_risk += 0.3
                    analysis["suspicious_attachments"].append(
                        {
                            "filename": filename,
                            "reason": "Suspiciously small executable file",
                        }
                    )

                analysis["file_type_analysis"][filename] = {
                    "extension": file_ext,
                    "size": file_size,
                    "risk_score": attachment_risk,
                }

                total_risk += attachment_risk

            if attachments:
                analysis["overall_attachment_risk"] = total_risk / len(attachments)

        except Exception as e:
            self.logger.error(f"Error analyzing attachments: {e}")
            analysis["error"] = str(e)

        return analysis

    def analyze_email_headers(self, email_data: Dict) -> Dict:
        """Analyze email headers for security indicators"""
        analysis = {
            "header_anomalies": [],
            "authentication_status": {},
            "routing_analysis": {},
            "trust_score": 0.5,
        }

        try:
            headers = email_data.get("headers", {})

            # Check SPF, DKIM, DMARC
            spf_result = headers.get("Authentication-Results", "")
            if "spf=fail" in spf_result.lower():
                analysis["authentication_status"]["SPF"] = "FAIL"
                analysis["header_anomalies"].append("SPF authentication failed")
                analysis["trust_score"] -= 0.3
            elif "spf=pass" in spf_result.lower():
                analysis["authentication_status"]["SPF"] = "PASS"
                analysis["trust_score"] += 0.1

            if "dkim=fail" in spf_result.lower():
                analysis["authentication_status"]["DKIM"] = "FAIL"
                analysis["header_anomalies"].append("DKIM authentication failed")
                analysis["trust_score"] -= 0.2
            elif "dkim=pass" in spf_result.lower():
                analysis["authentication_status"]["DKIM"] = "PASS"
                analysis["trust_score"] += 0.1

            # Check for suspicious routing
            received_headers = headers.get("Received", [])
            if isinstance(received_headers, str):
                received_headers = [received_headers]

            for received in received_headers:
                if re.search(
                    r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}", received
                ):
                    analysis["routing_analysis"]["suspicious_ip"] = True
                    analysis["header_anomalies"].append(
                        "Email routed through suspicious IP"
                    )
                    analysis["trust_score"] -= 0.1

            # Normalize trust score
            analysis["trust_score"] = max(0.0, min(1.0, analysis["trust_score"]))

        except Exception as e:
            self.logger.error(f"Error analyzing email headers: {e}")
            analysis["error"] = str(e)

        return analysis

    def analyze_domain_reputation(self, domain: str) -> Dict:
        """Analyze domain reputation"""
        analysis = {
            "domain": domain,
            "reputation_score": 0.5,
            "category": "unknown",
            "risk_indicators": [],
            "trust_indicators": [],
        }

        try:
            # Check whitelist/blacklist
            if domain in self.security_config.get("whitelisted_domains", []):
                analysis["reputation_score"] = 1.0
                analysis["category"] = "whitelisted"
                analysis["trust_indicators"].append("Domain is whitelisted")
                return analysis

            if domain in self.security_config.get("blocked_domains", []):
                analysis["reputation_score"] = 0.0
                analysis["category"] = "blacklisted"
                analysis["risk_indicators"].append("Domain is blacklisted")
                return analysis

            # Get cached reputation
            reputation = self.get_domain_reputation(domain)
            analysis["reputation_score"] = reputation

            # Categorize based on score
            if reputation > 0.8:
                analysis["category"] = "trusted"
            elif reputation > 0.6:
                analysis["category"] = "neutral"
            elif reputation > 0.3:
                analysis["category"] = "suspicious"
            else:
                analysis["category"] = "malicious"

        except Exception as e:
            self.logger.error(f"Error analyzing domain reputation for {domain}: {e}")
            analysis["error"] = str(e)

        return analysis

    def get_domain_reputation(self, domain: str) -> float:
        """Get domain reputation score"""
        try:
            # Check cache first
            if domain in self.domain_reputation_cache:
                cached_data = self.domain_reputation_cache[domain]
                if (
                    datetime.now() - cached_data["timestamp"]
                ).seconds < 3600:  # 1 hour cache
                    return cached_data["score"]

            # Check database
            with self.db_lock:
                cursor = self.conn.execute(
                    "SELECT reputation_score FROM domain_reputation WHERE domain = ?",
                    (domain,),
                )
                result = cursor.fetchone()

            if result:
                score = result[0]
            else:
                # Default neutral score for unknown domains
                score = 0.5

                # Store in database
                with self.db_lock:
                    self.conn.execute(
                        """
                        INSERT OR REPLACE INTO domain_reputation 
                        (domain, reputation_score, category)
                        VALUES (?, ?, ?)
                    """,
                        (domain, score, "unknown"),
                    )
                    self.conn.commit()

            # Cache result
            self.domain_reputation_cache[domain] = {
                "score": score,
                "timestamp": datetime.now(),
            }

            return score

        except Exception as e:
            self.logger.error(f"Error getting domain reputation for {domain}: {e}")
            return 0.5

    def calculate_security_score(
        self,
        sender_analysis: Dict,
        content_analysis: Dict,
        url_analysis: Dict,
        attachment_analysis: Dict,
        header_analysis: Dict,
        domain_analysis: Dict,
    ) -> float:
        """Calculate overall security score"""
        try:
            # Weighted scoring
            weights = {
                "sender": 0.2,
                "content": 0.25,
                "urls": 0.2,
                "attachments": 0.15,
                "headers": 0.1,
                "domain": 0.1,
            }

            scores = {
                "sender": 1.0 - sender_analysis.get("reputation_score", 0.5),
                "content": max(
                    content_analysis.get("phishing_score", 0.0),
                    content_analysis.get("spam_score", 0.0),
                ),
                "urls": url_analysis.get("overall_url_risk", 0.0),
                "attachments": attachment_analysis.get("overall_attachment_risk", 0.0),
                "headers": 1.0 - header_analysis.get("trust_score", 0.5),
                "domain": 1.0 - domain_analysis.get("reputation_score", 0.5),
            }

            # Calculate weighted average
            total_score = sum(
                scores[component] * weights[component] for component in weights
            )

            return max(0.0, min(1.0, total_score))

        except Exception as e:
            self.logger.error(f"Error calculating security score: {e}")
            return 0.5

    def determine_threat_level_and_action(
        self, security_score: float
    ) -> Tuple[ThreatLevel, SecurityAction]:
        """Determine threat level and required action based on security score"""
        thresholds = self.security_config.get("alert_thresholds", {})

        if security_score >= 0.9:
            return ThreatLevel.CRITICAL, SecurityAction.QUARANTINE
        elif security_score >= 0.7:
            return ThreatLevel.HIGH, SecurityAction.BLOCK
        elif security_score >= 0.5:
            return ThreatLevel.MEDIUM, SecurityAction.FLAG
        elif security_score >= 0.3:
            return ThreatLevel.LOW, SecurityAction.INVESTIGATE
        else:
            return ThreatLevel.LOW, SecurityAction.ALLOW

    def generate_security_recommendations(self, detailed_analysis: Dict) -> List[str]:
        """Generate security recommendations based on analysis"""
        recommendations = []

        try:
            # Sender-based recommendations
            sender_analysis = detailed_analysis.get("sender", {})
            if sender_analysis.get("reputation_score", 1.0) < 0.3:
                recommendations.append("Consider blocking this sender")

            if sender_analysis.get("risk_factors"):
                recommendations.append("Verify sender identity before taking action")

            # Content-based recommendations
            content_analysis = detailed_analysis.get("content", {})
            if content_analysis.get("phishing_score", 0.0) > 0.7:
                recommendations.append(
                    "High phishing risk - do not click links or provide information"
                )

            if content_analysis.get("social_engineering_indicators"):
                recommendations.append(
                    "Email contains social engineering tactics - exercise extreme caution"
                )

            # URL-based recommendations
            url_analysis = detailed_analysis.get("urls", {})
            if url_analysis.get("malicious_urls"):
                recommendations.append(
                    "Contains malicious URLs - do not click any links"
                )

            if url_analysis.get("suspicious_urls"):
                recommendations.append(
                    "Contains suspicious URLs - verify destinations before clicking"
                )

            # Attachment-based recommendations
            attachment_analysis = detailed_analysis.get("attachments", {})
            if attachment_analysis.get("malicious_attachments"):
                recommendations.append("Contains dangerous attachments - do not open")

            if attachment_analysis.get("suspicious_attachments"):
                recommendations.append("Scan attachments before opening")

        except Exception as e:
            self.logger.error(f"Error generating security recommendations: {e}")
            recommendations.append(
                "Unable to generate recommendations - manual review required"
            )

        return recommendations

    def take_security_action(
        self, email_data: Dict, security_analysis: Dict, account_type: str
    ):
        """Take automated security action based on analysis"""
        action = security_analysis.get("action_required", SecurityAction.ALLOW.value)
        message_id = email_data.get("message_id", "")

        try:
            if action == SecurityAction.QUARANTINE.value:
                self.quarantine_email(email_data, security_analysis, account_type)
            elif action == SecurityAction.BLOCK.value:
                self.block_email(email_data, security_analysis, account_type)
            elif action == SecurityAction.FLAG.value:
                self.flag_email(email_data, security_analysis, account_type)

            # Log action taken
            self.log_security_audit(
                "automated_security_action",
                account_type,
                message_id,
                action,
                "success",
                {"action_details": security_analysis},
            )

        except Exception as e:
            self.logger.error(f"Error taking security action for {message_id}: {e}")
            self.log_security_audit(
                "automated_security_action",
                account_type,
                message_id,
                action,
                "error",
                {"error": str(e)},
            )

    def quarantine_email(
        self, email_data: Dict, security_analysis: Dict, account_type: str
    ):
        """Quarantine suspicious email"""
        quarantine_id = f"Q_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(email_data.get('message_id', ''))}"

        # Save quarantined email data
        quarantine_file = self.quarantine_dir / f"{quarantine_id}.json"

        quarantine_data = {
            "quarantine_id": quarantine_id,
            "email_data": email_data,
            "security_analysis": security_analysis,
            "account_type": account_type,
            "quarantined_at": datetime.now().isoformat(),
            "status": "quarantined",
        }

        with open(quarantine_file, "w") as f:
            json.dump(quarantine_data, f, indent=2)

        # Log in database
        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO quarantine_emails 
                (quarantine_id, message_id, sender, recipient, subject, 
                 quarantine_reason, threat_score, quarantine_file)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    quarantine_id,
                    email_data.get("message_id", ""),
                    email_data.get("sender", ""),
                    email_data.get("recipient", ""),
                    email_data.get("subject", ""),
                    f"Security score: {security_analysis.get('security_score', 0.0)}",
                    security_analysis.get("security_score", 0.0),
                    str(quarantine_file),
                ),
            )
            self.conn.commit()

        self.logger.warning(f"Email quarantined: {quarantine_id}")

    def block_email(self, email_data: Dict, security_analysis: Dict, account_type: str):
        """Block email and sender"""
        sender = email_data.get("sender", "")

        # Add sender to temporary block list (could be implemented)
        self.logger.warning(f"Email blocked from sender: {sender}")

        # Update sender reputation
        self.update_sender_reputation(sender, malicious=True)

    def flag_email(self, email_data: Dict, security_analysis: Dict, account_type: str):
        """Flag email for review"""
        message_id = email_data.get("message_id", "")
        self.logger.info(f"Email flagged for review: {message_id}")

        # Could implement flagging mechanism here

    def log_security_incident(
        self, email_data: Dict, security_analysis: Dict, account_type: str
    ):
        """Log security incident"""
        incident_id = f"INC_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(email_data.get('message_id', ''))}"

        threat_level = security_analysis.get("threat_level", ThreatLevel.LOW.value)

        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO security_incidents 
                (incident_id, incident_type, threat_level, message_id, sender, 
                 recipient, subject, description, indicators, action_taken)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    incident_id,
                    "email_threat_detection",
                    threat_level,
                    email_data.get("message_id", ""),
                    email_data.get("sender", ""),
                    email_data.get("recipient", ""),
                    email_data.get("subject", ""),
                    f"Security analysis detected threats with score {security_analysis.get('security_score', 0.0)}",
                    json.dumps(security_analysis.get("threats_detected", [])),
                    security_analysis.get(
                        "action_required", SecurityAction.ALLOW.value
                    ),
                ),
            )
            self.conn.commit()

        self.logger.warning(f"Security incident logged: {incident_id}")

    def log_security_audit(
        self,
        event_type: str,
        actor_id: str,
        target_resource: str,
        action: str,
        outcome: str,
        details: Dict,
    ):
        """Log security audit event"""
        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO security_audit_log 
                (event_type, actor_id, target_resource, action, outcome, details)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    event_type,
                    actor_id,
                    target_resource,
                    action,
                    outcome,
                    json.dumps(details),
                ),
            )
            self.conn.commit()

        # Also log to audit logger
        self.audit_logger.info(
            f"{event_type} - {actor_id} - {action} on {target_resource} - {outcome}"
        )

    def update_sender_reputation(self, sender: str, malicious: bool = False):
        """Update sender reputation based on security analysis"""
        try:
            with self.db_lock:
                cursor = self.conn.execute(
                    "SELECT reputation_score, check_count, malicious_count FROM domain_reputation WHERE domain = ?",
                    (self.extract_domain(sender),),
                )
                result = cursor.fetchone()

                if result:
                    reputation_score, check_count, malicious_count = result
                    new_check_count = check_count + 1
                    new_malicious_count = malicious_count + (1 if malicious else 0)

                    # Recalculate reputation
                    if malicious:
                        new_reputation = max(0.1, reputation_score - 0.2)
                    else:
                        new_reputation = min(1.0, reputation_score + 0.05)

                    self.conn.execute(
                        """
                        UPDATE domain_reputation 
                        SET reputation_score = ?, check_count = ?, malicious_count = ?, last_checked = CURRENT_TIMESTAMP
                        WHERE domain = ?
                    """,
                        (
                            new_reputation,
                            new_check_count,
                            new_malicious_count,
                            self.extract_domain(sender),
                        ),
                    )
                else:
                    # New sender
                    initial_reputation = 0.2 if malicious else 0.7
                    self.conn.execute(
                        """
                        INSERT INTO domain_reputation 
                        (domain, reputation_score, check_count, malicious_count)
                        VALUES (?, ?, 1, ?)
                    """,
                        (
                            self.extract_domain(sender),
                            initial_reputation,
                            1 if malicious else 0,
                        ),
                    )

                self.conn.commit()

        except Exception as e:
            self.logger.error(f"Error updating sender reputation for {sender}: {e}")

    # Utility methods
    def extract_domain(self, email_address: str) -> str:
        """Extract domain from email address"""
        try:
            return email_address.split("@")[1].lower()
        except:
            return email_address.lower()

    def check_threat_intelligence_content(self, content: str) -> List[Dict]:
        """Check content against threat intelligence indicators"""
        matches = []

        try:
            with self.db_lock:
                cursor = self.conn.execute(
                    """
                    SELECT indicator_value, threat_type, confidence_score, description 
                    FROM threat_intelligence 
                    WHERE active = TRUE AND indicator_type = 'keyword'
                """
                )

                keywords = cursor.fetchall()

            for indicator_value, threat_type, confidence_score, description in keywords:
                if indicator_value.lower() in content.lower():
                    matches.append(
                        {
                            "indicator": indicator_value,
                            "threat_type": threat_type,
                            "confidence_score": confidence_score,
                            "description": description,
                        }
                    )

        except Exception as e:
            self.logger.error(f"Error checking threat intelligence: {e}")

        return matches

    def store_url_analysis(self, url_hash: str, url: str, analysis: Dict):
        """Store URL analysis results in database"""
        try:
            with self.db_lock:
                self.conn.execute(
                    """
                    INSERT OR REPLACE INTO url_analysis 
                    (url_hash, original_url, safety_score, categories, threat_types, scan_results)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        url_hash,
                        url,
                        analysis.get("safety_score", 0.5),
                        json.dumps(analysis.get("categories", [])),
                        json.dumps(analysis.get("risk_factors", [])),
                        json.dumps(analysis),
                    ),
                )
                self.conn.commit()

        except Exception as e:
            self.logger.error(f"Error storing URL analysis: {e}")

    def get_security_dashboard_data(self) -> Dict:
        """Get security dashboard data"""
        dashboard_data = {
            "timestamp": datetime.now().isoformat(),
            "threat_summary": {},
            "recent_incidents": [],
            "quarantine_status": {},
            "reputation_stats": {},
            "system_status": "active",
        }

        try:
            with self.db_lock:
                # Threat level summary
                cursor = self.conn.execute(
                    """
                    SELECT threat_level, COUNT(*) 
                    FROM security_incidents 
                    WHERE created_at > datetime('now', '-7 days')
                    GROUP BY threat_level
                """
                )
                dashboard_data["threat_summary"] = dict(cursor.fetchall())

                # Recent incidents
                cursor = self.conn.execute(
                    """
                    SELECT incident_id, incident_type, threat_level, sender, subject, created_at
                    FROM security_incidents 
                    WHERE created_at > datetime('now', '-24 hours')
                    ORDER BY created_at DESC 
                    LIMIT 10
                """
                )

                dashboard_data["recent_incidents"] = [
                    {
                        "incident_id": row[0],
                        "incident_type": row[1],
                        "threat_level": row[2],
                        "sender": row[3],
                        "subject": row[4],
                        "created_at": row[5],
                    }
                    for row in cursor.fetchall()
                ]

                # Quarantine status
                cursor = self.conn.execute(
                    """
                    SELECT 
                        COUNT(*) as total,
                        SUM(CASE WHEN reviewed = 0 THEN 1 ELSE 0 END) as pending_review,
                        SUM(CASE WHEN released = 1 THEN 1 ELSE 0 END) as released,
                        SUM(CASE WHEN deleted = 1 THEN 1 ELSE 0 END) as deleted
                    FROM quarantine_emails
                """
                )

                quar_stats = cursor.fetchone()
                dashboard_data["quarantine_status"] = {
                    "total": quar_stats[0],
                    "pending_review": quar_stats[1],
                    "released": quar_stats[2],
                    "deleted": quar_stats[3],
                }

        except Exception as e:
            self.logger.error(f"Error getting security dashboard data: {e}")
            dashboard_data["error"] = str(e)

        return dashboard_data

    def cleanup_old_data(self, days_old: int = 30):
        """Clean up old security data"""
        cutoff_date = datetime.now() - timedelta(days=days_old)

        try:
            with self.db_lock:
                # Clean up old incidents
                self.conn.execute(
                    "DELETE FROM security_incidents WHERE created_at < ? AND resolved = TRUE",
                    (cutoff_date.isoformat(),),
                )

                # Clean up old audit logs
                self.conn.execute(
                    "DELETE FROM security_audit_log WHERE timestamp < ?",
                    (cutoff_date.isoformat(),),
                )

                # Clean up old URL analysis
                self.conn.execute(
                    "DELETE FROM url_analysis WHERE last_scanned < ?",
                    (cutoff_date.isoformat(),),
                )

                self.conn.commit()

            self.logger.info(f"Cleaned up security data older than {days_old} days")

        except Exception as e:
            self.logger.error(f"Error cleaning up old security data: {e}")

    def shutdown(self):
        """Graceful shutdown"""
        self.logger.info("Shutting down Email Security Monitor")
        self.executor.shutdown(wait=True)
        self.conn.close()
