#!/usr/bin/env python3
"""
Heuristic hallucination scorer for CLI pipelines.
- If provider returns per-token logprobs in the JSON, compute avg NLL.
- Else apply light heuristics (contradiction patterns, "as an AI model" filler, overconfident claims).
- Optionally fetch provided sources (URLs) and check minimal overlap.
Outputs JSON: {score: float, hallucination: bool, reasons: [..]}
"""
import os, sys, json, math
try:
  import requests
except Exception:
  requests = None

THRESHOLD = float(os.getenv("HALLU_THRESHOLD", "3.0"))  # avg NLL threshold

def avg_neg_logprob(tokens):
  # tokens = [{"logprob": -0.1}, ...]
  vals = [ -t["logprob"] if t.get("logprob") is not None else 0.0 for t in tokens ]
  if not vals: return None
  return sum(vals)/len(vals)

def fetch_text(url, timeout=5):
  if not requests: return ""
  try:
    r = requests.get(url, timeout=timeout)
    if r.ok: return r.text[:100_000]
  except Exception:
    return ""
  return ""

def overlap(a, b):
  a=set(w.lower() for w in a.split())
  b=set(w.lower() for w in b.split())
  if not a or not b: return 0.0
  return len(a & b)/max(1,len(a|b))

def score_record(rec):
  prompt = rec.get("prompt","")
  response = rec.get("response","")
  tokens  = rec.get("tokens") or []   # optional [{logprob: -2.3}, ...]
  sources = rec.get("sources") or []  # optional list of URLs

  reasons = []
  score = None
  if tokens:
    nll = avg_neg_logprob(tokens)
    if nll is not None:
      score = nll
      if score > THRESHOLD: reasons.append(f"avg_nll>{THRESHOLD}")

  # Lightweight heuristics
  bad_patterns = [
    "as an ai language model", 
    "cannot access the internet but", 
    "definitely 100% certain",
    "production ready", 
    "fully implemented",
    "88/88 tests passed",
    "all agents deployed"
  ]
  if any(p in response.lower() for p in bad_patterns):
    reasons.append("filler/overconfident_pattern")

  # Optional grounding check
  if sources:
    hits = 0
    for u in sources[:3]:
      txt = fetch_text(u)
      if overlap(response[:2000], txt[:20000]) > 0.03:
        hits += 1
    if hits == 0:
      reasons.append("no_grounding_overlap")

  hallucination = bool(reasons) or (score is not None and score > THRESHOLD)
  return {"score": score if score is not None else -1.0,
          "hallucination": hallucination, "reasons": reasons,
          "prompt": prompt, "response": response}

def main():
  for line in sys.stdin:
    line=line.strip()
    if not line: continue
    try:
      rec=json.loads(line)
      print(json.dumps(score_record(rec)))
    except Exception as e:
      print(json.dumps({"error": str(e)}))

if __name__=="__main__": 
  main()