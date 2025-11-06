#!/usr/bin/env python3
"""
Gemini Hypothesis Generator with Quota Management
Generates 50 hypotheses/day using Gemini API
SOP v24.1: Subscription-First, Quota-Aware
"""
import os, json, subprocess, sys
from datetime import datetime

OUT="automation/hypotheses/queue.jsonl"

# Quota check
code = subprocess.call([sys.executable,"aican/services/quota_manager.py","gemini_hypotheses"])
if code==1: 
  print("[Quota] Gemini hypothesis limit reached. Stop.")
  sys.exit(0)

# Ask Gemini for structured JSON
prompt = """You are an Artificial Intelligence Hypothesis Generator for the AiCan 2.0 repository.

Generate 10 testable code improvement hypotheses as a JSON array.

Each object must have:
- id: unique identifier (format: "HYP-YYYYMMDD-NNN")
- title: concise description (max 80 chars)
- repo: "AiCan_2.0"
- kind: one of ["code", "refactor", "monetization", "test", "performance"]
- spec: clear implementation steps (3-5 bullet points)
- file: target file path in repository
- expected_benefit: quantified improvement (e.g., "+20% coverage", "-30ms latency")

Focus on:
1. Test coverage improvements (files with <80% coverage)
2. Type hint additions (Python 3.10+ syntax)
3. Performance optimizations (algorithmic improvements)
4. Code quality (reduce complexity, improve readability)
5. Monetization opportunities (revenue-generating features)

Output ONLY the JSON array, no markdown formatting."""

# Prefer the new google genai SDK; if not available, fall back to CLI/stub
try:
  import google.generativeai as genai
  genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
  model = genai.GenerativeModel('gemini-2.0-flash-exp')
  resp = model.generate_content(prompt)
  text = resp.text.strip()
  # Remove markdown code blocks if present
  if text.startswith("```"):
    text = text.split("```")[1]
    if text.startswith("json"):
      text = text[4:]
  text = text.strip()
  items = json.loads(text)
except Exception as e:
  print(f"[WARN] Gemini API failed: {e}")
  print("[STUB] Generating placeholder hypotheses...")
  # As a portability stub, produce 10 safe placeholder tasks
  items = [{"id":f"HYP-{datetime.utcnow():%Y%m%d}-{i:03d}","title":f"Placeholder task {i}",
            "repo":"AiCan_2.0","kind":"refactor","spec":"No-op for testing",
            "file":"README.md","expected_benefit":"Testing infrastructure"} for i in range(10)]

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT,"a") as f:
  for it in items:
    it["generated_ts"]=datetime.utcnow().isoformat()+"Z"
    f.write(json.dumps(it)+"\n")

print(f"[AHG] Wrote {len(items)} hypotheses → {OUT}")
