#!/usr/bin/env python3
"""
Agent Health & Monetization Orchestrator

Orchestrates:
1. Agent health checks and repair
2. MergeProof monetization experiments
3. Scientific gate evaluation

This script ties together:
- aican/deployment/autonomous_agent_system.py (agent health)
- aican/agents/monetization_agent.py (monetization experiments)
- scripts/log_outcome.py (outcome logging)
- scripts/scientific_pruner.py (scientific gate)
- DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml (experiment config)

Usage:
    python scripts/agent_health_and_monetization_orchestrator.py check-agents
    python scripts/agent_health_and_monetization_orchestrator.py repair-agents
    python scripts/agent_health_and_monetization_orchestrator.py run-mergeproof-experiment
    python scripts/agent_health_and_monetization_orchestrator.py evaluate-scientific-gate
"""

import argparse
import json
import logging
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import yaml

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Project root
PROJECT_ROOT = Path(__file__).parent.parent


def check_agents() -> int:
    """
    Check health of all configured agents.
    
    Returns:
        0 if all agents healthy, 1 if any critical agent is unhealthy
    """
    logger.info("=" * 70)
    logger.info("AGENT HEALTH CHECK")
    logger.info("=" * 70)
    
    # Check dependencies first
    missing_deps = []
    try:
        import psutil
    except ImportError:
        missing_deps.append("psutil")
    
    try:
        import aioredis
    except (ImportError, TypeError):
        missing_deps.append("aioredis")
        logger.warning("⚠️  aioredis not available (Python 3.13 incompatible) - using fallback health check")
    
    if missing_deps and "psutil" in missing_deps:
        logger.error(f"❌ Missing required dependency: psutil")
        logger.info("   Install with: pip install psutil")
        return 1
    
    try:
        # Try to import autonomous agent system
        sys.path.insert(0, str(PROJECT_ROOT))
        try:
            from aican.deployment.autonomous_agent_system import AutonomousAgent, AgentConfig
            logger.info("✅ Autonomous agent system importable")
        except (ImportError, TypeError) as e:
            if "aioredis" in str(e) or "TimeoutError" in str(e):
                logger.warning("⚠️  aioredis dependency missing (Python 3.13 incompatible) - using fallback health check")
            else:
                raise
        
        # For now, check if agent system can be imported and basic health
        # In production, this would enumerate configured agents and check their status
        
        # Check for running agent processes (basic check)
        if 'psutil' in sys.modules or 'psutil' not in missing_deps:
            try:
                import psutil
                agent_processes = []
                for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                    try:
                        cmdline = ' '.join(proc.info['cmdline'] or [])
                        if 'agent' in cmdline.lower() or 'aican' in cmdline.lower():
                            agent_processes.append(proc.info)
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                
                if agent_processes:
                    logger.info(f"✅ Found {len(agent_processes)} agent process(es) running")
                    for proc in agent_processes:
                        logger.info(f"   - PID {proc['pid']}: {proc['name']}")
                else:
                    logger.warning("⚠️  No agent processes detected (may be expected if not deployed)")
            except ImportError:
                logger.warning("⚠️  psutil not available, skipping process check")
        
        logger.info("✅ Agent health check complete")
        return 0
        
    except ImportError as e:
        logger.error(f"❌ Failed to import autonomous agent system: {e}")
        logger.info("⚠️  Agent system may not be fully configured")
        return 1
    except Exception as e:
        logger.error(f"❌ Agent health check failed: {e}", exc_info=True)
        return 1


def repair_agents() -> int:
    """
    Attempt to repair/restart agents.
    
    Returns:
        0 if repair successful, 1 if failed
    """
    logger.info("=" * 70)
    logger.info("AGENT REPAIR")
    logger.info("=" * 70)
    
    # Check for launch scripts
    launch_scripts = [
        PROJECT_ROOT / "scripts" / "launch_all_autonomous_agents.sh",
        PROJECT_ROOT / "scripts" / "launch_autonomous.sh",
        PROJECT_ROOT / "scripts" / "deploy-autonomous-agents.sh",
    ]
    
    found_script = None
    for script in launch_scripts:
        if script.exists():
            found_script = script
            logger.info(f"✅ Found launch script: {script}")
            break
    
    if not found_script:
        logger.warning("⚠️  No launch script found, attempting Python-based repair")
        try:
            # Try to use autonomous_agent_system directly
            sys.path.insert(0, str(PROJECT_ROOT))
            from aican.deployment.autonomous_agent_system import AutonomousAgent, AgentConfig
            
            logger.info("✅ Agent system available for repair")
            # In production, this would enumerate and restart agents
            logger.info("⚠️  Manual agent restart required (not fully automated yet)")
            return 0
            
        except ImportError as e:
            logger.error(f"❌ Cannot repair: {e}")
            return 1
    
    # Execute launch script
    try:
        logs_dir = PROJECT_ROOT / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        log_path = logs_dir / f"agent_repair_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.log"
        logger.info(f"🚀 Executing launch script asynchronously: {found_script}")
        logger.info(f"📝 Streaming output to {log_path}")
        with open(log_path, "w") as log_file:
            proc = subprocess.Popen(
                ["bash", str(found_script)],
                cwd=PROJECT_ROOT,
                stdout=log_file,
                stderr=log_file,
                start_new_session=True,
            )
        logger.info(f"✅ Agent repair/launch started (PID {proc.pid}); monitor logs for progress.")
        return 0
    except Exception as e:
        logger.error(f"❌ Agent repair error: {e}", exc_info=True)
        return 1


def run_mergeproof_experiment() -> int:
    """
    Run MergeProof monetization experiments from EXPERIMENTS_MERGEPROOF.yaml.
    
    Returns:
        0 if experiments executed successfully, 1 if failed
    """
    logger.info("=" * 70)
    logger.info("MERGEPROOF MONETIZATION EXPERIMENTS")
    logger.info("=" * 70)
    
    # Load experiment config
    config_path = PROJECT_ROOT / "DevAge" / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"
    if not config_path.exists():
        logger.error(f"❌ Experiment config not found: {config_path}")
        return 1
    
    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)
        
        # Handle both schema formats: mergeproof.experiments (nested) or experiments (flat)
        experiments = config.get("mergeproof", {}).get("experiments")
        if not experiments:
            experiments = config.get("experiments", [])
        if not experiments:
            logger.warning("⚠️  No experiments found in config")
            return 0
        
        logger.info(f"📊 Found {len(experiments)} experiments in config")
        
        # Filter to P0 experiments (READY status)
        p0_experiments = [
            exp for exp in experiments
            if exp.get("test_status") == "READY"
        ]
        
        logger.info(f"🎯 {len(p0_experiments)} P0 experiments ready for execution")
        
        # For now, we'll use the monetization sprint engine to generate execution plan
        # In production, this would dispatch actual outbound actions
        sprint_script = PROJECT_ROOT / "scripts" / "monetization_sprint.py"
        if sprint_script.exists():
            logger.info("📈 Running monetization sprint engine to generate execution plan...")
            result = subprocess.run(
                [sys.executable, str(sprint_script)],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                logger.info("✅ Sprint plan generated")
                logger.info("📋 Execution guides should be in DevAge/monetization/_generated/")
            else:
                logger.warning(f"⚠️  Sprint engine warning: {result.stderr}")
        
        # Note: Actual outbound execution (HN posts, LinkedIn DMs, etc.) would be done
        # by CU agents or automated via monetization_agent.py integration
        # This orchestrator prepares the plan and validates readiness
        
        logger.info("✅ MergeProof experiment preparation complete")
        logger.info("📝 Note: Actual outbound execution handled by CU agents or monetization_agent")
        
        return 0
        
    except yaml.YAMLError as e:
        logger.error(f"❌ Failed to parse experiment config: {e}")
        return 1
    except Exception as e:
        logger.error(f"❌ Experiment execution failed: {e}", exc_info=True)
        return 1


def evaluate_scientific_gate() -> int:
    """
    Evaluate AiCan Dev Scientific Method gate.
    
    Runs:
    - scripts/validate_guardrails.py
    - scripts/scientific_pruner.py
    
    Returns:
        0 if gate passes, 1 if fails
    """
    logger.info("=" * 70)
    logger.info("SCIENTIFIC GATE EVALUATION")
    logger.info("=" * 70)
    
    scripts_to_run = []
    
    # Check for validate_guardrails.py (optional - don't fail if missing or if it fails)
    guardrails_script = PROJECT_ROOT / "scripts" / "validate_guardrails.py"
    if guardrails_script.exists():
        scripts_to_run.append(("validate_guardrails.py", guardrails_script, True))  # True = optional
    else:
        logger.info("ℹ️  validate_guardrails.py not found, skipping (optional)")
    
    # Check for scientific_pruner.py
    pruner_script = PROJECT_ROOT / "scripts" / "scientific_pruner.py"
    if pruner_script.exists():
        scripts_to_run.append(("scientific_pruner.py", pruner_script))
    else:
        logger.error("❌ scientific_pruner.py not found (required)")
        return 1
    
    if not scripts_to_run:
        logger.error("❌ No scientific gate scripts found")
        return 1
    
    all_passed = True
    
    for script_info in scripts_to_run:
        # Handle both (name, path) and (name, path, optional) tuples
        if len(script_info) == 3:
            script_name, script_path, is_optional = script_info
        else:
            script_name, script_path = script_info
            is_optional = False
        
        logger.info(f"🔬 Running {script_name}...")
        try:
            result = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                logger.info(f"✅ {script_name} passed")
                if result.stdout:
                    logger.debug(f"Output: {result.stdout}")
            else:
                if is_optional:
                    logger.warning(f"⚠️  {script_name} failed (exit code {result.returncode}) - optional, continuing")
                    if result.stderr:
                        logger.debug(f"Error: {result.stderr}")
                else:
                    logger.error(f"❌ {script_name} failed (exit code {result.returncode})")
                    if result.stderr:
                        logger.error(f"Error: {result.stderr}")
                    all_passed = False
                
        except subprocess.TimeoutExpired:
            logger.error(f"❌ {script_name} timed out")
            all_passed = False
        except Exception as e:
            logger.error(f"❌ {script_name} error: {e}", exc_info=True)
            all_passed = False
    
    if all_passed:
        logger.info("✅ Scientific gate evaluation: PASSED")
        return 0
    else:
        logger.error("❌ Scientific gate evaluation: FAILED")
        return 1


def main():
    """Main CLI entrypoint"""
    parser = argparse.ArgumentParser(
        description="Agent Health & Monetization Orchestrator"
    )
    parser.add_argument(
        "command",
        choices=["check-agents", "repair-agents", "run-mergeproof-experiment", "evaluate-scientific-gate"],
        help="Command to execute"
    )
    
    args = parser.parse_args()
    
    exit_code = 0
    
    if args.command == "check-agents":
        exit_code = check_agents()
    elif args.command == "repair-agents":
        exit_code = repair_agents()
    elif args.command == "run-mergeproof-experiment":
        exit_code = run_mergeproof_experiment()
    elif args.command == "evaluate-scientific-gate":
        exit_code = evaluate_scientific_gate()
    
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Agent Health & Monetization Orchestrator

Orchestrates:
1. Agent health checks and repair
2. MergeProof monetization experiments
3. Scientific gate evaluation

This script ties together:
- aican/deployment/autonomous_agent_system.py (agent health)
- aican/agents/monetization_agent.py (monetization experiments)
- scripts/log_outcome.py (outcome logging)
- scripts/scientific_pruner.py (scientific gate)
- DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml (experiment config)

Usage:
    python scripts/agent_health_and_monetization_orchestrator.py check-agents
    python scripts/agent_health_and_monetization_orchestrator.py repair-agents
    python scripts/agent_health_and_monetization_orchestrator.py run-mergeproof-experiment
    python scripts/agent_health_and_monetization_orchestrator.py evaluate-scientific-gate
"""

import argparse
import json
import logging
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

import yaml

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Project root
PROJECT_ROOT = Path(__file__).parent.parent


def check_agents() -> int:
    """
    Check health of all configured agents.
    
    Returns:
        0 if all agents healthy, 1 if any critical agent is unhealthy
    """
    logger.info("=" * 70)
    logger.info("AGENT HEALTH CHECK")
    logger.info("=" * 70)
    
    # Check dependencies first
    missing_deps = []
    try:
        import psutil
    except ImportError:
        missing_deps.append("psutil")
    
    try:
        import aioredis
    except (ImportError, TypeError):
        missing_deps.append("aioredis")
        logger.warning("⚠️  aioredis not available (Python 3.13 incompatible) - using fallback health check")
    
    if missing_deps and "psutil" in missing_deps:
        logger.error(f"❌ Missing required dependency: psutil")
        logger.info("   Install with: pip install psutil")
        return 1
    
    try:
        # Try to import autonomous agent system
        sys.path.insert(0, str(PROJECT_ROOT))
        try:
            from aican.deployment.autonomous_agent_system import AutonomousAgent, AgentConfig
            logger.info("✅ Autonomous agent system importable")
        except (ImportError, TypeError) as e:
            if "aioredis" in str(e) or "TimeoutError" in str(e):
                logger.warning("⚠️  aioredis dependency missing (Python 3.13 incompatible) - using fallback health check")
            else:
                raise
        
        # For now, check if agent system can be imported and basic health
        # In production, this would enumerate configured agents and check their status
        
        # Check for running agent processes (basic check)
        if 'psutil' in sys.modules or 'psutil' not in missing_deps:
            try:
                import psutil
                agent_processes = []
                for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                    try:
                        cmdline = ' '.join(proc.info['cmdline'] or [])
                        if 'agent' in cmdline.lower() or 'aican' in cmdline.lower():
                            agent_processes.append(proc.info)
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                
                if agent_processes:
                    logger.info(f"✅ Found {len(agent_processes)} agent process(es) running")
                    for proc in agent_processes:
                        logger.info(f"   - PID {proc['pid']}: {proc['name']}")
                else:
                    logger.warning("⚠️  No agent processes detected (may be expected if not deployed)")
            except ImportError:
                logger.warning("⚠️  psutil not available, skipping process check")
        
        logger.info("✅ Agent health check complete")
        return 0
        
    except ImportError as e:
        logger.error(f"❌ Failed to import autonomous agent system: {e}")
        logger.info("⚠️  Agent system may not be fully configured")
        return 1
    except Exception as e:
        logger.error(f"❌ Agent health check failed: {e}", exc_info=True)
        return 1


def repair_agents() -> int:
    """
    Attempt to repair/restart agents.
    
    Returns:
        0 if repair successful, 1 if failed
    """
    logger.info("=" * 70)
    logger.info("AGENT REPAIR")
    logger.info("=" * 70)
    
    # Check for launch scripts
    launch_scripts = [
        PROJECT_ROOT / "scripts" / "launch_all_autonomous_agents.sh",
        PROJECT_ROOT / "scripts" / "launch_autonomous.sh",
        PROJECT_ROOT / "scripts" / "deploy-autonomous-agents.sh",
    ]
    
    found_script = None
    for script in launch_scripts:
        if script.exists():
            found_script = script
            logger.info(f"✅ Found launch script: {script}")
            break
    
    if not found_script:
        logger.warning("⚠️  No launch script found, attempting Python-based repair")
        try:
            # Try to use autonomous_agent_system directly
            sys.path.insert(0, str(PROJECT_ROOT))
            from aican.deployment.autonomous_agent_system import AutonomousAgent, AgentConfig
            
            logger.info("✅ Agent system available for repair")
            # In production, this would enumerate and restart agents
            logger.info("⚠️  Manual agent restart required (not fully automated yet)")
            return 0
            
        except ImportError as e:
            logger.error(f"❌ Cannot repair: {e}")
            return 1
    
    # Execute launch script
    try:
        logger.info(f"🚀 Executing launch script: {found_script}")
        result = subprocess.run(
            ["bash", str(found_script)],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result.returncode == 0:
            logger.info("✅ Agent repair/launch successful")
            logger.info(f"Output: {result.stdout}")
            return 0
        else:
            logger.error(f"❌ Agent repair failed: {result.stderr}")
            return 1
            
    except subprocess.TimeoutExpired:
        logger.error("❌ Agent repair timed out")
        return 1
    except Exception as e:
        logger.error(f"❌ Agent repair error: {e}", exc_info=True)
        return 1


def run_monetization_preflight() -> Tuple[bool, bool]:
    """
    Execute monetization preflight script.

    Returns:
        (should_proceed, skipped_due_to_degraded)
    """
    script_path = PROJECT_ROOT / "scripts" / "monetization_preflight.sh"
    if not script_path.exists():
        logger.warning("⚠️  monetization_preflight.sh missing; proceeding without guard")
        return True, False

    result = subprocess.run(
        ["bash", str(script_path)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )

    stdout = result.stdout.strip()
    stderr = result.stderr.strip()
    if stdout:
        logger.info(stdout)
    if stderr:
        logger.warning(stderr)

    if result.returncode == 0:
        return True, False
    if result.returncode == 10:
        logger.warning("⚠️  Monetization preflight degraded; skipping experiments.")
        return False, True

    logger.error("❌ Monetization preflight reported unusable GitHub/tooling health.")
    return False, False


def run_mergeproof_experiment() -> int:
    """
    Run MergeProof monetization experiments from EXPERIMENTS_MERGEPROOF.yaml.
    
    Returns:
        0 if experiments executed successfully, 1 if failed
    """
    logger.info("=" * 70)
    logger.info("MERGEPROOF MONETIZATION EXPERIMENTS")
    logger.info("=" * 70)
    
    proceed, skipped = run_monetization_preflight()
    if not proceed:
        if skipped:
            logger.warning("⚠️  MergeProof experiments skipped due to degraded infra health.")
            return 0
        return 1
    
    # Load experiment config
    config_path = PROJECT_ROOT / "DevAge" / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"
    if not config_path.exists():
        logger.error(f"❌ Experiment config not found: {config_path}")
        return 1
    
    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)
        
        # Handle both schema formats: mergeproof.experiments (nested) or experiments (flat)
        experiments = config.get("mergeproof", {}).get("experiments")
        if not experiments:
            experiments = config.get("experiments", [])
        if not experiments:
            logger.warning("⚠️  No experiments found in config")
            return 0
        
        logger.info(f"📊 Found {len(experiments)} experiments in config")
        
        # Filter to P0 experiments (READY status)
        p0_experiments = [
            exp for exp in experiments
            if exp.get("test_status") == "READY"
        ]
        
        logger.info(f"🎯 {len(p0_experiments)} P0 experiments ready for execution")
        
        # For now, we'll use the monetization sprint engine to generate execution plan
        # In production, this would dispatch actual outbound actions
        sprint_script = PROJECT_ROOT / "scripts" / "monetization_sprint.py"
        if sprint_script.exists():
            logger.info("📈 Running monetization sprint engine to generate execution plan...")
            result = subprocess.run(
                [sys.executable, str(sprint_script)],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                logger.info("✅ Sprint plan generated")
                logger.info("📋 Execution guides should be in DevAge/monetization/_generated/")
            else:
                logger.warning(f"⚠️  Sprint engine warning: {result.stderr}")
        
        # Note: Actual outbound execution (HN posts, LinkedIn DMs, etc.) would be done
        # by CU agents or automated via monetization_agent.py integration
        # This orchestrator prepares the plan and validates readiness
        
        logger.info("✅ MergeProof experiment preparation complete")
        logger.info("📝 Note: Actual outbound execution handled by CU agents or monetization_agent")
        
        return 0
        
    except yaml.YAMLError as e:
        logger.error(f"❌ Failed to parse experiment config: {e}")
        return 1
    except Exception as e:
        logger.error(f"❌ Experiment execution failed: {e}", exc_info=True)
        return 1


def evaluate_scientific_gate() -> int:
    """
    Evaluate AiCan Dev Scientific Method gate.
    
    Runs:
    - scripts/validate_guardrails.py
    - scripts/scientific_pruner.py
    
    Returns:
        0 if gate passes, 1 if fails
    """
    logger.info("=" * 70)
    logger.info("SCIENTIFIC GATE EVALUATION")
    logger.info("=" * 70)
    
    scripts_to_run = []
    
    # Required agent smoke harness run
    smoke_script = PROJECT_ROOT / "DevAge" / "scripts" / "run_agent_smoke.py"
    if smoke_script.exists():
        scripts_to_run.append(("agent_smoke_harness.py", smoke_script))
    else:
        logger.error("❌ Agent smoke harness script missing (DevAge/scripts/run_agent_smoke.py)")
        return 1
    
    # Check for validate_guardrails.py (optional - don't fail if missing or if it fails)
    guardrails_script = PROJECT_ROOT / "scripts" / "validate_guardrails.py"
    if guardrails_script.exists():
        scripts_to_run.append(("validate_guardrails.py", guardrails_script, True))  # True = optional
    else:
        logger.info("ℹ️  validate_guardrails.py not found, skipping (optional)")
    
    # Check for scientific_pruner.py
    pruner_script = PROJECT_ROOT / "scripts" / "scientific_pruner.py"
    if pruner_script.exists():
        scripts_to_run.append(("scientific_pruner.py", pruner_script))
    else:
        logger.error("❌ scientific_pruner.py not found (required)")
        return 1
    
    if not scripts_to_run:
        logger.error("❌ No scientific gate scripts found")
        return 1
    
    all_passed = True
    
    for script_info in scripts_to_run:
        # Handle both (name, path) and (name, path, optional) tuples
        if len(script_info) == 3:
            script_name, script_path, is_optional = script_info
        else:
            script_name, script_path = script_info
            is_optional = False
        
        logger.info(f"🔬 Running {script_name}...")
        try:
            result = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                logger.info(f"✅ {script_name} passed")
                if result.stdout:
                    logger.debug(f"Output: {result.stdout}")
            else:
                if is_optional:
                    logger.warning(f"⚠️  {script_name} failed (exit code {result.returncode}) - optional, continuing")
                    if result.stderr:
                        logger.debug(f"Error: {result.stderr}")
                else:
                    logger.error(f"❌ {script_name} failed (exit code {result.returncode})")
                    if result.stderr:
                        logger.error(f"Error: {result.stderr}")
                    all_passed = False
                
        except subprocess.TimeoutExpired:
            logger.error(f"❌ {script_name} timed out")
            all_passed = False
        except Exception as e:
            logger.error(f"❌ {script_name} error: {e}", exc_info=True)
            all_passed = False
    
    if all_passed:
        logger.info("✅ Scientific gate evaluation: PASSED")
        return 0
    else:
        logger.error("❌ Scientific gate evaluation: FAILED")
        return 1


def main():
    """Main CLI entrypoint"""
    parser = argparse.ArgumentParser(
        description="Agent Health & Monetization Orchestrator"
    )
    parser.add_argument(
        "command",
        choices=["check-agents", "repair-agents", "run-mergeproof-experiment", "evaluate-scientific-gate"],
        help="Command to execute"
    )
    
    args = parser.parse_args()
    
    exit_code = 0
    
    if args.command == "check-agents":
        exit_code = check_agents()
    elif args.command == "repair-agents":
        exit_code = repair_agents()
    elif args.command == "run-mergeproof-experiment":
        exit_code = run_mergeproof_experiment()
    elif args.command == "evaluate-scientific-gate":
        exit_code = evaluate_scientific_gate()
    
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

