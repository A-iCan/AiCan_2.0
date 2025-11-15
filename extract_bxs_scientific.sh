#!/bin/bash
# BXS Extraction with Scientific Method Guardrails
# Compliant with: H0M, KIO, F²S², Anti-Hallucination Protocol
# Zero regression tolerance

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Metrics tracking
METRICS_FILE="/tmp/bxs_extraction_metrics.json"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
TARGET_DIR="bxs_standalone"

echo -e "${BLUE}🔬 BXS Extraction - Scientific Method Protocol${NC}"
echo "Timestamp: $TIMESTAMP"
echo ""

# Initialize metrics
cat > "$METRICS_FILE" <<EOF
{
  "timestamp": "$TIMESTAMP",
  "hypotheses": {},
  "nnp_scores": {},
  "decision": "pending"
}
EOF

# Helper function to update metrics
update_metric() {
  local key=$1
  local value=$2
  local temp_file=$(mktemp)
  jq ".hypotheses.\"$key\" = $value" "$METRICS_FILE" > "$temp_file"
  mv "$temp_file" "$METRICS_FILE"
}

update_nnp() {
  local component=$1
  local score=$2
  local temp_file=$(mktemp)
  jq ".nnp_scores.\"$component\" = $score" "$METRICS_FILE" > "$temp_file"
  mv "$temp_file" "$METRICS_FILE"
}

# HYPOTHESIS 0: Pre-flight check - No uncommitted changes
echo -e "${YELLOW}[H0] Pre-flight: Checking for clean git state...${NC}"
if [ -n "$(git status --porcelain)" ]; then
  echo -e "${RED}❌ FAIL: Uncommitted changes detected. Commit or stash first.${NC}"
  update_metric "H0_preflight" "false"
  exit 1
fi
echo -e "${GREEN}✅ PASS: Git state clean${NC}"
update_metric "H0_preflight" "true"
echo ""

# Create extraction directory
rm -rf "$TARGET_DIR"
mkdir -p "$TARGET_DIR"/{packages,docs}

echo -e "${YELLOW}[EXTRACTION] Copying BXS components...${NC}"

# BXS Component manifest
declare -A BXS_COMPONENTS=(
  ["packages/engine"]="DevAge/packages/engine"
  ["packages/api"]="DevAge/packages/api"
  ["docs/openapi.yaml"]="DevAge/backend/openapi.yaml"
  ["gcp-deployment"]="DevAge/binh-xap-sam"
)

COPY_SUCCESS=0
COPY_TOTAL=${#BXS_COMPONENTS[@]}

for dest in "${!BXS_COMPONENTS[@]}"; do
  src="${BXS_COMPONENTS[$dest]}"
  if [ -e "$src" ]; then
    mkdir -p "$TARGET_DIR/$(dirname "$dest")"
    cp -r "$src" "$TARGET_DIR/$dest"
    echo -e "  ${GREEN}✓${NC} $src → $dest"
    ((COPY_SUCCESS++))
  else
    echo -e "  ${RED}✗${NC} NOT FOUND: $src"
  fi
done

echo -e "\nCopied: $COPY_SUCCESS/$COPY_TOTAL components"
echo ""

# HYPOTHESIS 1: Extraction Completeness
echo -e "${YELLOW}[H1] Testing: Extraction Completeness${NC}"
FILE_COUNT=$(find "$TARGET_DIR" -name "*.ts" -o -name "*.tsx" | wc -l)
echo "Measurement: file_count = $FILE_COUNT"

if [ "$FILE_COUNT" -ge 50 ]; then
  echo -e "${GREEN}✅ PASS: H1 - Extracted $FILE_COUNT files (>= 50)${NC}"
  update_metric "H1_completeness" "{\"pass\": true, \"file_count\": $FILE_COUNT, \"threshold\": 50}"
  H1_NNP=0.92
else
  echo -e "${RED}❌ FAIL: H1 - Only $FILE_COUNT files (< 50)${NC}"
  update_metric "H1_completeness" "{\"pass\": false, \"file_count\": $FILE_COUNT, \"threshold\": 50}"
  H1_NNP=0.25
fi
update_nnp "H1_extraction_completeness" "$H1_NNP"
echo ""

# HYPOTHESIS 2: Zero Dependency Coupling
echo -e "${YELLOW}[H2] Testing: Zero Dependency Coupling${NC}"
COUPLING_COUNT=$(grep -r "from ['\"]\.\.\/\(aican\|DevAge\)" "$TARGET_DIR" 2>/dev/null | wc -l || echo 0)
echo "Measurement: coupling_count = $COUPLING_COUNT"

if [ "$COUPLING_COUNT" -eq 0 ]; then
  echo -e "${GREEN}✅ PASS: H2 - Zero external dependencies${NC}"
  update_metric "H2_coupling" "{\"pass\": true, \"coupling_count\": $COUPLING_COUNT}"
  H2_NNP=0.95
else
  echo -e "${RED}❌ FAIL: H2 - Found $COUPLING_COUNT external imports${NC}"
  grep -r "from ['\"]\.\.\/\(aican\|DevAge\)" "$TARGET_DIR" || true
  update_metric "H2_coupling" "{\"pass\": false, \"coupling_count\": $COUPLING_COUNT}"
  H2_NNP=0.30
fi
update_nnp "H2_zero_coupling" "$H2_NNP"
echo ""

# HYPOTHESIS 4: Token Budget Compliance
echo -e "${YELLOW}[H4] Testing: Token Budget Compliance${NC}"
TOTAL_BYTES=$(find "$TARGET_DIR" \( -name "*.ts" -o -name "*.tsx" \) -exec cat {} \; 2>/dev/null | wc -c || echo 0)
TOKEN_COUNT=$((TOTAL_BYTES / 4))
TOKEN_LIMIT=192000
TOKEN_TARGET=96000

echo "Measurement: total_bytes = $TOTAL_BYTES"
echo "Measurement: token_count = $TOKEN_COUNT"
echo "Limit: $TOKEN_LIMIT (Gemini Deep Think)"
echo "Target: $TOKEN_TARGET (50% safety margin)"

if [ "$TOKEN_COUNT" -lt "$TOKEN_TARGET" ]; then
  UTILIZATION=$((TOKEN_COUNT * 100 / TOKEN_LIMIT))
  echo -e "${GREEN}✅ PASS: H4 - $TOKEN_COUNT tokens ($UTILIZATION% utilization)${NC}"
  update_metric "H4_tokens" "{\"pass\": true, \"token_count\": $TOKEN_COUNT, \"limit\": $TOKEN_LIMIT, \"utilization_pct\": $UTILIZATION}"
  H4_NNP=0.88
elif [ "$TOKEN_COUNT" -lt "$TOKEN_LIMIT" ]; then
  UTILIZATION=$((TOKEN_COUNT * 100 / TOKEN_LIMIT))
  echo -e "${YELLOW}⚠️  WARN: H4 - $TOKEN_COUNT tokens ($UTILIZATION% utilization) - above target${NC}"
  update_metric "H4_tokens" "{\"pass\": true, \"token_count\": $TOKEN_COUNT, \"limit\": $TOKEN_LIMIT, \"utilization_pct\": $UTILIZATION, \"warning\": \"above_target\"}"
  H4_NNP=0.65
else
  UTILIZATION=$((TOKEN_COUNT * 100 / TOKEN_LIMIT))
  echo -e "${RED}❌ FAIL: H4 - $TOKEN_COUNT tokens ($UTILIZATION% utilization) - EXCEEDS LIMIT${NC}"
  update_metric "H4_tokens" "{\"pass\": false, \"token_count\": $TOKEN_COUNT, \"limit\": $TOKEN_LIMIT, \"utilization_pct\": $UTILIZATION}"
  H4_NNP=0.15
fi
update_nnp "H4_token_budget" "$H4_NNP"
echo ""

# HYPOTHESIS 5: No Regression in Source
echo -e "${YELLOW}[H5] Testing: No Regression in AiCan_2.0${NC}"
MODIFIED_COUNT=$(git diff --name-only | grep "^DevAge/" | wc -l || echo 0)
echo "Measurement: modified_count = $MODIFIED_COUNT"

if [ "$MODIFIED_COUNT" -eq 0 ]; then
  echo -e "${GREEN}✅ PASS: H5 - Zero modifications to source${NC}"
  update_metric "H5_regression" "{\"pass\": true, \"modified_count\": $MODIFIED_COUNT}"
  H5_NNP=0.98
else
  echo -e "${RED}❌ FAIL: H5 - Modified $MODIFIED_COUNT source files${NC}"
  git diff --name-only | grep "^DevAge/" || true
  update_metric "H5_regression" "{\"pass\": false, \"modified_count\": $MODIFIED_COUNT}"
  H5_NNP=0.10
fi
update_nnp "H5_zero_regression" "$H5_NNP"
echo ""

# Create package.json for monorepo
echo -e "${YELLOW}[SETUP] Creating package.json...${NC}"
cat > "$TARGET_DIR/package.json" <<'EOF'
{
  "name": "binh-xap-sam-standalone",
  "version": "1.0.0",
  "description": "Binh Xập Xám (Chinese Poker) - Standalone extraction for Gemini Deep Think analysis",
  "private": true,
  "workspaces": [
    "packages/*"
  ],
  "engines": {
    "node": ">=18.0.0"
  },
  "scripts": {
    "build": "pnpm -r build",
    "test": "pnpm -r test",
    "type-check": "pnpm -r exec tsc --noEmit"
  },
  "devDependencies": {
    "typescript": "^5.6.3"
  },
  "keywords": [
    "binh-xap-sam",
    "chinese-poker",
    "poker",
    "game-engine"
  ],
  "license": "MIT"
}
EOF
echo -e "${GREEN}✓${NC} Created package.json"
echo ""

# Create README with analysis metadata
cat > "$TARGET_DIR/README.md" <<EOF
# Binh Xập Xám (Chinese Poker) - Standalone Package

**Extraction Date:** $TIMESTAMP
**Source:** AiCan_2.0/DevAge
**Purpose:** Gemini Deep Think analysis

## Extraction Metrics

- **Files:** $FILE_COUNT TypeScript files
- **Size:** $((TOTAL_BYTES / 1024))KB source code
- **Tokens:** $TOKEN_COUNT (estimated)
- **Gemini Utilization:** $((TOKEN_COUNT * 100 / TOKEN_LIMIT))%

## Structure

\`\`\`
bxs_standalone/
├── packages/
│   ├── engine/     # Core game logic
│   └── api/        # Express API server
├── docs/
│   └── openapi.yaml
└── vercel/         # Deployment config
\`\`\`

## Hypothesis Testing Results

| Hypothesis | Status | NNP | Decision |
|------------|--------|-----|----------|
| H1: Completeness | $([ "$FILE_COUNT" -ge 50 ] && echo "✅ PASS" || echo "❌ FAIL") | $H1_NNP | $(awk -v nnp="$H1_NNP" 'BEGIN{if(nnp>=0.70) print "KEEP"; else if(nnp>=0.40) print "INTEGRATE"; else print "OMIT"}') |
| H2: Coupling | $([ "$COUPLING_COUNT" -eq 0 ] && echo "✅ PASS" || echo "❌ FAIL") | $H2_NNP | $(awk -v nnp="$H2_NNP" 'BEGIN{if(nnp>=0.70) print "KEEP"; else if(nnp>=0.40) print "INTEGRATE"; else print "OMIT"}') |
| H4: Tokens | $([ "$TOKEN_COUNT" -lt "$TOKEN_TARGET" ] && echo "✅ PASS" || echo "⚠️ WARN") | $H4_NNP | $(awk -v nnp="$H4_NNP" 'BEGIN{if(nnp>=0.70) print "KEEP"; else if(nnp>=0.40) print "INTEGRATE"; else print "OMIT"}') |
| H5: Regression | $([ "$MODIFIED_COUNT" -eq 0 ] && echo "✅ PASS" || echo "❌ FAIL") | $H5_NNP | $(awk -v nnp="$H5_NNP" 'BEGIN{if(nnp>=0.70) print "KEEP"; else if(nnp>=0.40) print "INTEGRATE"; else print "OMIT"}') |

## Usage

\`\`\`bash
# Install dependencies
pnpm install

# Type check
pnpm type-check

# Build
pnpm build

# Run tests
pnpm test
\`\`\`

## Gemini Deep Think Import

\`\`\`python
import google.generativeai as genai

# Configure
genai.configure(api_key="YOUR_API_KEY")
model = genai.GenerativeModel("gemini-2.5-pro-latest")

# Import codebase (see scripts/gemini_import.py)
\`\`\`
EOF

echo -e "${GREEN}✓${NC} Created README.md"
echo ""

# Calculate overall NNP score
OVERALL_NNP=$(echo "scale=2; ($H1_NNP + $H2_NNP + $H4_NNP + $H5_NNP) / 4" | bc)
echo -e "${BLUE}📊 STATISTICAL SUMMARY${NC}"
echo "────────────────────────────────────────"
echo "H1 (Completeness):      NNP = $H1_NNP"
echo "H2 (Zero Coupling):     NNP = $H2_NNP"
echo "H4 (Token Budget):      NNP = $H4_NNP"
echo "H5 (Zero Regression):   NNP = $H5_NNP"
echo "────────────────────────────────────────"
echo "Overall NNP Score:      $OVERALL_NNP"
echo ""

# KIO Decision Framework
if (( $(echo "$OVERALL_NNP >= 0.70" | bc -l) )); then
  DECISION="KEEP"
  COLOR=$GREEN
  ACTION="✅ PROCEED with git commit and PR"
elif (( $(echo "$OVERALL_NNP >= 0.40" | bc -l) )); then
  DECISION="INTEGRATE"
  COLOR=$YELLOW
  ACTION="⚠️  REQUIRES manual fixes before commit"
else
  DECISION="OMIT"
  COLOR=$RED
  ACTION="❌ ABORT extraction - NNP below threshold"
fi

echo -e "${COLOR}KIO Decision: $DECISION${NC}"
echo -e "${COLOR}$ACTION${NC}"
echo ""

# Update final decision
temp_file=$(mktemp)
jq ".decision = \"$DECISION\" | .overall_nnp = $OVERALL_NNP" "$METRICS_FILE" > "$temp_file"
mv "$temp_file" "$METRICS_FILE"

# Save metrics to extraction directory
cp "$METRICS_FILE" "$TARGET_DIR/extraction_metrics.json"

if [ "$DECISION" = "KEEP" ]; then
  echo -e "${GREEN}✅ SUCCESS: BXS extraction complete${NC}"
  echo "Location: $TARGET_DIR/"
  echo "Metrics: $TARGET_DIR/extraction_metrics.json"
  exit 0
elif [ "$DECISION" = "INTEGRATE" ]; then
  echo -e "${YELLOW}⚠️  PARTIAL: Manual intervention required${NC}"
  exit 2
else
  echo -e "${RED}❌ FAILED: Extraction did not meet quality thresholds${NC}"
  exit 1
fi
