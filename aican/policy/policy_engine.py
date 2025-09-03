from __future__ import annotations

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict


class PolicyViolation(Exception):
    pass


class PolicyEngine:
    def __init__(self, policy_path: str = "policy/aican_quality_policy.json"):
        self.policy = json.loads(Path(policy_path).read_text())

    def _run(self, cmd: str) -> tuple[int, str]:
        try:
            out = subprocess.check_output(
                cmd, shell=True, stderr=subprocess.STDOUT, text=True
            )
            return 0, out
        except subprocess.CalledProcessError as e:
            return e.returncode, e.output

    def _coverage_ok(self, minimum: float) -> bool:
        cov_xml = Path("coverage.xml")
        if not cov_xml.exists():
            return False
        try:
            root = ET.fromstring(cov_xml.read_text())
            line_rate = float(root.attrib.get("line-rate", 0.0))
            return line_rate >= minimum
        except Exception:
            return False

    def evaluate(self) -> Dict[str, Any]:
        results = []
        for rule in self.policy["rules"]:
            rtype = rule["type"]
            ok = True
            detail = ""

            if rtype == "coverage":
                ok = self._coverage_ok(float(rule.get("min", 0.0)))
                detail = "coverage.xml parsed"

            elif rtype == "lint":
                code, out = self._run("ruff check .")
                ok = code == 0
                detail = out[-500:]

            elif rtype == "mypy":
                code, out = self._run("mypy aican")
                ok = code == 0
                detail = out[-500:]

            elif rtype == "bandit":
                code, out = self._run("bandit -r aican -q")
                ok = code == 0
                detail = out[-500:]

            elif rtype == "pydocstyle":
                code, out = self._run("pydocstyle aican")
                ok = code == 0
                detail = out[-500:]

            elif rtype == "pip-audit":
                # Require clean deps; relax in future if triage process is added
                code, out = self._run("pip-audit -r requirements.txt")
                ok = code == 0 or ("No known vulnerabilities found" in out)
                detail = out[-500:]

            elif rtype == "evidence":
                missing = [p for p in rule.get("paths", []) if not Path(p).exists()]
                ok = len(missing) == 0
                detail = f"missing: {missing}" if missing else "ok"

            elif rtype == "adr":
                # If orchestrator/agents are modified, require an ADR in docs/**
                requires_adr = any(Path(p).exists() for p in rule.get("on_paths", []))
                if requires_adr:
                    has_adr = any(
                        (
                            pp.name.lower().startswith("adr")
                            and pp.suffix in {".md", ".rst"}
                        )
                        for pp in Path("docs").glob("**/*")
                    )
                    ok = has_adr
                    detail = "ADR presence checked"
                else:
                    ok = True
                    detail = "ADR not required"

            results.append({"id": rule.get("id", rtype), "ok": ok, "detail": detail})

        violations = [r for r in results if not r["ok"]]
        return {"results": results, "violations": violations}


if __name__ == "__main__":
    engine = PolicyEngine()
    report = engine.evaluate()
    if report["violations"]:
        print(json.dumps(report, indent=2))
        raise PolicyViolation(
            f"Policy violations present: {[v['id'] for v in report['violations']]}"
        )
    else:
        print(json.dumps(report, indent=2))
        sys.exit(0)
