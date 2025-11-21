#!/bin/bash
# Terraform Validation Script
# Per SOP v25.2 - Evidence-based validation, not assumptions

set -e

echo "=== P-A Architecture Terraform Validation ==="
echo ""

# Check terraform is installed
if ! command -v terraform &> /dev/null; then
    echo "❌ ERROR: terraform not installed"
    exit 1
fi

echo "✅ Terraform installed: $(terraform version | head -1)"
echo ""

# Check for required files
echo "Checking required files..."
if [ ! -f "pa_architecture.tf" ]; then
    echo "❌ ERROR: pa_architecture.tf not found"
    exit 1
fi
echo "✅ pa_architecture.tf exists"

if [ ! -f "terraform.tfvars" ] && [ ! -f "dev.tfvars" ]; then
    echo "⚠️  WARNING: No tfvars file found. Copy dev.tfvars.example to dev.tfvars"
    echo "   Example: cp dev.tfvars.example dev.tfvars"
    exit 1
fi
echo "✅ tfvars file exists"
echo ""

# Initialize terraform (without backend for validation)
echo "Running terraform init..."
terraform init -backend=false
if [ $? -eq 0 ]; then
    echo "✅ terraform init succeeded"
else
    echo "❌ terraform init failed"
    exit 1
fi
echo ""

# Validate configuration
echo "Running terraform validate..."
terraform validate
if [ $? -eq 0 ]; then
    echo "✅ terraform validate succeeded"
else
    echo "❌ terraform validate failed"
    exit 1
fi
echo ""

# Format check
echo "Running terraform fmt -check..."
terraform fmt -check -recursive
if [ $? -eq 0 ]; then
    echo "✅ terraform fmt check passed"
else
    echo "⚠️  WARNING: terraform fmt check failed. Run 'terraform fmt -recursive' to fix"
fi
echo ""

# Dry-run plan (if tfvars exists)
if [ -f "terraform.tfvars" ] || [ -f "dev.tfvars" ]; then
    echo "Running terraform plan (dry-run)..."

    TFVARS_FILE="terraform.tfvars"
    if [ -f "dev.tfvars" ]; then
        TFVARS_FILE="dev.tfvars"
    fi

    terraform plan -var-file="$TFVARS_FILE" -out=tfplan

    if [ $? -eq 0 ]; then
        echo "✅ terraform plan succeeded"
        echo ""
        echo "Plan summary:"
        terraform show -json tfplan | jq -r '.resource_changes[] | "\(.change.actions[0]) \(.type).\(.name)"' | sort | uniq -c
        rm tfplan
    else
        echo "❌ terraform plan failed"
        exit 1
    fi
fi

echo ""
echo "=== ✅ ALL VALIDATIONS PASSED ==="
echo ""
echo "Next steps:"
echo "1. Review the plan output above"
echo "2. If satisfied, run: terraform apply -var-file=dev.tfvars"
echo "3. Monitor deployment progress"
echo ""
