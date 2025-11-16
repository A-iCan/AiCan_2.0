#!/usr/bin/env python3
"""
Minimal Gmail AI Agent - MVP
Production-ready, monetizable email automation ($49/month)

Architecture: Simple → Works → Monetizes
Based on: Google Gemini, Microsoft Copilot patterns
"""

import os
import json
from datetime import datetime
from pathlib import Path
from anthropic import Anthropic


class GmailAI:
    """Minimal Gmail AI Agent - Actually Works"""

    def __init__(self, api_key=None):
        self.client = Anthropic(api_key=api_key or os.getenv("ANTHROPIC_API_KEY"))
        self.usage_log = Path("usage_log.json")
        self.model = "claude-3-haiku-20240307"  # Fast + cheap

    def generate_email(self, context, email_type="professional"):
        """Generate email based on context"""

        templates = {
            "followup": {
                "system": "You write professional follow-up emails that are concise and action-oriented.",
                "prompt": f"Write a follow-up email based on this context: {context}\n\nKeep it under 150 words, professional tone."
            },
            "sales": {
                "system": "You write persuasive but not pushy sales emails that build genuine relationships.",
                "prompt": f"Write a sales email based on this context: {context}\n\nFocus on value, not features. Under 200 words."
            },
            "support": {
                "system": "You write empathetic customer support emails that solve problems clearly.",
                "prompt": f"Write a support email based on this context: {context}\n\nBe helpful, clear, and friendly. Under 150 words."
            },
            "professional": {
                "system": "You write clear, professional business emails.",
                "prompt": f"Write a professional email based on this context: {context}\n\nConcise and actionable."
            }
        }

        template = templates.get(email_type, templates["professional"])

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=512,
                system=template["system"],
                messages=[{
                    "role": "user",
                    "content": template["prompt"]
                }]
            )

            email_content = response.content[0].text

            # Log usage for billing
            self._log_usage(context, response.usage.input_tokens, response.usage.output_tokens)

            return {
                "success": True,
                "email": email_content,
                "type": email_type,
                "tokens": response.usage.input_tokens + response.usage.output_tokens,
                "cost": self._calculate_cost(response.usage.input_tokens, response.usage.output_tokens)
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "email": None
            }

    def categorize_email(self, subject, sender, body_preview):
        """Quick email categorization"""

        prompt = f"""Categorize this email in ONE WORD (personal, professional, marketing, spam, urgent):

Subject: {subject}
From: {sender}
Preview: {body_preview[:200]}

Category:"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=10,
                messages=[{"role": "user", "content": prompt}]
            )

            category = response.content[0].text.strip().lower()
            self._log_usage(f"categorize:{subject}", response.usage.input_tokens, response.usage.output_tokens)

            return {
                "success": True,
                "category": category,
                "tokens": response.usage.input_tokens + response.usage.output_tokens
            }

        except Exception as e:
            return {"success": False, "error": str(e), "category": "unknown"}

    def suggest_reply(self, email_content, tone="professional"):
        """Suggest quick reply to email"""

        prompt = f"""Read this email and suggest a brief reply ({tone} tone):

{email_content[:500]}

Brief reply (2-3 sentences):"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=200,
                messages=[{"role": "user", "content": prompt}]
            )

            reply = response.content[0].text.strip()
            self._log_usage("reply", response.usage.input_tokens, response.usage.output_tokens)

            return {
                "success": True,
                "reply": reply,
                "tokens": response.usage.input_tokens + response.usage.output_tokens,
                "cost": self._calculate_cost(response.usage.input_tokens, response.usage.output_tokens)
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _calculate_cost(self, input_tokens, output_tokens):
        """Calculate cost (Haiku pricing)"""
        # Claude Haiku: $0.25 per MTok input, $1.25 per MTok output
        input_cost = (input_tokens / 1_000_000) * 0.25
        output_cost = (output_tokens / 1_000_000) * 1.25
        return input_cost + output_cost

    def _log_usage(self, context, input_tokens, output_tokens):
        """Log usage for billing tracking"""

        logs = []
        if self.usage_log.exists():
            with open(self.usage_log) as f:
                logs = json.load(f)

        logs.append({
            "timestamp": datetime.now().isoformat(),
            "context": context[:100],
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": self._calculate_cost(input_tokens, output_tokens)
        })

        with open(self.usage_log, 'w') as f:
            json.dump(logs, f, indent=2)

    def get_usage_stats(self, days=30):
        """Get usage statistics"""

        if not self.usage_log.exists():
            return {
                "total_requests": 0,
                "total_tokens": 0,
                "total_cost": 0.0,
                "avg_cost_per_request": 0.0,
                "margin_at_49_per_month": 49.0
            }

        with open(self.usage_log) as f:
            logs = json.load(f)

        total_cost = sum(log.get("cost", 0) for log in logs)
        total_tokens = sum(log.get("input_tokens", 0) + log.get("output_tokens", 0) for log in logs)

        margin = 49.0 - total_cost

        return {
            "total_requests": len(logs),
            "total_tokens": total_tokens,
            "total_cost": round(total_cost, 4),
            "avg_cost_per_request": round(total_cost / len(logs), 4) if logs else 0.0,
            "margin_at_49_per_month": round(margin, 2)  # Profit margin
        }


# CLI Interface
def main():
    """Test the Gmail AI agent"""
    import sys

    agent = GmailAI()

    print("🤖 Gmail AI Agent - MVP Test\n")

    # Test 1: Generate follow-up email
    print("Test 1: Follow-up Email")
    print("-" * 50)
    result = agent.generate_email(
        "Just had great demo call with ACME Corp. They want pricing for 50 users.",
        email_type="followup"
    )

    if result["success"]:
        print(f"✅ Generated email:\n\n{result['email']}\n")
        print(f"Cost: ${result['cost']:.4f} | Tokens: {result['tokens']}")
    else:
        print(f"❌ Error: {result['error']}")

    print("\n" + "="*50 + "\n")

    # Test 2: Categorize email
    print("Test 2: Email Categorization")
    print("-" * 50)
    cat_result = agent.categorize_email(
        subject="Your Amazon order has shipped",
        sender="shipment-tracking@amazon.com",
        body_preview="Your package will arrive tomorrow..."
    )

    if cat_result["success"]:
        print(f"✅ Category: {cat_result['category']}")
        print(f"Tokens: {cat_result['tokens']}")
    else:
        print(f"❌ Error: {cat_result['error']}")

    print("\n" + "="*50 + "\n")

    # Test 3: Suggest reply
    print("Test 3: Quick Reply Suggestion")
    print("-" * 50)
    reply_result = agent.suggest_reply(
        "Hi, can we reschedule our meeting to next Tuesday at 2pm? Thanks!"
    )

    if reply_result["success"]:
        print(f"✅ Suggested reply:\n\n{reply_result['reply']}\n")
        print(f"Cost: ${reply_result['cost']:.4f} | Tokens: {reply_result['tokens']}")
    else:
        print(f"❌ Error: {reply_result['error']}")

    print("\n" + "="*50 + "\n")

    # Show usage stats
    stats = agent.get_usage_stats()
    print("📊 Usage Statistics")
    print("-" * 50)
    print(f"Total Requests: {stats['total_requests']}")
    print(f"Total Tokens: {stats['total_tokens']}")
    print(f"Total Cost: ${stats['total_cost']:.4f}")
    print(f"Avg Cost/Request: ${stats['avg_cost_per_request']:.4f}")
    print(f"\n💰 Profit Margin (at $49/month): ${stats['margin_at_49_per_month']:.2f}")
    print(f"   (Cost to serve: ${stats['total_cost']:.2f}, Revenue: $49.00)")


if __name__ == "__main__":
    # Check for API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ Error: ANTHROPIC_API_KEY environment variable not set")
        print("\nSet it with:")
        print("  export ANTHROPIC_API_KEY='your-api-key'")
        exit(1)

    main()
