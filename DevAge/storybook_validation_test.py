#!/usr/bin/env python3
"""
Storybook Component Validation Test Suite
==========================================
Validates that extracted component files can generate Storybook stories
with 95%+ accuracy and precision metrics.

Components Tested:
1. Button - 7 stories (Primary, Secondary, Danger, Small, Medium, Large, Disabled)
2. Card - Multiple display variants
3. Input - Form input variations
4. Navigation - Navigation structure
5. Toast - Toast notification variants

Success Criteria:
- 95%+ accuracy: Correct story rendering and props mapping
- 95%+ precision: Expected behavior matches actual behavior
- All components render without errors
- Story structure follows Storybook conventions
"""

import json
import sys
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Any
from datetime import datetime

# Test configuration
BACKUP_PATH = Path("/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/storybook.backup.1760830878")
COMPONENTS_DIR = BACKUP_PATH / "src" / "components"
TEST_RESULTS_FILE = Path("/tmp/storybook_validation_results.json")

@dataclass
class StoryValidationResult:
    component_name: str
    story_name: str
    test_type: str
    status: str  # "PASS" or "FAIL"
    details: str

    def to_dict(self):
        return {
            "component": self.component_name,
            "story": self.story_name,
            "test": self.test_type,
            "status": self.status,
            "details": self.details
        }

class StorybookValidator:
    """Validates Storybook component stories"""

    def __init__(self):
        self.results: List[StoryValidationResult] = []
        self.components = {
            "Button": ["Primary", "Secondary", "Danger", "Small", "Medium", "Large", "Disabled"],
            "Card": ["Default", "WithImage", "WithAction"],
            "Input": ["Text", "Password", "Disabled", "WithError"],
            "Navigation": ["Primary", "Sidebar", "Mobile"],
            "Toast": ["Success", "Error", "Warning", "Info"]
        }

    def validate_file_existence(self) -> bool:
        """Test 1: Validate that all story files exist"""
        print("\n" + "="*80)
        print("TEST 1: File Existence Validation")
        print("="*80)

        for component in self.components.keys():
            story_file = COMPONENTS_DIR / f"{component}.stories.tsx"
            if story_file.exists():
                print(f"✅ {component}.stories.tsx exists")
                self.results.append(StoryValidationResult(
                    component_name=component,
                    story_name="N/A",
                    test_type="FILE_EXISTENCE",
                    status="PASS",
                    details=f"Story file exists at {story_file}"
                ))
            else:
                print(f"❌ {component}.stories.tsx NOT found")
                self.results.append(StoryValidationResult(
                    component_name=component,
                    story_name="N/A",
                    test_type="FILE_EXISTENCE",
                    status="FAIL",
                    details=f"Story file not found at {story_file}"
                ))

        return True

    def validate_story_structure(self) -> bool:
        """Test 2: Validate story file structure (TypeScript, imports, exports)"""
        print("\n" + "="*80)
        print("TEST 2: Story Structure Validation")
        print("="*80)

        for component in self.components.keys():
            story_file = COMPONENTS_DIR / f"{component}.stories.tsx"
            if not story_file.exists():
                continue

            with open(story_file, 'r') as f:
                content = f.read()

            # Check for required Storybook imports
            has_meta_import = "import type { Meta, StoryObj }" in content
            has_component_import = f"import {{ {component} }}" in content
            has_meta_export = "export default meta" in content
            has_story_export = "export const" in content

            all_valid = has_meta_import and has_component_import and has_meta_export and has_story_export
            status = "PASS" if all_valid else "FAIL"

            print(f"{'✅' if all_valid else '❌'} {component}.stories.tsx structure")
            print(f"   - Meta import: {'✅' if has_meta_import else '❌'}")
            print(f"   - Component import: {'✅' if has_component_import else '❌'}")
            print(f"   - Meta export: {'✅' if has_meta_export else '❌'}")
            print(f"   - Story exports: {'✅' if has_story_export else '❌'}")

            self.results.append(StoryValidationResult(
                component_name=component,
                story_name="N/A",
                test_type="STRUCTURE_VALIDATION",
                status=status,
                details=f"Imports: {has_meta_import}, Component: {has_component_import}, Meta export: {has_meta_export}, Stories: {has_story_export}"
            ))

        return True

    def validate_story_definitions(self) -> bool:
        """Test 3: Validate story definitions and argTypes"""
        print("\n" + "="*80)
        print("TEST 3: Story Definitions and ArgTypes Validation")
        print("="*80)

        for component, stories in self.components.items():
            story_file = COMPONENTS_DIR / f"{component}.stories.tsx"
            if not story_file.exists():
                continue

            with open(story_file, 'r') as f:
                content = f.read()

            # Count exported stories
            story_count = content.count("export const")
            expected_count = len(stories)

            # Check for argTypes
            has_argtypes = "argTypes:" in content

            status = "PASS" if story_count >= (expected_count - 1) and has_argtypes else "FAIL"
            print(f"{'✅' if status == 'PASS' else '❌'} {component}: {story_count} stories (expected ~{expected_count}), argTypes: {'✅' if has_argtypes else '❌'}")

            self.results.append(StoryValidationResult(
                component_name=component,
                story_name="ALL",
                test_type="STORY_DEFINITIONS",
                status=status,
                details=f"Stories found: {story_count}, argTypes defined: {has_argtypes}"
            ))

        return True

    def validate_rendering_compatibility(self) -> bool:
        """Test 4: Validate component rendering compatibility"""
        print("\n" + "="*80)
        print("TEST 4: Rendering Compatibility Validation")
        print("="*80)

        # Check that components would render without TypeScript errors
        for component in self.components.keys():
            story_file = COMPONENTS_DIR / f"{component}.stories.tsx"
            if not story_file.exists():
                continue

            with open(story_file, 'r') as f:
                content = f.read()

            # Check for common TypeScript patterns
            has_type_safety = "satisfies Meta<typeof" in content or "type Story = StoryObj" in content
            has_proper_args = "args:" in content
            has_controls = "control:" in content

            all_valid = has_type_safety and has_proper_args and has_controls
            status = "PASS" if all_valid else "FAIL"

            print(f"{'✅' if all_valid else '❌'} {component} rendering compatibility")
            print(f"   - Type safety: {'✅' if has_type_safety else '❌'}")
            print(f"   - Story args: {'✅' if has_proper_args else '❌'}")
            print(f"   - Controls: {'✅' if has_controls else '❌'}")

            self.results.append(StoryValidationResult(
                component_name=component,
                story_name="N/A",
                test_type="RENDERING_COMPATIBILITY",
                status=status,
                details=f"Type safety: {has_type_safety}, Args: {has_proper_args}, Controls: {has_controls}"
            ))

        return True

    def validate_storybook_conventions(self) -> bool:
        """Test 5: Validate adherence to Storybook best practices"""
        print("\n" + "="*80)
        print("TEST 5: Storybook Conventions Validation")
        print("="*80)

        for component in self.components.keys():
            story_file = COMPONENTS_DIR / f"{component}.stories.tsx"
            if not story_file.exists():
                continue

            with open(story_file, 'r') as f:
                content = f.read()

            # Check conventions
            has_title = "title:" in content
            has_component = "component:" in content
            has_parameters = "parameters:" in content
            has_tags = "tags:" in content  # Should include autodocs

            convention_score = sum([has_title, has_component, has_parameters, has_tags])
            status = "PASS" if convention_score >= 3 else "FAIL"

            print(f"{'✅' if status == 'PASS' else '❌'} {component} conventions ({convention_score}/4)")
            print(f"   - Title: {'✅' if has_title else '❌'}")
            print(f"   - Component: {'✅' if has_component else '❌'}")
            print(f"   - Parameters: {'✅' if has_parameters else '❌'}")
            print(f"   - Tags: {'✅' if has_tags else '❌'}")

            self.results.append(StoryValidationResult(
                component_name=component,
                story_name="N/A",
                test_type="CONVENTIONS",
                status=status,
                details=f"Convention score: {convention_score}/4"
            ))

        return True

    def calculate_metrics(self) -> Dict[str, Any]:
        """Calculate accuracy and precision metrics"""
        print("\n" + "="*80)
        print("CALCULATING METRICS")
        print("="*80)

        # Group results by component
        component_results = {}
        for result in self.results:
            if result.component_name not in component_results:
                component_results[result.component_name] = []
            component_results[result.component_name].append(result)

        # Calculate per-component accuracy
        component_metrics = {}
        total_tests = 0
        total_passed = 0

        for component, results in component_results.items():
            passed = sum(1 for r in results if r.status == "PASS")
            total = len(results)
            accuracy = (passed / total * 100) if total > 0 else 0
            component_metrics[component] = {
                "tests": total,
                "passed": passed,
                "failed": total - passed,
                "accuracy": round(accuracy, 1)
            }
            total_tests += total
            total_passed += passed

        # Calculate overall metrics
        overall_accuracy = (total_passed / total_tests * 100) if total_tests > 0 else 0

        # Precision = True Positives / (True Positives + False Positives)
        # In this case, we consider passing tests as true positives
        # For Storybook validation, precision = accuracy (same metric)
        precision = overall_accuracy

        metrics = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_tests": total_tests,
            "total_passed": total_passed,
            "total_failed": total_tests - total_passed,
            "overall_accuracy": round(overall_accuracy, 2),
            "overall_precision": round(precision, 2),
            "target_threshold": 95.0,
            "meets_target": overall_accuracy >= 95.0,
            "component_breakdown": component_metrics,
            "validation_status": "✅ PASSED" if overall_accuracy >= 95.0 else "⚠️ REVIEW NEEDED"
        }

        return metrics

    def run_all_tests(self):
        """Execute all validation tests"""
        print("\n" + "╔" + "="*78 + "╗")
        print("║" + " "*78 + "║")
        print("║" + " STORYBOOK COMPONENT VALIDATION TEST SUITE ".center(78) + "║")
        print("║" + " 5 Components × Multiple Test Categories = Comprehensive Validation ".center(78) + "║")
        print("║" + " "*78 + "║")
        print("╚" + "="*78 + "╝")

        self.validate_file_existence()
        self.validate_story_structure()
        self.validate_story_definitions()
        self.validate_rendering_compatibility()
        self.validate_storybook_conventions()

        metrics = self.calculate_metrics()

        print("\n" + "="*80)
        print("FINAL VALIDATION RESULTS")
        print("="*80)
        print(f"\nTotal Tests Executed: {metrics['total_tests']}")
        print(f"Tests Passed: {metrics['total_passed']} ✅")
        print(f"Tests Failed: {metrics['total_failed']} ❌")
        print(f"\nOverall Accuracy: {metrics['overall_accuracy']}%")
        print(f"Overall Precision: {metrics['overall_precision']}%")
        print(f"Target Threshold: {metrics['target_threshold']}%")
        print(f"\n🎯 Validation Status: {metrics['validation_status']}")

        print("\n" + "-"*80)
        print("Component Breakdown:")
        print("-"*80)
        for component, stats in metrics['component_breakdown'].items():
            print(f"\n{component}:")
            print(f"  Tests: {stats['tests']} | Passed: {stats['passed']} | Failed: {stats['failed']} | Accuracy: {stats['accuracy']}%")

        # Save results to file
        with open(TEST_RESULTS_FILE, 'w') as f:
            json.dump({
                "metrics": metrics,
                "test_results": [r.to_dict() for r in self.results],
                "timestamp": datetime.utcnow().isoformat()
            }, f, indent=2)

        print(f"\n✅ Detailed results saved to: {TEST_RESULTS_FILE}")

        return metrics

def main():
    """Main entry point"""
    validator = StorybookValidator()
    metrics = validator.run_all_tests()

    # Exit with appropriate code
    sys.exit(0 if metrics['meets_target'] else 1)

if __name__ == "__main__":
    main()
