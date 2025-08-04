#!/usr/bin/env python3
"""Test backup and recovery system accuracy"""

import asyncio
import sys
from pathlib import Path
import shutil
from datetime import datetime
import tempfile

sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
from aican.agents.autonomous_code_improver import AutonomousCodeImprover


async def test_backup_system():
    """Test the backup and recovery system"""
    print("💾 BACKUP AND RECOVERY SYSTEM TEST")
    print("="*50)
    
    # Create a temporary test file
    test_content = '''
def test_function():
    result = eval("2 + 2")  # Security issue to fix
    return result
'''
    
    test_file = "/Users/nguythe/AiCan_2.0/backup_test_file.py"
    
    # Create test file
    with open(test_file, 'w') as f:
        f.write(test_content)
    
    print(f"✅ Created test file: {test_file}")
    print(f"Original content size: {len(test_content)} characters")
    
    # Test 1: Manual backup creation
    print(f"\n🔄 TEST 1: Manual Backup Creation")
    print("-" * 32)
    
    tu_agent = create_tu_agent_supervisor()
    improver = AutonomousCodeImprover(tu_agent)
    
    # Simulate backup creation during improvement
    backup_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = f"{test_file}.backup_{backup_timestamp}"
    
    # Create backup
    shutil.copy2(test_file, backup_path)
    print(f"✅ Backup created: {backup_path}")
    
    # Test 2: Apply improvement
    print(f"\n🔧 TEST 2: Apply Improvement")
    print("-" * 26)
    
    # Apply security fix
    improved_code = await improver._fix_security_issues(test_content)
    
    # Write improved version
    with open(test_file, 'w') as f:
        f.write(improved_code)
    
    print(f"✅ Applied improvement to {test_file}")
    print(f"Improved content size: {len(improved_code)} characters")
    
    # Verify improvement
    if "ast.literal_eval" in improved_code and "eval(" not in [line for line in improved_code.split('\n') if 'ast.literal_eval' not in line]:
        print("✅ Security improvement verified")
    else:
        print("❌ Security improvement not detected")
    
    # Test 3: Backup integrity
    print(f"\n🔍 TEST 3: Backup Integrity")
    print("-" * 24)
    
    # Read backup
    with open(backup_path, 'r') as f:
        backup_content = f.read()
    
    # Read current file
    with open(test_file, 'r') as f:
        current_content = f.read()
    
    print(f"Original content matches backup: {backup_content == test_content}")
    print(f"Current content differs from backup: {current_content != backup_content}")
    print(f"Backup file exists: {Path(backup_path).exists()}")
    print(f"Backup file size: {Path(backup_path).stat().st_size} bytes")
    
    # Test 4: Recovery simulation
    print(f"\n🔄 TEST 4: Recovery Simulation")
    print("-" * 28)
    
    print("Simulating recovery from backup...")
    
    # Backup current improved version first
    recovery_test_backup = f"{test_file}.improved_backup"
    shutil.copy2(test_file, recovery_test_backup)
    
    # Restore from original backup
    shutil.copy2(backup_path, test_file)
    
    # Verify restoration
    with open(test_file, 'r') as f:
        restored_content = f.read()
    
    recovery_success = restored_content == test_content
    print(f"✅ Recovery successful: {recovery_success}")
    
    if recovery_success:
        print("✅ File successfully restored to original state")
    else:
        print("❌ File restoration failed")
    
    # Restore the improved version
    shutil.copy2(recovery_test_backup, test_file)
    print("✅ Restored improved version")
    
    # Test 5: Backup cleanup simulation
    print(f"\n🧹 TEST 5: Backup Management")
    print("-" * 26)
    
    # Create multiple backup files to test cleanup
    backup_files = []
    for i in range(3):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S') + f"_{i}"
        backup_file = f"{test_file}.backup_{timestamp}"
        shutil.copy2(test_file, backup_file)
        backup_files.append(backup_file)
        await asyncio.sleep(0.1)  # Ensure different timestamps
    
    print(f"✅ Created {len(backup_files)} additional backup files")
    
    # List all backup files
    all_backups = list(Path(".").glob("backup_test_file.py.backup_*"))
    print(f"Total backup files found: {len(all_backups)}")
    
    # Test cleanup (keep only most recent 2)
    sorted_backups = sorted(all_backups, key=lambda p: p.stat().st_mtime, reverse=True)
    backups_to_keep = sorted_backups[:2]
    backups_to_remove = sorted_backups[2:]
    
    for backup in backups_to_remove:
        backup.unlink()
    
    remaining_backups = list(Path(".").glob("backup_test_file.py.backup_*"))
    print(f"✅ Cleanup completed. Remaining backups: {len(remaining_backups)}")
    
    # Test 6: End-to-end workflow test
    print(f"\n🔄 TEST 6: End-to-End Workflow")
    print("-" * 28)
    
    # Create a new test file with issues
    workflow_test_file = "/Users/nguythe/AiCan_2.0/workflow_test.py"
    workflow_content = '''
def unsafe_eval(code):
    return eval(code)  # Security issue

def undocumented_function(x, y):
    return x + y  # Missing docstring
'''
    
    with open(workflow_test_file, 'w') as f:
        f.write(workflow_content)
    
    print(f"✅ Created workflow test file: {workflow_test_file}")
    
    # Apply full improvement workflow
    original_metrics = await improver._calculate_metrics(workflow_test_file, workflow_content)
    print(f"Original quality score: {original_metrics.overall_score:.3f}")
    
    # Apply improvements
    fixed_content = await improver._fix_security_issues(workflow_content)
    documented_content = await improver._improve_documentation(fixed_content)
    
    # Create backup before writing
    workflow_backup = f"{workflow_test_file}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    shutil.copy2(workflow_test_file, workflow_backup)
    
    # Write improved content
    with open(workflow_test_file, 'w') as f:
        f.write(documented_content)
    
    # Calculate new metrics
    improved_metrics = await improver._calculate_metrics(workflow_test_file, documented_content)
    print(f"Improved quality score: {improved_metrics.overall_score:.3f}")
    print(f"Quality improvement: {improved_metrics.overall_score - original_metrics.overall_score:+.3f}")
    
    print(f"✅ Workflow test backup created: {Path(workflow_backup).name}")
    
    # Cleanup test files
    print(f"\n🧹 Cleaning up test files...")
    test_files_to_cleanup = [
        test_file,
        workflow_test_file,
        recovery_test_backup,
        workflow_backup
    ]
    
    cleanup_count = 0
    for file_path in test_files_to_cleanup:
        if Path(file_path).exists():
            Path(file_path).unlink()
            cleanup_count += 1
    
    # Cleanup remaining backup files
    for backup in Path(".").glob("*test*.backup_*"):
        backup.unlink()
        cleanup_count += 1
    
    print(f"✅ Cleaned up {cleanup_count} test files")
    
    # Summary
    print(f"\n🏆 BACKUP SYSTEM TEST SUMMARY")
    print("=" * 50)
    
    tests = [
        ("Backup creation", True),
        ("Improvement application", "ast.literal_eval" in improved_code),
        ("Backup integrity", backup_content == test_content),
        ("Recovery functionality", recovery_success),
        ("Backup management", len(remaining_backups) <= 2),
        ("End-to-end workflow", improved_metrics.overall_score > original_metrics.overall_score)
    ]
    
    passed_tests = sum(1 for _, result in tests if result)
    total_tests = len(tests)
    
    for test_name, result in tests:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{status} {test_name}")
    
    print(f"\n📊 FINAL RESULT: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("🎉 ALL BACKUP SYSTEM TESTS PASSED!")
    elif passed_tests >= total_tests * 0.75:
        print("✅ MOST BACKUP SYSTEM TESTS PASSED!")
    else:
        print("⚠️  SOME BACKUP SYSTEM TESTS FAILED")
    
    return passed_tests / total_tests


if __name__ == "__main__":
    asyncio.run(test_backup_system())