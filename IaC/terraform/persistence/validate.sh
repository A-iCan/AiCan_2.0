#!/bin/bash
# ============================================================================
# H62 Persistence Layer - Terraform Validation Script
# Authority: CC (Claude Code) executing GG directive
# Purpose: Pre-commit validation for Terraform infrastructure
# ============================================================================

set -e

echo "🔍 H62 Terraform Validation Pipeline"
echo "===================================="

# 1. Format Check
echo ""
echo "1️⃣  Checking Terraform formatting..."
if terraform fmt -check -recursive; then
    echo "✅ Terraform formatting is correct"
else
    echo "❌ Terraform formatting issues detected. Run: terraform fmt -recursive"
    exit 1
fi

# 2. Validation
echo ""
echo "2️⃣  Validating Terraform configuration..."
if terraform validate; then
    echo "✅ Terraform configuration is valid"
else
    echo "❌ Terraform validation failed"
    exit 1
fi

# 3. Security Scanning (if tfsec is installed)
echo ""
echo "3️⃣  Running security scan..."
if command -v tfsec &> /dev/null; then
    if tfsec . --minimum-severity MEDIUM; then
        echo "✅ Security scan passed"
    else
        echo "⚠️  Security issues detected (review above)"
    fi
else
    echo "⚠️  tfsec not installed (optional). Install: brew install tfsec"
fi

# 4. Policy Compliance (if checkov is installed)
echo ""
echo "4️⃣  Running policy compliance check..."
if command -v checkov &> /dev/null; then
    if checkov -d . --quiet --compact; then
        echo "✅ Policy compliance check passed"
    else
        echo "⚠️  Policy compliance issues detected (review above)"
    fi
else
    echo "⚠️  checkov not installed (optional). Install: pip install checkov"
fi

echo ""
echo "===================================="
echo "✅ Terraform validation complete!"
echo ""
echo "Next steps:"
echo "  1. Review outputs above"
echo "  2. Run: terraform init"
echo "  3. Run: terraform plan -out=tfplan"
echo "  4. Review plan carefully"
echo "  5. Run: terraform apply tfplan"
