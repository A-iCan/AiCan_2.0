#!/usr/bin/env bash
set -euo pipefail

# Vercel environment synchronization script
# Pulls the latest environment variables from Vercel project
# Ensures all local terminals and agents use consistent configuration

APP_DIR="${APP_DIR:-apps/aican-fly}"
ENV_FILE="${ENV_FILE:-.env.local}"

echo "🔄 Syncing environment variables from Vercel..."
echo "📁 App directory: $APP_DIR"
echo "📄 Target file: $ENV_FILE"

cd "$APP_DIR" || { echo "❌ Cannot find app directory: $APP_DIR"; exit 1; }

# Check if vercel is installed
if ! command -v vercel >/dev/null 2>&1; then
  echo "⚠️  Vercel CLI not found. Install with: npm install -g vercel"
  exit 1
fi

# Backup existing env file
if [ -f "$ENV_FILE" ]; then
  cp "$ENV_FILE" "${ENV_FILE}.backup.$(date +%Y%m%d_%H%M%S)"
  echo "📦 Backed up existing $ENV_FILE"
fi

# Pull environment variables
echo "⬇️  Pulling environment variables..."
if npx vercel env pull "$ENV_FILE" --yes; then
  echo "✅ Environment variables synced successfully"

  # Show summary of what was pulled
  if [ -f "$ENV_FILE" ]; then
    ENV_COUNT=$(grep -c "^[^#]" "$ENV_FILE" 2>/dev/null || echo "0")
    echo "📊 Total environment variables: $ENV_COUNT"

    # Show key names (not values for security)
    echo "🔑 Keys found:"
    grep "^[^#]" "$ENV_FILE" | cut -d'=' -f1 | sed 's/^/  - /' | head -10

    if [ "$ENV_COUNT" -gt 10 ]; then
      echo "  ... and $((ENV_COUNT - 10)) more"
    fi
  fi
else
  echo "❌ Failed to sync environment variables"
  echo "💡 Make sure you're logged in with: vercel login"
  echo "💡 And that your project is linked with: vercel link"
  exit 1
fi

# Validate critical environment variables
echo "🔍 Validating critical environment variables..."
MISSING_VARS=()

# Check for essential keys
if ! grep -q "^GEMINI_API_KEY=" "$ENV_FILE" 2>/dev/null; then
  MISSING_VARS+=("GEMINI_API_KEY")
fi

if ! grep -q "^DATABASE_URL=" "$ENV_FILE" 2>/dev/null; then
  MISSING_VARS+=("DATABASE_URL")
fi

if [ ${#MISSING_VARS[@]} -gt 0 ]; then
  echo "⚠️  Missing critical environment variables:"
  printf '  - %s\n' "${MISSING_VARS[@]}"
  echo "💡 Add them in your Vercel project dashboard and re-run this script"
else
  echo "✅ All critical environment variables present"
fi

# Source the environment file to make variables available
if [ -f "$ENV_FILE" ]; then
  echo "📤 Environment variables are now available in $ENV_FILE"
  echo "💡 To use in your current shell: source $ENV_FILE"
  echo "💡 To restart services with new env: pm2 restart all --update-env"
fi

echo "🎉 Environment sync complete!"
