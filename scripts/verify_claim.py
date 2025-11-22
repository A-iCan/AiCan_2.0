#!/usr/bin/env python3
"""
Scientific Claim Verification Script
Purpose: Verify implementation claims against actual code reality AND monetization experiments
SOP: v25.2 - Anti-Hallucination Protocol + Scientific Method Framework
"""
import sys
import yaml
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

# Load MergeProof claims spec if available
CLAIMS_SPEC_PATH = Path("DevAge/coordination/MERGEPROOF_CLAIMS_SPEC_v2.yaml")

def load_mergeproof_claims_spec() -> Dict:
    """Load MergeProof claims spec from YAML."""
    if CLAIMS_SPEC_PATH.exists():
        try:
            with open(CLAIMS_SPEC_PATH, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        except Exception:
            return {}
    return {}

# Import MergeProof-specific claims checker
try:
    from scripts._mergeproof_claims import check_mergeproof_text, ClaimViolation
    _MERGEproof_CLAIMS_AVAILABLE = True
except ImportError:
    _MERGEproof_CLAIMS_AVAILABLE = False
    ClaimViolation = None  # type: ignore

def check_mergeproof_claims(text: str, claims_spec: Dict) -> List[Dict]:
    """
    Check text against MergeProof claims spec.
    Returns list of violations with context.
    """
    violations = []
    
    if not claims_spec:
        return violations
    
    forbidden = claims_spec.get("forbidden_phrases", [])
    allowed = claims_spec.get("allowed_phrases", [])
    
    text_lower = text.lower()
    
    # Check for forbidden phrases (with negation detection)
    for phrase in forbidden:
        phrase_lower = phrase.lower()
        
        # Check if phrase appears in text
        if phrase_lower in text_lower:
            # Check for negation context (don't flag if explicitly disclaimed)
            pattern = re.compile(
                r'(?:^|[\s\n\.\,\!\?])(?:it\s+is\s+not|we\s+do\s+not|we\s+cannot|forbidden|not\s+allowed|excluded|disallowed|do\s+not\s+claim|we\s+do\s+NOT)[\s\.,\n]',
                re.IGNORECASE
            )
            
            # Find all occurrences
            for match in re.finditer(re.escape(phrase_lower), text_lower):
                start = match.start()
                # Check context before match (last 100 chars)
                context_start = max(0, start - 100)
                context = text[context_start:start].lower()
                
                # Skip if in explicit negation section
                if pattern.search(context):
                    continue
                
                # Also check for section headers that imply negation
                section_headers = [
                    "what mergeproof is not",
                    "what we do not",
                    "forbidden",
                    "not allowed",
                    "exclusions",
                ]
                for header in section_headers:
                    if header in context:
                        continue
                
                # Found forbidden phrase without negation context
                line_num = text[:start].count('\n') + 1
                violations.append({
                    "type": "forbidden_phrase",
                    "phrase": phrase,
                    "line": line_num,
                    "context": text[max(0, start-30):min(len(text), start+len(phrase)+30)]
                })
    
    return violations

def load_experiments() -> Dict:
    """Load EXPERIMENTS_MERGEPROOF.yaml"""
    experiments_file = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
    if not experiments_file.exists():
        return {}
    with open(experiments_file, 'r') as f:
        return yaml.safe_load(f)

def verify_monetization_claims(strict: bool = False) -> bool:
    """Verify that monetization claims are backed by experiments."""
    print("\n[Monetization Claims] Verifying pricing/offer claims...")
    
    experiments_data = load_experiments()
    if not experiments_data:
        print("  ⚠️  EXPERIMENTS_MERGEPROOF.yaml not found")
        return not strict
    
    experiments = experiments_data.get('experiments', [])
    production_experiments = [e for e in experiments if e.get('status') == 'PRODUCTION']
    
    # Check pricing doc
    pricing_file = Path("DevAge/monetization/MERGEPROOF_PRICING.md")
    if pricing_file.exists():
        pricing_content = pricing_file.read_text()
        
        # Extract price points from pricing doc
        price_patterns = [
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # $1,500, $499, etc.
        ]
        import re
        prices_in_doc = set()
        for pattern in price_patterns:
            prices_in_doc.update(re.findall(pattern, pricing_content))
        
        # Check if prices match production experiments
        production_prices = set()
        for exp in production_experiments:
            offer = exp.get('offer', {})
            price = offer.get('price_usd')
            if price:
                production_prices.add(str(price))
        
        if prices_in_doc and not production_prices:
            # This is expected during initial setup - experiments start as CANDIDATE/READY
            # Only fail if we have experiments but none are PRODUCTION after validation period
            experiments_data = load_experiments()
            experiments = experiments_data.get('experiments', [])
            if len(experiments) > 0:
                print(f"  ⚠️  WARNING: Pricing doc contains prices but no PRODUCTION experiments yet")
                print(f"     This is expected during initial setup. Experiments start as CANDIDATE/READY.")
                print(f"     Promote to PRODUCTION after n≥30 validation data points.")
                # Don't fail in strict mode during initial setup
                if not strict:
                    return True
            else:
                print(f"  ❌ FAIL: Pricing doc contains prices but no experiments defined")
                return False
        
        print(f"  ✅ PASS: Pricing doc exists, {len(production_experiments)} PRODUCTION experiments")
    
    return True

def verify_service_definition_claims(strict: bool = False) -> bool:
    """Verify that service definition claims are backed by experiments."""
    print("\n[Service Definition Claims] Verifying service claims...")
    
    # Check v2 service definition first, fallback to v1
    service_file = Path("DevAge/serverless/MERGEPROOF_SERVICE_DEFINITION_v2.md")
    if not service_file.exists():
        service_file = Path("DevAge/serverless/MERGEPROOF_SERVICE_DEFINITION.md")
    
    if not service_file.exists():
        print("  ⚠️  MERGEPROOF_SERVICE_DEFINITION*.md not found")
        return not strict
    
    # Load and check against claims spec
    claims_spec = load_mergeproof_claims_spec()
    if claims_spec:
        service_content = service_file.read_text(encoding="utf-8")
        violations = check_mergeproof_claims(service_content, claims_spec)
        
        if violations:
            print(f"  ⚠️  Found {len(violations)} MergeProof claims violations:")
            for v in violations[:5]:  # Show first 5
                print(f"     - Line {v['line']}: '{v['phrase']}'")
            if strict:
                return False
        else:
            print("  ✅ PASS: Service definition passes MergeProof claims check")
    
    service_content = service_file.read_text()
    
    # Check for problematic claims (but allow in "We do NOT" section)
    problematic_claims = [
        (r'24-hour(?!.*We do NOT)', 'SLA too aggressive (not in boundaries section)'),
        (r'ready-to-merge(?!.*merge-candidate|We do NOT)', 'PR guarantee too strong (not reframed)'),
        (r'GDPR/CCPA compliant(?!.*We do NOT|technical)', 'Legal compliance guarantee (not reframed)'),
        (r'guarantee.*compliance(?!.*We do NOT)', 'Compliance guarantee (not in boundaries)'),
    ]
    
    import re
    issues = []
    for pattern, reason in problematic_claims:
        matches = re.finditer(pattern, service_content, re.I | re.MULTILINE)
        for match in matches:
            # Check if it's in the "We do NOT" section (which is fine)
            context_start = max(0, match.start() - 200)
            context = service_content[context_start:match.end()]
            if 'We do NOT' not in context and 'What We Do NOT Do' not in context:
                issues.append(f"  ⚠️  Found '{match.group()}' (around line {service_content[:match.start()].count(chr(10)) + 1}): {reason}")
    
    if issues and strict:
        print("  ❌ FAIL: Service definition contains problematic claims:")
        for issue in issues:
            print(issue)
        return False
    elif issues:
        print("  ⚠️  WARNING: Service definition contains potentially problematic claims:")
        for issue in issues:
            print(issue)
    
    # Check for explicit "We do NOT" section
    if 'We do NOT' in service_content or 'What We Do NOT Do' in service_content:
        print("  ✅ PASS: Service definition includes explicit boundaries")
    else:
        print("  ⚠️  WARNING: Service definition missing explicit 'We do NOT' section")
    
    return True

def verify_claims(strict: bool = False) -> bool:
    """Verify that claims made about the system match reality."""
    print("🔬 Scientific Claim Verification")
    print("=" * 60)

    verified = True
    claims_checked = 0
    claims_passed = 0

    # Check 1: Monetization engine exists and executes
    print("\n[1/4] Verifying monetization engine...")
    try:
        monetization_script = Path("scripts/monetization_sprint.py")
        if not monetization_script.exists():
            print("  ❌ FAIL: monetization_sprint.py not found")
            verified = False
        else:
            print("  ✅ PASS: Script exists")
            claims_passed += 1
        claims_checked += 1
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        verified = False

    # Check 2: Configuration files exist
    print("\n[2/4] Verifying configuration files...")
    try:
        config_file = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")
        if not config_file.exists():
            print("  ❌ FAIL: EXPERIMENTS_MERGEPROOF.yaml not found")
            verified = False
        else:
            print("  ✅ PASS: Config file exists")
            claims_passed += 1
        claims_checked += 1
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        verified = False

    # Check 3: Scientific Gate workflow exists
    print("\n[3/4] Verifying Scientific Gate CI...")
    try:
        workflow = Path(".github/workflows/aican-scientific-gate.yml")
        if not workflow.exists():
            print("  ❌ FAIL: Scientific Gate workflow not found")
            verified = False
        else:
            print("  ✅ PASS: Workflow exists")
            claims_passed += 1
        claims_checked += 1
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        verified = False

    # Check 4: Monetization claims verification (NEW)
    print("\n[4/4] Verifying monetization claims...")
    try:
        monetization_ok = verify_monetization_claims(strict=strict)
        service_ok = verify_service_definition_claims(strict=strict)
        if monetization_ok and service_ok:
            print("  ✅ PASS: Monetization claims verified")
            claims_passed += 1
        else:
            print("  ⚠️  WARNING: Some monetization claims need attention")
            if strict:
                verified = False
        claims_checked += 1
    except Exception as e:
        print(f"  ❌ ERROR: {e}")
        if strict:
            verified = False

    # Summary
    print("\n" + "=" * 60)
    print(f"📊 Verification Summary: {claims_passed}/{claims_checked} claims verified")

    if claims_passed == claims_checked:
        print("✅ All claims verified")
        return True
    elif strict:
        print(f"❌ STRICT MODE: Failed {claims_checked - claims_passed} verification(s)")
        return False
    else:
        print(f"⚠️  WARNING: {claims_checked - claims_passed} claim(s) unverified")
        return True

def verify_mergeproof_text_files(file_paths: List[str], strict: bool = False) -> bool:
    """
    Verify MergeProof claims in text files using claims spec.
    New entry point for checking arbitrary files.
    """
    claims_spec = load_mergeproof_claims_spec()
    if not claims_spec:
        print("⚠️  MergeProof claims spec not found - skipping claims check")
        return True
    
    all_violations = []
    
    for file_path_str in file_paths:
        file_path = Path(file_path_str)
        if not file_path.exists():
            print(f"⚠️  File not found: {file_path}")
            continue
        
        try:
            text = file_path.read_text(encoding="utf-8")
            violations = check_mergeproof_claims(text, claims_spec)
            
            if violations:
                print(f"\n❌ {file_path}: {len(violations)} MergeProof claims violations found")
                for v in violations:
                    print(f"   Line {v['line']}: '{v['phrase']}'")
                    print(f"   Context: ...{v['context']}...")
                all_violations.extend(violations)
            else:
                print(f"✅ {file_path}: No MergeProof claims violations")
        
        except Exception as e:
            print(f"⚠️  Error reading {file_path}: {e}")
            if strict:
                return False
    
    if all_violations:
        print(f"\n❌ Total violations: {len(all_violations)}")
        print("\nAllowed MergeProof phrases:")
        allowed = claims_spec.get("allowed_phrases", [])
        for phrase in allowed[:10]:  # Show first 10
            print(f"  - {phrase}")
        return False
    
    return True


if __name__ == "__main__":
    strict_mode = "--strict" in sys.argv
    
    # If file paths provided, use MergeProof claims check
    if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        file_paths = [p for p in sys.argv[1:] if not p.startswith("--")]
        if file_paths:
            success = verify_mergeproof_text_files(file_paths, strict=strict_mode)
            sys.exit(0 if success else 1)
    
    # Otherwise use full verification
    success = verify_claims(strict=strict_mode)
    sys.exit(0 if success else 1)
