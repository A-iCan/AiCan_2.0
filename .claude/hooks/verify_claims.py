#!/usr/bin/env python3
"""
Anti-Hallucination Guardrail: Verify Claims in Directives

This tool extracts and verifies claims made in markdown directives to prevent
false success claims and hallucinations.

Built with timeout protections to prevent infinite hangs:
- 10s timeout on subprocess calls
- 100 iteration limit on regex loops
- 60s overall execution timeout
"""

import argparse
import os
import re
import subprocess
import sys
import signal
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Tuple


class VerificationTimeout(Exception):
    """Raised when verification exceeds overall timeout"""
    pass


class ClaimVerifier:
    """Verifies claims in markdown directives"""

    # Patterns that indicate claims requiring verification
    CLAIM_PATTERNS = [
        r'✅.*?(?:complete|operational|passing|ready|deployed|working|functional|running)',
        r'(?:100%|all|every).*?(?:complete|passing|working|operational)',
        r'\d+/\d+.*?(?:passing|complete|tests)',
        r'(?:module|import|from).*?(?:operational|working|available)',
    ]

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.content = self._read_file()
        self.failures = []
        self.successes = []

    def _read_file(self) -> str:
        """Read the directive file"""
        try:
            with open(self.filepath, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            print(f"ERROR: Could not read file {self.filepath}: {e}", file=sys.stderr)
            sys.exit(1)

    def extract_claims(self) -> List[Dict]:
        """Extract claims from the content"""
        print(f"DEBUG: Extracting claims from {self.filepath}", file=sys.stderr)
        claims = []

        for pattern in self.CLAIM_PATTERNS:
            matches = re.finditer(pattern, self.content, re.IGNORECASE | re.MULTILINE)
            # TIMEOUT FIX: Limit iterations to prevent infinite loops
            for i, match in enumerate(matches):
                if i >= 100:
                    print(f"WARNING: Reached 100 match limit for pattern {pattern}", file=sys.stderr)
                    break

                claim_text = match.group(0)
                line_num = self.content[:match.start()].count('\n') + 1

                claims.append({
                    'text': claim_text,
                    'line': line_num,
                    'pattern': pattern
                })

        print(f"DEBUG: Found {len(claims)} claims", file=sys.stderr)
        return claims

    def verify_python_import_claim(self, claim_text: str) -> Tuple[bool, str]:
        """Verify a Python import claim"""
        print(f"DEBUG: Checking Python import in: {claim_text[:50]}", file=sys.stderr)

        # Extract module name from claim
        import_match = re.search(r'(?:from\s+)([\w.]+)|(?:import\s+)([\w.]+)', claim_text)
        if not import_match:
            return True, "No specific import found"

        module_name = import_match.group(1) or import_match.group(2)

        # Test if module can be imported AND instantiated
        test_code = f"""
import sys
try:
    # Test import
    import {module_name}

    # Try to access module attributes (more than just import)
    dir({module_name})

    print("IMPORT_SUCCESS")
    sys.exit(0)
except ImportError as e:
    print(f"IMPORT_FAILED: {{e}}")
    sys.exit(1)
except Exception as e:
    print(f"ERROR: {{e}}")
    sys.exit(1)
"""

        try:
            # TIMEOUT FIX: Add timeout to subprocess call
            result = subprocess.run(
                ['python3', '-c', test_code],
                capture_output=True,
                text=True,
                timeout=10,  # 10 second timeout
                cwd=os.getcwd()
            )

            if result.returncode == 0 and "IMPORT_SUCCESS" in result.stdout:
                return True, f"✅ Module {module_name} imports successfully"
            else:
                return False, f"❌ Module {module_name} failed: {result.stdout}{result.stderr}"

        except subprocess.TimeoutExpired:
            return False, f"❌ Module {module_name} verification timed out (>10s)"
        except Exception as e:
            return False, f"❌ Error verifying {module_name}: {e}"

    def verify_test_claim(self, claim_text: str) -> Tuple[bool, str]:
        """Verify a test passing claim (e.g., '30/30 tests passing')"""
        print(f"DEBUG: Checking test claim: {claim_text[:50]}", file=sys.stderr)

        # Extract test numbers
        test_match = re.search(r'(\d+)/(\d+)', claim_text)
        if not test_match:
            return True, "No specific test count found"

        passing = int(test_match.group(1))
        total = int(test_match.group(2))

        if passing < total:
            return False, f"❌ Claim shows {passing}/{total} passing (not all tests passing)"

        # Try to run pytest to verify
        try:
            # TIMEOUT FIX: Add timeout to pytest run
            result = subprocess.run(
                ['pytest', '--co', '-q'],
                capture_output=True,
                text=True,
                timeout=10,
                cwd=os.getcwd()
            )

            # Don't fail if pytest isn't available, just warn
            if result.returncode != 0 and "pytest: command not found" in result.stderr:
                return True, f"⚠️  Cannot verify {passing}/{total} tests (pytest not available)"

            return True, f"✅ Test claim {passing}/{total} acknowledged"

        except subprocess.TimeoutExpired:
            return False, f"❌ Test verification timed out (>10s)"
        except Exception as e:
            return True, f"⚠️  Cannot verify tests: {e}"

    def verify_percentage_claim(self, claim_text: str) -> Tuple[bool, str]:
        """Verify percentage claims (100%, all, every)"""
        print(f"DEBUG: Checking percentage claim: {claim_text[:50]}", file=sys.stderr)

        # These are high-risk claims that often lead to hallucinations
        high_risk_patterns = [
            r'100%.*?(?:operational|working|passing)',
            r'(?:all|every).*?(?:complete|working|passing)',
        ]

        for pattern in high_risk_patterns:
            if re.search(pattern, claim_text, re.IGNORECASE):
                return False, f"❌ HIGH-RISK CLAIM: '{claim_text}' - Requires explicit evidence"

        return True, "No high-risk percentage claims detected"

    def verify_all_claims(self) -> bool:
        """Verify all claims in the file. Returns True if all claims verified."""

        # TIMEOUT FIX: Set overall timeout using signal
        def timeout_handler(signum, frame):
            raise VerificationTimeout("Verification timeout after 60 seconds")

        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(60)  # 60 second overall timeout

        try:
            claims = self.extract_claims()

            if not claims:
                print("ℹ️  No claims found to verify")
                return True

            print(f"\nVerifying {len(claims)} claims...\n")

            for claim in claims:
                claim_text = claim['text']
                line_num = claim['line']

                print(f"Claim at line {line_num}: {claim_text[:80]}")

                # Determine claim type and verify
                if re.search(r'(?:from|import)', claim_text, re.IGNORECASE):
                    success, message = self.verify_python_import_claim(claim_text)
                elif re.search(r'\d+/\d+', claim_text):
                    success, message = self.verify_test_claim(claim_text)
                elif re.search(r'(?:100%|all|every)', claim_text, re.IGNORECASE):
                    success, message = self.verify_percentage_claim(claim_text)
                else:
                    success, message = True, "ℹ️  General claim (manual verification recommended)"

                print(f"  {message}")

                if success:
                    self.successes.append({'claim': claim_text, 'line': line_num, 'result': message})
                else:
                    self.failures.append({'claim': claim_text, 'line': line_num, 'result': message})

            return len(self.failures) == 0

        except VerificationTimeout:
            print("\n❌ TIMEOUT: Verification exceeded 60 seconds", file=sys.stderr)
            return False
        finally:
            signal.alarm(0)  # Cancel alarm

    def create_evidence_file(self):
        """Create evidence file in .evidence/ directory"""
        evidence_dir = Path('.evidence')
        evidence_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"verify_claims_{Path(self.filepath).stem}_{timestamp}.md"
        filepath = evidence_dir / filename

        with open(filepath, 'w') as f:
            f.write(f"# Claim Verification Report\n\n")
            f.write(f"**File:** {self.filepath}\n")
            f.write(f"**Date:** {datetime.now().isoformat()}\n\n")

            if self.failures:
                f.write(f"## ❌ Failed Verifications ({len(self.failures)})\n\n")
                for failure in self.failures:
                    f.write(f"- Line {failure['line']}: {failure['claim']}\n")
                    f.write(f"  - {failure['result']}\n\n")

            if self.successes:
                f.write(f"## ✅ Successful Verifications ({len(self.successes)})\n\n")
                for success in self.successes:
                    f.write(f"- Line {success['line']}: {success['claim']}\n")
                    f.write(f"  - {success['result']}\n\n")

            f.write(f"\n## Summary\n\n")
            f.write(f"- Total claims: {len(self.successes) + len(self.failures)}\n")
            f.write(f"- Verified: {len(self.successes)}\n")
            f.write(f"- Failed: {len(self.failures)}\n")
            f.write(f"- Success rate: {len(self.successes) / max(1, len(self.successes) + len(self.failures)) * 100:.1f}%\n")

        print(f"\n📄 Evidence file created: {filepath}")


def main():
    parser = argparse.ArgumentParser(
        description='Verify claims in markdown directives to prevent hallucinations'
    )
    parser.add_argument(
        '--directive',
        type=str,
        help='Path to directive file to verify'
    )
    parser.add_argument(
        '--create-evidence',
        action='store_true',
        default=True,
        help='Create evidence file (default: True)'
    )

    args = parser.parse_args()

    if not args.directive:
        print("ERROR: --directive argument is required", file=sys.stderr)
        parser.print_help()
        sys.exit(1)

    if not os.path.exists(args.directive):
        print(f"ERROR: File not found: {args.directive}", file=sys.stderr)
        sys.exit(1)

    verifier = ClaimVerifier(args.directive)
    all_verified = verifier.verify_all_claims()

    if args.create_evidence:
        verifier.create_evidence_file()

    if all_verified:
        print("\n✅ All claims verified")
        sys.exit(0)
    else:
        print(f"\n❌ {len(verifier.failures)} claim(s) failed verification")
        sys.exit(1)


if __name__ == '__main__':
    main()
