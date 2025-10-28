#!/usr/bin/env python3
"""
URR (Unified Readiness Report) Gate - Evidence Validator
Purpose: Validate that Unified Readiness Report includes verifiable evidence
Status: Active implementation enforcing SOP v18 evidence requirements
SOP: v18.0, v22.0
"""
import sys
import os
import re
from pathlib import Path

def validate_urr_exists():
    """Check if UNIFIED_READINESS_REPORT.md exists."""
    urr_path = Path("UNIFIED_READINESS_REPORT.md")
    if not urr_path.exists():
        print("❌ FAILED: UNIFIED_READINESS_REPORT.md not found")
        print("   Required at repository root: UNIFIED_READINESS_REPORT.md")
        return False
    print("✅ PASSED: UNIFIED_READINESS_REPORT.md exists")
    return True

def validate_urr_structure(content):
    """Validate that URR has proper claim-evidence structure."""
    errors = []
    
    # Check for required headers
    required_headers = [
        "Unified Readiness Report",
        "correlation_id:",
        "sop:",
        "Evidence"
    ]
    
    for header in required_headers:
        if header not in content:
            errors.append(f"Missing required header/field: {header}")
    
    # Check for claim-evidence pattern
    # Look for claims (### Claim) followed by evidence (** Evidence)
    claims = re.findall(r'###\s+Claim\s+[\d\.]+:', content)
    evidences = re.findall(r'\*\*Evidence\s+[\d\.]+:', content)
    
    if len(claims) == 0:
        errors.append("No claims found (expected ### Claim X.Y: format)")
    else:
        print(f"✅ Found {len(claims)} claims")
    
    if len(evidences) == 0:
        errors.append("No evidence items found (expected **Evidence X.Y.Z: format)")
    else:
        print(f"✅ Found {len(evidences)} evidence items")
    
    # Validate that there's at least some evidence per claim
    if len(claims) > 0 and len(evidences) < len(claims):
        errors.append(f"Insufficient evidence: {len(evidences)} evidence items for {len(claims)} claims")
    
    return errors

def validate_evidence_quality(content):
    """Validate that evidence includes verifiable artifacts."""
    errors = []
    warnings = []
    
    # Check for verifiable artifact types
    artifact_patterns = {
        'file_references': r'(?:\*\*File:\*\*|\*\*Path:\*\*|\*\*Directory:\*\*)\s+`[^`]+`',
        'urls': r'https?://[^\s\)]+',
        'verification_commands': r'```bash\n.*?\n```',
        'json_snippets': r'```json\n.*?\n```',
        'git_references': r'(?:commit|Commit|Git Commit):\s*[a-f0-9]{7,40}',
    }
    
    for artifact_type, pattern in artifact_patterns.items():
        matches = re.findall(pattern, content, re.DOTALL)
        count = len(matches)
        if count > 0:
            print(f"✅ Found {count} {artifact_type.replace('_', ' ')}")
        else:
            warnings.append(f"No {artifact_type.replace('_', ' ')} found (recommended)")
    
    # Check for verification commands section
    if "Verification Commands" in content or "## §14. Verification Commands" in content:
        print("✅ Verification commands section present")
    else:
        warnings.append("No verification commands section found")
    
    # Check for approval checklist
    if "Approval Checklist" in content or "## §15. Approval Checklist" in content:
        print("✅ Approval checklist present")
    else:
        errors.append("Missing approval checklist section")
    
    return errors, warnings

def validate_file_references(content):
    """Validate that referenced files actually exist."""
    errors = []
    warnings = []
    
    # Extract file references
    file_pattern = r'\*\*File:\*\*\s+`([^`]+)`'
    file_refs = re.findall(file_pattern, content)
    
    if not file_refs:
        # Try alternate patterns
        file_pattern2 = r'(?:\*\*Path:\*\*|\*\*Directory:\*\*)\s+`([^`]+)`'
        file_refs = re.findall(file_pattern2, content)
    
    checked_files = set()
    for file_ref in file_refs:
        if file_ref in checked_files:
            continue
        checked_files.add(file_ref)
        
        # Clean up the path
        file_path = file_ref.strip()
        
        # Skip URLs and special paths
        if file_path.startswith('http') or file_path.startswith('$'):
            continue
        
        # Check if file or directory exists
        if os.path.exists(file_path):
            # Don't print for each file to avoid clutter
            pass
        else:
            warnings.append(f"Referenced file not found: {file_path}")
    
    if len(checked_files) > 0:
        print(f"✅ Checked {len(checked_files)} file references")
    
    return errors, warnings

def main():
    """Main validation function."""
    print("=" * 60)
    print("URR Gate: Unified Readiness Report Validator")
    print("SOP v18.0 - Verifiable Action Protocol Compliance")
    print("=" * 60)
    print()
    
    all_errors = []
    all_warnings = []
    
    # Step 1: Check if URR exists
    if not validate_urr_exists():
        return 1
    
    # Step 2: Read URR content
    try:
        with open("UNIFIED_READINESS_REPORT.md", "r") as f:
            content = f.read()
        print(f"✅ Read URR ({len(content)} bytes)")
    except Exception as e:
        print(f"❌ FAILED: Cannot read UNIFIED_READINESS_REPORT.md: {e}")
        return 1
    
    print()
    print("Validating URR Structure...")
    print("-" * 60)
    
    # Step 3: Validate structure
    structure_errors = validate_urr_structure(content)
    all_errors.extend(structure_errors)
    
    print()
    print("Validating Evidence Quality...")
    print("-" * 60)
    
    # Step 4: Validate evidence quality
    quality_errors, quality_warnings = validate_evidence_quality(content)
    all_errors.extend(quality_errors)
    all_warnings.extend(quality_warnings)
    
    print()
    print("Validating File References...")
    print("-" * 60)
    
    # Step 5: Validate file references
    file_errors, file_warnings = validate_file_references(content)
    all_errors.extend(file_errors)
    all_warnings.extend(file_warnings)
    
    # Summary
    print()
    print("=" * 60)
    print("VALIDATION SUMMARY")
    print("=" * 60)
    
    if all_errors:
        print(f"❌ ERRORS: {len(all_errors)}")
        for error in all_errors:
            print(f"   - {error}")
    
    if all_warnings:
        print(f"⚠️  WARNINGS: {len(all_warnings)}")
        for warning in all_warnings[:5]:  # Show first 5 warnings
            print(f"   - {warning}")
        if len(all_warnings) > 5:
            print(f"   ... and {len(all_warnings) - 5} more warnings")
    
    if not all_errors and not all_warnings:
        print("✅ ALL CHECKS PASSED - No errors or warnings")
    elif not all_errors:
        print("✅ VALIDATION PASSED - No critical errors (warnings can be addressed)")
    else:
        print("❌ VALIDATION FAILED - Critical errors must be fixed")
    
    print()
    
    # Return exit code
    if all_errors:
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())

