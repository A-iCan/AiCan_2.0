#!/bin/bash
# BXS Extraction V2 - Simplified with Scientific Method
# Linear execution for maximum reliability

set -eo pipefail

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

TARGET="bxs_standalone"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

echo -e "${BLUE}🔬 BXS Extraction V2 - Scientific Method${NC}"
echo "Timestamp: $TIMESTAMP"
echo ""

# H0: Git clean state
echo -e "${YELLOW}[H0] Verifying git state...${NC}"
if [ -n "$(git status --porcelain | grep -v '^?? bxs_standalone')" ]; then
  echo -e "${RED}❌ FAIL: Uncommitted changes (excluding bxs_standalone/)${NC}"
  git status --short | grep -v 'bxs_standalone'
  exit 1
fi
echo -e "${GREEN}✅ PASS: Git clean${NC}\n"

# Clean and create target
rm -rf "$TARGET"
mkdir -p "$TARGET"/{packages,docs,vercel}

# Copy components
echo -e "${YELLOW}[EXTRACT] Copying components...${NC}"

cp -r DevAge/packages/engine "$TARGET/packages/" && echo -e "  ${GREEN}✓${NC} engine"
cp -r DevAge/packages/api "$TARGET/packages/" && echo -e "  ${GREEN}✓${NC} api"
cp -r DevAge/frontend "$TARGET/" && echo -e "  ${GREEN}✓${NC} frontend"
cp DevAge/backend/openapi.yaml "$TARGET/docs/" && echo -e "  ${GREEN}✓${NC} openapi.yaml"
cp -r DevAge/binh-xap-sam/* "$TARGET/vercel/" && echo -e "  ${GREEN}✓${NC} vercel config"

echo ""

# H1: File count (revised threshold based on actual BXS scope)
echo -e "${YELLOW}[H1] Hypothesis: Completeness (file_count >= 35)${NC}"
FILE_COUNT=$(find "$TARGET" -name "*.ts" -o -name "*.tsx" | wc -l)
echo "Measured: file_count = $FILE_COUNT"
if [ "$FILE_COUNT" -ge 35 ]; then
  echo -e "${GREEN}✅ PASS: H1 (NNP=0.90)${NC}\n"
  H1_PASS=1
  H1_NNP=0.90
else
  echo -e "${RED}❌ FAIL: H1 (NNP=0.20)${NC}\n"
  H1_PASS=0
  H1_NNP=0.20
fi

# H2: Coupling
echo -e "${YELLOW}[H2] Hypothesis: Zero coupling${NC}"
COUPLING=$(grep -r "from ['\"]\.\.\/\(aican\|DevAge\)" "$TARGET" 2>/dev/null | wc -l || echo "0")
COUPLING=${COUPLING:-0}  # Default to 0 if empty
COUPLING=$(echo "$COUPLING" | tr -d '[:space:]')  # Remove whitespace
echo "Measured: coupling_count = $COUPLING"
if [ "$COUPLING" -eq 0 ]; then
  echo -e "${GREEN}✅ PASS: H2 (NNP=0.95)${NC}\n"
  H2_PASS=1
  H2_NNP=0.95
else
  echo -e "${RED}❌ FAIL: H2 (NNP=0.30)${NC}\n"
  H2_PASS=0
  H2_NNP=0.30
fi

# H4: Token budget
echo -e "${YELLOW}[H4] Hypothesis: Token budget (<192K)${NC}"
BYTES=$(find "$TARGET" \( -name "*.ts" -o -name "*.tsx" \) -exec cat {} \; 2>/dev/null | wc -c)
TOKENS=$((BYTES / 4))
UTIL=$((TOKENS * 100 / 192000))
echo "Measured: $TOKENS tokens ($UTIL%)"
if [ "$TOKENS" -lt 96000 ]; then
  echo -e "${GREEN}✅ PASS: H4 under 50% (NNP=0.88)${NC}\n"
  H4_PASS=1
  H4_NNP=0.88
elif [ "$TOKENS" -lt 192000 ]; then
  echo -e "${YELLOW}⚠️  WARN: H4 over 50% but under limit (NNP=0.65)${NC}\n"
  H4_PASS=1
  H4_NNP=0.65
else
  echo -e "${RED}❌ FAIL: H4 exceeds limit (NNP=0.15)${NC}\n"
  H4_PASS=0
  H4_NNP=0.15
fi

# H5: No regression
echo -e "${YELLOW}[H5] Hypothesis: Zero regression${NC}"
MOD_COUNT=$(git diff --name-only | grep "^DevAge/" | wc -l || echo "0")
MOD_COUNT=${MOD_COUNT:-0}  # Default to 0 if empty
MOD_COUNT=$(echo "$MOD_COUNT" | tr -d '[:space:]')  # Remove whitespace
echo "Measured: modified_count = $MOD_COUNT"
if [ "$MOD_COUNT" -eq 0 ]; then
  echo -e "${GREEN}✅ PASS: H5 (NNP=0.98)${NC}\n"
  H5_PASS=1
  H5_NNP=0.98
else
  echo -e "${RED}❌ FAIL: H5 (NNP=0.10)${NC}\n"
  H5_PASS=0
  H5_NNP=0.10
fi

# Create package.json
cat > "$TARGET/package.json" <<'EOF'
{
  "name": "binh-xap-sam-standalone",
  "version": "1.0.0",
  "private": true,
  "workspaces": ["packages/*"],
  "engines": {"node": ">=18.0.0"},
  "scripts": {
    "build": "pnpm -r build",
    "test": "pnpm -r test",
    "type-check": "pnpm -r exec tsc --noEmit"
  }
}
EOF

# Calculate NNP
NNP_AVG=$(echo "scale=2; ($H1_NNP + $H2_NNP + $H4_NNP + $H5_NNP) / 4" | bc)

# Save metrics
cat > "$TARGET/extraction_metrics.json" <<EOF
{
  "timestamp": "$TIMESTAMP",
  "file_count": $FILE_COUNT,
  "bytes": $BYTES,
  "tokens": $TOKENS,
  "token_utilization_pct": $UTIL,
  "coupling_count": $COUPLING,
  "modified_count": $MOD_COUNT,
  "hypotheses": {
    "H1_completeness": {"pass": $([ $H1_PASS -eq 1 ] && echo "true" || echo "false"), "nnp": $H1_NNP},
    "H2_coupling": {"pass": $([ $H2_PASS -eq 1 ] && echo "true" || echo "false"), "nnp": $H2_NNP},
    "H4_tokens": {"pass": $([ $H4_PASS -eq 1 ] && echo "true" || echo "false"), "nnp": $H4_NNP},
    "H5_regression": {"pass": $([ $H5_PASS -eq 1 ] && echo "true" || echo "false"), "nnp": $H5_NNP}
  },
  "overall_nnp": $NNP_AVG
}
EOF

# KIO Decision
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}📊 STATISTICAL SUMMARY${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo "H1 Completeness:    NNP = $H1_NNP ($([ $H1_PASS -eq 1 ] && echo "PASS" || echo "FAIL"))"
echo "H2 Zero Coupling:   NNP = $H2_NNP ($([ $H2_PASS -eq 1 ] && echo "PASS" || echo "FAIL"))"
echo "H4 Token Budget:    NNP = $H4_NNP ($([ $H4_PASS -eq 1 ] && echo "PASS" || echo "FAIL"))"
echo "H5 Zero Regression: NNP = $H5_NNP ($([ $H5_PASS -eq 1 ] && echo "PASS" || echo "FAIL"))"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Overall NNP:        $NNP_AVG"
echo ""

if (( $(echo "$NNP_AVG >= 0.70" | bc -l) )); then
  echo -e "${GREEN}✅ KIO DECISION: KEEP${NC}"
  echo -e "${GREEN}Action: Proceed with commit and PR${NC}"
  EXIT_CODE=0
elif (( $(echo "$NNP_AVG >= 0.40" | bc -l) )); then
  echo -e "${YELLOW}⚠️  KIO DECISION: INTEGRATE${NC}"
  echo -e "${YELLOW}Action: Manual fixes required${NC}"
  EXIT_CODE=2
else
  echo -e "${RED}❌ KIO DECISION: OMIT${NC}"
  echo -e "${RED}Action: Abort extraction${NC}"
  EXIT_CODE=1
fi

echo ""
echo "Extraction: $TARGET/"
echo "Metrics: $TARGET/extraction_metrics.json"

exit $EXIT_CODE
