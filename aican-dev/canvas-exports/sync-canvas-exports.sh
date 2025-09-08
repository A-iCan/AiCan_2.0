#!/usr/bin/env bash
# Sync Canvas exports to AiCan Dev monorepo

CANVAS_DIR="canvas-exports"
TARGET_DIR="apps/aican-fly-canvas"

echo "🔄 Syncing Canvas exports to monorepo..."

# Create target directory
mkdir -p "$TARGET_DIR/src/components"
mkdir -p "$TARGET_DIR/public"

# Copy components
cp "$CANVAS_DIR/aican-fly-components.jsx" "$TARGET_DIR/src/components/"
cp "$CANVAS_DIR/aican-fly-canvas.html" "$TARGET_DIR/public/"

# Generate package.json for Canvas app
cat > "$TARGET_DIR/package.json" << 'PKG_EOF'
{
  "name": "aican-fly-canvas-prototype",
  "version": "0.1.0",
  "private": true,
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "next": "13.4.0",
    "@tailwindcss/typography": "^0.5.9"
  },
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "export": "next export"
  }
}
PKG_EOF

echo "✅ Canvas prototype synced to $TARGET_DIR"
echo "Next: cd $TARGET_DIR && npm install && npm run dev"
