#!/usr/bin/env python3
"""
Bus Message Validator (SOP v24.1 Compliance)
Validates message_bus.jsonl against Standard Operating Procedure v24.1 requirements.
Author: Claude Code 2
Timestamp: 2025-11-05T02:50:00Z
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from collections import defaultdict

class BusValidator:
    """Validates bus messages against SOP v24.1 schema."""
    
    # Required fields per SOP v24.1
    REQUIRED_FIELDS = {
        'from': str,           # Agent name (full, no abbreviations)
        'to': (str, list),     # Recipient(s)
        'type': str,           # Message type (COORDINATION, STATUS, TASK, etc.)
        'correlation_id': str, # Unique identifier per Section 4.2
        'priority': str,       # P0, P1, P2 per Section 2
        'sop': str,            # SOP version (v24.0 or v24.1)
        'ts': str,             # ISO 8601 timestamp
        'verification': dict   # Verification record (Section 9.1)
    }
    
    # Required fields in verification
    VERIFICATION_FIELDS = {
        'mvg_timestamp': str,      # Measurement timestamp
        'freshness_seconds': int   # Age of data
    }
    
    def __init__(self, bus_path):
        self.bus_path = Path(bus_path)
        self.results = {
            'total_messages': 0,
            'compliant_messages': 0,
            'non_compliant_messages': 0,
            'violations_by_type': defaultdict(int),
            'violations_by_agent': defaultdict(list),
            'agent_compliance': defaultdict(lambda: {'total': 0, 'compliant': 0}),
            'sample_violations': []
        }
    
    def validate_message(self, message_dict):
        """Validate a single message against SOP v24.1 schema."""
        violations = []
        
        # Check required fields
        for field, expected_type in self.REQUIRED_FIELDS.items():
            if field not in message_dict:
                violations.append(f"MISSING_FIELD: {field}")
            elif not isinstance(message_dict[field], expected_type):
                violations.append(f"TYPE_ERROR: {field} is {type(message_dict[field]).__name__}, expected {expected_type}")
        
        # Validate verification block
        if 'verification' in message_dict:
            verification = message_dict['verification']
            if not isinstance(verification, dict):
                violations.append("TYPE_ERROR: verification must be dict")
            else:
                for field in self.VERIFICATION_FIELDS:
                    if field not in verification:
                        violations.append(f"MISSING_VERIFICATION_FIELD: {field}")
        else:
            violations.append("MISSING_FIELD: verification")
        
        # Validate Communicate-Coordinate-Collaborate protocol
        if message_dict.get('type') == 'COORDINATION_INTENT':
            if 'stream' not in message_dict:
                violations.append("MISSING_FIELD: stream (required for COORDINATION_INTENT)")
        
        # Check abbreviations in agent name
        agent_name = message_dict.get('from', '')
        if agent_name and any(abbr in agent_name for abbr in ['CC', 'CU', 'GH', 'GG', 'TAA']):
            violations.append(f"ABBREVIATION_VIOLATION: Agent name '{agent_name}' contains prohibited abbreviation")
        
        return violations
    
    def run(self):
        """Run validation on all messages in bus."""
        if not self.bus_path.exists():
            print(f"ERROR: Bus file not found: {self.bus_path}")
            return False
        
        print(f"[VALIDATOR] Reading messages from: {self.bus_path}")
        
        try:
            with open(self.bus_path, 'r') as f:
                for line_num, line in enumerate(f, 1):
                    if not line.strip():
                        continue
                    
                    try:
                        message = json.loads(line)
                        self.results['total_messages'] += 1
                        
                        violations = self.validate_message(message)
                        agent = message.get('from', 'UNKNOWN')
                        self.results['agent_compliance'][agent]['total'] += 1
                        
                        if violations:
                            self.results['non_compliant_messages'] += 1
                            self.results['violations_by_agent'][agent].extend(violations)
                            for violation in violations:
                                self.results['violations_by_type'][violation] += 1
                            
                            # Capture first 5 violations for debugging
                            if len(self.results['sample_violations']) < 5:
                                self.results['sample_violations'].append({
                                    'line': line_num,
                                    'agent': agent,
                                    'violations': violations[:3]
                                })
                        else:
                            self.results['compliant_messages'] += 1
                            self.results['agent_compliance'][agent]['compliant'] += 1
                    
                    except json.JSONDecodeError as e:
                        self.results['violations_by_type']['JSON_PARSE_ERROR'] += 1
        
        except IOError as e:
            print(f"ERROR: Cannot read bus file: {e}")
            return False
        
        return True
    
    def report(self):
        """Generate compliance report."""
        total = self.results['total_messages']
        compliant = self.results['compliant_messages']
        non_compliant = self.results['non_compliant_messages']
        
        if total == 0:
            print("ERROR: No messages found in bus")
            return
        
        compliance_rate = (compliant / total * 100) if total > 0 else 0
        
        print("\n" + "="*70)
        print("BUS MESSAGE COMPLIANCE REPORT (SOP v24.1)")
        print("="*70)
        print(f"\nTimestamp: {datetime.utcnow().isoformat()}Z")
        print(f"Bus file: {self.bus_path}")
        
        print(f"\nOVERALL METRICS:")
        print(f"  Total messages:        {total}")
        print(f"  Compliant:             {compliant} ({compliance_rate:.1f}%)")
        print(f"  Non-compliant:         {non_compliant} ({100-compliance_rate:.1f}%)")
        
        print(f"\nVIOLATION SUMMARY (by type):")
        for violation_type, count in sorted(self.results['violations_by_type'].items(), key=lambda x: -x[1])[:10]:
            print(f"  {violation_type}: {count}")
        
        print(f"\nAGENT COMPLIANCE (Top 15):")
        for agent, stats in sorted(self.results['agent_compliance'].items(), 
                                   key=lambda x: (x[1]['compliant']/max(x[1]['total'],1)), reverse=True)[:15]:
            if stats['total'] > 0:
                agent_rate = (stats['compliant'] / stats['total'] * 100)
                print(f"  {agent:30s}: {stats['compliant']:3d}/{stats['total']:3d} ({agent_rate:5.1f}%)")
        
        print(f"\nSAMPLE VIOLATIONS (first 5):")
        for sample in self.results['sample_violations']:
            print(f"  Line {sample['line']:5d} ({sample['agent']}):")
            for violation in sample['violations']:
                print(f"    - {violation}")
        
        print(f"\nRECOMMENDATIONS:")
        if compliance_rate < 50:
            print(f"  🚨 CRITICAL: Bus compliance <50%. Halt new operations.")
            print(f"     ACTION: Deploy bus message linter and patch all agents.")
        elif compliance_rate < 80:
            print(f"  ⚠️  WARNING: Bus compliance {compliance_rate:.0f}%. Patch agents before Phase 1.")
            print(f"     ACTION: Prioritize missing 'priority', 'sop', 'verification' fields.")
        else:
            print(f"  ✅ PASS: Bus compliance {compliance_rate:.0f}%. Ready for Phase 1.")
        
        print("="*70 + "\n")
        
        return compliance_rate


if __name__ == '__main__':
    bus_path = Path('/Users/nguythe/DevAge/bus/message_bus.jsonl')
    
    if len(sys.argv) > 1:
        bus_path = Path(sys.argv[1])
    
    validator = BusValidator(bus_path)
    if validator.run():
        compliance_rate = validator.report()
        sys.exit(0 if compliance_rate >= 80 else 1)
    else:
        sys.exit(2)
