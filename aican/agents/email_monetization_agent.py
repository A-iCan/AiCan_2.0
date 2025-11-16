#!/usr/bin/env python3
"""
Production Email Monetization Agent
Wraps gmail_product_agent.py with:
- Real-time cost tracking (per-action, per-user, conversation-based)
- Revenue modeling (SaaS, pay-per-action, subscription tiers)
- Industry best practices from Google, Salesforce, Microsoft, AWS

Based on 2025 industry research:
- Salesforce Agentforce: Flex Credits ($0.10/action), Digital Wallet tracking
- Microsoft Copilot: $20-$30/user/month, GPT-5 integration
- Google Gemini: Privacy-first, automated workflows, style matching
- AWS SES+Lambda: Graviton2 optimization, batch processing, free tier

Author: AiCan Team
Date: 2025-11-16
Version: 1.0.0 (Production)
"""

import asyncio
import json
import logging
import os
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from anthropic import Anthropic

# Import the existing Gmail Product Agent
try:
    from aican.agents.gmail_product_agent import (
        ActionType,
        AgentConfig,
        EmailCategory,
        EmailState,
        GmailProductAgent,
        Priority,
    )

    GMAIL_AGENT_AVAILABLE = True
except ImportError:
    GMAIL_AGENT_AVAILABLE = False
    logging.warning("Gmail Product Agent not available - running in test mode")


# ==================== PRICING & COST MODELS ====================


class PricingModel(str, Enum):
    """Pricing model types"""

    FREE_TIER = "free_tier"  # Free tier with limits
    PAY_PER_ACTION = "pay_per_action"  # $0.10 per action (Salesforce style)
    PER_USER_BASIC = "per_user_basic"  # $20/user/month (Microsoft Copilot style)
    PER_USER_PRO = "per_user_pro"  # $125/user/month (Salesforce Agentforce)
    PER_USER_ENTERPRISE = "per_user_enterprise"  # $550+/user/month
    CONVERSATION_BASED = "conversation_based"  # $2 per conversation


class CostCategory(str, Enum):
    """Cost categories for tracking"""

    LLM_INFERENCE = "llm_inference"  # Claude/GPT API calls
    EMAIL_SEND = "email_send"  # Gmail API sends (free for most use cases)
    STORAGE = "storage"  # Vector DB, SQLite, etc.
    COMPUTE = "compute"  # Lambda/processing time
    DATA_EGRESS = "data_egress"  # Network costs


@dataclass
class CostEntry:
    """Individual cost entry"""

    timestamp: str
    user_email: str
    action_type: str  # classify, generate, send, etc.
    cost_category: CostCategory
    model_name: Optional[str]
    tokens_input: int
    tokens_output: int
    cost_usd: float
    processing_time_ms: float
    metadata: Dict[str, Any]


@dataclass
class RevenueEntry:
    """Individual revenue entry"""

    timestamp: str
    user_email: str
    pricing_model: PricingModel
    amount_usd: float
    action_count: int
    metadata: Dict[str, Any]


@dataclass
class UserUsageStats:
    """User usage statistics"""

    user_email: str
    emails_processed: int
    auto_replies_sent: int
    drafts_created: int
    total_cost_usd: float
    total_revenue_usd: float
    profit_usd: float
    avg_cost_per_email: float
    avg_revenue_per_email: float
    current_tier: PricingModel
    last_updated: str


# ==================== COST TRACKING DATABASE ====================


class CostTracker:
    """Production-ready cost tracking with SQLite"""

    def __init__(self, db_path: str = "data/cost_tracking.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(__name__)
        self._init_db()

    def _init_db(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Cost entries table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS cost_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    user_email TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    cost_category TEXT NOT NULL,
                    model_name TEXT,
                    tokens_input INTEGER DEFAULT 0,
                    tokens_output INTEGER DEFAULT 0,
                    cost_usd REAL NOT NULL,
                    processing_time_ms REAL NOT NULL,
                    metadata TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # Revenue entries table
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS revenue_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    user_email TEXT NOT NULL,
                    pricing_model TEXT NOT NULL,
                    amount_usd REAL NOT NULL,
                    action_count INTEGER DEFAULT 1,
                    metadata TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # User stats table (aggregated)
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS user_stats (
                    user_email TEXT PRIMARY KEY,
                    emails_processed INTEGER DEFAULT 0,
                    auto_replies_sent INTEGER DEFAULT 0,
                    drafts_created INTEGER DEFAULT 0,
                    total_cost_usd REAL DEFAULT 0.0,
                    total_revenue_usd REAL DEFAULT 0.0,
                    profit_usd REAL DEFAULT 0.0,
                    current_tier TEXT DEFAULT 'free_tier',
                    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # Indexes for performance
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_cost_user ON cost_entries(user_email)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_cost_timestamp ON cost_entries(timestamp)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_revenue_user ON revenue_entries(user_email)"
            )

            conn.commit()
            self.logger.info(f"Cost tracking database initialized: {self.db_path}")

    def log_cost(self, entry: CostEntry):
        """Log a cost entry"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO cost_entries
                (timestamp, user_email, action_type, cost_category, model_name,
                 tokens_input, tokens_output, cost_usd, processing_time_ms, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    entry.timestamp,
                    entry.user_email,
                    entry.action_type,
                    entry.cost_category.value,
                    entry.model_name,
                    entry.tokens_input,
                    entry.tokens_output,
                    entry.cost_usd,
                    entry.processing_time_ms,
                    json.dumps(entry.metadata),
                ),
            )
            conn.commit()

    def log_revenue(self, entry: RevenueEntry):
        """Log a revenue entry"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO revenue_entries
                (timestamp, user_email, pricing_model, amount_usd, action_count, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    entry.timestamp,
                    entry.user_email,
                    entry.pricing_model.value,
                    entry.amount_usd,
                    entry.action_count,
                    json.dumps(entry.metadata),
                ),
            )
            conn.commit()

    def update_user_stats(self, user_email: str, stats: Dict[str, Any]):
        """Update user statistics"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO user_stats (user_email, emails_processed, auto_replies_sent,
                                       drafts_created, total_cost_usd, total_revenue_usd,
                                       profit_usd, current_tier)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_email) DO UPDATE SET
                    emails_processed = emails_processed + ?,
                    auto_replies_sent = auto_replies_sent + ?,
                    drafts_created = drafts_created + ?,
                    total_cost_usd = total_cost_usd + ?,
                    total_revenue_usd = total_revenue_usd + ?,
                    profit_usd = total_revenue_usd - total_cost_usd,
                    current_tier = ?,
                    last_updated = CURRENT_TIMESTAMP
            """,
                (
                    user_email,
                    stats.get("emails_processed", 0),
                    stats.get("auto_replies_sent", 0),
                    stats.get("drafts_created", 0),
                    stats.get("cost_usd", 0.0),
                    stats.get("revenue_usd", 0.0),
                    stats.get("cost_usd", 0.0) - stats.get("revenue_usd", 0.0),
                    stats.get("pricing_model", PricingModel.FREE_TIER.value),
                    # UPDATE values
                    stats.get("emails_processed", 0),
                    stats.get("auto_replies_sent", 0),
                    stats.get("drafts_created", 0),
                    stats.get("cost_usd", 0.0),
                    stats.get("revenue_usd", 0.0),
                    stats.get("pricing_model", PricingModel.FREE_TIER.value),
                ),
            )
            conn.commit()

    def get_user_stats(self, user_email: str) -> Optional[UserUsageStats]:
        """Get user statistics"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT user_email, emails_processed, auto_replies_sent, drafts_created,
                       total_cost_usd, total_revenue_usd, profit_usd, current_tier, last_updated
                FROM user_stats WHERE user_email = ?
            """,
                (user_email,),
            )
            row = cursor.fetchone()

            if not row:
                return None

            return UserUsageStats(
                user_email=row[0],
                emails_processed=row[1],
                auto_replies_sent=row[2],
                drafts_created=row[3],
                total_cost_usd=row[4],
                total_revenue_usd=row[5],
                profit_usd=row[6],
                avg_cost_per_email=row[4] / max(row[1], 1),
                avg_revenue_per_email=row[5] / max(row[1], 1),
                current_tier=PricingModel(row[7]),
                last_updated=row[8],
            )

    def get_total_stats(self) -> Dict[str, Any]:
        """Get total platform statistics"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Total costs
            cursor.execute("SELECT SUM(cost_usd) FROM cost_entries")
            total_cost = cursor.fetchone()[0] or 0.0

            # Total revenue
            cursor.execute("SELECT SUM(amount_usd) FROM revenue_entries")
            total_revenue = cursor.fetchone()[0] or 0.0

            # Total users
            cursor.execute("SELECT COUNT(DISTINCT user_email) FROM user_stats")
            total_users = cursor.fetchone()[0] or 0

            # Total emails processed
            cursor.execute("SELECT SUM(emails_processed) FROM user_stats")
            total_emails = cursor.fetchone()[0] or 0

            return {
                "total_cost_usd": total_cost,
                "total_revenue_usd": total_revenue,
                "total_profit_usd": total_revenue - total_cost,
                "total_users": total_users,
                "total_emails_processed": total_emails,
                "avg_cost_per_email": total_cost / max(total_emails, 1),
                "avg_revenue_per_email": total_revenue / max(total_emails, 1),
                "profit_margin": (
                    (total_revenue - total_cost) / total_revenue if total_revenue > 0 else 0.0
                ),
            }


# ==================== PRICING ENGINE ====================


class PricingEngine:
    """Calculate costs and revenue based on pricing models"""

    # Claude API pricing (as of 2025-11-16)
    CLAUDE_PRICING = {
        "claude-3-opus-4-20250514": {"input": 15.00 / 1_000_000, "output": 75.00 / 1_000_000},
        "claude-3-5-sonnet-20241022": {"input": 3.00 / 1_000_000, "output": 15.00 / 1_000_000},
        "claude-3-haiku-20240307": {"input": 0.25 / 1_000_000, "output": 1.25 / 1_000_000},
    }

    # Revenue pricing (industry-aligned)
    REVENUE_PRICING = {
        PricingModel.FREE_TIER: 0.0,  # Free up to 50 emails/month
        PricingModel.PAY_PER_ACTION: 0.10,  # $0.10 per action (Salesforce model)
        PricingModel.PER_USER_BASIC: 20.0 / 30,  # $20/month = ~$0.67/day
        PricingModel.PER_USER_PRO: 125.0 / 30,  # $125/month = ~$4.17/day
        PricingModel.PER_USER_ENTERPRISE: 550.0 / 30,  # $550/month = ~$18.33/day
        PricingModel.CONVERSATION_BASED: 2.0,  # $2 per conversation
    }

    FREE_TIER_LIMIT = 50  # emails per month

    @classmethod
    def calculate_llm_cost(
        cls, model: str, tokens_input: int, tokens_output: int
    ) -> Tuple[float, str]:
        """Calculate LLM API cost"""
        if model not in cls.CLAUDE_PRICING:
            # Default to Haiku for unknown models
            model = "claude-3-haiku-20240307"

        pricing = cls.CLAUDE_PRICING[model]
        cost = (tokens_input * pricing["input"]) + (tokens_output * pricing["output"])

        return cost, model

    @classmethod
    def calculate_revenue(
        cls, pricing_model: PricingModel, action_count: int, user_stats: Optional[UserUsageStats]
    ) -> float:
        """Calculate revenue for an action"""
        # Free tier check
        if user_stats and user_stats.emails_processed >= cls.FREE_TIER_LIMIT:
            # User exceeded free tier, apply pricing
            return cls.REVENUE_PRICING[pricing_model] * action_count
        elif pricing_model == PricingModel.FREE_TIER:
            return 0.0
        else:
            return cls.REVENUE_PRICING[pricing_model] * action_count

    @classmethod
    def recommend_pricing_tier(cls, emails_per_month: int) -> PricingModel:
        """Recommend optimal pricing tier based on usage"""
        if emails_per_month <= cls.FREE_TIER_LIMIT:
            return PricingModel.FREE_TIER
        elif emails_per_month <= 200:
            return PricingModel.PER_USER_BASIC  # Best value for light users
        elif emails_per_month <= 1000:
            return PricingModel.PER_USER_PRO  # Best for moderate usage
        else:
            return PricingModel.PAY_PER_ACTION  # Best for high volume


# ==================== MONETIZATION AGENT ====================


class EmailMonetizationAgent:
    """Production-ready email agent with full monetization"""

    def __init__(
        self,
        user_email: str,
        pricing_model: PricingModel = PricingModel.FREE_TIER,
        config: Optional[AgentConfig] = None,
    ):
        self.user_email = user_email
        self.pricing_model = pricing_model
        self.logger = self._setup_logging()

        # Cost tracking
        self.cost_tracker = CostTracker()

        # Gmail agent (if available)
        if GMAIL_AGENT_AVAILABLE and config:
            self.gmail_agent = GmailProductAgent(config)
        else:
            self.gmail_agent = None
            self.logger.warning("Gmail agent not available - running in cost tracking only mode")

        # Statistics
        self.session_stats = {
            "emails_processed": 0,
            "auto_replies_sent": 0,
            "drafts_created": 0,
            "total_cost_usd": 0.0,
            "total_revenue_usd": 0.0,
        }

    def _setup_logging(self) -> logging.Logger:
        """Setup logging"""
        logging.basicConfig(
            level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        return logging.getLogger(__name__)

    async def initialize(self) -> bool:
        """Initialize the monetization agent"""
        self.logger.info(f"Initializing Email Monetization Agent for {self.user_email}...")
        self.logger.info(f"Pricing Model: {self.pricing_model.value}")

        if self.gmail_agent:
            if not await self.gmail_agent.initialize():
                self.logger.error("Gmail agent initialization failed")
                return False

        self.logger.info("Email Monetization Agent initialized successfully")
        return True

    async def process_email_with_tracking(self, email_data: Dict) -> Tuple[EmailState, float, float]:
        """Process email and track costs/revenue"""
        start_time = datetime.now()

        if not self.gmail_agent:
            raise RuntimeError("Gmail agent not available")

        # Process email through Gmail agent
        result = await self.gmail_agent.process_email(email_data)

        # Calculate costs
        # Note: In production, you'd capture actual token usage from the LLM API
        # For now, we estimate based on processing
        estimated_tokens_input = len(email_data.get("body", "")) // 4  # ~4 chars per token
        estimated_tokens_output = (
            len(result.response_draft) // 4 if result.response_draft else 100
        )

        # Cost for classification (fast model)
        classify_cost, _ = PricingEngine.calculate_llm_cost(
            "claude-3-haiku-20240307", estimated_tokens_input, 50
        )

        # Cost for response generation (quality model)
        generate_cost, _ = PricingEngine.calculate_llm_cost(
            "claude-3-5-sonnet-20241022", estimated_tokens_input, estimated_tokens_output
        )

        total_cost = classify_cost + generate_cost

        # Log cost entry
        cost_entry = CostEntry(
            timestamp=datetime.now().isoformat(),
            user_email=self.user_email,
            action_type=result.action_taken or "process",
            cost_category=CostCategory.LLM_INFERENCE,
            model_name="claude-3-5-sonnet-20241022",
            tokens_input=estimated_tokens_input,
            tokens_output=estimated_tokens_output,
            cost_usd=total_cost,
            processing_time_ms=result.processing_time_ms or 0.0,
            metadata={
                "category": result.category.value if result.category else "unknown",
                "priority": result.priority.value if result.priority else "unknown",
                "confidence": result.confidence_score or 0.0,
            },
        )
        self.cost_tracker.log_cost(cost_entry)

        # Calculate revenue
        user_stats = self.cost_tracker.get_user_stats(self.user_email)
        revenue = PricingEngine.calculate_revenue(self.pricing_model, 1, user_stats)

        # Log revenue entry
        revenue_entry = RevenueEntry(
            timestamp=datetime.now().isoformat(),
            user_email=self.user_email,
            pricing_model=self.pricing_model,
            amount_usd=revenue,
            action_count=1,
            metadata={
                "action_type": result.action_taken or "process",
                "category": result.category.value if result.category else "unknown",
            },
        )
        self.cost_tracker.log_revenue(revenue_entry)

        # Update session stats
        self.session_stats["emails_processed"] += 1
        self.session_stats["total_cost_usd"] += total_cost
        self.session_stats["total_revenue_usd"] += revenue

        if result.action_taken == "auto_reply_ready":
            self.session_stats["auto_replies_sent"] += 1
        elif result.action_taken == "draft_created":
            self.session_stats["drafts_created"] += 1

        # Update database stats
        self.cost_tracker.update_user_stats(
            self.user_email,
            {
                "emails_processed": 1,
                "auto_replies_sent": 1 if result.action_taken == "auto_reply_ready" else 0,
                "drafts_created": 1 if result.action_taken == "draft_created" else 0,
                "cost_usd": total_cost,
                "revenue_usd": revenue,
                "pricing_model": self.pricing_model.value,
            },
        )

        return result, total_cost, revenue

    async def process_inbox_with_tracking(
        self, max_emails: int = 10
    ) -> List[Tuple[EmailState, float, float]]:
        """Process inbox emails with cost/revenue tracking"""
        if not self.gmail_agent:
            raise RuntimeError("Gmail agent not available")

        self.logger.info(f"Processing inbox (max {max_emails} emails)...")

        # Fetch emails
        emails = self.gmail_agent.gmail_client.get_recent_emails(max_results=max_emails)
        self.logger.info(f"Found {len(emails)} unread emails")

        results = []
        for email_data in emails:
            try:
                result, cost, revenue = await self.process_email_with_tracking(email_data)
                results.append((result, cost, revenue))

                profit = revenue - cost
                self.logger.info(
                    f"✅ {email_data['subject'][:40]} | "
                    f"Action: {result.action_taken} | "
                    f"Cost: ${cost:.4f} | Revenue: ${revenue:.4f} | Profit: ${profit:.4f}"
                )

            except Exception as e:
                self.logger.error(f"❌ Failed to process email: {e}")
                continue

        return results

    def get_session_report(self) -> Dict[str, Any]:
        """Get session financial report"""
        profit = self.session_stats["total_revenue_usd"] - self.session_stats["total_cost_usd"]
        margin = (
            profit / self.session_stats["total_revenue_usd"]
            if self.session_stats["total_revenue_usd"] > 0
            else 0.0
        )

        return {
            **self.session_stats,
            "profit_usd": profit,
            "profit_margin": margin,
            "avg_cost_per_email": (
                self.session_stats["total_cost_usd"] / max(self.session_stats["emails_processed"], 1)
            ),
            "avg_revenue_per_email": (
                self.session_stats["total_revenue_usd"]
                / max(self.session_stats["emails_processed"], 1)
            ),
            "pricing_model": self.pricing_model.value,
        }

    def get_user_lifetime_stats(self) -> Optional[UserUsageStats]:
        """Get lifetime statistics for user"""
        return self.cost_tracker.get_user_stats(self.user_email)

    def get_platform_stats(self) -> Dict[str, Any]:
        """Get platform-wide statistics"""
        return self.cost_tracker.get_total_stats()


# ==================== CLI & DEMO ====================


async def main():
    """Main entry point for testing"""
    import sys

    print("=" * 80)
    print("📧 Email Monetization Agent - Production Demo")
    print("=" * 80)
    print()

    # Check if Gmail agent is available
    if not GMAIL_AGENT_AVAILABLE:
        print("❌ Gmail Product Agent not available")
        print("   Please ensure gmail_product_agent.py is in the correct location")
        sys.exit(1)

    # Configuration
    user_email = os.getenv("USER_EMAIL", "theanhbach@gmail.com")
    pricing_model = PricingModel.PAY_PER_ACTION  # $0.10 per action

    gmail_config = AgentConfig(
        user_email=user_email,
        credentials_path="config/gmail_credentials.json",
        token_path="config/gmail_token.json",
        style_learning_enabled=True,
        auto_reply_threshold=0.85,
        style_match_threshold=0.75,
    )

    # Initialize monetization agent
    agent = EmailMonetizationAgent(user_email=user_email, pricing_model=pricing_model, config=gmail_config)

    if not await agent.initialize():
        print("❌ Agent initialization failed")
        sys.exit(1)

    print(f"✅ Agent initialized for: {user_email}")
    print(f"💰 Pricing Model: {pricing_model.value}")
    print()

    # Process inbox
    print("📨 Processing inbox...")
    results = await agent.process_inbox_with_tracking(max_emails=5)

    print()
    print("=" * 80)
    print("📊 SESSION REPORT")
    print("=" * 80)

    session_report = agent.get_session_report()
    print(f"Emails Processed: {session_report['emails_processed']}")
    print(f"Auto-Replies Sent: {session_report['auto_replies_sent']}")
    print(f"Drafts Created: {session_report['drafts_created']}")
    print()
    print(f"💵 Total Cost: ${session_report['total_cost_usd']:.4f}")
    print(f"💰 Total Revenue: ${session_report['total_revenue_usd']:.4f}")
    print(f"📈 Profit: ${session_report['profit_usd']:.4f}")
    print(f"📊 Margin: {session_report['profit_margin']:.1%}")
    print()
    print(f"Avg Cost/Email: ${session_report['avg_cost_per_email']:.4f}")
    print(f"Avg Revenue/Email: ${session_report['avg_revenue_per_email']:.4f}")
    print()

    # Lifetime stats
    lifetime_stats = agent.get_user_lifetime_stats()
    if lifetime_stats:
        print("=" * 80)
        print("📊 LIFETIME USER STATS")
        print("=" * 80)
        print(f"Total Emails: {lifetime_stats.emails_processed}")
        print(f"Total Cost: ${lifetime_stats.total_cost_usd:.4f}")
        print(f"Total Revenue: ${lifetime_stats.total_revenue_usd:.4f}")
        print(f"Total Profit: ${lifetime_stats.profit_usd:.4f}")
        print(f"Current Tier: {lifetime_stats.current_tier.value}")
        print()

    # Platform stats
    platform_stats = agent.get_platform_stats()
    print("=" * 80)
    print("🌐 PLATFORM STATS")
    print("=" * 80)
    print(f"Total Users: {platform_stats['total_users']}")
    print(f"Total Emails: {platform_stats['total_emails_processed']}")
    print(f"Platform Revenue: ${platform_stats['total_revenue_usd']:.2f}")
    print(f"Platform Cost: ${platform_stats['total_cost_usd']:.2f}")
    print(f"Platform Profit: ${platform_stats['total_profit_usd']:.2f}")
    print(f"Profit Margin: {platform_stats['profit_margin']:.1%}")
    print()

    print("=" * 80)
    print("✅ Demo complete!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
