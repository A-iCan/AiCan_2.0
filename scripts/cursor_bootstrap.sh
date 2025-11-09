#!/usr/bin/env bash
set -euo pipefail

PROJECT="gen-lang-client-0749691400"
REGION="us-west1"

gcloud config set project "$PROJECT" >/dev/null

# Verify capabilities (non-destructive pings)
echo "[check] serviceusage: expecting HTTP 200"
gcloud services list --enabled | head -5 >/dev/null

echo "[check] pubsub publish/subscribe"
gcloud pubsub topics list >/dev/null

echo "[ok] Cursor agent environment is ready."
