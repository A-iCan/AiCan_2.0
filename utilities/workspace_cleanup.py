#!/usr/bin/env python3
"""
AiCan 2.0 Workspace Cleanup Script
This script organizes the workspace by moving files into appropriate directories
and creating a clean, structured project layout.
"""

import os
import shutil
import json
from pathlib import Path
from datetime import datetime

class WorkspaceCleanup:
    def __init__(self, base_path):
        self.base_path = Path(base_path)
        self.cleanup_report = {
            "timestamp": datetime.now().isoformat(),
            "moved_files": [],
            "created_directories": [],
            "errors": []
        }
    
    def create_directory_structure(self):
        """Create organized directory structure"""
        directories = [
            "archive/logs",
            "archive/old_deployments", 
            "archive/old_reports",
            "archive/deprecated",
            "src/karaoke",
            "src/agents",
            "src/workflows",
            "src/automation",
            "src/monitoring",
            "src/api",
            "src/utils",
            "deployment/scripts",
            "deployment/configs",
            "deployment/docker",
            "docs/guides",
            "docs/api",
            "docs/deployment",
            "tests/integration",
            "tests/unit",
            "reports/current",
            "reports/archive",
            "logs/current",
            "logs/archive",
            "temp/cache",
        ]
        
        for directory in directories:
            dir_path = self.base_path / directory
            if not dir_path.exists():
                dir_path.mkdir(parents=True, exist_ok=True)
                self.cleanup_report["created_directories"].append(str(directory))
                print(f"✅ Created directory: {directory}")
    
    def move_files_by_pattern(self):
        """Move files based on patterns and types"""
        file_moves = {
            # Karaoke related files
            "src/karaoke/": [
                "*karaoke*.py", "*aikara*.py", "*vietnamese*.py", 
                "*lyrics*.py", "*audio*.py", "*video*.py"
            ],
            
            # Agent files
            "src/agents/": [
                "*agent*.py", "*autonomous*.py", "*monitor*.py"
            ],
            
            # Workflow files  
            "src/workflows/": [
                "*workflow*.py", "*automation*.py", "*template*.py",
                "*notion*.py", "*pipeline*.py"
            ],
            
            # API files
            "src/api/": [
                "*api*.py", "*server*.py"
            ],
            
            # Deployment scripts
            "deployment/scripts/": [
                "deploy_*.py", "deploy*.sh", "*deployment*.py", 
                "setup*.sh", "start_*.sh", "stop_*.sh", "launch_*.sh",
                "auto*.sh", "quick*.sh", "connect*.sh", "create*.sh"
            ],
            
            # Configuration files
            "deployment/configs/": [
                "*config*.json", "*.yml", "*.yaml", "requirements*.txt"
            ],
            
            # Docker files
            "deployment/docker/": [
                "Dockerfile*", "docker-compose*.yml"
            ],
            
            # Documentation
            "docs/guides/": [
                "*GUIDE*.md", "*README*.md", "*MANUAL*.md",
                "*SUMMARY*.md", "*STATUS*.md", "*COMPLETE*.md"
            ],
            
            "docs/api/": [
                "*API*.md", "*DOCUMENTATION*.md"
            ],
            
            "docs/deployment/": [
                "*DEPLOY*.md", "*DEPLOYMENT*.md"
            ],
            
            # Test files
            "tests/": [
                "test_*.py", "*test*.py"
            ],
            
            # Log files
            "archive/logs/": [
                "*.log"
            ],
            
            # Report files
            "reports/archive/": [
                "*report*.json", "*report*.md", "*report*.png"
            ],
            
            # Deprecated/old files
            "archive/deprecated/": [
                "*simple*.py", "*old*.py", "*temp*.py", "*backup*.py"
            ],
            
            # Database files
            "data/": [
                "*.db"
            ],
            
            # Cache files
            "temp/cache/": [
                "*cache*"
            ]
        }
        
        for target_dir, patterns in file_moves.items():
            for pattern in patterns:
                self._move_files_matching_pattern(pattern, target_dir)
    
    def _move_files_matching_pattern(self, pattern, target_dir):
        """Move files matching a specific pattern to target directory"""
        import fnmatch
        
        target_path = self.base_path / target_dir
        
        for file_path in self.base_path.glob(pattern):
            if file_path.is_file() and file_path.parent == self.base_path:
                try:
                    destination = target_path / file_path.name
                    
                    # Handle duplicates
                    counter = 1
                    original_dest = destination
                    while destination.exists():
                        stem = original_dest.stem
                        suffix = original_dest.suffix
                        destination = target_path / f"{stem}_{counter}{suffix}"
                        counter += 1
                    
                    shutil.move(str(file_path), str(destination))
                    self.cleanup_report["moved_files"].append({
                        "from": str(file_path),
                        "to": str(destination)
                    })
                    print(f"📁 Moved: {file_path.name} → {target_dir}")
                    
                except Exception as e:
                    error_msg = f"Error moving {file_path}: {str(e)}"
                    self.cleanup_report["errors"].append(error_msg)
                    print(f"❌ {error_msg}")
    
    def archive_old_files(self):
        """Archive files that appear to be old or deprecated"""
        current_date = datetime.now()
        archive_threshold_days = 30
        
        # Files with specific old dates in names
        old_date_patterns = [
            "*20250802*", "*1754*"  # Old timestamps in filenames
        ]
        
        for pattern in old_date_patterns:
            for file_path in self.base_path.glob(pattern):
                if file_path.is_file():
                    try:
                        archive_path = self.base_path / "archive" / "old_deployments" / file_path.name
                        shutil.move(str(file_path), str(archive_path))
                        self.cleanup_report["moved_files"].append({
                            "from": str(file_path),
                            "to": str(archive_path)
                        })
                        print(f"🗄️  Archived old file: {file_path.name}")
                    except Exception as e:
                        self.cleanup_report["errors"].append(f"Error archiving {file_path}: {str(e)}")
    
    def clean_empty_directories(self):
        """Remove empty directories"""
        for root, dirs, files in os.walk(self.base_path, topdown=False):
            for directory in dirs:
                dir_path = Path(root) / directory
                try:
                    if not any(dir_path.iterdir()):
                        dir_path.rmdir()
                        print(f"🗑️  Removed empty directory: {dir_path.relative_to(self.base_path)}")
                except OSError:
                    pass  # Directory not empty or permission issue
    
    def create_gitignore_updates(self):
        """Update .gitignore with common patterns"""
        gitignore_additions = """
# Cleanup additions
temp/
*.tmp
logs/current/
cache/
*.cache
.DS_Store
*.pyc
__pycache__/
.vscode/settings.json
.env.local
"""
        gitignore_path = self.base_path / ".gitignore"
        
        try:
            if gitignore_path.exists():
                with open(gitignore_path, 'a') as f:
                    f.write(gitignore_additions)
            else:
                with open(gitignore_path, 'w') as f:
                    f.write(gitignore_additions)
            print("📝 Updated .gitignore")
        except Exception as e:
            self.cleanup_report["errors"].append(f"Error updating .gitignore: {str(e)}")
    
    def generate_cleanup_report(self):
        """Generate a report of cleanup activities"""
        report_path = self.base_path / "reports" / "current" / f"workspace_cleanup_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        try:
            with open(report_path, 'w') as f:
                json.dump(self.cleanup_report, f, indent=2)
            print(f"📊 Cleanup report saved: {report_path}")
        except Exception as e:
            print(f"❌ Error saving cleanup report: {str(e)}")
    
    def run_cleanup(self):
        """Execute the complete cleanup process"""
        print("🧹 Starting AiCan 2.0 Workspace Cleanup...")
        print("=" * 50)
        
        # Step 1: Create directory structure
        print("\n📁 Creating organized directory structure...")
        self.create_directory_structure()
        
        # Step 2: Move files by patterns  
        print("\n📦 Organizing files by type...")
        self.move_files_by_pattern()
        
        # Step 3: Archive old files
        print("\n🗄️  Archiving old files...")
        self.archive_old_files()
        
        # Step 4: Clean empty directories
        print("\n🗑️  Cleaning empty directories...")
        self.clean_empty_directories()
        
        # Step 5: Update .gitignore
        print("\n📝 Updating .gitignore...")
        self.create_gitignore_updates()
        
        # Step 6: Generate report
        print("\n📊 Generating cleanup report...")
        self.generate_cleanup_report()
        
        print("\n" + "=" * 50)
        print("✅ Workspace cleanup completed!")
        print(f"📈 Summary:")
        print(f"   • Created {len(self.cleanup_report['created_directories'])} directories")
        print(f"   • Moved {len(self.cleanup_report['moved_files'])} files")
        print(f"   • Encountered {len(self.cleanup_report['errors'])} errors")


def main():
    """Main execution function"""
    workspace_path = "/Users/nguythe/AiCan_2.0"
    
    cleanup = WorkspaceCleanup(workspace_path)
    
    # Ask for confirmation
    print("🧹 AiCan 2.0 Workspace Cleanup Tool")
    print("=" * 40)
    print("This will organize your workspace by:")
    print("• Creating structured directories")
    print("• Moving files to appropriate locations")
    print("• Archiving old/deprecated files")
    print("• Cleaning up empty directories")
    print("\nIMPORTANT: This will move many files. Make sure you have a backup!")
    
    response = input("\nProceed with cleanup? (y/N): ").strip().lower()
    
    if response == 'y':
        cleanup.run_cleanup()
    else:
        print("❌ Cleanup cancelled.")


if __name__ == "__main__":
    main()
