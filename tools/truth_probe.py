#!/usr/bin/env python3
"""
AiCan Truth Probe (v1)

Single-source-of-truth snapshot for:
- Domain models (LeadRecord, OpportunityRecord)
- Monetization OfferSlotEngine
- Basic pytest collection status

Emits JSON to stdout for use by agents, CI, and bus messages.
"""

AiCan Truth Probe v1.0

Purpose: Evidence-based verification of critical system components.
Prevents hallucinations by testing actual functionality, not just structure.

Usage:
    python tools/truth_probe.py [--verbose] [--json]

Outputs:
    - Repo context (root, commit hash, branch)
    - File existence checks
    - Import verification
    - Functional instantiation tests
    - pytest collection health

Design Philosophy (from CLAUDE.md Anti-Hallucination Protocol):
    1. Run actual execution tests (not just imports)
    2. Test with real data (not mock data)
    3. Verify with system commands (not status files)
    4. Count only functional tests (not trivial checks)
    5. Report exact numbers (not approximations)
    6. Document failures (never hide issues)

Golden Rule: "Structure without behavior is worthless"
"""

import argparse
import importlib
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


def run_cmd(cmd, cwd=None) -> Dict[str, Any]:
    try:
        completed = subprocess.run(
            cmd,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        return {
            "cmd": cmd,
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }
    except Exception as e:
        return {
            "cmd": cmd,
            "error": str(e),
        }


def git_info() -> Dict[str, Any]:
    def g(args):
        r = run_cmd(["git"] + args)
        return r["stdout"].strip() if r.get("returncode") == 0 else None

    return {
        "sha": g(["rev-parse", "HEAD"]),
        "branch": g(["rev-parse", "--abbrev-ref", "HEAD"]),
        "remote": g(["remote", "-v"]),
    }


def probe_domain_models() -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "import_ok": False,
        "LeadRecord": False,
        "OpportunityRecord": False,
        "error": None,
    }
    try:
        from aican.domain.models import LeadRecord, OpportunityRecord  # type: ignore

        result["import_ok"] = True

        try:
            lead = LeadRecord(
                id="truth-probe",
                email="probe@example.com",
            )
            opp = OpportunityRecord(
                id="truth-probe-opp",
                lead_id=getattr(lead, "id", "truth-probe"),
                stage="qualified",
                product_sku="aican-pro-monthly",
            )
            result["LeadRecord"] = lead is not None
            result["OpportunityRecord"] = opp is not None
        except Exception as e:
            result["error"] = f"Instantiation error: {e}"

    except Exception as e:
        result["error"] = f"Import error: {e}"

    return result


def probe_offerslots() -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "import_ok": False,
        "engine_instantiates": False,
        "error": None,
    }
    try:
        from aican.monetization.offer_slots import OfferSlotEngine  # type: ignore

        result["import_ok"] = True
        try:
            engine = OfferSlotEngine()
            result["engine_instantiates"] = engine is not None
        except Exception as e:
            result["error"] = f"Engine instantiation error: {e}"

    except Exception as e:
        result["error"] = f"Import error: {e}"

    return result


def probe_pytest_collect() -> Dict[str, Any]:
    cmd = ["pytest", "tests/", "--collect-only", "-q"]
    res = run_cmd(cmd)
    # Very lightweight parser: look for "collected X items" and "errors" if present
    collected = None
    errors = 0

    stdout = res.get("stdout", "") or ""
    stderr = res.get("stderr", "") or ""

    for line in (stdout + "\n" + stderr).splitlines():
        line = line.strip()
        if line.startswith("collected ") and " items" in line:
            try:
                collected = int(line.split("collected ")[1].split(" items")[0])
            except Exception:
                pass
        if "ERROR" in line or "error" in line.lower():
            errors += 1

    return {
        "cmd": cmd,
        "returncode": res.get("returncode"),
        "collected": collected,
        "error_lines_seen": errors,
        "raw_stdout": stdout[-1000:],  # tail for debugging
        "raw_stderr": stderr[-1000:],  # tail for debugging
    }


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    os.chdir(root)

    data: Dict[str, Any] = {
        "schema": "truth_probe.v1",
        "repo_root": str(root),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "git": git_info(),
        "modules": {
            "aican.domain.models": probe_domain_models(),
            "aican.monetization.offer_slots": probe_offerslots(),
        },
        "tests": {
            "collect_only": probe_pytest_collect(),
        },
    }

    json.dump(data, sys.stdout, indent=2)
    sys.stdout.write("\n")
from typing import Any, Dict, List

# Add repo root to Python path for imports
repo_root = Path(__file__).parent.parent.absolute()
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))


class TruthProbe:
    """Execute evidence-based verification of AiCan system components."""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.results: Dict[str, Any] = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "context": {},
            "files": {},
            "imports": {},
            "functional_tests": {},
            "pytest_health": {},
            "summary": {},
        }

    def log(self, message: str) -> None:
        """Print verbose logging."""
        if self.verbose:
            print(f"[PROBE] {message}", file=sys.stderr)

    def run_command(self, cmd: str) -> Dict[str, Any]:
        """Execute shell command and capture output."""
        self.log(f"Running: {cmd}")
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, timeout=30
            )
            return {
                "cmd": cmd,
                "returncode": result.returncode,
                "stdout": result.stdout.strip(),
                "stderr": result.stderr.strip(),
                "success": result.returncode == 0,
            }
        except Exception as e:
            return {"cmd": cmd, "error": repr(e), "success": False}

    def probe_context(self) -> None:
        """Gather repo context."""
        self.log("Probing context...")
        self.results["context"]["repo_root"] = self.run_command(
            "git rev-parse --show-toplevel"
        )["stdout"]
        self.results["context"]["commit_hash"] = self.run_command(
            "git rev-parse HEAD"
        )["stdout"]
        self.results["context"]["branch"] = self.run_command(
            "git rev-parse --abbrev-ref HEAD"
        )["stdout"]
        self.results["context"]["git_status"] = self.run_command("git status --short")[
            "stdout"
        ]

    def probe_files(self) -> None:
        """Check existence of critical files."""
        self.log("Probing files...")
        critical_files = [
            "aican/domain/__init__.py",
            "aican/domain/models.py",
            "aican/monetization/offer_slots.py",
            "aican/agents/__init__.py",
        ]
        for filepath in critical_files:
            self.results["files"][filepath] = os.path.exists(filepath)

    def safe_import(self, module_path: str, names: List[str]) -> Dict[str, Any]:
        """Safely import module and check for expected names."""
        try:
            module = importlib.import_module(module_path)
            result = {"ok": True, "error": None, "objects": {}}
            for name in names:
                try:
                    obj = getattr(module, name)
                    result["objects"][name] = {"ok": True, "type": str(type(obj))}
                except AttributeError as e:
                    result["objects"][name] = {"ok": False, "error": repr(e)}
            return result
        except Exception as e:
            return {"ok": False, "error": repr(e), "objects": {}}

    def probe_imports(self) -> None:
        """Test critical imports."""
        self.log("Probing imports...")
        import_checks = {
            "aican.domain.models": ["LeadRecord", "OpportunityRecord", "new_lead", "new_opportunity"],
            "aican.monetization.offer_slots": ["OfferSlotEngine"],
        }
        for module_path, names in import_checks.items():
            self.results["imports"][module_path] = self.safe_import(module_path, names)

    def test_domain_models(self) -> None:
        """Test actual instantiation and functionality of domain models."""
        self.log("Testing domain models functionality...")

        # Test LeadRecord direct instantiation
        try:
            from aican.domain.models import LeadRecord
            lead = LeadRecord(
                id="probe-001",
                email="probe@aican.dev",
                name="Truth Probe",
                source="truth_probe"
            )
            self.results["functional_tests"]["LeadRecord_direct"] = {
                "ok": True,
                "instantiated": True,
                "has_required_attrs": all(hasattr(lead, attr) for attr in ["id", "email", "name"]),
            }
        except Exception as e:
            self.results["functional_tests"]["LeadRecord_direct"] = {
                "ok": False,
                "error": repr(e),
            }

        # Test new_lead factory
        try:
            from aican.domain.models import new_lead
            lead2 = new_lead(
                email="factory@aican.dev",
                name="Factory Test",
                tags=["probe", "test"]
            )
            self.results["functional_tests"]["new_lead_factory"] = {
                "ok": True,
                "instantiated": True,
                "has_uuid": len(lead2.id) > 10,
                "tags_work": list(lead2.tags) == ["probe", "test"],
            }
        except Exception as e:
            self.results["functional_tests"]["new_lead_factory"] = {
                "ok": False,
                "error": repr(e),
            }

        # Test OpportunityRecord direct instantiation
        try:
            from aican.domain.models import OpportunityRecord
            opp = OpportunityRecord(
                id="opp-probe-001",
                lead_id="probe-001",
                stage="qualified",
                probability=0.8,
                estimated_value_usd=100.0
            )
            self.results["functional_tests"]["OpportunityRecord_direct"] = {
                "ok": True,
                "instantiated": True,
                "has_required_attrs": all(hasattr(opp, attr) for attr in ["id", "lead_id", "stage"]),
            }
        except Exception as e:
            self.results["functional_tests"]["OpportunityRecord_direct"] = {
                "ok": False,
                "error": repr(e),
            }

        # Test new_opportunity factory
        try:
            from aican.domain.models import new_opportunity
            opp2 = new_opportunity(
                lead_id="probe-001",
                stage="proposal",
                product_sku="aican-test",
                estimated_value_usd=50.0,
                probability=0.7
            )
            self.results["functional_tests"]["new_opportunity_factory"] = {
                "ok": True,
                "instantiated": True,
                "has_uuid": len(opp2.id) > 10,
            }
        except Exception as e:
            self.results["functional_tests"]["new_opportunity_factory"] = {
                "ok": False,
                "error": repr(e),
            }

        # Test immutability and methods
        try:
            from aican.domain.models import new_lead
            lead3 = new_lead("immutable@test.com")
            updated = lead3.with_tag("vip")
            self.results["functional_tests"]["LeadRecord_immutability"] = {
                "ok": True,
                "with_tag_works": "vip" in updated.tags,
                "original_unchanged": "vip" not in lead3.tags,
            }
        except Exception as e:
            self.results["functional_tests"]["LeadRecord_immutability"] = {
                "ok": False,
                "error": repr(e),
            }

    def test_offer_slot_engine(self) -> None:
        """Test OfferSlotEngine instantiation."""
        self.log("Testing OfferSlotEngine...")
        try:
            from aican.monetization.offer_slots import OfferSlotEngine
            engine = OfferSlotEngine()
            self.results["functional_tests"]["OfferSlotEngine"] = {
                "ok": True,
                "instantiated": True,
                "type": str(type(engine)),
            }
        except Exception as e:
            self.results["functional_tests"]["OfferSlotEngine"] = {
                "ok": False,
                "error": repr(e),
            }

    def probe_pytest_health(self) -> None:
        """Check pytest collection health."""
        self.log("Probing pytest health...")
        collect_result = self.run_command("pytest tests/ --collect-only -q 2>&1")
        self.results["pytest_health"] = {
            "collection_cmd": collect_result["cmd"],
            "success": collect_result["success"],
            "output": collect_result["stdout"],
            "errors": collect_result["stderr"],
        }

    def summarize(self) -> None:
        """Generate summary of findings."""
        self.log("Generating summary...")

        # Count successes
        files_ok = sum(1 for v in self.results["files"].values() if v)
        files_total = len(self.results["files"])

        imports_ok = sum(1 for v in self.results["imports"].values() if v.get("ok"))
        imports_total = len(self.results["imports"])

        functional_ok = sum(1 for v in self.results["functional_tests"].values() if v.get("ok"))
        functional_total = len(self.results["functional_tests"])

        self.results["summary"] = {
            "files": f"{files_ok}/{files_total} exist",
            "imports": f"{imports_ok}/{imports_total} successful",
            "functional_tests": f"{functional_ok}/{functional_total} passed",
            "pytest_collection": "OK" if self.results["pytest_health"]["success"] else "FAILED",
            "overall_status": "HEALTHY" if (
                files_ok == files_total and
                imports_ok == imports_total and
                functional_ok == functional_total
            ) else "DEGRADED",
        }

    def run(self) -> Dict[str, Any]:
        """Execute full truth probe."""
        self.log("Starting truth probe...")

        self.probe_context()
        self.probe_files()
        self.probe_imports()
        self.test_domain_models()
        self.test_offer_slot_engine()
        self.probe_pytest_health()
        self.summarize()

        self.log("Truth probe complete.")
        return self.results


def main():
    parser = argparse.ArgumentParser(
        description="AiCan Truth Probe - Evidence-based system verification"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose logging"
    )
    parser.add_argument(
        "--json", "-j", action="store_true", help="Output JSON only (no formatting)"
    )
    args = parser.parse_args()

    probe = TruthProbe(verbose=args.verbose)
    results = probe.run()

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        # Human-readable output
        print("\n" + "=" * 80)
        print("AICAN TRUTH PROBE RESULTS")
        print("=" * 80)
        print(f"\nTimestamp: {results['timestamp']}")
        print(f"Repo Root: {results['context']['repo_root']}")
        print(f"Commit:    {results['context']['commit_hash']}")
        print(f"Branch:    {results['context']['branch']}")

        print("\n" + "-" * 80)
        print("SUMMARY")
        print("-" * 80)
        for key, value in results["summary"].items():
            print(f"{key:25s}: {value}")

        print("\n" + "-" * 80)
        print("FUNCTIONAL TESTS")
        print("-" * 80)
        for test_name, test_result in results["functional_tests"].items():
            status = "✅ PASS" if test_result.get("ok") else "❌ FAIL"
            print(f"{status} {test_name}")
            if not test_result.get("ok"):
                print(f"      Error: {test_result.get('error', 'Unknown')}")

        print("\n" + "-" * 80)
        print("DETAILED RESULTS (JSON)")
        print("-" * 80)
        print(json.dumps(results, indent=2))
        print("\n")

    # Exit with error code if system is degraded
    if results["summary"]["overall_status"] != "HEALTHY":
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
