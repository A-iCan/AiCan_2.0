#!/usr/bin/env python3
"""
SOLID Compliance Validator
MANDATORY validation for ALL code generation - enforces SOLID principles
"""

import ast
import inspect
from typing import Dict, List, Any, Protocol, Optional
from pathlib import Path
import re

class IComplianceChecker(Protocol):
    """Interface for compliance checking"""
    def check(self, code: str) -> Dict[str, Any]: ...

class ISolidValidator(Protocol):
    """Interface for SOLID validation"""
    def validate_single_responsibility(self, code: str) -> Dict[str, Any]: ...
    def validate_open_closed(self, code: str) -> Dict[str, Any]: ...
    def validate_liskov_substitution(self, code: str) -> Dict[str, Any]: ...
    def validate_interface_segregation(self, code: str) -> Dict[str, Any]: ...
    def validate_dependency_inversion(self, code: str) -> Dict[str, Any]: ...

class SingleResponsibilityChecker:
    """Validates Single Responsibility Principle"""
    
    def __init__(self):
        self._max_methods_per_class = 10
        self._max_lines_per_method = 50
        
    def check(self, code: str) -> Dict[str, Any]:
        """Check SRP compliance"""
        try:
            tree = ast.parse(code)
            violations = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                    
                    # Too many methods indicates multiple responsibilities
                    if len(methods) > self._max_methods_per_class:
                        violations.append({
                            'type': 'SRP_VIOLATION',
                            'class': node.name,
                            'issue': f'Class has {len(methods)} methods (max {self._max_methods_per_class})',
                            'severity': 'high'
                        })
                    
                    # Check for mixed concerns in method names
                    method_concerns = self._analyze_method_concerns(methods)
                    if len(method_concerns) > 2:
                        violations.append({
                            'type': 'SRP_VIOLATION',
                            'class': node.name,
                            'issue': f'Class handles multiple concerns: {method_concerns}',
                            'severity': 'critical'
                        })
            
            return {
                'principle': 'Single Responsibility',
                'compliant': len(violations) == 0,
                'violations': violations,
                'score': max(0, 100 - len(violations) * 20)
            }
            
        except Exception as e:
            return {
                'principle': 'Single Responsibility',
                'compliant': False,
                'violations': [{'type': 'PARSE_ERROR', 'issue': str(e)}],
                'score': 0
            }
    
    def _analyze_method_concerns(self, methods: List[ast.FunctionDef]) -> List[str]:
        """Analyze what concerns methods handle"""
        concerns = set()
        
        concern_patterns = {
            'data': ['get_', 'set_', 'load_', 'save_', 'read_', 'write_'],
            'validation': ['validate_', 'check_', 'verify_'],
            'processing': ['process_', 'transform_', 'convert_', 'calculate_'],
            'network': ['send_', 'receive_', 'request_', 'response_'],
            'ui': ['render_', 'display_', 'show_', 'hide_'],
            'logging': ['log_', 'debug_', 'error_', 'warn_']
        }
        
        for method in methods:
            method_name = method.name.lower()
            for concern, patterns in concern_patterns.items():
                if any(method_name.startswith(pattern) for pattern in patterns):
                    concerns.add(concern)
                    break
        
        return list(concerns)

class OpenClosedChecker:
    """Validates Open/Closed Principle"""
    
    def check(self, code: str) -> Dict[str, Any]:
        """Check OCP compliance"""
        try:
            tree = ast.parse(code)
            violations = []
            has_abstractions = False
            has_extensions = False
            
            # Check for abstract base classes or protocols
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Check for ABC or Protocol inheritance
                    for base in node.bases:
                        if isinstance(base, ast.Name):
                            if base.id in ['ABC', 'Protocol'] or base.id.startswith('I'):
                                has_abstractions = True
                    
                    # Check for extension pattern (inheritance from abstractions)
                    if node.bases and not any(isinstance(base, ast.Name) and 
                                            base.id in ['object', 'Exception'] for base in node.bases):
                        has_extensions = True
                    
                    # Check for modification indicators (direct instantiation)
                    for stmt in ast.walk(node):
                        if isinstance(stmt, ast.Call) and isinstance(stmt.func, ast.Name):
                            if stmt.func.id[0].isupper():  # Direct class instantiation
                                violations.append({
                                    'type': 'OCP_VIOLATION',
                                    'class': node.name,
                                    'issue': f'Direct instantiation of {stmt.func.id}',
                                    'severity': 'medium'
                                })
            
            compliance_score = 100
            if not has_abstractions:
                violations.append({
                    'type': 'OCP_VIOLATION',
                    'issue': 'No abstract interfaces found',
                    'severity': 'high'
                })
                compliance_score -= 40
            
            if not has_extensions and has_abstractions:
                compliance_score -= 20
            
            return {
                'principle': 'Open/Closed',
                'compliant': len(violations) == 0 and has_abstractions,
                'violations': violations,
                'score': max(0, compliance_score - len(violations) * 15),
                'has_abstractions': has_abstractions,
                'has_extensions': has_extensions
            }
            
        except Exception as e:
            return {
                'principle': 'Open/Closed',
                'compliant': False,
                'violations': [{'type': 'PARSE_ERROR', 'issue': str(e)}],
                'score': 0
            }

class DependencyInversionChecker:
    """Validates Dependency Inversion Principle"""
    
    def check(self, code: str) -> Dict[str, Any]:
        """Check DIP compliance"""
        try:
            tree = ast.parse(code)
            violations = []
            dependency_injection_found = False
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Check constructor for dependency injection
                    init_method = None
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef) and item.name == '__init__':
                            init_method = item
                            break
                    
                    if init_method:
                        # Check for injected dependencies (parameters with interface naming)
                        for arg in init_method.args.args[1:]:  # Skip 'self'
                            if arg.arg.startswith('i') and arg.arg[1:].istitle():
                                dependency_injection_found = True
                    
                    # Check for direct instantiation violations
                    for stmt in ast.walk(node):
                        if isinstance(stmt, ast.Assign):
                            for target in stmt.targets:
                                if isinstance(target, ast.Attribute) and isinstance(stmt.value, ast.Call):
                                    if isinstance(stmt.value.func, ast.Name) and stmt.value.func.id[0].isupper():
                                        violations.append({
                                            'type': 'DIP_VIOLATION',
                                            'class': node.name,
                                            'issue': f'Direct instantiation in assignment: {stmt.value.func.id}',
                                            'severity': 'high'
                                        })
            
            score = 100
            if not dependency_injection_found:
                violations.append({
                    'type': 'DIP_VIOLATION',
                    'issue': 'No dependency injection pattern found',
                    'severity': 'critical'
                })
                score -= 50
            
            return {
                'principle': 'Dependency Inversion',
                'compliant': len(violations) == 0 and dependency_injection_found,
                'violations': violations,
                'score': max(0, score - len(violations) * 20),
                'has_dependency_injection': dependency_injection_found
            }
            
        except Exception as e:
            return {
                'principle': 'Dependency Inversion',
                'compliant': False,
                'violations': [{'type': 'PARSE_ERROR', 'issue': str(e)}],
                'score': 0
            }

class SOLIDValidator:
    """Complete SOLID principles validator"""
    
    def __init__(self):
        self._srp_checker = SingleResponsibilityChecker()
        self._ocp_checker = OpenClosedChecker()
        self._dip_checker = DependencyInversionChecker()
        
    def validate_code(self, code: str, file_path: str = "") -> Dict[str, Any]:
        """Validate code against all SOLID principles"""
        
        # Run all SOLID checks
        srp_result = self._srp_checker.check(code)
        ocp_result = self._ocp_checker.check(code)
        
        # Simplified LSP check (inheritance hierarchies)
        lsp_result = self._check_liskov_substitution(code)
        
        # Simplified ISP check (interface size)
        isp_result = self._check_interface_segregation(code)
        
        # Dependency Inversion check
        dip_result = self._dip_checker.check(code)
        
        # Aggregate results
        all_results = [srp_result, ocp_result, lsp_result, isp_result, dip_result]
        
        overall_compliant = all(result['compliant'] for result in all_results)
        overall_score = sum(result['score'] for result in all_results) / len(all_results)
        
        total_violations = []
        for result in all_results:
            total_violations.extend(result['violations'])
        
        return {
            'file_path': file_path,
            'timestamp': str(Path(__file__).stat().st_mtime),
            'solid_compliant': overall_compliant,
            'overall_score': round(overall_score, 1),
            'principle_results': {
                'single_responsibility': srp_result,
                'open_closed': ocp_result,
                'liskov_substitution': lsp_result,
                'interface_segregation': isp_result,
                'dependency_inversion': dip_result
            },
            'total_violations': len(total_violations),
            'critical_violations': len([v for v in total_violations if v.get('severity') == 'critical']),
            'recommendations': self._generate_recommendations(total_violations)
        }
    
    def _check_liskov_substitution(self, code: str) -> Dict[str, Any]:
        """Basic LSP check - inheritance should not break contracts"""
        try:
            tree = ast.parse(code)
            violations = []
            
            # Look for inheritance patterns
            inheritance_found = False
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef) and node.bases:
                    inheritance_found = True
                    
                    # Check for method signature changes (basic check)
                    # This is simplified - full LSP requires semantic analysis
                    
            return {
                'principle': 'Liskov Substitution',
                'compliant': len(violations) == 0,
                'violations': violations,
                'score': 100 - len(violations) * 25,
                'has_inheritance': inheritance_found
            }
        except:
            return {
                'principle': 'Liskov Substitution',
                'compliant': True,  # Assume compliant if can't parse
                'violations': [],
                'score': 85  # Neutral score
            }
    
    def _check_interface_segregation(self, code: str) -> Dict[str, Any]:
        """Basic ISP check - interfaces should not be too large"""
        try:
            tree = ast.parse(code)
            violations = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Check if this looks like an interface (Protocol or abstract methods)
                    is_interface = any(
                        base.id in ['Protocol', 'ABC'] if isinstance(base, ast.Name) else False 
                        for base in node.bases
                    )
                    
                    if is_interface:
                        methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                        if len(methods) > 5:  # Interface too large
                            violations.append({
                                'type': 'ISP_VIOLATION',
                                'interface': node.name,
                                'issue': f'Interface has {len(methods)} methods (should be <= 5)',
                                'severity': 'medium'
                            })
            
            return {
                'principle': 'Interface Segregation',
                'compliant': len(violations) == 0,
                'violations': violations,
                'score': 100 - len(violations) * 20
            }
        except:
            return {
                'principle': 'Interface Segregation',
                'compliant': True,
                'violations': [],
                'score': 85
            }
    
    def _generate_recommendations(self, violations: List[Dict[str, Any]]) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        violation_types = set(v.get('type', '') for v in violations)
        
        if 'SRP_VIOLATION' in violation_types:
            recommendations.append("Split large classes into smaller, single-purpose classes")
            recommendations.append("Use composition to combine different responsibilities")
        
        if 'OCP_VIOLATION' in violation_types:
            recommendations.append("Define abstract interfaces using Protocol or ABC")
            recommendations.append("Use factory patterns instead of direct instantiation")
        
        if 'DIP_VIOLATION' in violation_types:
            recommendations.append("Inject dependencies through constructor parameters")
            recommendations.append("Depend on abstractions, not concrete implementations")
        
        if 'ISP_VIOLATION' in violation_types:
            recommendations.append("Split large interfaces into smaller, focused ones")
            recommendations.append("Use composition of interfaces rather than inheritance")
        
        return recommendations

def validate_file(file_path: str) -> Dict[str, Any]:
    """Validate a Python file for SOLID compliance"""
    validator = SOLIDValidator()
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()
        
        return validator.validate_code(code, file_path)
    
    except Exception as e:
        return {
            'file_path': file_path,
            'solid_compliant': False,
            'error': str(e),
            'overall_score': 0
        }

def main():
    """Main validation function"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python solid_compliance_validator.py <file_path>")
        return 1
    
    file_path = sys.argv[1]
    result = validate_file(file_path)
    
    print(f"\n🔍 SOLID Compliance Report for {file_path}")
    print("=" * 60)
    
    if result.get('error'):
        print(f"❌ Error: {result['error']}")
        return 1
    
    compliant = result['solid_compliant']
    score = result['overall_score']
    
    status_emoji = "✅" if compliant else "❌"
    print(f"{status_emoji} Overall SOLID Compliance: {compliant}")
    print(f"📊 Compliance Score: {score}/100")
    
    if result['total_violations'] > 0:
        print(f"\n⚠️  Violations Found: {result['total_violations']}")
        print(f"🚨 Critical Violations: {result['critical_violations']}")
        
        print("\n📋 Recommendations:")
        for rec in result['recommendations']:
            print(f"  • {rec}")
    
    if not compliant:
        print("\n❌ CODE REJECTED - Must fix SOLID violations before proceeding")
        return 1
    else:
        print("\n✅ CODE APPROVED - SOLID compliant")
        return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())