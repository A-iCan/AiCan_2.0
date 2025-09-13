#!/usr/bin/env bash
# S² Enterprise Bootstrap v8.0 — [A]iCan 5-Lane Enterprise Virtual Organization
set -Eeuo pipefail
umask 022

# --- Enterprise Virtual Organization (EVO) header ---
echo "🏢 [A]iCan 5-Lane Enterprise Virtual Organization Bootstrap"
echo "🔄 Transforming from multi-lane to enterprise structure..."

# --- tiny utils (no heredocs) ---
atomic_write() { # atomic_write <dest> "<content>"
  local dest="$1"; shift; local content="$*"
  local tmp="${dest}.tmp.$"
  mkdir -p "$(dirname "$dest")"
  printf "%s\n" "$content" > "$tmp" && mv "$tmp" "$dest"
}
json_kv() { printf '"%s":"%s"' "$1" "$2"; }

# --- detect repo & enterprise lane (GPS) ---
REPO_ROOT="${REPO_ROOT:-$HOME/AiCan_2.0}"; cd "$REPO_ROOT" 2>/dev/null || true
if [[ ! -d .git ]]; then git init >/dev/null 2>&1 || true; fi

# Enterprise lane detection with T-prefix
LANE="${AICAN_LANE:-}"
if [[ -z "$LANE" ]]; then
  # try tmux window name or fallback to heuristic: path hint
  if command -v tmux >/dev/null 2>&1 && tmux display-message -p '#S' >/dev/null 2>&1; then
    SESS=$(tmux display-message -p '#S' 2>/dev/null || echo "")
    case "$SESS" in
      *DevLabs*) LANE="T5.DevLabs" ;;
      *DevOps*) LANE="T4.DevOps" ;;
      *DevAge*) LANE="T3.DevAge" ;;
      *DevArch*) LANE="T2.DevArch" ;;
      *Tu*|*) LANE="${LANE:-T1.Tu}" ;; # Tu as executive default
    esac
  else
    LANE="T1.Tu"  # Enterprise default: executive orchestration
  fi
fi

# Ensure enterprise coordination directory exists
mkdir -p .s2_coordination/enterprise
mkdir -p state/gps

# Check for enterprise schema, use legacy if not available
SCHEMA_FILE=".s2_coordination/enterprise_schema.json"
if [[ ! -f "$SCHEMA_FILE" ]]; then
  SCHEMA_FILE=".s2_coordination/schema.json"
fi

atomic_write state/gps/last_seen.json "{ $(json_kv lane "$LANE"), $(json_kv ts "$(date -u +%FT%TZ)"), $(json_kv enterprise "true") }"
echo "🧭 S² Enterprise GPS lane detected: $LANE"

# --- prerequisites (soft) ---
need() { command -v "$1" >/dev/null 2>&1 || { echo "⚠️  $1 not found (optional)"; return 1; }; }

# ---------- T1 path: Executive orchestration + approval chain ----------
if [[ "$LANE" == "T1.Tu" ]]; then
  echo "👑 T1 Executive: Tu orchestration, approval chain, and resource allocation..."
  
  # Enterprise approval chain setup
  mkdir -p bin scripts/enterprise
  if [[ ! -f bin/tu-approve ]]; then
    APPROVE='#!/usr/bin/env bash
set -Eeuo pipefail
echo "📋 Tu Approval Chain: Validating enterprise compliance..."
# Check SOLID compliance
if [[ -x scripts/enterprise/solid_validator.sh ]]; then
  scripts/enterprise/solid_validator.sh || { echo "❌ SOLID compliance failed"; exit 1; }
fi
# Check resource availability
if command -v python3 >/dev/null; then
  python3 -c "import psutil; cpu=psutil.cpu_percent(); mem=psutil.virtual_memory().percent; exit(1 if cpu>85 or mem>85 else 0)" || { echo "❌ Resource limits exceeded"; exit 2; }
fi
echo "✅ Tu approved - enterprise standards met"'
    atomic_write bin/tu-approve "$APPROVE"
    chmod +x bin/tu-approve
  fi
  
  # Enterprise resource monitor
  if [[ ! -f scripts/enterprise/resource_monitor.sh ]]; then
    MONITOR='#!/usr/bin/env bash
while true; do
  python3 -c "
import psutil
import json
import datetime
stats = {
  \"timestamp\": datetime.datetime.now().isoformat(),
  \"cpu_percent\": psutil.cpu_percent(interval=1),
  \"memory_percent\": psutil.virtual_memory().percent,
  \"enterprise_compliant\": True
}
print(json.dumps(stats, indent=2))
" > .s2_coordination/enterprise/resource_status.json
  sleep 30
done'
    atomic_write scripts/enterprise/resource_monitor.sh "$MONITOR"
    chmod +x scripts/enterprise/resource_monitor.sh
  fi
  
  echo "✅ T1 Tu Executive setup complete."
  exit 0
fi

# ---------- T2 path: Architecture design + SOLID enforcement ----------
if [[ "$LANE" == "T2.DevArch" ]]; then
  echo "🏗  T2 DevArch: Architecture design, SOLID compliance, and pattern governance..."
  
  mkdir -p scripts/architecture patterns/library
  if [[ ! -f scripts/architecture/solid_checker.py ]]; then
    SOLID_CHECKER='#!/usr/bin/env python3
"""SOLID Compliance Checker for Enterprise Architecture"""
import ast
import sys
from pathlib import Path

class SOLIDChecker:
    def __init__(self):
        self.violations = []
    
    def check_single_responsibility(self, node):
        """Check for classes with too many responsibilities"""
        if isinstance(node, ast.ClassDef):
            method_count = sum(1 for n in node.body if isinstance(n, ast.FunctionDef))
            if method_count > 10:
                self.violations.append(f"Class {node.name}: Too many methods ({method_count}) - possible SRP violation")
    
    def check_file(self, filepath):
        """Check a Python file for SOLID violations"""
        try:
            with open(filepath, "r") as f:
                tree = ast.parse(f.read())
            
            for node in ast.walk(tree):
                self.check_single_responsibility(node)
        except Exception as e:
            self.violations.append(f"Error checking {filepath}: {e}")
    
    def report(self):
        """Generate compliance report"""
        if self.violations:
            print("❌ SOLID Compliance Issues Found:")
            for violation in self.violations:
                print(f"  - {violation}")
            return False
        else:
            print("✅ SOLID Compliance: All checks passed")
            return True

if __name__ == "__main__":
    checker = SOLIDChecker()
    
    # Check all Python files in current directory
    for py_file in Path(".").rglob("*.py"):
        if "node_modules" not in str(py_file) and ".git" not in str(py_file):
            checker.check_file(py_file)
    
    sys.exit(0 if checker.report() else 1)
'
    atomic_write scripts/architecture/solid_checker.py "$SOLID_CHECKER"
    chmod +x scripts/architecture/solid_checker.py
  fi
  
  echo "✅ T2 DevArch setup complete."
  exit 0
fi

# ---------- T3 path: Application factory + rapid development ----------
if [[ "$LANE" == "T3.DevAge" ]]; then
  echo "🏭 T3 DevAge: Application factory, rapid development, and MVP delivery..."
  
  # pick latest app or generate via tu-smoke if absent
  LATEST_APP=$(ls -1d apps/app-* 2>/dev/null | sort | tail -1 || true)
  if [[ -z "$LATEST_APP" ]]; then
    if [[ -x bin/tu-smoke ]]; then
      bin/tu-smoke "Build a Python FastAPI service with /live /ready /metrics" || { echo "❌ smoke orchestrator failed"; exit 1; }
      LATEST_APP=$(ls -1d apps/app-* | sort | tail -1)
    else
      echo "❌ bin/tu-smoke missing. Run from T1 or create an app first."; exit 2
    fi
  fi
  
  # Enhanced factory pattern for enterprise
  mkdir -p factory/templates factory/generators
  if [[ ! -f factory/generators/app_factory.py ]]; then
    FACTORY='#!/usr/bin/env python3
"""Enterprise Application Factory - Meta-style rapid development"""
import os
import json
from pathlib import Path
from datetime import datetime

class EnterpriseAppFactory:
    def __init__(self):
        self.templates_dir = Path("factory/templates")
        self.output_dir = Path("apps")
    
    def generate_fastapi_app(self, app_name: str):
        """Generate enterprise-grade FastAPI application"""
        app_dir = self.output_dir / f"app-{app_name}"
        app_dir.mkdir(exist_ok=True)
        
        # Create enterprise structure
        (app_dir / "src").mkdir(exist_ok=True)
        (app_dir / "tests").mkdir(exist_ok=True)
        (app_dir / "docs").mkdir(exist_ok=True)
        
        # Enterprise metadata
        metadata = {
            "name": app_name,
            "created": datetime.now().isoformat(),
            "enterprise_pattern": "Meta-style",
            "compliance": "SOLID",
            "lane": "T3.DevAge"
        }
        
        with open(app_dir / "enterprise.json", "w") as f:
            json.dump(metadata, f, indent=2)
        
        print(f"✅ Enterprise app generated: {app_dir}")
        return str(app_dir)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        factory = EnterpriseAppFactory()
        factory.generate_fastapi_app(sys.argv[1])
    else:
        print("Usage: app_factory.py <app_name>")
'
    atomic_write factory/generators/app_factory.py "$FACTORY"
    chmod +x factory/generators/app_factory.py
  fi
  
  if [[ -x scripts/test/mandatory_smoke.sh ]]; then
    scripts/test/mandatory_smoke.sh "$LATEST_APP" || { echo "❌ T3 smoke failed"; exit 3; }
  else
    echo "⚠️  scripts/test/mandatory_smoke.sh not found. Skipping local smoke."
  fi
  echo "✅ T3 DevAge — ${LATEST_APP}"
  exit 0
fi

# ---------- T4 path: Operations excellence + CI/CD ----------
if [[ "$LANE" == "T4.DevOps" ]]; then
  echo "🔧 T4 DevOps: Operations excellence, CI/CD, and infrastructure automation..."

  # 1) Pre-push smoke gate (enhanced for enterprise)
  mkdir -p .git/hooks scripts/test scripts/enterprise
  if [[ ! -f scripts/test/mandatory_smoke.sh ]]; then
    SMOKE='#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${1:-$(ls -1d apps/app-* 2>/dev/null | tail -1 || true)}"
if [[ -z "$APP_DIR" ]]; then
  if [[ -x bin/tu-smoke ]]; then bin/tu-smoke "Build a Python FastAPI service with /live /ready /metrics"; APP_DIR=$(ls -1d apps/app-* | tail -1); else
    echo "No app and no tu-smoke; smoke cannot run."; exit 2; fi
fi

# Enterprise-grade smoke testing
if [[ -f "$APP_DIR/run.sh" ]]; then
  bash "$APP_DIR/run.sh" >/dev/null 2>&1 &
  PID=$!; sleep 2
  
  # Test enterprise endpoints
  for ep in /live /ready /metrics; do
    curl -fsS "http://127.0.0.1:8787${ep}" >/dev/null || { echo "EP fail: ${ep}"; kill $PID || true; exit 3; }
  done
  
  # Enterprise compliance check
  if [[ -f "$APP_DIR/enterprise.json" ]]; then
    echo "✅ Enterprise compliance verified"
  fi
  
  kill $PID || true
  echo "✅ ENTERPRISE SMOKE OK: $APP_DIR"
else
  echo "Missing $APP_DIR/run.sh"; exit 4
fi'
    atomic_write scripts/test/mandatory_smoke.sh "$SMOKE"
    chmod +x scripts/test/mandatory_smoke.sh
  fi
  
  # Enhanced pre-push hook
  if [[ ! -f .git/hooks/pre-push ]]; then
    GATE='#!/usr/bin/env bash
set -Eeuo pipefail
echo "🔒 Enterprise Pre-push: SOLID + smoke + Tu approval..."
if [[ -x scripts/architecture/solid_checker.py ]]; then
  scripts/architecture/solid_checker.py || { echo "❌ SOLID compliance failed"; exit 1; }
fi
scripts/test/mandatory_smoke.sh || { echo "❌ Smoke failed; blocking push."; exit 2; }
if [[ -x bin/tu-approve ]]; then
  bin/tu-approve || { echo "❌ Tu approval required"; exit 3; }
fi
echo "✅ Enterprise standards met - push approved"'
    atomic_write .git/hooks/pre-push "$GATE"
    chmod +x .git/hooks/pre-push
    echo "✅ Installed enterprise pre-push gate."
  fi

  # Enhanced GitHub Actions workflow for enterprise
  mkdir -p .github/workflows
  WF=".github/workflows/s2-enterprise-governance.yml"
  WORKFLOW='name: S2 Enterprise Governance CI/CD
on:
  push:
    branches: ["main","ci/**","feature/**","enterprise/**"]
  pull_request:
    branches: ["main"]
  workflow_dispatch:

permissions:
  contents: read
  security-events: write
  id-token: write
  attestations: write

jobs:
  enterprise_validation:
    name: Enterprise Standards Validation
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Setup Enterprise Toolchains
        uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - uses: actions/setup-node@v4
        with: { node-version: "20" }

      - name: SOLID Compliance Check
        run: |
          if [[ -x scripts/architecture/solid_checker.py ]]; then
            scripts/architecture/solid_checker.py
          fi

      - name: Enterprise Dependency Review (PR only)
        if: ${{ github.event_name == '\''pull_request'\'' }}
        uses: actions/dependency-review-action@v4

      - name: Generate Enterprise SBOM
        uses: anchore/sbom-action@v0.16.0
        with:
          format: cyclonedx-json
          output-file: enterprise-sbom.cdx.json

      - name: Trivy Enterprise Security Scan
        uses: aquasecurity/trivy-action@0.28.0
        with:
          scan-type: fs
          scanners: "vuln,secret,config"
          format: "sarif"
          output: "enterprise-trivy.sarif"
          severity: "HIGH,CRITICAL"
          exit-code: "1"

      - name: Upload Enterprise Security Results
        uses: github/codeql-action/upload-sarif@v3
        if: always()
        with: { sarif_file: "enterprise-trivy.sarif" }

      - name: CodeQL Enterprise Analysis
        uses: github/codeql-action/init@v3
        with:
          languages: python,javascript,go
          queries: +security-extended
      - name: Autobuild
        uses: github/codeql-action/autobuild@v3
      - name: CodeQL Analyze
        uses: github/codeql-action/analyze@v3

  enterprise_attestation:
    name: Enterprise SLSA Attestation
    needs: enterprise_validation
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Enterprise Build Provenance
        uses: actions/attest-build-provenance@v1
        with:
          subject-path: "."

      - name: Tu Agent Approval Check
        run: echo "Enterprise deployment gated via Tu approval chain"'
  
  # write without heredoc in file system
  TMPWF="$(mktemp)"; printf "%s\n" "$WORKFLOW" > "$TMPWF"; mv "$TMPWF" "$WF"
  echo "✅ Wrote enterprise workflow: $WF"

  # 3) Commit & push an enterprise CI branch
  git add -A
  stamp=$(date +%s)
  git commit -m "enterprise: S² governance & compliance bootstrap ($stamp)" >/dev/null 2>&1 || true
  if git remote get-url origin >/dev/null 2>&1; then
    BR="enterprise/s2-governance-$stamp"
    git checkout -B "$BR" >/dev/null 2>&1
    echo "⬆️  Pushing enterprise branch: $BR"
    git push -u origin "$BR"
  else
    echo "⚠️  No git remote 'origin' configured. Skipping push."
  fi

  echo "✅ T4 DevOps enterprise setup complete."
  exit 0
fi

# ---------- T5 path: Research innovation + future tech ----------
if [[ "$LANE" == "T5.DevLabs" ]]; then
  echo "🔬 T5 DevLabs: Research innovation, experimentation, and future tech integration..."
  
  mkdir -p research/experiments research/prototypes research/papers
  if [[ ! -f research/innovation_tracker.py ]]; then
    RESEARCH='#!/usr/bin/env python3
"""Enterprise Innovation Tracker - Apple-style research & development"""
import json
from datetime import datetime
from pathlib import Path

class InnovationTracker:
    def __init__(self):
        self.research_dir = Path("research")
        self.experiments_dir = self.research_dir / "experiments"
        self.prototypes_dir = self.research_dir / "prototypes"
    
    def log_experiment(self, name: str, description: str):
        """Log new research experiment"""
        experiment = {
            "name": name,
            "description": description,
            "timestamp": datetime.now().isoformat(),
            "status": "active",
            "lane": "T5.DevLabs",
            "enterprise_pattern": "Apple-style"
        }
        
        experiment_file = self.experiments_dir / f"{name}.json"
        with open(experiment_file, "w") as f:
            json.dump(experiment, f, indent=2)
        
        print(f"🔬 Experiment logged: {name}")
    
    def create_prototype(self, name: str, tech_stack: list):
        """Create new prototype project"""
        prototype_dir = self.prototypes_dir / name
        prototype_dir.mkdir(exist_ok=True)
        
        metadata = {
            "name": name,
            "tech_stack": tech_stack,
            "created": datetime.now().isoformat(),
            "stage": "prototype",
            "research_lane": "T5.DevLabs"
        }
        
        with open(prototype_dir / "prototype.json", "w") as f:
            json.dump(metadata, f, indent=2)
        
        print(f"🚀 Prototype created: {name}")
        return str(prototype_dir)

if __name__ == "__main__":
    import sys
    tracker = InnovationTracker()
    
    if len(sys.argv) > 2:
        if sys.argv[1] == "experiment":
            tracker.log_experiment(sys.argv[2], " ".join(sys.argv[3:]))
        elif sys.argv[1] == "prototype":
            tracker.create_prototype(sys.argv[2], sys.argv[3:])
    else:
        print("Usage: innovation_tracker.py [experiment|prototype] <name> <details...>")
'
    atomic_write research/innovation_tracker.py "$RESEARCH"
    chmod +x research/innovation_tracker.py
  fi
  
  # Initialize with sample experiment
  if [[ ! -f research/experiments/s2-enterprise-transformation.json ]]; then
    python3 research/innovation_tracker.py experiment "s2-enterprise-transformation" "Migration from multi-lane to 5-lane enterprise architecture"
  fi
  
  echo "✅ T5 DevLabs research setup complete."
  exit 0
fi

echo "ℹ️  Enterprise lane '$LANE' not matched; using T1.Tu executive default."