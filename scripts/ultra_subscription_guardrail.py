#!/usr/bin/env python3
"""
Ultra Subscription Guardrail Script
Tracks Google AI Ultra usage and compares against API-based alternatives

Purpose:
- Monitor actual Ultra feature usage (Jules, Deep Think, Deep Research, Gemini App)
- Calculate equivalent API costs if using Vertex AI + xAI instead
- Provide break-even analysis to decide whether to keep Ultra or downgrade to Pro

Authority: GG (Lead Strategist)
Correlation ID: gg-20251115-ultra-guardrail
Created: 2025-11-15
"""

import json
import logging
import sqlite3
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional


# Pricing Constants (USD)
ULTRA_PROMO_PRICE = 124.99  # First 3 months promo
ULTRA_FULL_PRICE = 249.99   # Regular price after promo
PRO_PRICE = 19.99           # Google AI Pro monthly

# Gemini API Pricing (Vertex AI) - per 1M tokens
GEMINI_2_0_FLASH_INPUT = 0.10
GEMINI_2_0_FLASH_OUTPUT = 0.40
GEMINI_2_5_FLASH_INPUT = 0.30
GEMINI_2_5_FLASH_OUTPUT = 2.50
GEMINI_2_5_PRO_INPUT = 1.25
GEMINI_2_5_PRO_OUTPUT = 10.00

# xAI grok-code-fast-1 Pricing - per 1M tokens
XAI_CODE_FAST_INPUT = 0.20
XAI_CODE_FAST_CACHED_INPUT = 0.02
XAI_CODE_FAST_OUTPUT = 1.50

# Ultra Feature Caps (daily limits)
ULTRA_JULES_TASKS_DAILY = 300
ULTRA_JULES_CONCURRENT = 60
ULTRA_DEEP_THINK_DAILY = 10
ULTRA_DEEP_RESEARCH_DAILY = 200
ULTRA_GEMINI_PROMPTS_DAILY = 500

# Pro Feature Caps (for comparison)
PRO_JULES_TASKS_DAILY = 100
PRO_JULES_CONCURRENT = 15
PRO_GEMINI_PROMPTS_DAILY = 100


@dataclass
class UltraUsageLog:
    """Single usage event log entry"""
    timestamp: str
    feature: str  # "jules", "deep_think", "deep_research", "gemini_app"
    tokens_estimated: int  # Estimated token usage
    task_description: str
    was_critical: bool  # Was this task actually critical to AiCan development?


@dataclass
class UsageSummary:
    """Daily usage summary"""
    date: str
    jules_tasks_count: int
    deep_think_count: int
    deep_research_count: int
    gemini_app_prompts_count: int
    total_estimated_tokens: int
    critical_tasks_count: int


@dataclass
class BreakEvenAnalysis:
    """Break-even analysis comparing Ultra vs API costs"""
    period_days: int
    ultra_cost_total: float
    api_equivalent_cost: float
    pro_plan_cost: float
    api_plus_pro_cost: float
    ultra_is_worthwhile: bool
    recommendation: str
    savings_or_loss: float


class UltraSubscriptionGuardrail:
    """
    Tracks Ultra subscription usage and provides break-even analysis

    Usage:
        guardrail = UltraSubscriptionGuardrail()

        # Log usage events
        guardrail.log_jules_task(tokens=5000, description="H62 refactor", critical=True)
        guardrail.log_deep_think(tokens=192000, description="MLOps strategy", critical=True)

        # Get analysis
        analysis = guardrail.analyze_break_even(days=30)
        print(analysis.recommendation)
    """

    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize guardrail system

        Args:
            db_path: Path to SQLite database for usage logs
                    (defaults to .aican/ultra_usage.db)
        """
        if db_path is None:
            db_path = Path.home() / ".aican" / "ultra_usage.db"

        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger(__name__)
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(message)s"
        )

        self._init_database()

    def _init_database(self):
        """Initialize SQLite database schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS usage_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    feature TEXT NOT NULL,
                    tokens_estimated INTEGER NOT NULL,
                    task_description TEXT,
                    was_critical INTEGER NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_timestamp
                ON usage_log(timestamp)
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_feature
                ON usage_log(feature)
            """)

            conn.commit()

    def log_usage(
        self,
        feature: str,
        tokens_estimated: int,
        task_description: str,
        was_critical: bool
    ):
        """
        Log a usage event

        Args:
            feature: "jules", "deep_think", "deep_research", "gemini_app"
            tokens_estimated: Estimated tokens used
            task_description: Brief description of what was done
            was_critical: Whether this task was critical to AiCan development
        """
        timestamp = datetime.now().isoformat()

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO usage_log
                    (timestamp, feature, tokens_estimated, task_description, was_critical)
                VALUES (?, ?, ?, ?, ?)
                """,
                (timestamp, feature, tokens_estimated, task_description, int(was_critical))
            )
            conn.commit()

        self.logger.info(
            f"✅ Logged {feature} usage: {tokens_estimated:,} tokens "
            f"({'CRITICAL' if was_critical else 'non-critical'})"
        )

    def log_jules_task(self, tokens: int, description: str, critical: bool):
        """Log Jules task usage"""
        self.log_usage("jules", tokens, description, critical)

    def log_deep_think(self, tokens: int, description: str, critical: bool):
        """Log Deep Think usage"""
        self.log_usage("deep_think", tokens, description, critical)

    def log_deep_research(self, tokens: int, description: str, critical: bool):
        """Log Deep Research usage"""
        self.log_usage("deep_research", tokens, description, critical)

    def log_gemini_app(self, tokens: int, description: str, critical: bool):
        """Log Gemini App prompt usage"""
        self.log_usage("gemini_app", tokens, description, critical)

    def get_usage_summary(self, days: int = 30) -> UsageSummary:
        """
        Get usage summary for the last N days

        Args:
            days: Number of days to look back

        Returns:
            UsageSummary with aggregated statistics
        """
        start_date = (datetime.now() - timedelta(days=days)).isoformat()

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                SELECT
                    feature,
                    COUNT(*) as count,
                    SUM(tokens_estimated) as total_tokens,
                    SUM(was_critical) as critical_count
                FROM usage_log
                WHERE timestamp >= ?
                GROUP BY feature
                """,
                (start_date,)
            )

            results = cursor.fetchall()

        feature_counts = {row[0]: row[1] for row in results}
        total_tokens = sum(row[2] for row in results)
        critical_count = sum(row[3] for row in results)

        return UsageSummary(
            date=datetime.now().date().isoformat(),
            jules_tasks_count=feature_counts.get("jules", 0),
            deep_think_count=feature_counts.get("deep_think", 0),
            deep_research_count=feature_counts.get("deep_research", 0),
            gemini_app_prompts_count=feature_counts.get("gemini_app", 0),
            total_estimated_tokens=total_tokens,
            critical_tasks_count=critical_count
        )

    def estimate_api_cost(self, total_tokens: int) -> float:
        """
        Estimate equivalent API cost using recommended model mix

        Assumes:
        - 80% of tasks on Gemini 2.0 Flash (cheap)
        - 20% of tasks on Gemini 2.5 Pro (heavy reasoning)
        - 80% input, 20% output token split

        Args:
            total_tokens: Total tokens used

        Returns:
            Estimated cost in USD
        """
        input_tokens = int(total_tokens * 0.8)
        output_tokens = int(total_tokens * 0.2)

        # 80% on Gemini 2.0 Flash
        flash_input_cost = (input_tokens * 0.8) * (GEMINI_2_0_FLASH_INPUT / 1_000_000)
        flash_output_cost = (output_tokens * 0.8) * (GEMINI_2_0_FLASH_OUTPUT / 1_000_000)

        # 20% on Gemini 2.5 Pro
        pro_input_cost = (input_tokens * 0.2) * (GEMINI_2_5_PRO_INPUT / 1_000_000)
        pro_output_cost = (output_tokens * 0.2) * (GEMINI_2_5_PRO_OUTPUT / 1_000_000)

        total_cost = flash_input_cost + flash_output_cost + pro_input_cost + pro_output_cost

        return round(total_cost, 2)

    def analyze_break_even(
        self,
        days: int = 30,
        is_promo_period: bool = True
    ) -> BreakEvenAnalysis:
        """
        Analyze whether Ultra subscription is worth keeping

        Args:
            days: Number of days to analyze
            is_promo_period: Whether currently in $124.99 promo period

        Returns:
            BreakEvenAnalysis with recommendation
        """
        summary = self.get_usage_summary(days)

        # Calculate costs
        ultra_monthly_cost = ULTRA_PROMO_PRICE if is_promo_period else ULTRA_FULL_PRICE
        ultra_cost_total = ultra_monthly_cost * (days / 30.0)

        api_cost = self.estimate_api_cost(summary.total_estimated_tokens)
        pro_cost = PRO_PRICE * (days / 30.0)
        api_plus_pro_cost = api_cost + pro_cost

        savings_or_loss = ultra_cost_total - api_plus_pro_cost

        # Determine if Ultra is worthwhile
        # Ultra is worth it if:
        # 1. You're saving money compared to API + Pro, OR
        # 2. You're using >50% of Ultra-exclusive features critically
        ultra_exclusive_usage_pct = (
            (summary.jules_tasks_count / (ULTRA_JULES_TASKS_DAILY * days)) * 100
            if days > 0 else 0
        )

        critical_usage_pct = (
            (summary.critical_tasks_count / max(
                summary.jules_tasks_count +
                summary.deep_think_count +
                summary.deep_research_count, 1
            )) * 100
        )

        ultra_is_worthwhile = (
            (savings_or_loss < 0) or  # Saving money
            (ultra_exclusive_usage_pct > 50 and critical_usage_pct > 70)
        )

        # Generate recommendation
        if ultra_is_worthwhile:
            if is_promo_period:
                recommendation = (
                    f"✅ KEEP Ultra during promo period. "
                    f"You're using {critical_usage_pct:.0f}% of features critically. "
                    f"Re-evaluate when promo ends."
                )
            else:
                recommendation = (
                    f"✅ KEEP Ultra at full price. "
                    f"High critical usage ({critical_usage_pct:.0f}%) justifies cost."
                )
        else:
            recommendation = (
                f"❌ DOWNGRADE to Pro + API. "
                f"You'd save ${abs(savings_or_loss):.2f} over {days} days. "
                f"Only {critical_usage_pct:.0f}% of Ultra features are used critically."
            )

        return BreakEvenAnalysis(
            period_days=days,
            ultra_cost_total=round(ultra_cost_total, 2),
            api_equivalent_cost=round(api_cost, 2),
            pro_plan_cost=round(pro_cost, 2),
            api_plus_pro_cost=round(api_plus_pro_cost, 2),
            ultra_is_worthwhile=ultra_is_worthwhile,
            recommendation=recommendation,
            savings_or_loss=round(savings_or_loss, 2)
        )

    def generate_report(self, days: int = 30, is_promo: bool = True) -> str:
        """
        Generate comprehensive usage and break-even report

        Args:
            days: Number of days to analyze
            is_promo: Whether in promo period

        Returns:
            Formatted report string
        """
        summary = self.get_usage_summary(days)
        analysis = self.analyze_break_even(days, is_promo)

        report = f"""
╔══════════════════════════════════════════════════════════════════╗
║   Google AI Ultra Subscription Guardrail Report                  ║
║   Period: Last {days} days                                          ║
║   Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}                          ║
╚══════════════════════════════════════════════════════════════════╝

📊 USAGE SUMMARY
────────────────────────────────────────────────────────────────────
Jules Tasks:           {summary.jules_tasks_count:>6} / {ULTRA_JULES_TASKS_DAILY * days} available ({summary.jules_tasks_count / (ULTRA_JULES_TASKS_DAILY * days) * 100:.1f}%)
Deep Think:            {summary.deep_think_count:>6} / {ULTRA_DEEP_THINK_DAILY * days} available ({summary.deep_think_count / (ULTRA_DEEP_THINK_DAILY * days) * 100:.1f}%)
Deep Research:         {summary.deep_research_count:>6} / {ULTRA_DEEP_RESEARCH_DAILY * days} available ({summary.deep_research_count / (ULTRA_DEEP_RESEARCH_DAILY * days) * 100:.1f}%)
Gemini App Prompts:    {summary.gemini_app_prompts_count:>6} / {ULTRA_GEMINI_PROMPTS_DAILY * days} available ({summary.gemini_app_prompts_count / (ULTRA_GEMINI_PROMPTS_DAILY * days) * 100:.1f}%)

Total Tokens Used:     {summary.total_estimated_tokens:>12,}
Critical Tasks:        {summary.critical_tasks_count:>6}

💰 COST ANALYSIS
────────────────────────────────────────────────────────────────────
Ultra Cost ({"promo" if is_promo else "full"}):    ${analysis.ultra_cost_total:>8.2f}

Alternative (API + Pro):
  - Gemini API:        ${analysis.api_equivalent_cost:>8.2f}
  - Google AI Pro:     ${analysis.pro_plan_cost:>8.2f}
  - Combined:          ${analysis.api_plus_pro_cost:>8.2f}

Savings/Loss:          ${analysis.savings_or_loss:>8.2f} {'(LOSS - Ultra costs more)' if analysis.savings_or_loss > 0 else '(SAVINGS with Ultra)'}

🎯 RECOMMENDATION
────────────────────────────────────────────────────────────────────
{analysis.recommendation}

📈 NEXT STEPS
────────────────────────────────────────────────────────────────────
"""

        if analysis.ultra_is_worthwhile:
            report += """1. Continue tracking usage weekly
2. Re-run analysis before promo period ends
3. Focus on using Jules for H62/H63 refactors
4. Maximize Deep Think for strategic planning
"""
        else:
            report += """1. Downgrade to Google AI Pro ($19.99/mo)
2. Migrate autonomous agents to Vertex AI API
3. Use xAI grok-code-fast-1 for code-heavy tasks
4. Keep tracking to validate savings
"""

        report += """
────────────────────────────────────────────────────────────────────
Database: {db_path}
────────────────────────────────────────────────────────────────────
""".format(db_path=self.db_path)

        return report


def main():
    """CLI interface for Ultra subscription guardrail"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Track Google AI Ultra usage and analyze break-even"
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Log command
    log_parser = subparsers.add_parser("log", help="Log a usage event")
    log_parser.add_argument("feature", choices=["jules", "deep_think", "deep_research", "gemini_app"])
    log_parser.add_argument("--tokens", type=int, required=True, help="Estimated tokens")
    log_parser.add_argument("--description", required=True, help="Task description")
    log_parser.add_argument("--critical", action="store_true", help="Mark as critical")

    # Report command
    report_parser = subparsers.add_parser("report", help="Generate usage report")
    report_parser.add_argument("--days", type=int, default=30, help="Days to analyze")
    report_parser.add_argument("--full-price", action="store_true", help="Use full price (not promo)")

    # Export command
    export_parser = subparsers.add_parser("export", help="Export data to JSON")
    export_parser.add_argument("--days", type=int, default=30, help="Days to export")
    export_parser.add_argument("--output", default="ultra_usage_export.json", help="Output file")

    args = parser.parse_args()

    guardrail = UltraSubscriptionGuardrail()

    if args.command == "log":
        guardrail.log_usage(
            feature=args.feature,
            tokens_estimated=args.tokens,
            task_description=args.description,
            was_critical=args.critical
        )
        print(f"✅ Logged {args.feature} usage")

    elif args.command == "report":
        is_promo = not args.full_price
        report = guardrail.generate_report(days=args.days, is_promo=is_promo)
        print(report)

    elif args.command == "export":
        summary = guardrail.get_usage_summary(days=args.days)
        analysis = guardrail.analyze_break_even(days=args.days)

        export_data = {
            "summary": asdict(summary),
            "analysis": asdict(analysis),
            "exported_at": datetime.now().isoformat()
        }

        with open(args.output, "w") as f:
            json.dump(export_data, f, indent=2)

        print(f"✅ Exported to {args.output}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
