# ---- Stage 1: build ----
FROM node:20 AS build
WORKDIR /app
COPY package.json yarn.lock ./
RUN yarn install --frozen-lockfile
COPY ./src ./src
COPY tsconfig.json ./
RUN yarn build

# ---- Stage 2: runtime ----
FROM node:20-alpine
ENV NODE_ENV=production
WORKDIR /app
COPY --from=build /app/dist ./dist
COPY package.json ./
RUN yarn install --production --frozen-lockfile --ignore-scripts --prefer-offline
EXPOSE 8080
CMD ["node","dist/index.js"]

