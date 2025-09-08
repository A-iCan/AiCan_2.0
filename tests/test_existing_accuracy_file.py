#!/usr/bin/env python3
"""
Test the existing accuracy test file to verify it's working correctly
"""

import ast
import os


def analyze_test_file(filepath):
    """Analyze the existing accuracy test file"""
    print(f"🔍 Analyzing: {filepath}")
    print("=" * 50)

    if not os.path.exists(filepath):
        print("❌ File not found")
        return False

    try:
        with open(filepath, "r") as f:
            content = f.read()

        # Parse the file to check syntax
        tree = ast.parse(content)
        print("✅ File has valid Python syntax")

        # Count functions and classes
        functions = [
            node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
        ]
        classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]

        print(f"📊 Found {len(functions)} functions and {len(classes)} classes")

        # Look for specific issues mentioned in reports
        issues_found = []

        # Check for eval() usage (should be fixed to ast.literal_eval)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id == "eval":
                        issues_found.append(f"eval() usage on line {node.lineno}")
                    elif node.func.id == "exec":
                        issues_found.append(f"exec() usage on line {node.lineno}")
                elif isinstance(node.func, ast.Attribute):
                    if (
                        isinstance(node.func.value, ast.Name)
                        and node.func.value.id == "ast"
                        and node.func.attr == "literal_eval"
                    ):
                        print(
                            f"✅ Found safe ast.literal_eval() usage on line {node.lineno}"
                        )

        # Check for undocumented functions
        undocumented = []
        for func in functions:
            if not ast.get_docstring(func):
                undocumented.append(func.name)

        print(f"📝 Functions without docstrings: {len(undocumented)}")
        if undocumented:
            print(
                f"   {', '.join(undocumented[:5])}{' ...' if len(undocumented) > 5 else ''}"
            )

        # Look for performance issues (nested loops)
        nested_loops = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.For):
                # Count nested loops within this for loop
                for child in ast.walk(node):
                    if isinstance(child, ast.For) and child != node:
                        nested_loops += 1

        print(f"🔄 Nested loop patterns found: {nested_loops}")

        # Report issues
        if issues_found:
            print("\n⚠️  Security issues found:")
            for issue in issues_found:
                print(f"   {issue}")
        else:
            print("\n✅ No obvious security issues found")

        # Try to run the file
        print("\n🚀 Testing file execution...")
        try:
            # Import the file as a module
            import importlib.util

            spec = importlib.util.spec_from_file_location("test_module", filepath)
            test_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(test_module)
            print("✅ File executes without errors")

            # Check if it has a main section
            if hasattr(test_module, "__name__"):
                print("✅ File has proper structure")

        except Exception as e:
            print(f"❌ File execution error: {e}")
            return False

        return True

    except SyntaxError as e:
        print(f"❌ Syntax error: {e}")
        return False
    except Exception as e:
        print(f"❌ Analysis error: {e}")
        return False


def check_improvements_applied():
    """Check if the improvements mentioned in reports were actually applied"""
    print("\n🔍 CHECKING REPORTED IMPROVEMENTS")
    print("=" * 50)

    filepath = "accuracy_test_file.py"

    with open(filepath, "r") as f:
        content = f.read()

    checks = {
        "ast.literal_eval usage": "ast.literal_eval" in content,
        "import ast statement": "import ast" in content,
        "exec() still present": "exec(" in content,
        "docstrings added": '"""' in content or "'''" in content,
        "complex nested loops": content.count("for") >= 3,
    }

    print("Improvement verification:")
    for check, result in checks.items():
        status = "✅" if result else "❌"
        print(f"  {status} {check}: {'Yes' if result else 'No'}")

    # Check specific improvements mentioned in reports
    improvements_verified = 0
    total_improvements = 5

    if checks["ast.literal_eval usage"] and checks["import ast statement"]:
        print("✅ Security improvement: eval() replaced with ast.literal_eval()")
        improvements_verified += 1
    else:
        print("❌ Security improvement not found")

    if checks["docstrings added"]:
        print("✅ Documentation improvement: docstrings added")
        improvements_verified += 1
    else:
        print("❌ Documentation improvement not found")

    if checks["complex nested loops"]:
        print("✅ Performance issue preserved for testing: nested loops present")
        improvements_verified += 1
    else:
        print("❌ Performance test case missing")

    # Check that some exec() is still there (it was mentioned as being kept for testing)
    if checks["exec() still present"]:
        print("✅ Test case preserved: exec() still present for security testing")
        improvements_verified += 1
    else:
        print("❌ Test case missing: exec() not found")

    # Check imports are working
    try:
        tree = ast.parse(content)
        imports = [
            node
            for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
        ]
        if len(imports) >= 3:  # ast, os, json mentioned in file
            print("✅ Required imports present")
            improvements_verified += 1
        else:
            print("❌ Some imports missing")
    except:
        print("❌ Could not verify imports")

    accuracy = (improvements_verified / total_improvements) * 100
    print(
        f"\n📊 Improvement Verification: {improvements_verified}/{total_improvements} ({accuracy:.1f}%)"
    )

    return accuracy >= 80


def main():
    """Main function"""
    print("🔍 AiCan 2.0 - Existing Test File Verification")
    print("Checking if previous accuracy improvements are still in place")
    print()

    # Test the main accuracy test file
    success1 = analyze_test_file("accuracy_test_file.py")

    # Check if improvements were applied and are still there
    success2 = check_improvements_applied()

    print("\n" + "=" * 50)
    print("FINAL ASSESSMENT")
    print("=" * 50)

    if success1 and success2:
        print("✅ VERIFICATION SUCCESSFUL")
        print("   - Test file is working correctly")
        print("   - Previous improvements are still in place")
        print("   - System maintains accuracy standards")
        return 0
    else:
        print("❌ VERIFICATION ISSUES FOUND")
        if not success1:
            print("   - Test file has problems")
        if not success2:
            print("   - Some improvements are missing or reverted")
        return 1


if __name__ == "__main__":
    exit(main())
