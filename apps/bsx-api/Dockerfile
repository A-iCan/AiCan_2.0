# ---- Stage 1: Build Stage ----
# Use a full Node.js image to get build tools
FROM node:20 AS build-stage

WORKDIR /app

# 1. Use .dockerignore to avoid copying node_modules
# 2. Copy package files first to leverage build cache
COPY package.json package-lock.json* ./

# 3. Install ALL dependencies (incl. dev) needed for build/test
RUN npm ci

# 4. Copy source code
COPY . .

# 5. Run build steps (TypeScript compilation)
RUN npm run build

# 6. Prune dev dependencies for a clean production node_modules
RUN npm prune --production

# ---- Stage 2: Final Runtime Stage ----
# 7. Use a minimal, secure base image
FROM node:20-alpine

WORKDIR /app

# 8. Set Node.js best practices
ENV NODE_ENV=production

# 9. Copy artifacts from build-stage
COPY --from=build-stage /app/node_modules ./node_modules
COPY --from=build-stage /app/dist ./dist
COPY --from=build-stage /app/package.json ./package.json

# 10. Expose the port Cloud Run expects
EXPOSE 8080

# 11. Use 'node', not 'npm start', for faster startup
# This directly reduces cold-start latency
CMD ["node", "dist/app.js"]

