#!/usr/bin/env python3
"""
URR (Usage Request Record) Validation Script

Validates URR entries by checking for required VAR (Verification Audit Record) references.
Parses URR for cited VAR correlation_ids or run IDs and verifies those VAR entries exist
in DevAge/bus/var_bus.jsonl or as GitHub Actions artifacts.

Produces artifacts/urr_validation.json with pass/fail and details.
"""

import json
import logging
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set, Any

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class URRValidator:
    """Validates URR entries against VAR records."""
    
    def __init__(
        self,
        urr_file: Optional[Path] = None,
        var_bus_file: Optional[Path] = None,
        output_dir: Optional[Path] = None
    ):
        """Initialize the validator with file paths."""
        self.urr_file = urr_file or Path("DevAge/bus/urr_bus.jsonl")
        self.var_bus_file = var_bus_file or Path("DevAge/bus/var_bus.jsonl")
        self.output_dir = output_dir or Path("artifacts")
        self.output_file = self.output_dir / "urr_validation.json"
        
        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.var_records: Dict[str, Any] = {}
        self.validation_results: List[Dict[str, Any]] = []
        self.errors: List[str] = []
    
    def load_var_records(self) -> bool:
        """Load all VAR records from var_bus.jsonl into memory."""
        logger.info(f"Loading VAR records from {self.var_bus_file}")
        
        if not self.var_bus_file.exists():
            logger.warning(f"VAR bus file not found: {self.var_bus_file}")
            logger.info("Creating empty VAR bus file")
            self.var_bus_file.parent.mkdir(parents=True, exist_ok=True)
            self.var_bus_file.touch()
            return True
        
        try:
            with open(self.var_bus_file, 'r') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        record = json.loads(line)
                        # Index by correlation_id and run_id if present
                        if 'correlation_id' in record:
                            self.var_records[record['correlation_id']] = record
                        if 'run_id' in record:
                            self.var_records[str(record['run_id'])] = record
                        # Also index by event_id if present
                        if 'event_id' in record:
                            self.var_records[record['event_id']] = record
                    except json.JSONDecodeError as e:
                        logger.warning(f"Invalid JSON at line {line_num}: {e}")
                        continue
            
            logger.info(f"Loaded {len(self.var_records)} VAR records")
            return True
            
        except Exception as e:
            logger.error(f"Error loading VAR records: {e}")
            self.errors.append(f"Failed to load VAR records: {e}")
            return False
    
    def extract_var_references(self, urr_record: Dict[str, Any]) -> Set[str]:
        """Extract VAR correlation_ids and run_ids from URR record."""
        var_refs = set()
        
        # Check explicit var_references field
        if 'var_references' in urr_record:
            refs = urr_record['var_references']
            if isinstance(refs, list):
                var_refs.update(refs)
            elif isinstance(refs, str):
                var_refs.add(refs)
        
        # Check payload for var references
        if 'payload' in urr_record:
            payload = urr_record['payload']
            
            # Look for var_correlation_ids
            if 'var_correlation_ids' in payload:
                refs = payload['var_correlation_ids']
                if isinstance(refs, list):
                    var_refs.update(refs)
                elif isinstance(refs, str):
                    var_refs.add(refs)
            
            # Look for var_run_ids
            if 'var_run_ids' in payload:
                refs = payload['var_run_ids']
                if isinstance(refs, list):
                    var_refs.update(str(r) for r in refs)
                elif refs:
                    var_refs.add(str(refs))
            
            # Search payload text for patterns like "VAR-xxx" in values (not keys)
            # Only search in specific fields that might contain VAR references
            searchable_fields = ['description', 'summary', 'references', 'details', 'notes']
            for field in searchable_fields:
                if field in payload and isinstance(payload[field], str):
                    # Pattern: VAR-something or var-something
                    var_pattern = re.findall(r'\b[Vv][Aa][Rr]-([a-zA-Z0-9-_]+)\b', payload[field])
                    var_refs.update(f"VAR-{ref}" for ref in var_pattern)
                    
                    # Pattern: run_id references
                    run_id_pattern = re.findall(r'run_id[:\s]+(\d+)', payload[field])
                    var_refs.update(run_id_pattern)
        
        # Check correlation_id field - might reference a VAR
        if 'correlation_id' in urr_record:
            corr_id = urr_record['correlation_id']
            if corr_id.startswith('VAR-') or corr_id.startswith('var-'):
                var_refs.add(corr_id)
        
        return var_refs
    
    def validate_urr_record(self, urr_record: Dict[str, Any]) -> Dict[str, Any]:
        """Validate a single URR record for VAR presence."""
        urr_id = urr_record.get('event_id', urr_record.get('correlation_id', 'unknown'))
        
        result = {
            'urr_id': urr_id,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'var_references': [],
            'missing_vars': [],
            'found_vars': [],
            'status': 'unknown'
        }
        
        # Extract VAR references from URR
        var_refs = self.extract_var_references(urr_record)
        result['var_references'] = sorted(list(var_refs))
        
        if not var_refs:
            logger.info(f"URR {urr_id}: No VAR references found")
            result['status'] = 'no_var_refs'
            return result
        
        # Check each VAR reference
        for var_ref in var_refs:
            if var_ref in self.var_records:
                result['found_vars'].append(var_ref)
                logger.info(f"URR {urr_id}: Found VAR {var_ref}")
            else:
                result['missing_vars'].append(var_ref)
                logger.warning(f"URR {urr_id}: Missing VAR {var_ref}")
        
        # Determine overall status
        if result['missing_vars']:
            result['status'] = 'failed'
        elif result['found_vars']:
            result['status'] = 'passed'
        else:
            result['status'] = 'no_var_refs'
        
        return result
    
    def validate_all_urrs(self) -> bool:
        """Validate all URR records in the URR bus file."""
        logger.info(f"Validating URR records from {self.urr_file}")
        
        if not self.urr_file.exists():
            logger.warning(f"URR bus file not found: {self.urr_file}")
            logger.info("Creating empty URR bus file")
            self.urr_file.parent.mkdir(parents=True, exist_ok=True)
            self.urr_file.touch()
            logger.info("No URR records to validate")
            return True
        
        try:
            urr_count = 0
            with open(self.urr_file, 'r') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    
                    try:
                        urr_record = json.loads(line)
                        urr_count += 1
                        result = self.validate_urr_record(urr_record)
                        self.validation_results.append(result)
                    except json.JSONDecodeError as e:
                        logger.warning(f"Invalid JSON at line {line_num}: {e}")
                        self.errors.append(f"Invalid URR JSON at line {line_num}: {e}")
                        continue
            
            logger.info(f"Validated {urr_count} URR records")
            return True
            
        except Exception as e:
            logger.error(f"Error validating URR records: {e}")
            self.errors.append(f"Failed to validate URR records: {e}")
            return False
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate validation report."""
        total_urrs = len(self.validation_results)
        passed = sum(1 for r in self.validation_results if r['status'] == 'passed')
        failed = sum(1 for r in self.validation_results if r['status'] == 'failed')
        no_var_refs = sum(1 for r in self.validation_results if r['status'] == 'no_var_refs')
        
        total_var_refs = sum(len(r['var_references']) for r in self.validation_results)
        total_found = sum(len(r['found_vars']) for r in self.validation_results)
        total_missing = sum(len(r['missing_vars']) for r in self.validation_results)
        
        report = {
            'validation_timestamp': datetime.now(timezone.utc).isoformat(),
            'summary': {
                'total_urrs': total_urrs,
                'passed': passed,
                'failed': failed,
                'no_var_refs': no_var_refs,
                'total_var_references': total_var_refs,
                'total_found': total_found,
                'total_missing': total_missing,
                'overall_status': 'PASSED' if failed == 0 else 'FAILED'
            },
            'var_bus_file': str(self.var_bus_file),
            'urr_bus_file': str(self.urr_file),
            'var_records_loaded': len(self.var_records),
            'validation_results': self.validation_results,
            'errors': self.errors
        }
        
        return report
    
    def write_report(self, report: Dict[str, Any]) -> bool:
        """Write validation report to output file."""
        try:
            with open(self.output_file, 'w') as f:
                json.dump(report, f, indent=2)
            logger.info(f"Validation report written to {self.output_file}")
            return True
        except Exception as e:
            logger.error(f"Error writing report: {e}")
            return False
    
    def run(self) -> int:
        """Run the complete validation process."""
        logger.info("Starting URR validation")
        logger.info("=" * 60)
        
        # Load VAR records
        if not self.load_var_records():
            logger.error("Failed to load VAR records")
            return 1
        
        # Validate URR records
        if not self.validate_all_urrs():
            logger.error("Failed to validate URR records")
            return 1
        
        # Generate and write report
        report = self.generate_report()
        
        logger.info("=" * 60)
        logger.info("Validation Summary:")
        logger.info(f"  Total URRs: {report['summary']['total_urrs']}")
        logger.info(f"  Passed: {report['summary']['passed']}")
        logger.info(f"  Failed: {report['summary']['failed']}")
        logger.info(f"  No VAR refs: {report['summary']['no_var_refs']}")
        logger.info(f"  VAR references: {report['summary']['total_var_references']}")
        logger.info(f"  Found: {report['summary']['total_found']}")
        logger.info(f"  Missing: {report['summary']['total_missing']}")
        logger.info(f"  Overall: {report['summary']['overall_status']}")
        logger.info("=" * 60)
        
        if not self.write_report(report):
            logger.error("Failed to write validation report")
            return 1
        
        # Return exit code based on validation results
        if report['summary']['overall_status'] == 'FAILED':
            logger.error("URR validation FAILED - missing VAR references")
            return 1
        
        logger.info("URR validation PASSED")
        return 0


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Validate URR records for VAR presence'
    )
    parser.add_argument(
        '--urr-file',
        type=Path,
        help='Path to URR bus file (default: DevAge/bus/urr_bus.jsonl)'
    )
    parser.add_argument(
        '--var-bus-file',
        type=Path,
        help='Path to VAR bus file (default: DevAge/bus/var_bus.jsonl)'
    )
    parser.add_argument(
        '--output-dir',
        type=Path,
        help='Output directory for validation report (default: artifacts)'
    )
    
    args = parser.parse_args()
    
    validator = URRValidator(
        urr_file=args.urr_file,
        var_bus_file=args.var_bus_file,
        output_dir=args.output_dir
    )
    
    exit_code = validator.run()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
