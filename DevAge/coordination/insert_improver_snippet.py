#!/usr/bin/env python3
"""
coordination/insert_improver_snippet.py

Safely insert AGENT_META integration snippet into aican/agents/autonomous_code_improver.py.

Usage:
  python3 coordination/insert_improver_snippet.py

This script:
- Backs up the original file to .bak
- Searches for common insertion points (patterns)
- Inserts the snippet from coordination/AGENT_META_INTEGRATION_SNIPPET.txt after the first match
- Prints the diff and exit status 0 if inserted, 1 if not matched
"""
import difflib
import os
import shutil
import sys

REPO_ROOT = os.getcwd()
TARGET = os.path.join(REPO_ROOT, "aican", "agents", "autonomous_code_improver.py")
BACKUP = TARGET + ".bak"
SNIPPET_PATH = os.path.join(REPO_ROOT, "coordination", "AGENT_META_INTEGRATION_SNIPPET.txt")

if not os.path.exists(TARGET):
    print(f"ERROR: target file not found: {TARGET}")
    sys.exit(2)
if not os.path.exists(SNIPPET_PATH):
    print(f"ERROR: snippet file not found: {SNIPPET_PATH}")
    sys.exit(2)

with open(TARGET, "r", encoding="utf-8") as f:
    orig = f.read().splitlines()

with open(SNIPPET_PATH, "r", encoding="utf-8") as f:
    snippet_lines = f.read().splitlines()

# Candidate patterns to look for (ordered)
patterns = [
    "gh_client.create_pull",  # generic GH client name
    "gh.pr.create",  # gh cli wrapper
    "octokit.pulls.create",  # octokit
    "self.create_pr(",  # custom wrapper
    "create_pr(",  # function
    "create_pull(",  # alt
    "pulls.create(",  # octokit shorthand
    "open_pr(",  # custom helper
    "relay_push.sh",  # after call site if they use relay shell
]


def find_insertion_index(lines):
    for i, line in enumerate(lines):
        for p in patterns:
            if p in line:
                # Insert before or after? We'll insert ABOVE the PR creation call to ensure directive exists
                return i
    return None


idx = find_insertion_index(orig)
if idx is None:
    # Try fallback: look for "def run(" or "def execute(" as a coarse insertion point
    for i, line in enumerate(orig):
        if (
            line.strip().startswith("def run(")
            or line.strip().startswith("def execute(")
            or line.strip().startswith("def main(")
        ):
            idx = i + 1
            break

if idx is None:
    print(
        "No suitable insertion point found. Please open the file and insert the snippet manually."
    )
    sys.exit(1)

# Backup original
shutil.copyfile(TARGET, BACKUP)
print(f"Backup created: {BACKUP}")

# Compose new content
new_lines = (
    orig[:idx]
    + [
        "",
        "# >>> AGENT_META integration snippet inserted by coordination/insert_improver_snippet.py >>>",
    ]
    + snippet_lines
    + ["# <<< end snippet >>>", ""]
    + orig[idx:]
)

# Write new file
with open(TARGET, "w", encoding="utf-8") as f:
    f.write("\n".join(new_lines))

# Print diff
diff = difflib.unified_diff(
    orig, new_lines, fromfile=TARGET, tofile=TARGET + ".modified", lineterm=""
)
print("\n".join(diff))

print(
    "\nInsertion complete. Please review the modified file, run tests, then `git add` and commit the change."
)
sys.exit(0)
