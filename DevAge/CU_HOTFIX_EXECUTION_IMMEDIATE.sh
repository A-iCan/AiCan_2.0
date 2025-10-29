#!/bin/bash
# CU HOTFIX EXECUTION SCRIPT
# Date: 2025-10-28T06:50:00Z
# Purpose: Apply CG's surgical fix to comment-intake workflow
# Time: ~5 minutes to create PR

set -euo pipefail

echo "════════════════════════════════════════════════════════════════"
echo "🚀 CU HOTFIX EXECUTION - COMMENT-INTAKE WORKFLOW FIX"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Step 1: Create fix branch
echo "STEP 1: Creating fix branch (cg/fix-intake-no-trigger)..."
git checkout -b cg/fix-intake-no-trigger
echo "✅ Branch created"
echo ""

# Step 2: Apply the patch
echo "STEP 2: Applying CG's hotfix patch..."
git apply <<'PATCH'
--- a/.github/workflows/comment_intake_to_outbox.yml
+++ b/.github/workflows/comment_intake_to_outbox.yml
@@ -1,31 +1,31 @@
 name: "Comment Intake → Outbox"

 on:
   issue_comment:
     types: [created]

 permissions:
   contents: write
   issues: read
   pull-requests: read
+  # (no actions:write needed because we won't trigger other workflows)

 env:
   BUS_JSON: ${{ github.event.comment.body }}
   GITHUB_RUN_ID: ${{ github.run_id }}
   GITHUB_SHA: ${{ github.sha }}

 jobs:
   extract-and-file:
     runs-on: ubuntu-latest
     steps:
       - uses: actions/checkout@v4
         with:
           fetch-depth: 0
           ref: ${{ github.event.pull_request.head.ref || github.ref }}

       - name: Extract & validate bus DIRECTIVE
         run: |
           # Parse bus fence from comment body
           DIRECTIVE=$(printf '%s' "$BUS_JSON" | sed -n '/^```bus/,/^```$/p' | sed '1d;$d')
           if [ -z "$DIRECTIVE" ]; then
             echo "No bus fence found; exiting gracefully"
             exit 0
           fi
           echo "DIRECTIVE=$DIRECTIVE" >> $GITHUB_ENV

       - name: File DIRECTIVE to inbox
         run: |
           mkdir -p DevAge/bridge/inbox
           TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
           HMAC=$(echo -n "$DIRECTIVE" | openssl dgst -sha256 -hmac "$BRIDGE_HMAC_SECRET" -hex | cut -d' ' -f2)
           SIGNED_MSG=$(printf '{"directive":%s,"hmac":"%s","signed_at":"%s"}' "$DIRECTIVE" "$HMAC" "$TIMESTAMP")
           printf '%s\n' "$SIGNED_MSG" > "DevAge/bridge/inbox/$(echo "$DIRECTIVE" | jq -r .correlation_id).json"
           git config user.name "github-actions[bot]"
           git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
           git add "DevAge/bridge/inbox/$(echo "$DIRECTIVE" | jq -r .correlation_id).json"
           git commit -m "inbox: add directive $(echo "$DIRECTIVE" | jq -r .correlation_id)" || echo "nothing to commit"
           git push

       - name: Append directive to outbox
         run: |
           mkdir -p DevAge/bus/outbox
-          printf '%s\n' "$BUS_JSON" >> DevAge/bus/outbox/bus_outbox.jsonl
+          # ensure the append actually diffs even if last line lacks newline
+          { printf '%s\n' "$BUS_JSON"; } >> DevAge/bus/outbox/bus_outbox.jsonl
           git config user.name "github-actions[bot]"
           git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
           git add DevAge/bus/outbox/bus_outbox.jsonl
-          git commit -m "comment-intake: append ${GITHUB_RUN_ID} (${GITHUB_SHA:0:7})" || echo "nothing to commit"
-          git push
+          if git diff --cached --quiet; then
+            echo "nothing to commit"
+          else
+            git commit -m "comment-intake: append ${GITHUB_RUN_ID} (${GITHUB_SHA:0:7})"
+            git push
+          fi

-      - name: Trigger publisher workflow
-        env:
-          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
-        run: |
-          gh workflow run "Bridge Outbox Publisher" --repo ${{ github.repository }}
+      # Removed manual publisher trigger; scheduled publisher will pick it up
PATCH
echo "✅ Patch applied successfully"
echo ""

# Step 3: Commit the changes
echo "STEP 3: Committing changes..."
git commit -am "fix(intake): remove manual trigger; ensure append creates a real diff"
echo "✅ Commit created"
echo ""

# Step 4: Push to origin
echo "STEP 4: Pushing to origin..."
git push -u origin cg/fix-intake-no-trigger
echo "✅ Pushed to origin/cg/fix-intake-no-trigger"
echo ""

# Step 5: Create PR
echo "STEP 5: Creating pull request..."
gh pr create \
  --title "Fix comment-intake: no manual trigger; reliable append" \
  --body "Removes actions:write trigger (perm-less), ensures append produces a diff. Publisher cron will process outbox." \
  --label automation
echo "✅ PR created!"
echo ""

echo "════════════════════════════════════════════════════════════════"
echo "✅ HOTFIX EXECUTION COMPLETE"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Next steps:"
echo "1. Wait for PR approval"
echo "2. Merge PR to main"
echo "3. Post DIRECTIVE retest comment on issue #216"
echo "4. Monitor workflow run"
echo ""
