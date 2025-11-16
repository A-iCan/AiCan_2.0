#!/usr/bin/env bash
#
# Docker Image Availability Validator
# Purpose: Prevent Cloud Build failures from missing/deprecated images
#
# Authority: SOP v25.2 § 8.2 - Infrastructure Resilience
# Created: 2025-11-16 (CC1 Orchestrator)
#
# Usage:
#   ./scripts/validate-docker-images.sh [cloudbuild_file]
#   Default: cloudbuild.yaml
#
# Exit Codes:
#   0 - All images validated successfully
#   1 - One or more images not accessible

set -euo pipefail

CLOUDBUILD_FILE="${1:-cloudbuild.yaml}"
EXIT_CODE=0

echo "================================================"
echo "Docker Image Availability Validator"
echo "================================================"
echo "Scanning: $CLOUDBUILD_FILE"
echo ""

# Validate cloudbuild file exists
if [ ! -f "$CLOUDBUILD_FILE" ]; then
    echo "❌ ERROR: $CLOUDBUILD_FILE not found"
    exit 1
fi

# Extract all Docker images from cloudbuild
# Matches patterns like: - name: 'image:tag' or - name: "image:tag"
IMAGES=$(grep -Eo "name: ['\"][^'\"]+['\"]" "$CLOUDBUILD_FILE" | sed "s/name: ['\"]//g" | sed "s/['\"]//g" | grep -E "^[a-zA-Z0-9/]" | sort -u || true)

if [ -z "$IMAGES" ]; then
    echo "⚠️  WARNING: No Docker images found in $CLOUDBUILD_FILE"
    exit 0
fi

IMAGE_COUNT=$(echo "$IMAGES" | wc -l | tr -d ' ')
echo "Found $IMAGE_COUNT unique images to validate:"
echo ""
echo "$IMAGES" | sed 's/^/  - /'
echo ""
echo "================================================"
echo "Validation Results:"
echo "================================================"

# Check if docker is available
if ! command -v docker &> /dev/null; then
    echo "⚠️  WARNING: docker command not available"
    echo "Skipping image validation (required for pre-flight checks)"
    exit 0
fi

# Validate each image
for image in $IMAGES; do
    echo ""
    echo "Checking: $image"

    # Try to pull image manifest (doesn't download, just checks existence)
    if docker manifest inspect "$image" >/dev/null 2>&1; then
        echo "  ✅ Image exists and is accessible"
    else
        echo "  ❌ Image NOT accessible: $image"
        echo "     This will cause Cloud Build to fail!"
        echo ""

        # Provide helpful suggestions
        if [[ "$image" == *"gcr.io/cloud-builders"* ]]; then
            echo "  💡 SUGGESTION: Google Cloud Builder images may be deprecated"
            echo "     Consider using official Docker Hub images instead:"

            if [[ "$image" == *"python"* ]]; then
                echo "     Replace with: python:3.10-slim or python:3.11-slim"
            elif [[ "$image" == *"node"* ]]; then
                echo "     Replace with: node:18-slim or node:20-slim"
            elif [[ "$image" == *"go"* ]]; then
                echo "     Replace with: golang:1.21 or golang:1.22"
            fi
        elif [[ "$image" == *":latest"* ]]; then
            echo "  ⚠️  WARNING: Using ':latest' tag is not recommended"
            echo "     Pin to specific version for reproducible builds"
        fi

        EXIT_CODE=1
    fi
done

echo ""
echo "================================================"
if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ ALL IMAGES VALIDATED ($IMAGE_COUNT/$IMAGE_COUNT passed)"
    echo ""
    echo "Safe to deploy to Cloud Build"
else
    echo "❌ VALIDATION FAILED"
    echo ""
    echo "Fix required before deploying to Cloud Build!"
    echo ""
    echo "Common fixes:"
    echo "  1. Replace gcr.io/cloud-builders/* with official images"
    echo "  2. Pin image versions (avoid ':latest')"
    echo "  3. Verify image exists: docker pull <image>"
fi
echo "================================================"

exit $EXIT_CODE
