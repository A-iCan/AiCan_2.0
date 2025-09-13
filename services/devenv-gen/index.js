#!/usr/bin/env node
const fs = require("fs");
const yaml = require("js-yaml");

const templates = {
  "python-api": {
    image: "python:3.11-slim",
    ports: ["8000:8000"],
    command: "python -m http.server 8000",
    environment: { PYTHONUNBUFFERED: "1", ENTERPRISE_MODE: "true" },
    healthcheck: {
      test: ["CMD", "curl", "-f", "http://localhost:8000"],
      interval: "30s",
      timeout: "10s"
    },
    labels: { "enterprise.aican.role": "primary-app", "enterprise.aican.version": "2025.1" },
    networks: ["enterprise"]
  }
};

const manifest = yaml.load(fs.readFileSync(process.argv[2], "utf8"));
const template = templates[manifest.spec.template];
const compose = {
  version: "3.8",
  services: {
    app: { ...template, restart: "unless-stopped" }
  },
  networks: {
    enterprise: { driver: "bridge" }
  }
};

// Add dependencies
if (manifest.spec.dependencies) {
  manifest.spec.dependencies.forEach(dep => {
    compose.services[dep.name] = {
      image: dep.image,
      ports: dep.ports || [],
      environment: dep.environment || {},
      restart: "unless-stopped",
      networks: ["enterprise"],
      labels: { "enterprise.aican.role": "dependency" }
    };
  });
}

console.log(yaml.dump(compose));