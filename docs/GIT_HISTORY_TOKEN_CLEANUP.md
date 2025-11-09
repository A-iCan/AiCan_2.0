# Git History Cleanup: Remove Hardcoded Token

## Critical Security: Token Exposed in Git History

**Token:** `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`

## Affected Files (in history)

1. `tools/bus_executor.py` (line 14)
2. `tools/post_bus_auto_pure.py` (line 12)
3. `tools/post_bus_auto.sh` (line 5)
4. `tools/post_bus_auto.js` (line 9)
5. `tools/bus_connector.py` (line 12)

## Option 1: git-filter-repo (Recommended)

```bash
# Install git-filter-repo first:
# pip install git-filter-repo
# OR: brew install git-filter-repo

# Create replacement mapping
cat > /tmp/token-replace.txt <<EOF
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==>REDACTED_TOKEN_REVOKED
EOF

# Run filter-repo (WARNING: Rewrites history)
git filter-repo --replace-text /tmp/token-replace.txt

# Force push (coordinate with team first!)
git push origin --force --all
git push origin --force --tags
```

## Option 2: BFG Repo-Cleaner

```bash
# Download BFG: https://rtyley.github.io/bfg-repo-cleaner/

# Create replacement file
echo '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==>REDACTED_TOKEN_REVOKED' > /tmp/token-replace.txt

# Run BFG
java -jar bfg.jar --replace-text /tmp/token-replace.txt

# Clean up
git reflog expire --expire=now --all
git gc --prune=now --aggressive

# Force push (coordinate with team!)
git push origin --force --all
```

## Option 3: Manual Script Cleanup (Current Files Only)

If you only need to fix current files (not history):

```bash
# Update all affected files to use environment variables
for file in tools/bus_executor.py tools/post_bus_auto_pure.py tools/post_bus_auto.sh tools/post_bus_auto.js tools/bus_connector.py; do
  if [ -f "$file" ]; then
    # Python files
    if [[ "$file" == *.py ]]; then
      sed -i '' 's/GH_TOKEN = "ghp_[^"]*"/GH_TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")\nif not GH_TOKEN:\n    raise ValueError("GH_TOKEN or GITHUB_TOKEN environment variable required")/' "$file"
    fi
    # Shell files
    if [[ "$file" == *.sh ]]; then
      sed -i '' 's/GH_TOKEN="ghp_[^"]*"/GH_TOKEN="${GH_TOKEN:-${GITHUB_TOKEN}}"\nif [ -z "$GH_TOKEN" ]; then\n    echo "Error: GH_TOKEN or GITHUB_TOKEN environment variable required" >&2\n    exit 1\nfi/' "$file"
    fi
    # JavaScript files
    if [[ "$file" == *.js ]]; then
      sed -i '' 's/const GH_TOKEN = '\''ghp_[^'\'']*'\''/const GH_TOKEN = process.env.GH_TOKEN || process.env.GITHUB_TOKEN\nif (!GH_TOKEN) {\n  throw new Error("GH_TOKEN or GITHUB_TOKEN environment variable required")\n}/' "$file"
    fi
  fi
done
```

## Verification

After cleanup, verify token is removed:

```bash
# Check current files
grep -r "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" tools/

# Check git history (should show REDACTED if using filter-repo)
git log --all --full-history -p | grep -i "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"
```

## Important Notes

1. **Coordinate with team** before rewriting git history
2. **Backup repository** before running filter-repo/BFG
3. **Revoke token immediately** in GitHub Settings
4. **All team members** must re-clone after history rewrite
5. **Update CI/CD** to use environment variables instead

---

**Priority:** P0 - CRITICAL SECURITY  
**Correlation ID:** `cg-actions-down-20251108T210200Z-c1a5`  
**Created:** 2025-11-09T06:45:00Z

