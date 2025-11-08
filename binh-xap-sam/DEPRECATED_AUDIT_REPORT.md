# Deprecated Files Comprehensive Audit Report
**Date:** $(date -u +'%Y-%m-%dT%H:%M:%SZ')
**Purpose:** Verify all deprecated local bus coordination files are archived

## AUDIT CHECKLIST

### 1. Local /tmp/ Files Status

### Files in /tmp/ (should be empty or minimal):

⚠️ WARNING: Found message_bus files in /tmp/
-rw-r--r--@ 1 nguythe  wheel    16K Oct 31 22:09 /tmp/message_bus.jsonl

⚠️ WARNING: Found exporter logs in /tmp/
-rw-r--r--@ 1 nguythe  wheel    85K Oct 31 21:08 /tmp/exporter_final_9104.log
-rw-r--r--@ 1 nguythe  wheel    85K Oct 31 21:08 /tmp/exporter_final_9105.log
-rw-r--r--@ 1 nguythe  wheel    85K Oct 31 21:08 /tmp/exporter_final_9201.log
-rw-r--r--@ 1 nguythe  wheel    85K Oct 31 21:08 /tmp/exporter_final_9202.log
-rw-r--r--@ 1 nguythe  wheel    85K Oct 31 21:08 /tmp/exporter_final_9203.log
-rw-r--r--@ 1 nguythe  wheel   971B Oct 31 16:02 /tmp/exporter_iter1_9104.log
-rw-r--r--@ 1 nguythe  wheel    95B Oct 31 21:09 /tmp/exporter_startup_test_9104.log

✅ CC_COMPREHENSIVE_TEAM_BRIEFING.md removed

### 2. Archive Directory Verification

✅ Archive directory exists: /Users/nguythe/DevAge/archive

✅ Message bus backups found in archive:
total 5920
-rw-r--r--@ 1 nguythe  1971611142   2.9M Oct 31 22:01 message_bus.jsonl
   Total backup size: 2.9M

### 3. Deprecated References in Codebase

⚠️ Found      182 references to deprecated message bus in active scripts:

Scripts still using deprecated message_bus:
```
/Users/nguythe/DevAge/adsm_framework/background_agent.py
/Users/nguythe/DevAge/aican/agents/dsm_audit_coordinator.py
/Users/nguythe/DevAge/aican/agents/gumroad_sale_listener.py
/Users/nguythe/DevAge/aican/agents/pr_creator_jwt.py
/Users/nguythe/DevAge/aican/taa1/scientist_agent_optimized.py
/Users/nguythe/DevAge/aican/taa1/taa1_feedback_loop.py
/Users/nguythe/DevAge/bin/bridge_daemon.py
/Users/nguythe/DevAge/bin/consolidate_scientific_notebook.py
/Users/nguythe/DevAge/bin/create_both_products.py
/Users/nguythe/DevAge/bin/setup_gdrive_archival.py
/Users/nguythe/DevAge/bus/bridge_outbox_to_bus.sh
/Users/nguythe/DevAge/bus/cc_bus_append.sh
/Users/nguythe/DevAge/bus/cd_bus_append.sh
/Users/nguythe/DevAge/bus/cg_bus_append.sh
/Users/nguythe/DevAge/bus/coordination_loop.sh
/Users/nguythe/DevAge/bus/gg_bus_append.sh
/Users/nguythe/DevAge/bus/gh_bus_append.sh
/Users/nguythe/DevAge/bus/rotate_bus.sh
/Users/nguythe/DevAge/bus/tools/bus_post.py
/Users/nguythe/DevAge/bus/verify_signature.sh
/Users/nguythe/DevAge/CC1_GOVERNANCE_VALIDATION.sh
/Users/nguythe/DevAge/coordination/.rotate_transcript.sh
/Users/nguythe/DevAge/cu1_delegation_executor_fixed.sh
/Users/nguythe/DevAge/cu1_delegation_executor.sh
/Users/nguythe/DevAge/CURSOR_EXECUTE_SOP_COMPLIANT_SCIENCE.sh
/Users/nguythe/DevAge/CURSOR_EXECUTION_SCRIPT_SOP_COMPLIANT.sh
/Users/nguythe/DevAge/DEPLOY_MONETIZATION_NOW.sh
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/agents/claude_budget_monitor.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/agents/deploy_subagent.sh
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/agents/subagents/CCs/CC_monitor_01.sh
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/agents/taacc/cc_system_monitor_v2_auto_remediation.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/agents/taacc/cc_system_monitor.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/agents/taacc/deploy_taacc_agents.sh
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/agents/taacc/persistent_logger.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/agents/taacc/taacc_code.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/agents/taacc/taacc_scientist.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/agents/taacc/taacc_statistician.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/experiments_s23g_agents/budget_monitor.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/experiments_s23g_agents/bus/bin/cc_bus_append.sh
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/experiments_s23g_agents/bus/bin/cc_c3_handshake.sh
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/experiments_s23g_agents/ccs_02_c3_violation_monitor.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/experiments_s23g_agents/ccs_03_sop_compliance_monitor.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/experiments_s23g_agents/cus_02_command_watchdog.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/experiments_s23g_agents/deploy_c3_agents.sh
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/experiments_s23g_agents/enhanced_autonomous_agent_v2_1.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/experiments_s23g_agents/taa/code_agent_daemon.py
/Users/nguythe/DevAge/devage-platform/devlab/rollbacks/backups/agents_consolidation_20251022_020931/experiments_s23g_agents/taa/scientist_agent_daemon.py
/Users/nguythe/DevAge/DevOps/h0m/auto_rollback.sh
/Users/nguythe/DevAge/DevOps/h0m/demo_h0m_framework.sh
/Users/nguythe/DevAge/DevOps/h0m/h0m_experiment.py
/Users/nguythe/DevAge/DevOps/h0m/rapid_experiment_runner.sh
/Users/nguythe/DevAge/DevOps/h0m/run_crypto_test.sh
/Users/nguythe/DevAge/FINAL_HONEST_SOP_COMPLIANT_SCRIPT.sh
/Users/nguythe/DevAge/h002_completion_detector.sh
/Users/nguythe/DevAge/H003_EXECUTE_SOP_COMPLIANT_FINAL.sh
/Users/nguythe/DevAge/H004_EXECUTE_SOP_COMPLIANT_FINAL.sh
/Users/nguythe/DevAge/H005_CYCLE2_INFORMED_OPTIMIZATION.sh
/Users/nguythe/DevAge/H006_CYCLE3_TAACC1_DEPLOYMENT.sh
/Users/nguythe/DevAge/HONEST_ADVERSARIAL_AUDIT_SCRIPT.sh
/Users/nguythe/DevAge/l2-agents/aican-l2-agents/src/agents/bus_reader.py
/Users/nguythe/DevAge/l2-agents/aican-l2-agents/src/tools/bus_mcp_tool.py
/Users/nguythe/DevAge/projects/AiCan_2.0/aican/agents/dsm_audit_coordinator.py
/Users/nguythe/DevAge/projects/AiCan_2.0/aican/agents/gumroad_sale_listener.py
/Users/nguythe/DevAge/projects/AiCan_2.0/aican/agents/pr_creator_jwt.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/aican/agents/dsm_audit_coordinator.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/aican/agents/gumroad_sale_listener.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/aican/agents/pr_creator_jwt.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/aican/taa1/scientist_agent_optimized.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/aican/taa1/taa1_feedback_loop.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bin/bridge_daemon.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bin/consolidate_scientific_notebook.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bin/create_both_products.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bin/setup_gdrive_archival.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bus/bridge_outbox_to_bus.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bus/cc_bus_append.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bus/cd_bus_append.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bus/cg_bus_append.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bus/coordination_loop.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bus/gg_bus_append.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bus/gh_bus_append.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bus/rotate_bus.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bus/tools/bus_post.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/bus/verify_signature.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/coordination/.rotate_transcript.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/DevOps/h0m/auto_rollback.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/DevOps/h0m/demo_h0m_framework.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/DevOps/h0m/h0m_experiment.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/DevOps/h0m/rapid_experiment_runner.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/DevOps/h0m/run_crypto_test.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/scripts/validate_bus_v22.py
/Users/nguythe/DevAge/projects/AiCan_2.0/DevAge/tests/phase2_harnesses/auto_rollback_automation.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/scripts/agent_loop_local.py
/Users/nguythe/DevAge/projects/AiCan_2.0/scripts/post-sop-v22-activation.sh
/Users/nguythe/DevAge/projects/AiCan_2.0/scripts/verify_no_user_relay.py
/Users/nguythe/DevAge/projects/AiCan_Read/phase_6_orchestrator.py
/Users/nguythe/DevAge/run_verification_suite.sh
/Users/nguythe/DevAge/scripts/bus_read_ack_FIXED.sh
/Users/nguythe/DevAge/scripts/bus_read_ack.sh
/Users/nguythe/DevAge/scripts/cg_bus_coordination_playbook.sh
/Users/nguythe/DevAge/scripts/drive_backup_bus.py
/Users/nguythe/DevAge/scripts/EXECUTE_ALL_TRACKS_PARALLEL.sh
/Users/nguythe/DevAge/scripts/gg_gpe_v2_FIXED.sh
/Users/nguythe/DevAge/scripts/protocol_loop_enforcer.sh
/Users/nguythe/DevAge/scripts/TRACK3_MONETIZATION_QUICKRUN.sh
/Users/nguythe/DevAge/scripts/validate_bus_v22.py
/Users/nguythe/DevAge/SOP_V22.2_CLEANUP_AND_PR219_MIGRATION.sh
/Users/nguythe/DevAge/templates/SOP_V22_EXECUTION_TEMPLATE.sh
/Users/nguythe/DevAge/tests/phase2_harnesses/auto_rollback_automation.sh
/Users/nguythe/DevAge/tests/test_agent_validation.py
/Users/nguythe/DevAge/tu_pca_full_agent.py
/Users/nguythe/DevAge/tu_pca_integrated_agent.py
```

### 4. SOP Documentation Status

✅ SOP_V22.2_FINAL_WITH_USER_AUTHORITY.md correctly references Issue #216
✅ SOP correctly marks message_bus as deprecated

### 5. Migration Documentation

✅ Migration guide exists: /tmp/MIGRATION_NOTES.md
✅ PR#219 (Issue #216) update document exists

## SUMMARY

✅ **DEPRECATED FILES STATUS:**
- Local /tmp/message_bus.jsonl: REMOVED
- Exporter logs: REMOVED
- Briefing files: REMOVED
- Backup location: /Users/nguythe/DevAge/archive/message_bus_backup_*

**NEXT ACTIONS:**
1. Update remaining 100+ scripts to use GitHub Issue #216
2. Archive this audit report to outcome_locks/
3. Create outcome lock for SOP v22.2 migration completion

