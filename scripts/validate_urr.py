#!/usr/bin/env python3
"""
URR (Unified Readiness Report) Validator

Validates URR markdown files for SOP v17.6 compliance.
Checks structure, required sections, and format consistency.
"""

import argparse
import re
import sys
from pathlib import Path
from typing import List, Tuple


class URRValidator:
    """Validator for Unified Readiness Report markdown files."""

    REQUIRED_SECTIONS = [
        "Executive Summary",
        "Readiness Status",
        "Quality Metrics",
        "Security Assessment",
        "Deployment Checklist",
    ]

    def __init__(self, urr_path: Path):
        self.urr_path = urr_path
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def validate(self) -> bool:
        """Run all validation checks."""
        print(f"🔍 Validating URR: {self.urr_path}")
        print("=" * 60)

        if not self._check_file_exists():
            return False

        content = self._read_file()
        if content is None:
            return False

        self._check_required_sections(content)
        self._check_markdown_format(content)
        self._check_metrics_format(content)

        return self._report_results()

    def _check_file_exists(self) -> bool:
        """Check if URR file exists."""
        if not self.urr_path.exists():
            error_msg = f"URR file not found: {self.urr_path}"
            self.errors.append(error_msg)
            print(f"❌ {error_msg}")
            return False
        
        if not self.urr_path.is_file():
            error_msg = f"URR path is not a file: {self.urr_path}"
            self.errors.append(error_msg)
            print(f"❌ {error_msg}")
            return False
        
        print(f"✅ File exists: {self.urr_path}")
        return True

    def _read_file(self) -> str | None:
        """Read and return file content."""
        try:
            content = self.urr_path.read_text(encoding="utf-8")
            print(f"✅ File readable ({len(content)} bytes)")
            return content
        except Exception as e:
            self.errors.append(f"Failed to read URR file: {e}")
            return None

    def _check_required_sections(self, content: str) -> None:
        """Check if all required sections are present."""
        print("\n📋 Checking Required Sections:")
        
        for section in self.REQUIRED_SECTIONS:
            # Match markdown headers with any level (# to ######)
            # Escape section name and use raw string properly
            escaped_section = re.escape(section)
            pattern = r'^#{1,6}\s+' + escaped_section + r'\s*$'
            if re.search(pattern, content, re.MULTILINE):
                print(f"  ✅ {section}")
            else:
                self.warnings.append(f"Missing recommended section: {section}")
                print(f"  ⚠️  {section} (recommended)")

    def _check_markdown_format(self, content: str) -> None:
        """Check basic markdown formatting."""
        print("\n📝 Checking Markdown Format:")
        
        # Check for at least one header
        if re.search(r'^#\s+', content, re.MULTILINE):
            print("  ✅ Contains markdown headers")
        else:
            self.errors.append("No markdown headers found")
            print("  ❌ No markdown headers found")

        # Check for empty file
        if len(content.strip()) < 100:
            self.warnings.append("URR content is very short (< 100 chars)")
            print(f"  ⚠️  Content is short ({len(content.strip())} chars)")
        else:
            print(f"  ✅ Content size: {len(content)} bytes")

    def _check_metrics_format(self, content: str) -> None:
        """Check for presence of metrics/status indicators."""
        print("\n📊 Checking Metrics & Status:")
        
        # Look for common metric patterns
        metric_patterns = [
            (r'\b(PASS|FAIL|BLOCKED|READY|NOT_READY)\b', "Status indicators"),
            (r'\b\d+%', "Percentage metrics"),
            (r'\b(P0|P1|P2|P3)\b', "Priority indicators"),
        ]
        
        found_metrics = False
        for pattern, description in metric_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                print(f"  ✅ Found {description}")
                found_metrics = True
        
        if not found_metrics:
            self.warnings.append("No metrics or status indicators found")
            print("  ⚠️  No metrics found (recommended)")

    def _report_results(self) -> bool:
        """Print validation results and return success status."""
        print("\n" + "=" * 60)
        print("📊 Validation Results:")
        print("=" * 60)
        
        if self.errors:
            print(f"\n❌ ERRORS ({len(self.errors)}):")
            for error in self.errors:
                print(f"  • {error}")
        
        if self.warnings:
            print(f"\n⚠️  WARNINGS ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"  • {warning}")
        
        if not self.errors and not self.warnings:
            print("\n✅ All checks passed!")
            return True
        elif not self.errors:
            print("\n✅ Validation passed with warnings")
            return True
        else:
            print(f"\n❌ Validation failed with {len(self.errors)} error(s)")
            return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Validate URR (Unified Readiness Report) markdown files"
    )
    parser.add_argument(
        "--urr",
        type=Path,
        default=Path("DevAge/coordination/UNIFIED_READINESS_REPORT.md"),
        help="Path to URR markdown file (default: DevAge/coordination/UNIFIED_READINESS_REPORT.md)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as errors",
    )
    
    args = parser.parse_args()
    
    validator = URRValidator(args.urr)
    success = validator.validate()
    
    # In strict mode, warnings count as failures
    if args.strict and validator.warnings:
        print("\n⚠️  Strict mode: treating warnings as errors")
        success = False
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
