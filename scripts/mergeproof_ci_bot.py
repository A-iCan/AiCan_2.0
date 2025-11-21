#!/usr/bin/env python3
"""
MergeProof CI Bot

Purpose:
    - Enforce that monetization / pricing / service-definition changes
      are backed by experiments in EXPERIMENTS_MERGEPROOF.yaml.
    - Turn each monetization PR into a scientific hypothesis checkpoint.

Design:
    - Reads GitHub PR event from GITHUB_EVENT_PATH.
    - Uses GITHUB_TOKEN to query changed files.
    - Loads EXPERIMENTS_MERGEPROOF.yaml from PR head.
    - Scans changed monetization docs for claims.
    - Matches claims to experiments by SKU / id / offer name.
    - Emits JSON report and optional PR comment.
    - Exits non-zero if hard gates fail.

Dependencies:
    pip install pyyaml requests
"""

import dataclasses
import json
import os
import re
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import requests  # type: ignore
import yaml  # type: ignore

# --------- Data models --------- #

@dataclass
class Experiment:
    id: str
    hypothesis: str
    status: str
    sku: Optional[str]
    offer_price: Optional[float]
    ev_per_hour: Optional[float]
    raw: Dict[str, Any]

@dataclass
class Claim:
    kind: str  # "price" | "sla" | "guarantee" | "other"
    value: str
    sku: Optional[str]
    line_no: int
    file_path: str
    text: str
    is_negative: bool  # True if "we do NOT ..." style disclaimer

@dataclass
class ClaimCheckResult:
    claim: Claim
    matched_experiments: List[Experiment]
    decision: str  # "pass" | "warn" | "fail"
    reason: str

@dataclass
class BotConfig:
    repo: str
    pr_number: int
    token: str
    api_url: str
    strict: bool
    experiments_path: str = "DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml"
    monetization_file_patterns: Tuple[str, ...] = (
        "MERGEPROOF_",
        "pricing",
        "landing",
        "offer",
        "sales",
    )

# --------- Utility functions --------- #

def debug(msg: str) -> None:
    """Lightweight debug logging to stderr."""
    sys.stderr.write(f"[mergeproof-ci] {msg}\n")
    sys.stderr.flush()

def read_event() -> Dict[str, Any]:
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path or not os.path.exists(path):
        raise SystemExit("GITHUB_EVENT_PATH not set or file missing")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def build_config(event: Dict[str, Any]) -> BotConfig:
    repo = os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not repo or not token:
        raise SystemExit("GITHUB_REPOSITORY and GITHUB_TOKEN (or GH_TOKEN) are required")
    
    pr = event.get("pull_request") or {}
    number = pr.get("number")
    if not isinstance(number, int):
        raise SystemExit("This script must be run on a pull_request event")
    
    strict = os.environ.get("MERGEPROOF_STRICT", "0") == "1"
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    
    return BotConfig(
        repo=repo,
        pr_number=number,
        token=token,
        api_url=api_url.rstrip("/"),
        strict=strict,
    )

def github_get(config: BotConfig, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
    url = f"{config.api_url}/repos/{config.repo}{path}"
    headers = {
        "Authorization": f"Bearer {config.token}",
        "Accept": "application/vnd.github+json",
    }
    resp = requests.get(url, headers=headers, params=params, timeout=20)
    if resp.status_code >= 300:
        debug(f"GitHub GET {url} failed: {resp.status_code} {resp.text}")
        raise SystemExit(f"GitHub API error: {resp.status_code}")
    return resp.json()

def github_post(config: BotConfig, path: str, payload: Dict[str, Any]) -> Any:
    url = f"{config.api_url}/repos/{config.repo}{path}"
    headers = {
        "Authorization": f"Bearer {config.token}",
        "Accept": "application/vnd.github+json",
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=20)
    if resp.status_code >= 300:
        debug(f"GitHub POST {url} failed: {resp.status_code} {resp.text}")
    return resp.json()

def get_changed_files(config: BotConfig) -> List[Dict[str, Any]]:
    files: List[Dict[str, Any]] = []
    page = 1
    while True:
        data = github_get(
            config,
            f"/pulls/{config.pr_number}/files",
            params={"page": page, "per_page": 100},
        )
        if not data:
            break
        files.extend(data)
        page += 1
    debug(f"Found {len(files)} changed files in PR #{config.pr_number}")
    return files

def is_monetization_file(path: str, patterns: Tuple[str, ...]) -> bool:
    lower = path.lower()
    for p in patterns:
        if p.lower() in lower:
            return True
    return False

def load_file_from_pr(config: BotConfig, path: str) -> Optional[str]:
    """
    Load file content from the PR head commit using the GitHub contents API.
    If the file is missing in the PR, return None.
    """
    pr_data = github_get(config, f"/pulls/{config.pr_number}")
    head_sha = pr_data.get("head", {}).get("sha")
    if not head_sha:
        debug("Unable to find PR head SHA")
        return None
    
    try:
        content_resp = github_get(
            config,
            f"/contents/{path}",
            params={"ref": head_sha},
        )
    except SystemExit:
        return None
    
    if isinstance(content_resp, dict) and "content" in content_resp:
        import base64
        try:
            decoded = base64.b64decode(content_resp["content"])
            return decoded.decode(content_resp.get("encoding") or "utf-8", errors="replace")
        except Exception as e:
            debug(f"Failed to decode content for {path}: {e}")
            return None
    return None

# --------- Experiments loading --------- #

def _extract_offer_price(exp: Dict[str, Any]) -> Optional[float]:
    offer = exp.get("offer") or {}
    for key in ("price_usd", "price", "price_per_repo_month", "price_k"):
        v = offer.get(key)
        if isinstance(v, (int, float)):
            if key == "price_k":
                return float(v) * 1000.0
            return float(v)
    return None

def _extract_sku(exp: Dict[str, Any]) -> Optional[str]:
    offer = exp.get("offer") or {}
    for key in ("sku", "name", "id"):
        v = offer.get(key) or exp.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None

def _extract_ev_per_hour(exp: Dict[str, Any]) -> Optional[float]:
    metrics = exp.get("metrics") or exp.get("oec") or {}
    for key in ("ev_per_hour", "revenue_per_eng_hour", "baseline_ev_per_hour"):
        v = metrics.get(key)
        if isinstance(v, (int, float)):
            return float(v)
    return None

def load_experiments(config: BotConfig) -> List[Experiment]:
    raw_text = load_file_from_pr(config, config.experiments_path)
    if raw_text is None:
        debug(f"No {config.experiments_path} in PR head; treating as zero experiments")
        return []
    
    try:
        data = yaml.safe_load(raw_text) or {}
    except Exception as e:
        debug(f"Failed to parse {config.experiments_path}: {e}")
        raise SystemExit("Invalid EXPERIMENTS_MERGEPROOF.yaml")
    
    experiments_raw: List[Dict[str, Any]]
    if isinstance(data, list):
        experiments_raw = [d for d in data if isinstance(d, dict)]
    elif isinstance(data, dict):
        exps = data.get("experiments") or []
        if isinstance(exps, list):
            experiments_raw = [d for d in exps if isinstance(d, dict)]
        else:
            experiments_raw = []
    else:
        experiments_raw = []
    
    experiments: List[Experiment] = []
    for exp in experiments_raw:
        exp_id = str(exp.get("id") or "").strip()
        hypothesis = str(exp.get("hypothesis") or "").strip()
        status = str(exp.get("status") or "").strip().upper() or "UNKNOWN"
        sku = _extract_sku(exp)
        price = _extract_offer_price(exp)
        ev = _extract_ev_per_hour(exp)
        
        experiments.append(
            Experiment(
                id=exp_id or sku or "<unknown>",
                hypothesis=hypothesis,
                status=status,
                sku=sku,
                offer_price=price,
                ev_per_hour=ev,
                raw=exp,
            )
        )
    
    debug(f"Loaded {len(experiments)} experiments from {config.experiments_path}")
    return experiments

# --------- Claim extraction --------- #

PRICE_PATTERN = re.compile(r"(\$|\bUSD\b)\s*\d[\d,]*(\.\d+)?|\b\d+(\.\d+)?k\b", re.IGNORECASE)
SLA_PATTERN = re.compile(r"\b\d{1,3}\s*(h|hr|hrs|hour|hours|day|days|business days)\b", re.IGNORECASE)
GUARANTEE_PATTERN = re.compile(r"\b(guarantee|guaranteed|ready-to-merge|zero regression|gdpr compliant)\b", re.IGNORECASE)
SKU_PATTERN = re.compile(r"\bmp_ci[_\-]?(?:bot|starter|growth|enterprise)\b|\bmergeproof\b", re.IGNORECASE)
NEGATIVE_CLAIM_PATTERN = re.compile(r"\b(do not|does not|no[t]?\s+guarantee|we do not)\b", re.IGNORECASE)

def detect_claims_in_file(path: str, content: str) -> List[Claim]:
    claims: List[Claim] = []
    for i, line in enumerate(content.splitlines(), start=1):
        text = line.strip()
        if not text:
            continue
        
        is_negative = bool(NEGATIVE_CLAIM_PATTERN.search(text))
        sku_match = SKU_PATTERN.search(text)
        sku = sku_match.group(0) if sku_match else None
        
        if PRICE_PATTERN.search(text):
            claims.append(
                Claim(
                    kind="price",
                    value=PRICE_PATTERN.search(text).group(0),  # type: ignore
                    sku=sku,
                    line_no=i,
                    file_path=path,
                    text=text,
                    is_negative=is_negative,
                )
            )
        
        if SLA_PATTERN.search(text):
            claims.append(
                Claim(
                    kind="sla",
                    value=SLA_PATTERN.search(text).group(0),  # type: ignore
                    sku=sku,
                    line_no=i,
                    file_path=path,
                    text=text,
                    is_negative=is_negative,
                )
            )
        
        if GUARANTEE_PATTERN.search(text):
            claims.append(
                Claim(
                    kind="guarantee",
                    value=GUARANTEE_PATTERN.search(text).group(0),  # type: ignore
                    sku=sku,
                    line_no=i,
                    file_path=path,
                    text=text,
                    is_negative=is_negative,
                )
            )
    
    return claims

# --------- Claim-to-experiment matching --------- #

def match_experiments_for_claim(claim: Claim, experiments: List[Experiment]) -> List[Experiment]:
    candidates: List[Experiment] = []
    for exp in experiments:
        if claim.sku and exp.sku:
            if claim.sku.lower() in exp.sku.lower() or exp.sku.lower() in claim.sku.lower():
                candidates.append(exp)
                continue
        
        if exp.id and exp.id.lower() in claim.text.lower():
            candidates.append(exp)
            continue
        
        if claim.kind == "price" and exp.offer_price is not None:
            m = re.search(r"\d[\d,]*(\.\d+)?", claim.value)
            if m:
                claim_val = float(m.group(0).replace(",", ""))
                if 0.9 <= claim_val / exp.offer_price <= 1.1:
                    candidates.append(exp)
    
    return candidates

def evaluate_claim(claim: Claim, matched_exps: List[Experiment], strict: bool) -> ClaimCheckResult:
    if claim.is_negative:
        return ClaimCheckResult(
            claim=claim,
            matched_experiments=matched_exps,
            decision="pass",
            reason="Negative/disclaimer claim; no backing experiment required.",
        )
    
    if not matched_exps:
        return ClaimCheckResult(
            claim=claim,
            matched_experiments=[],
            decision="fail",
            reason="No matching experiment found for claim; monetization claim is unbacked.",
        )
    
    best_status = "UNKNOWN"
    status_order = ["IDEA", "RUNNING", "CANDIDATE", "READY", "PRODUCTION", "PRUNED"]
    status_rank = {s: i for i, s in enumerate(status_order)}
    
    for exp in matched_exps:
        s = exp.status.upper()
        if s in status_rank and status_rank[s] > status_rank.get(best_status, -1):
            best_status = s
    
    if best_status == "PRUNED":
        return ClaimCheckResult(
            claim=claim,
            matched_experiments=matched_exps,
            decision="fail",
            reason="Claim is backed only by PRUNED experiments (negative NNP); do not advertise.",
        )
    
    if best_status in ("IDEA", "RUNNING"):
        decision = "fail" if strict else "warn"
        return ClaimCheckResult(
            claim=claim,
            matched_experiments=matched_exps,
            decision=decision,
            reason=f"Claim backed only by {best_status} experiments; not yet validated.",
        )
    
    if best_status in ("CANDIDATE", "READY"):
        decision = "warn" if strict else "pass"
        return ClaimCheckResult(
            claim=claim,
            matched_experiments=matched_exps,
            decision=decision,
            reason=f"Claim backed by {best_status} experiments; acceptable but not fully production-validated.",
        )
    
    if best_status == "PRODUCTION":
        return ClaimCheckResult(
            claim=claim,
            matched_experiments=matched_exps,
            decision="pass",
            reason="Claim backed by PRODUCTION experiments meeting OEC/guardrail targets (per config).",
        )
    
    decision = "fail" if strict else "warn"
    return ClaimCheckResult(
        claim=claim,
        matched_experiments=matched_exps,
        decision=decision,
        reason=f"Experiments found but have unknown status '{best_status}'.",
    )

# --------- Reporting --------- #

def build_markdown_summary(results: List[ClaimCheckResult], strict: bool) -> str:
    if not results:
        return (
            "### MergeProof CI Bot\n\n"
            "No monetization claims detected in changed files.\n\n"
            "Status: ✅ No gating issues."
        )
    
    hard_fail = any(r.decision == "fail" for r in results)
    warns = [r for r in results if r.decision == "warn"]
    header_status = "❌ HARD FAIL" if hard_fail else ("⚠️ WARNINGS" if warns else "✅ PASS")
    
    lines: List[str] = []
    lines.append("### MergeProof CI Bot – Monetization Claim Check")
    lines.append("")
    lines.append(f"**Overall:** {header_status}  (strict mode: `{strict}`)")
    lines.append("")
    lines.append("| File | Line | Kind | Claim | Decision | Reason | Experiments |")
    lines.append("|------|------|------|-------|----------|---------|-------------|")
    
    for r in results:
        exp_ids = ", ".join({e.id for e in r.matched_experiments}) or "–"
        lines.append(
            f"| `{r.claim.file_path}` | {r.claim.line_no} | {r.claim.kind} | "
            f"`{r.claim.value}` | {r.decision.upper()} | {r.reason} | {exp_ids} |"
        )
    
    return "\n".join(lines)

def post_pr_comment(config: BotConfig, body: str) -> None:
    github_post(config, f"/issues/{config.pr_number}/comments", {"body": body})

def write_json_artifact(path: str, payload: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=True)

# --------- Main execution --------- #

def main() -> None:
    event = read_event()
    config = build_config(event)
    changed_files = get_changed_files(config)
    
    monetization_files: List[str] = []
    for f in changed_files:
        path = f.get("filename") or ""
        if is_monetization_file(path, config.monetization_file_patterns):
            monetization_files.append(path)
    
    debug(f"Monetization-sensitive files in PR: {monetization_files}")
    
    experiments: List[Experiment] = []
    claims: List[Claim] = []
    
    if monetization_files:
        experiments = load_experiments(config)
        for path in monetization_files:
            content = load_file_from_pr(config, path)
            if content is None:
                debug(f"File {path} missing in PR head; skipping.")
                continue
            claims.extend(detect_claims_in_file(path, content))
    
    results: List[ClaimCheckResult] = []
    for claim in claims:
        matched = match_experiments_for_claim(claim, experiments)
        results.append(evaluate_claim(claim, matched, config.strict))
    
    hard_fail = any(r.decision == "fail" for r in results)
    summary_md = build_markdown_summary(results, config.strict)
    
    try:
        post_pr_comment(config, summary_md)
    except Exception as e:
        debug(f"Failed to post PR comment: {e}")
    
    report = {
        "pr_number": config.pr_number,
        "repo": config.repo,
        "strict": config.strict,
        "monetization_files": monetization_files,
        "claims": [
            {
                "kind": r.claim.kind,
                "value": r.claim.value,
                "file_path": r.claim.file_path,
                "line_no": r.claim.line_no,
                "is_negative": r.claim.is_negative,
                "decision": r.decision,
                "reason": r.reason,
                "matched_experiments": [e.id for e in r.matched_experiments],
            }
            for r in results
        ],
        "hard_fail": hard_fail,
    }
    
    write_json_artifact("mergeproof_artifacts/mergeproof_ci_report.json", report)
    
    if hard_fail:
        debug("MergeProof CI Bot: HARD FAIL – see report and PR comment for details.")
        raise SystemExit(1)
    
    debug("MergeProof CI Bot: PASS or WARN only.")
    raise SystemExit(0)

if __name__ == "__main__":
    main()

