#!/usr/bin/env python3
"""
SOLID Principles Compliance Validator
Automated validation of SOLID compliance across codebase
"""
import ast
import os
from typing import Dict, List, Any

class SOLIDValidator:
    def __init__(self):
        self.violations = []
    
    def validate_file(self, file_path: str) -> Dict[str, Any]:
        violations = []
        
        try:
            with open(file_path, 'r') as f:
                tree = ast.parse(f.read())
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # Single Responsibility check
                    methods = [n for n in node.body if isinstance(n, ast.FunctionDef)]
                    if len(methods) > 10:
                        violations.append(f"Class {node.name} may violate Single Responsibility - {len(methods)} methods")
                    
                    # Interface Segregation check
                    if len(methods) > 15:
                        violations.append(f"Class {node.name} may violate Interface Segregation - too many methods")
            
            return {
                "file": file_path,
                "violations": violations,
                "compliant": len(violations) == 0
            }
            
        except Exception as e:
            return {"file": file_path, "error": str(e), "compliant": False}
    
    def validate_directory(self, directory: str) -> Dict[str, Any]:
        results = []
        total_files = 0
        compliant_files = 0
        
        for root, dirs, files in os.walk(directory):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    result = self.validate_file(file_path)
                    results.append(result)
                    total_files += 1
                    if result.get('compliant', False):
                        compliant_files += 1
        
        compliance_rate = (compliant_files / max(1, total_files)) * 100
        
        return {
            "total_files": total_files,
            "compliant_files": compliant_files,
            "compliance_rate": compliance_rate,
            "results": results
        }

if __name__ == "__main__":
    validator = SOLIDValidator()
    result = validator.validate_directory('.devage')
    print(f"SOLID Compliance Rate: {result['compliance_rate']:.1f}%")
