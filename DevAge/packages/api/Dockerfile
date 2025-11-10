# ---- Stage 1: build ----
FROM node:20 AS build
WORKDIR /app

# Copy root package.json and workspace config
COPY package.json ./
COPY packages/api/package.json ./packages/api/
COPY packages/engine/package.json ./packages/engine/

# Install dependencies (monorepo workspace)
RUN yarn install --frozen-lockfile

# Copy source files
COPY packages/api/src ./packages/api/src
COPY packages/api/tsconfig.json ./packages/api/
COPY packages/engine/src ./packages/engine/src
COPY packages/engine/tsconfig.json ./packages/engine/

# Build API
WORKDIR /app/packages/api
RUN yarn build

# ---- Stage 2: runtime ----
FROM node:20-alpine
ENV NODE_ENV=production
WORKDIR /app

# Copy built files and package.json
COPY --from=build /app/packages/api/dist ./dist
COPY --from=build /app/packages/api/package.json ./package.json
COPY --from=build /app/packages/engine/src ./packages/engine/src
COPY --from=build /app/packages/engine/package.json ./packages/engine/package.json
COPY package.json ./

# Install production dependencies
RUN yarn install --production --frozen-lockfile --ignore-scripts --prefer-offline

EXPOSE 8080
CMD ["node","dist/server.js"]

