#!/bin/bash
# Fix API Deployment - Resolve 404/503 errors on Cloud Run
# Root cause: Missing dependencies or gunicorn/uvicorn mismatch

set -e

echo "🔍 Diagnosing API deployment issue..."

# Check 1: Verify Dockerfile uses correct module path
echo "📋 Checking Dockerfile configuration..."
if grep -q "aican.api.app:app" aican/api/Dockerfile; then
    echo "✅ Dockerfile uses correct module path: aican.api.app:app"
else
    echo "❌ Dockerfile module path mismatch!"
    exit 1
fi

# Check 2: Verify requirements.txt exists and has all deps
echo "📋 Checking requirements.txt..."
if [ -f "aican/api/requirements.txt" ]; then
    echo "✅ requirements.txt exists"
    echo "   Dependencies:"
    cat aican/api/requirements.txt | grep -v "^#" | grep -v "^$" | sed 's/^/   - /'
else
    echo "❌ requirements.txt missing!"
    exit 1
fi

# Check 3: Test local import
echo "📋 Testing local module import..."
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
if python3 -c "from aican.api.app import app; print('✅ Import successful')" 2>&1; then
    echo "✅ Module imports successfully locally"
else
    echo "❌ Module import failed - missing dependencies?"
    echo "   Run: pip install -r aican/api/requirements.txt"
    exit 1
fi

# Check 4: Verify uvicorn is in requirements
if grep -q "uvicorn" aican/api/requirements.txt; then
    echo "✅ uvicorn in requirements.txt"
else
    echo "❌ uvicorn missing from requirements.txt!"
    exit 1
fi

echo ""
echo "✅ All checks passed!"
echo ""
echo "🔧 Next steps to fix Cloud Run deployment:"
echo "   1. Verify Cloud Build uses aican/api/Dockerfile"
echo "   2. Check Cloud Run service logs for import errors:"
echo "      gcloud run services logs read aican-api --project=gen-lang-client-0749691400 --limit=50"
echo "   3. If gunicorn error appears, verify Cloud Run service config doesn't override CMD"
echo "   4. Rebuild and redeploy:"
echo "      gcloud builds submit --config=cloudbuild.yaml"
echo ""

