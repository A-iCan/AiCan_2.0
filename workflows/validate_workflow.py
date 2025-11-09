#!/usr/bin/env python3
import yaml
import sys

def validate_workflow(filepath):
    try:
        with open(filepath, 'r') as f:
            content = f.read()
            
        # Try to parse as YAML
        doc = yaml.safe_load(content)
        
        # Check basic workflow structure
        if 'name' not in doc:
            print("Warning: Missing 'name' field")
        if 'on' not in doc:
            print("Error: Missing 'on' field (triggers)")
            return False
        if 'jobs' not in doc:
            print("Error: Missing 'jobs' field")
            return False
            
        print(f"✅ Workflow appears to be valid YAML")
        print(f"  Name: {doc.get('name', 'Unnamed')}")
        print(f"  Jobs: {', '.join(doc.get('jobs', {}).keys())}")
        
        # Check for schedule trigger
        if 'schedule' in doc.get('on', {}):
            print(f"  Schedule: {doc['on']['schedule']}")
        
        # Check for manual trigger
        if 'workflow_dispatch' in doc.get('on', {}):
            print(f"  ✅ Manual trigger enabled")
            
        return True
        
    except yaml.YAMLError as e:
        print(f"❌ YAML parsing error:")
        print(f"  {e}")
        
        # Try to provide more specific error location
        if hasattr(e, 'problem_mark'):
            mark = e.problem_mark
            print(f"  Line: {mark.line + 1}, Column: {mark.column + 1}")
            
            # Show the problematic line
            lines = content.split('\n')
            if mark.line < len(lines):
                print(f"  Content: {lines[mark.line]}")
                
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    filepath = sys.argv[1] if len(sys.argv) > 1 else ".github/workflows/aivitals-daily-podcast-automation.yml"
    sys.exit(0 if validate_workflow(filepath) else 1)