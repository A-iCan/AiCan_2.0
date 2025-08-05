#!/usr/bin/env python3
"""
Migrate to Refactored Architecture

Updates existing code to use the new refactored Tu orchestrator
and Notion integration agent.
"""

import os
import re
from pathlib import Path
from typing import List, Tuple, Dict
import shutil
from datetime import datetime


class ArchitectureMigrator:
    """Migrate codebase to refactored architecture"""
    
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.backup_path = self.base_path / f"backup_before_migration_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.migration_log = []
        self.files_to_update = []
        
    def migrate(self):
        """Execute migration to refactored architecture"""
        print("🔄 MIGRATING TO REFACTORED ARCHITECTURE")
        print("=" * 50)
        
        # Step 1: Create backup
        print("\n1️⃣ Creating backup...")
        self._create_backup()
        print(f"  ✅ Backup created at: {self.backup_path}")
        
        # Step 2: Identify files to update
        print("\n2️⃣ Scanning for files to update...")
        self._scan_files()
        print(f"  ✅ Found {len(self.files_to_update)} files to update")
        
        # Step 3: Update imports
        print("\n3️⃣ Updating imports...")
        import_updates = self._update_imports()
        print(f"  ✅ Updated {import_updates} import statements")
        
        # Step 4: Update class references
        print("\n4️⃣ Updating class references...")
        class_updates = self._update_class_references()
        print(f"  ✅ Updated {class_updates} class references")
        
        # Step 5: Create compatibility layer
        print("\n5️⃣ Creating compatibility layer...")
        self._create_compatibility_layer()
        print("  ✅ Compatibility layer created")
        
        # Step 6: Update configuration files
        print("\n6️⃣ Updating configuration...")
        self._update_configuration()
        print("  ✅ Configuration updated")
        
        # Step 7: Generate migration report
        print("\n7️⃣ Generating migration report...")
        report_path = self._generate_report()
        print(f"  ✅ Report saved to: {report_path}")
        
        print("\n" + "=" * 50)
        print("✅ MIGRATION COMPLETE")
        print(f"📁 Backup available at: {self.backup_path}")
        print("⚠️  Please review changes and test thoroughly")
        
    def _create_backup(self):
        """Create backup of critical files"""
        # Create backup directory
        self.backup_path.mkdir(exist_ok=True)
        
        # Backup critical files
        critical_files = [
            "aican/agents/tu_notion_agent.py",
            "deploy_tu_agent.py",
            "demo_tu_workflow.py",
            "comprehensive_notion_workflow.py",
            "aican_central_hub_notion_workflow.py"
        ]
        
        for file_path in critical_files:
            src = self.base_path / file_path
            if src.exists():
                dst = self.backup_path / file_path
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                self.migration_log.append(f"Backed up: {file_path}")
    
    def _scan_files(self):
        """Scan for files that need updating"""
        patterns = [
            r"from.*tu_notion_agent import",
            r"TuNotionAgent",
            r"tu_notion_agent"
        ]
        
        for py_file in self.base_path.rglob("*.py"):
            # Skip backup and migration files
            if "backup" in str(py_file) or "migrate" in str(py_file):
                continue
                
            # Skip the new refactored files
            if py_file.name in ["tu_agent_refactored.py", "notion_integration_agent.py"]:
                continue
            
            try:
                content = py_file.read_text()
                for pattern in patterns:
                    if re.search(pattern, content):
                        self.files_to_update.append(py_file)
                        break
            except Exception as e:
                self.migration_log.append(f"Error scanning {py_file}: {e}")
    
    def _update_imports(self) -> int:
        """Update import statements"""
        updates = 0
        
        import_mappings = [
            # Map old imports to new ones
            (r"from aican\.agents\.tu_notion_agent import TuNotionAgent",
             "from tu_agent_refactored import TuMasterOrchestrator"),
            (r"from aican\.agents\.tu_notion_agent import NotionIntegrationEngine",
             "from notion_integration_agent import NotionIntegrationAgent"),
            (r"import aican\.agents\.tu_notion_agent",
             "import tu_agent_refactored\nimport notion_integration_agent"),
        ]
        
        for file_path in self.files_to_update:
            try:
                content = file_path.read_text()
                original_content = content
                
                for old_import, new_import in import_mappings:
                    content = re.sub(old_import, new_import, content)
                
                if content != original_content:
                    file_path.write_text(content)
                    updates += 1
                    self.migration_log.append(f"Updated imports in: {file_path.relative_to(self.base_path)}")
                    
            except Exception as e:
                self.migration_log.append(f"Error updating imports in {file_path}: {e}")
        
        return updates
    
    def _update_class_references(self) -> int:
        """Update class references"""
        updates = 0
        
        class_mappings = [
            # Map old classes to new ones
            (r"TuNotionAgent\(\)", "TuMasterOrchestrator()"),
            (r"TuNotionAgent\(", "TuMasterOrchestrator("),
            (r"tu_notion_agent", "tu_orchestrator"),
        ]
        
        for file_path in self.files_to_update:
            try:
                content = file_path.read_text()
                original_content = content
                
                for old_class, new_class in class_mappings:
                    content = re.sub(old_class, new_class, content)
                
                if content != original_content:
                    file_path.write_text(content)
                    updates += 1
                    self.migration_log.append(f"Updated classes in: {file_path.relative_to(self.base_path)}")
                    
            except Exception as e:
                self.migration_log.append(f"Error updating classes in {file_path}: {e}")
        
        return updates
    
    def _create_compatibility_layer(self):
        """Create compatibility layer for smooth transition"""
        compat_content = '''#!/usr/bin/env python3
"""
Compatibility Layer for Refactored Architecture

Provides backward compatibility during migration period.
"""

from tu_agent_refactored import TuMasterOrchestrator
from notion_integration_agent import NotionIntegrationAgent

# Compatibility aliases
TuNotionAgent = TuMasterOrchestrator
NotionIntegrationEngine = NotionIntegrationAgent

# Compatibility warning
import warnings

def compatibility_warning():
    warnings.warn(
        "Using compatibility layer for refactored architecture. "
        "Please update your code to use TuMasterOrchestrator and NotionIntegrationAgent directly.",
        DeprecationWarning,
        stacklevel=2
    )

# Show warning when imported
compatibility_warning()
'''
        
        compat_path = self.base_path / "tu_notion_agent_compat.py"
        compat_path.write_text(compat_content)
        self.migration_log.append("Created compatibility layer")
    
    def _update_configuration(self):
        """Update configuration files"""
        # Update deployment scripts to use new architecture
        deployment_updates = {
            "deploy_tu_agent.py": {
                "old": "from aican.agents.tu_notion_agent import TuNotionAgent",
                "new": "from tu_agent_refactored import TuMasterOrchestrator"
            },
            "demo_tu_workflow.py": {
                "old": "tu_agent = TuNotionAgent()",
                "new": "tu_orchestrator = TuMasterOrchestrator()\nnotion_agent = NotionIntegrationAgent()"
            }
        }
        
        for file_name, update in deployment_updates.items():
            file_path = self.base_path / file_name
            if file_path.exists():
                try:
                    content = file_path.read_text()
                    content = content.replace(update["old"], update["new"])
                    file_path.write_text(content)
                    self.migration_log.append(f"Updated configuration in: {file_name}")
                except Exception as e:
                    self.migration_log.append(f"Error updating {file_name}: {e}")
    
    def _generate_report(self) -> Path:
        """Generate migration report"""
        report = f"""# Architecture Migration Report

**Date**: {datetime.now().isoformat()}
**Migration**: Tu Agent Refactoring v2.0

## Summary

- **Files Scanned**: {len(list(self.base_path.rglob('*.py')))}
- **Files Updated**: {len(self.files_to_update)}
- **Backup Location**: {self.backup_path}

## Migration Changes

### Import Updates
- `TuNotionAgent` → `TuMasterOrchestrator`
- `NotionIntegrationEngine` → `NotionIntegrationAgent`

### Architecture Changes
- Tu Agent is now a pure orchestrator
- Notion integration is a separate agent
- Clean separation of concerns achieved

## Updated Files

"""
        for file_path in self.files_to_update:
            report += f"- {file_path.relative_to(self.base_path)}\n"
        
        report += "\n## Migration Log\n\n"
        for log_entry in self.migration_log:
            report += f"- {log_entry}\n"
        
        report += """
## Next Steps

1. Review all updated files
2. Run comprehensive tests
3. Deploy with new architecture using `deploy_refactored_architecture.py`
4. Monitor system health
5. Remove compatibility layer after full transition

## Rollback Instructions

If issues arise, restore from backup:
```bash
cp -r {backup_path}/* /Users/nguythe/AiCan_2.0/
```
""".format(backup_path=self.backup_path)
        
        report_path = self.base_path / f"MIGRATION_REPORT_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        report_path.write_text(report)
        
        return report_path


if __name__ == "__main__":
    migrator = ArchitectureMigrator()
    migrator.migrate()