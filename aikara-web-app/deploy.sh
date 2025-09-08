#!/bin/bash

echo "🚀 Deploying AiKara Web App..."

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check if Vercel CLI is installed
if ! command_exists vercel; then
    echo -e "${BLUE}Installing Vercel CLI...${NC}"
    npm i -g vercel
fi

# Check if dependencies are installed
if [ ! -d "node_modules" ]; then
    echo -e "${BLUE}Installing dependencies...${NC}"
    npm install
fi

# Build the project
echo -e "${BLUE}Building for production...${NC}"
npm run build

if [ $? -ne 0 ]; then
    echo -e "${RED}Build failed! Please fix the errors and try again.${NC}"
    exit 1
fi

echo -e "${GREEN}Build successful!${NC}"

# Deploy to Vercel
echo -e "${BLUE}Deploying to Vercel...${NC}"
echo -e "${BLUE}You'll be prompted to log in if needed.${NC}"

vercel --prod

# Alternative deployment options
echo -e "\n${GREEN}Deployment complete!${NC}"
echo -e "\n${BLUE}Alternative deployment options:${NC}"
echo "1. Deploy to Netlify: npm run build && netlify deploy --prod"
echo "2. Deploy to GitHub Pages: npm run build && npm run export"
echo "3. Deploy to custom server: scp -r .next/* user@server:/path/to/app"
echo -e "\n${BLUE}Don't forget to:${NC}"
echo "- Set environment variables in your hosting platform"
echo "- Configure custom domain if needed"
echo "- Enable HTTPS for production"
