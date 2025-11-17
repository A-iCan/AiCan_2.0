#!/bin/bash
set -e

echo "========================================="
echo "VALIDATING INDUSTRY-STANDARD FRAMEWORK"
echo "========================================="

# 1. Check dependencies
echo ""
echo "[1/5] Checking dependencies..."
python3 -c "import mlflow; import streamlit; import pandas; import plotly; print('✅ All dependencies installed')" || {
    echo "❌ Missing dependencies. Run: pip install mlflow streamlit pandas plotly scipy numpy statsmodels"
    exit 1
}

# 2. Test MLflow integration
echo ""
echo "[2/5] Testing MLflow integration..."
python3 -m aican.science.mlflow_integration 2>/dev/null && echo "✅ MLflow integration working" || {
    echo "❌ MLflow integration failed"
    exit 1
}

# 3. Verify experiment files exist
echo ""
echo "[3/5] Verifying experiment framework files..."
files=(
    "aican/science/experiment_registry.py"
    "aican/science/mlflow_integration.py"
    ".github/workflows/experiment-automation.yml"
    "experiments/dashboard.py"
    "generate_hypotheses.py"
)
for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✅ $file"
    else
        echo "  ❌ $file (missing)"
        exit 1
    fi
done

# 4. Test hypothesis generation
echo ""
echo "[4/5] Testing hypothesis generation..."
python3 generate_hypotheses.py > /tmp/hypothesis_output.txt 2>&1 && {
    grep -q "H6-E1" /tmp/hypothesis_output.txt && echo "✅ Hypothesis generation working"
} || {
    echo "❌ Hypothesis generation failed"
    cat /tmp/hypothesis_output.txt
    exit 1
}

# 5. Check MLflow runs directory
echo ""
echo "[5/5] Checking MLflow tracking..."
if [ -d "mlruns" ]; then
    count=$(find mlruns -type d -name "run-*" 2>/dev/null | wc -l)
    echo "✅ MLflow tracking active ($count runs recorded)"
else
    echo "⚠️  No MLflow runs yet (will be created on first experiment)"
fi

echo ""
echo "========================================="
echo "✅ FRAMEWORK VALIDATION COMPLETE"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. mlflow ui           # View experiment tracking"
echo "2. streamlit run experiments/dashboard.py  # View live dashboard"
echo "3. Run your first experiment!"
