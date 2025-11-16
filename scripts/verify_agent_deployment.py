#!/usr/bin/env python3
"""
Agent Deployment Verification Guardrail

PREVENTS: False "all agents working" claims
PURPOSE: Test each agent's ACTUAL functionality before declaring success
USAGE: python3 scripts/verify_agent_deployment.py

This script is a GUARDRAIL that must pass before claiming agents are "deployed and functional".
It tests actual agent operations, not just endpoint existence.
"""

import requests
import json
from typing import Dict, List, Tuple
from datetime import datetime, timezone
from enum import Enum

class AgentStatus(Enum):
    WORKING = "WORKING"           # Agent executes core function successfully
    NEEDS_SETUP = "NEEDS_SETUP"   # Agent needs credentials/config (after impl is correct)
    BROKEN = "BROKEN"             # Agent has implementation bugs
    UNTESTED = "UNTESTED"         # Agent not yet tested

class AgentTest:
    """Test definition for a single agent"""
    def __init__(self, name: str, endpoint: str, test_payload: Dict,
                 success_check, expected_errors: List[str] = None):
        self.name = name
        self.endpoint = endpoint
        self.test_payload = test_payload
        self.success_check = success_check  # Function to check if response indicates success
        self.expected_errors = expected_errors or []  # Errors that indicate "needs setup" not "broken"

class AgentVerifier:
    """Verifies agent deployment by testing actual functionality"""

    def __init__(self, base_url: str = "http://127.0.0.1:8000"):
        self.base_url = base_url
        self.results = {}

    def define_tests(self) -> List[AgentTest]:
        """Define tests for each agent's core functionality"""

        def check_taa_success(resp):
            """TAA should create opportunities"""
            if resp.status_code != 200:
                return False, f"HTTP {resp.status_code}"
            data = resp.json()
            if not data.get('opportunity_created'):
                return False, "No opportunity created"
            return True, "Lead → Opportunity successful"

        def check_tu_success(resp):
            """Tu should delegate to agents"""
            if resp.status_code != 200:
                return False, f"HTTP {resp.status_code}"
            data = resp.json()
            if not data.get('assigned_agents'):
                return False, "No agents assigned"
            return True, f"Delegated to {data['assigned_agents']}"

        def check_social_success(resp):
            """Social agents should accept posts (may need credentials)"""
            if resp.status_code == 200:
                return True, "Posted successfully"
            if resp.status_code == 500:
                error = resp.json().get('detail', '')
                # These are SETUP issues, not bugs
                if any(x in error.lower() for x in ['credential', 'token', 'auth', 'permission']):
                    return None, f"Needs credentials: {error[:100]}"
                # These are BUGS
                if 'unexpected keyword' in error or 'missing' in error or 'positional argument' in error:
                    return False, f"Implementation bug: {error[:100]}"
                return False, f"Error: {error[:100]}"
            return False, f"HTTP {resp.status_code}"

        def check_product_success(resp):
            """Product agent should generate offers (demo mode acceptable)"""
            if resp.status_code == 200:
                data = resp.json()
                # Check if in demo mode (needs setup) or working with real API
                if 'offer_proposal' in data:
                    offer = data['offer_proposal']
                    # Check if demo mode by looking at model or other indicators
                    if isinstance(offer, dict):
                        full_md = offer.get('full_proposal_markdown', '')
                        if 'DEMO MODE' in full_md or 'demo_mode' in str(offer):
                            return None, "Works in demo mode (GOOGLE_AI_API_KEY needed for production)"
                    return True, "Offer generated (production mode)"
                return True, "Offer generated"
            if resp.status_code == 500:
                error = resp.json().get('detail', '')
                # Check if it's a setup issue (missing API key) vs bug
                if 'GOOGLE_AI_API_KEY' in error or 'api_key required' in error:
                    return False, f"BROKEN: Still requires API key (demo mode not working): {error[:100]}"
                return False, f"Error: {error[:100]}"
            return False, f"HTTP {resp.status_code}"

        def check_sales_success(resp):
            """Sales agent should score leads"""
            if resp.status_code == 200:
                return True, "Lead scored"
            if resp.status_code == 500:
                error = resp.json().get('detail', '')
                return False, f"Error: {error[:100]}"
            return False, f"HTTP {resp.status_code}"

        return [
            AgentTest(
                name="TAAAgent",
                endpoint="/api/taa/process_lead",
                test_payload={
                    'email': 'guardrail-test@test.com',
                    'name': 'Guardrail Test',
                    'source': 'verification_guardrail',
                    'event': 'user_first_login',
                    'context': {
                        'user': {
                            'id': 'guardrail_test',
                            'plan': 'free',
                            'created_at': datetime.now(timezone.utc).isoformat()
                        }
                    }
                },
                success_check=check_taa_success
            ),
            AgentTest(
                name="TuOrchestrator",
                endpoint="/api/orchestrator/ceo_task",
                test_payload={
                    'task_id': 'GUARDRAIL_TEST',
                    'task_type': 'innovation_initiatives',
                    'title': 'Verification test',
                    'description': 'Guardrail verification',
                    'priority': 'low'
                },
                success_check=check_tu_success
            ),
            AgentTest(
                name="FacebookAgent",
                endpoint="/api/social/facebook",
                test_payload={
                    'content': 'Test post',
                    'platform': 'facebook'
                },
                success_check=check_social_success,
                expected_errors=['credential', 'token', 'auth']
            ),
            AgentTest(
                name="InstagramAgent",
                endpoint="/api/social/instagram",
                test_payload={
                    'content': 'Test post',
                    'platform': 'instagram'
                },
                success_check=check_social_success,
                expected_errors=['credential', 'token', 'auth']
            ),
            AgentTest(
                name="GmailAgent",
                endpoint="/api/email/process",
                test_payload={'max_emails': 1},
                success_check=check_social_success,  # Reuse same logic
                expected_errors=['credential', 'oauth', 'auth']
            ),
            AgentTest(
                name="NotionAgent",
                endpoint="/api/notion/sync",
                test_payload={'operation': 'test'},
                success_check=check_social_success,  # Reuse same logic
                expected_errors=['credential', 'token', 'integration']
            ),
            AgentTest(
                name="ProductAgent",
                endpoint="/api/agents/product",
                test_payload={'lead_profile': {'email': 'test@test.com', 'source': 'test'}},
                success_check=check_product_success
            ),
            AgentTest(
                name="SalesAgent",
                endpoint="/api/agents/sales",
                test_payload={'lead_record': {'email': 'test@test.com'}},
                success_check=check_sales_success
            ),
        ]

    def test_agent(self, test: AgentTest) -> Tuple[AgentStatus, str]:
        """Test a single agent and categorize result"""
        try:
            resp = requests.post(
                f"{self.base_url}{test.endpoint}",
                json=test.test_payload,
                timeout=5
            )

            success, message = test.success_check(resp)

            if success is True:
                return AgentStatus.WORKING, message
            elif success is None:  # Needs setup (credentials)
                return AgentStatus.NEEDS_SETUP, message
            else:  # success is False = broken
                return AgentStatus.BROKEN, message

        except requests.exceptions.ConnectionError:
            return AgentStatus.BROKEN, "API server not running"
        except requests.exceptions.Timeout:
            return AgentStatus.BROKEN, "Request timeout"
        except Exception as e:
            return AgentStatus.BROKEN, f"Test error: {type(e).__name__}: {str(e)[:100]}"

    def verify_all(self) -> Dict[str, Dict]:
        """Verify all agents and return categorized results"""
        tests = self.define_tests()

        for test in tests:
            status, message = self.test_agent(test)
            self.results[test.name] = {
                'status': status.value,
                'message': message,
                'endpoint': test.endpoint
            }

        return self.results

    def generate_report(self) -> str:
        """Generate human-readable report"""
        working = [k for k, v in self.results.items() if v['status'] == 'WORKING']
        needs_setup = [k for k, v in self.results.items() if v['status'] == 'NEEDS_SETUP']
        broken = [k for k, v in self.results.items() if v['status'] == 'BROKEN']

        report = []
        report.append("="*70)
        report.append("AGENT DEPLOYMENT VERIFICATION REPORT")
        report.append("="*70)
        report.append("")
        report.append(f"SUMMARY: {len(working)}/{len(self.results)} agents WORKING")
        report.append(f"  - {len(working)} WORKING (functional without external setup)")
        report.append(f"  - {len(needs_setup)} NEEDS_SETUP (needs credentials/config)")
        report.append(f"  - {len(broken)} BROKEN (has implementation bugs)")
        report.append("")

        if working:
            report.append("✅ WORKING AGENTS:")
            for agent in working:
                msg = self.results[agent]['message']
                report.append(f"  ✅ {agent}: {msg}")
            report.append("")

        if needs_setup:
            report.append("⚠️  NEEDS SETUP (not broken, needs credentials):")
            for agent in needs_setup:
                msg = self.results[agent]['message']
                report.append(f"  ⚠️  {agent}: {msg}")
            report.append("")

        if broken:
            report.append("❌ BROKEN (has implementation bugs):")
            for agent in broken:
                msg = self.results[agent]['message']
                endpoint = self.results[agent]['endpoint']
                report.append(f"  ❌ {agent} ({endpoint})")
                report.append(f"     {msg}")
            report.append("")

        report.append("="*70)
        report.append("ACCURATE CLAIM TO MAKE:")
        report.append("="*70)
        report.append(f'"{len(working)}/{len(self.results)} agents WORKING. '
                     f'{len(needs_setup)} need credentials. {len(broken)} have bugs."')
        report.append("")

        if broken:
            report.append("⚠️  DO NOT CLAIM 'all agents functional' until bugs are fixed!")

        report.append("="*70)

        return "\n".join(report)


def main():
    """Run verification and output report"""
    print("Starting agent deployment verification...")
    print("This guardrail prevents false 'all agents working' claims.\n")

    verifier = AgentVerifier()
    verifier.verify_all()

    report = verifier.generate_report()
    print(report)

    # Save report to file
    with open('logs/agent_verification_report.txt', 'w') as f:
        f.write(report)
        f.write(f"\n\nTimestamp: {datetime.now().isoformat()}\n")

    print(f"\n📄 Report saved to: logs/agent_verification_report.txt")

    # Exit code indicates if ALL agents are working
    working_count = sum(1 for v in verifier.results.values() if v['status'] == 'WORKING')
    total_count = len(verifier.results)

    if working_count == total_count:
        print("\n✅ ALL AGENTS WORKING - Safe to claim 'all functional'")
        return 0
    else:
        print(f"\n⚠️  ONLY {working_count}/{total_count} WORKING - Do NOT claim 'all functional'")
        return 1


if __name__ == "__main__":
    exit(main())
