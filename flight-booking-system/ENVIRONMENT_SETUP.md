# Environment Setup Guide - Flight Booking System

This guide explains how to set up and configure the development environment for the Flight Booking System.

## 🔧 Configuration System Overview

The system uses a dual-layer configuration approach:
- **HashiCorp Vault** for production secrets management
- **Environment Variables** as fallback for development

## 📁 Configuration Files

### Core Configuration Files

- `config/app-config.js` - Main application configuration manager
- `config/vault-integration.js` - Vault client integration
- `.env` - Development environment variables
- `.env.example` - Template for environment setup
- `vault-config.yaml` - Vault server configuration

### Test Files

- `test-config-integration.js` - Configuration system integration tests
- `scripts/test-vault-connection.sh` - Vault connectivity tests
- `scripts/setup-vault.sh` - Automated vault setup

## 🚀 Quick Start (Development)

### 1. Environment Setup

```bash
# Copy environment template
cp .env.example .env

# Edit environment variables as needed
nano .env
```

### 2. Test Configuration

```bash
# Run configuration integration tests
node test-config-integration.js

# Should output:
# 🎉 All Configuration Tests Passed!
# Environment setup is working correctly
```

### 3. Start Application

```bash
# Load environment and start
source .env && npm start
```

## 🔐 Vault Setup (Production)

### Prerequisites

- HashiCorp Vault installed (`brew install vault` or similar)
- `jq` for JSON processing

### Setup Steps

1. **Initialize Vault**
   ```bash
   ./scripts/setup-vault.sh
   ```

2. **Test Connection**
   ```bash
   ./scripts/test-vault-connection.sh
   ```

3. **Use Vault Configuration**
   ```bash
   # Enable vault in environment
   echo "USE_VAULT_SECRETS=true" >> .env.local

   # Start application with vault
   source .env.local && npm start
   ```

## 🛠 Configuration Reference

### Application Settings

| Variable | Description | Default |
|----------|-------------|---------|
| `NODE_ENV` | Environment mode | `development` |
| `API_HOST` | API server host | `localhost` |
| `API_PORT` | API server port | `8000` |
| `API_VERSION` | API version | `v2` |

### Feature Flags

| Variable | Description | Default |
|----------|-------------|---------|
| `ENABLE_ARRIVAL_SEARCH` | Enable arrival-by search | `true` |
| `ENABLE_MULTI_CITY` | Enable multi-city booking | `true` |
| `ENABLE_PRICE_PREDICTION` | Enable price prediction | `false` |

### API Configuration

| Variable | Description | Required |
|----------|-------------|----------|
| `FLIGHT_API_KEY` | Primary flight API key | Development |
| `FLIGHT_API_SECRET` | Primary flight API secret | Development |
| `BACKUP_FLIGHT_API_KEY` | Backup flight API key | Optional |
| `BACKUP_FLIGHT_API_SECRET` | Backup flight API secret | Optional |

### Database Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_HOST` | PostgreSQL host | `localhost` |
| `DATABASE_PORT` | PostgreSQL port | `5432` |
| `DATABASE_NAME` | Database name | `flight_booking_dev` |
| `DATABASE_USER` | Database user | `postgres` |
| `DATABASE_PASSWORD` | Database password | `password` |

### Cache Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `CACHE_TTL_SEARCH_RESULTS` | Search cache TTL (seconds) | `300` |
| `CACHE_TTL_FLIGHT_DETAILS` | Flight details cache TTL | `600` |
| `REDIS_HOST` | Redis server host | `localhost` |
| `REDIS_PORT` | Redis server port | `6379` |

## 📊 Configuration Testing

### Run All Tests

```bash
# Configuration integration test
node test-config-integration.js

# Output verification
✅ Configuration initialized successfully
✅ Configuration validation passed
✅ Feature flags working correctly
✅ Configuration getters working
✅ Utility methods working
✅ Database URL generation working
✅ Configuration summary working
```

### Manual Verification

```javascript
// Test configuration loading
const { appConfig } = require('./config/app-config.js');

await appConfig.initialize();
console.log(appConfig.getSummary());
```

## 🔄 Configuration Refresh

The configuration system supports runtime refresh:

```javascript
// Refresh configuration (reloads from Vault/env)
await appConfig.refresh();

// Get updated configuration
const newConfig = appConfig.getAll();
```

## 🚨 Security Best Practices

### Development Environment

- ✅ Use `.env` for local development
- ✅ Never commit `.env` files to git
- ✅ Use development/test API keys only
- ✅ Set `USE_VAULT_SECRETS=false` for development

### Production Environment

- ✅ Use HashiCorp Vault for all secrets
- ✅ Set `USE_VAULT_SECRETS=true`
- ✅ Configure proper Vault authentication
- ✅ Use production API keys in Vault
- ✅ Enable audit logging in Vault

### Vault Secret Paths

```bash
# Flight API secrets
vault kv put flight-booking/apis/amadeus api_key="..." api_secret="..."
vault kv put flight-booking/apis/sabre api_key="..." api_secret="..."

# Database secrets
vault kv put flight-booking/database/primary host="..." password="..."
vault kv put flight-booking/database/redis host="..." password="..."

# Authentication secrets
vault kv put flight-booking/auth/jwt secret="..." expires_in="24h"

# Payment processor secrets
vault kv put flight-booking/payments/stripe public_key="..." secret_key="..."
vault kv put flight-booking/payments/paypal client_id="..." client_secret="..."
```

## 🐛 Troubleshooting

### Configuration Not Loading

1. **Check environment file exists**
   ```bash
   ls -la .env*
   ```

2. **Verify Node.js version**
   ```bash
   node -v  # Should be >= 14.0.0
   ```

3. **Test configuration manually**
   ```bash
   node test-config-integration.js
   ```

### Vault Connection Issues

1. **Check Vault status**
   ```bash
   vault status
   ```

2. **Test authentication**
   ```bash
   ./scripts/test-vault-connection.sh
   ```

3. **Verify environment variables**
   ```bash
   echo $VAULT_ADDR
   echo $VAULT_ROLE_ID
   ```

### Feature Flags Not Working

1. **Check feature flag values**
   ```javascript
   console.log(process.env.ENABLE_ARRIVAL_SEARCH);
   ```

2. **Verify configuration loading**
   ```javascript
   console.log(appConfig.get('features.arrivalSearch'));
   ```

## 📖 API Reference

### AppConfig Class

```javascript
const { appConfig } = require('./config/app-config.js');

// Initialize configuration
await appConfig.initialize();

// Get configuration values
const apiPort = appConfig.get('application.apiPort');
const dbConfig = appConfig.get('database.primary');

// Check feature flags
const isEnabled = appConfig.isFeatureEnabled('arrivalSearch');

// Utility methods
const isDev = appConfig.isDevelopment();
const isProd = appConfig.isProduction();

// Get database URLs
const dbUrl = appConfig.getDatabaseUrl();
const redisUrl = appConfig.getRedisUrl();

// Configuration summary
const summary = appConfig.getSummary();
```

### VaultIntegration Class

```javascript
const { vaultIntegration } = require('./config/vault-integration.js');

// Initialize vault
await vaultIntegration.initialize();

// Get specific secrets
const flightApiConfig = await vaultIntegration.getFlightApiConfig();
const dbConfig = await vaultIntegration.getDatabaseConfig();

// Get all configuration
const allConfig = await vaultIntegration.getAllConfig();

// Clear cache
vaultIntegration.clearCache();
```

## 🔄 Development Workflow

1. **Start Development**
   ```bash
   # Use local environment
   cp .env.example .env
   node test-config-integration.js
   npm run dev
   ```

2. **Test Changes**
   ```bash
   # Test configuration changes
   node test-config-integration.js
   npm test
   ```

3. **Deploy to Production**
   ```bash
   # Setup vault secrets
   ./scripts/setup-vault.sh
   ./scripts/test-vault-connection.sh

   # Deploy with vault configuration
   USE_VAULT_SECRETS=true npm start
   ```

## ✅ Environment Status

**Current Status**: Environment setup is fully configured and tested

- ✅ Configuration system working
- ✅ Environment variables loaded
- ✅ Feature flags operational
- ✅ Database connection configured
- ✅ Cache configuration ready
- ✅ Vault integration prepared (fallback to env vars)
- ✅ Integration tests passing

**Ready for**: Application development and flight search service integration