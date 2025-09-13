/**
 * Vault Integration Module for Flight Booking System
 * Handles secure retrieval of secrets from HashiCorp Vault
 */

const https = require('https');
const http = require('http');
const fs = require('fs');
const path = require('path');

class VaultIntegration {
    constructor(options = {}) {
        this.vaultAddr = options.vaultAddr || process.env.VAULT_ADDR || 'http://localhost:8200';
        this.roleId = options.roleId || process.env.VAULT_ROLE_ID;
        this.secretId = options.secretId || process.env.VAULT_SECRET_ID;
        this.mountPath = options.mountPath || process.env.VAULT_MOUNT_PATH || 'flight-booking';
        this.useVault = options.useVault !== false && (process.env.USE_VAULT_SECRETS === 'true');

        this.token = null;
        this.tokenExpiry = null;
        this.secretsCache = new Map();
        this.cacheExpiry = new Map();
        this.cacheTtl = options.cacheTtl || 300000; // 5 minutes default

        // Initialize logger
        this.logger = options.logger || console;
    }

    /**
     * Initialize the vault integration and authenticate
     */
    async initialize() {
        if (!this.useVault) {
            this.logger.info('Vault integration disabled, using environment variables');
            return false;
        }

        if (!this.roleId || !this.secretId) {
            this.logger.warn('Vault credentials not found, falling back to environment variables');
            this.useVault = false;
            return false;
        }

        try {
            await this.authenticate();
            this.logger.info('Vault integration initialized successfully');
            return true;
        } catch (error) {
            this.logger.error('Failed to initialize vault integration:', error.message);
            this.useVault = false;
            return false;
        }
    }

    /**
     * Authenticate with vault using AppRole
     */
    async authenticate() {
        const authData = {
            role_id: this.roleId,
            secret_id: this.secretId
        };

        try {
            const response = await this.makeRequest('POST', '/v1/auth/approle/login', authData);

            if (response.auth && response.auth.client_token) {
                this.token = response.auth.client_token;
                this.tokenExpiry = new Date(Date.now() + (response.auth.lease_duration * 1000));

                this.logger.info('Vault authentication successful');
                return this.token;
            }

            throw new Error('Authentication failed: Invalid response');
        } catch (error) {
            this.logger.error('Vault authentication failed:', error.message);
            throw error;
        }
    }

    /**
     * Check if token is still valid
     */
    isTokenValid() {
        return this.token && this.tokenExpiry && new Date() < this.tokenExpiry;
    }

    /**
     * Get a secret from vault or cache
     */
    async getSecret(secretPath, fallbackEnvKey = null) {
        // If vault is disabled, use environment variables
        if (!this.useVault) {
            if (fallbackEnvKey && process.env[fallbackEnvKey]) {
                return process.env[fallbackEnvKey];
            }
            return null;
        }

        // Check cache first
        const cacheKey = secretPath;
        const cached = this.secretsCache.get(cacheKey);
        const cacheExp = this.cacheExpiry.get(cacheKey);

        if (cached && cacheExp && new Date() < cacheExp) {
            return cached;
        }

        // Ensure we have a valid token
        if (!this.isTokenValid()) {
            await this.authenticate();
        }

        try {
            const response = await this.makeRequest('GET', `/v1/${this.mountPath}/data/${secretPath}`, null, {
                'X-Vault-Token': this.token
            });

            if (response.data && response.data.data) {
                const secretData = response.data.data;

                // Cache the result
                this.secretsCache.set(cacheKey, secretData);
                this.cacheExpiry.set(cacheKey, new Date(Date.now() + this.cacheTtl));

                return secretData;
            }

            throw new Error(`Secret not found: ${secretPath}`);
        } catch (error) {
            this.logger.error(`Failed to retrieve secret ${secretPath}:`, error.message);

            // Fallback to environment variable if provided
            if (fallbackEnvKey && process.env[fallbackEnvKey]) {
                this.logger.warn(`Using fallback environment variable: ${fallbackEnvKey}`);
                return { [fallbackEnvKey]: process.env[fallbackEnvKey] };
            }

            throw error;
        }
    }

    /**
     * Get flight API configuration
     */
    async getFlightApiConfig() {
        try {
            const amadeusSecrets = await this.getSecret('apis/amadeus');
            const sabreSecrets = await this.getSecret('apis/sabre');

            return {
                primary: {
                    provider: 'amadeus',
                    apiKey: amadeusSecrets.api_key,
                    apiSecret: amadeusSecrets.api_secret,
                    endpoint: amadeusSecrets.endpoint
                },
                backup: {
                    provider: 'sabre',
                    apiKey: sabreSecrets.api_key,
                    apiSecret: sabreSecrets.api_secret,
                    endpoint: sabreSecrets.endpoint
                }
            };
        } catch (error) {
            this.logger.error('Failed to get flight API config:', error.message);

            // Fallback to environment variables
            return {
                primary: {
                    provider: 'amadeus',
                    apiKey: process.env.FLIGHT_API_KEY || process.env.AMADEUS_API_KEY,
                    apiSecret: process.env.FLIGHT_API_SECRET || process.env.AMADEUS_API_SECRET,
                    endpoint: process.env.FLIGHT_API_URL || 'https://api.amadeus.com'
                },
                backup: {
                    provider: 'sabre',
                    apiKey: process.env.BACKUP_FLIGHT_API_KEY || process.env.SABRE_API_KEY,
                    apiSecret: process.env.BACKUP_FLIGHT_API_SECRET || process.env.SABRE_API_SECRET,
                    endpoint: process.env.BACKUP_FLIGHT_API_URL || 'https://api.sabre.com'
                }
            };
        }
    }

    /**
     * Get database configuration
     */
    async getDatabaseConfig() {
        try {
            const dbSecrets = await this.getSecret('database/primary');
            const redisSecrets = await this.getSecret('database/redis');

            return {
                primary: {
                    host: dbSecrets.host,
                    port: parseInt(dbSecrets.port),
                    database: dbSecrets.database,
                    username: dbSecrets.username,
                    password: dbSecrets.password
                },
                redis: {
                    host: redisSecrets.host,
                    port: parseInt(redisSecrets.port),
                    password: redisSecrets.password,
                    database: parseInt(redisSecrets.database)
                }
            };
        } catch (error) {
            this.logger.error('Failed to get database config:', error.message);

            // Fallback to environment variables
            return {
                primary: {
                    host: process.env.DATABASE_HOST || 'localhost',
                    port: parseInt(process.env.DATABASE_PORT) || 5432,
                    database: process.env.DATABASE_NAME || 'flight_booking_db',
                    username: process.env.DATABASE_USER || 'postgres',
                    password: process.env.DATABASE_PASSWORD || 'password'
                },
                redis: {
                    host: process.env.REDIS_HOST || 'localhost',
                    port: parseInt(process.env.REDIS_PORT) || 6379,
                    password: process.env.REDIS_PASSWORD,
                    database: parseInt(process.env.REDIS_DB) || 0
                }
            };
        }
    }

    /**
     * Get JWT configuration
     */
    async getJwtConfig() {
        try {
            const jwtSecrets = await this.getSecret('auth/jwt');

            return {
                secret: jwtSecrets.secret,
                expiresIn: jwtSecrets.expires_in,
                refreshExpiresIn: jwtSecrets.refresh_expires_in
            };
        } catch (error) {
            this.logger.error('Failed to get JWT config:', error.message);

            // Fallback to environment variables
            return {
                secret: process.env.JWT_SECRET || 'dev_secret_key_change_in_production',
                expiresIn: process.env.JWT_EXPIRES_IN || '24h',
                refreshExpiresIn: process.env.JWT_REFRESH_EXPIRES_IN || '7d'
            };
        }
    }

    /**
     * Get payment processor configuration
     */
    async getPaymentConfig() {
        try {
            const stripeSecrets = await this.getSecret('payments/stripe');
            const paypalSecrets = await this.getSecret('payments/paypal');

            return {
                stripe: {
                    publicKey: stripeSecrets.public_key,
                    secretKey: stripeSecrets.secret_key,
                    webhookSecret: stripeSecrets.webhook_secret
                },
                paypal: {
                    clientId: paypalSecrets.client_id,
                    clientSecret: paypalSecrets.client_secret,
                    mode: paypalSecrets.mode
                }
            };
        } catch (error) {
            this.logger.error('Failed to get payment config:', error.message);

            // Fallback to environment variables
            return {
                stripe: {
                    publicKey: process.env.STRIPE_PUBLIC_KEY,
                    secretKey: process.env.STRIPE_SECRET_KEY,
                    webhookSecret: process.env.STRIPE_WEBHOOK_SECRET
                },
                paypal: {
                    clientId: process.env.PAYPAL_CLIENT_ID,
                    clientSecret: process.env.PAYPAL_CLIENT_SECRET,
                    mode: process.env.PAYPAL_MODE || 'sandbox'
                }
            };
        }
    }

    /**
     * Get external services configuration
     */
    async getServicesConfig() {
        try {
            const emailSecrets = await this.getSecret('services/email');
            const smsSecrets = await this.getSecret('services/sms');

            return {
                email: {
                    provider: emailSecrets.provider,
                    apiKey: emailSecrets.api_key,
                    fromEmail: emailSecrets.from_email
                },
                sms: {
                    provider: smsSecrets.provider,
                    accountSid: smsSecrets.account_sid,
                    authToken: smsSecrets.auth_token,
                    fromNumber: smsSecrets.from_number
                }
            };
        } catch (error) {
            this.logger.error('Failed to get services config:', error.message);

            // Fallback to environment variables
            return {
                email: {
                    provider: process.env.EMAIL_SERVICE || 'console',
                    apiKey: process.env.EMAIL_API_KEY,
                    fromEmail: process.env.EMAIL_FROM || 'noreply@flightbooking.com'
                },
                sms: {
                    provider: process.env.SMS_SERVICE || 'console',
                    accountSid: process.env.SMS_ACCOUNT_SID,
                    authToken: process.env.SMS_AUTH_TOKEN,
                    fromNumber: process.env.SMS_FROM_NUMBER
                }
            };
        }
    }

    /**
     * Get monitoring configuration
     */
    async getMonitoringConfig() {
        try {
            const sentrySecrets = await this.getSecret('monitoring/sentry');
            const newrelicSecrets = await this.getSecret('monitoring/newrelic');

            return {
                sentry: {
                    dsn: sentrySecrets.dsn
                },
                newrelic: {
                    licenseKey: newrelicSecrets.license_key
                }
            };
        } catch (error) {
            this.logger.error('Failed to get monitoring config:', error.message);

            // Fallback to environment variables
            return {
                sentry: {
                    dsn: process.env.SENTRY_DSN
                },
                newrelic: {
                    licenseKey: process.env.NEW_RELIC_LICENSE_KEY
                }
            };
        }
    }

    /**
     * Get all configuration at once
     */
    async getAllConfig() {
        const [
            flightApi,
            database,
            jwt,
            payment,
            services,
            monitoring
        ] = await Promise.all([
            this.getFlightApiConfig(),
            this.getDatabaseConfig(),
            this.getJwtConfig(),
            this.getPaymentConfig(),
            this.getServicesConfig(),
            this.getMonitoringConfig()
        ]);

        return {
            flightApi,
            database,
            jwt,
            payment,
            services,
            monitoring,
            application: {
                nodeEnv: process.env.NODE_ENV || 'development',
                apiHost: process.env.API_HOST || 'localhost',
                apiPort: parseInt(process.env.API_PORT) || 8000,
                apiVersion: process.env.API_VERSION || 'v2'
            }
        };
    }

    /**
     * Clear secrets cache
     */
    clearCache() {
        this.secretsCache.clear();
        this.cacheExpiry.clear();
        this.logger.info('Secrets cache cleared');
    }

    /**
     * Make HTTP request to vault
     */
    makeRequest(method, path, data = null, headers = {}) {
        return new Promise((resolve, reject) => {
            const url = new URL(this.vaultAddr + path);
            const isHttps = url.protocol === 'https:';
            const client = isHttps ? https : http;

            const options = {
                hostname: url.hostname,
                port: url.port || (isHttps ? 443 : 80),
                path: url.pathname,
                method: method,
                headers: {
                    'Content-Type': 'application/json',
                    ...headers
                },
                timeout: 10000 // 10 second timeout
            };

            const req = client.request(options, (res) => {
                let body = '';
                res.on('data', (chunk) => body += chunk);
                res.on('end', () => {
                    try {
                        const parsed = JSON.parse(body);
                        if (res.statusCode >= 200 && res.statusCode < 300) {
                            resolve(parsed);
                        } else {
                            reject(new Error(`HTTP ${res.statusCode}: ${body}`));
                        }
                    } catch (error) {
                        reject(new Error(`JSON parse error: ${error.message}`));
                    }
                });
            });

            req.on('error', (error) => {
                reject(new Error(`Request failed: ${error.message}`));
            });

            req.on('timeout', () => {
                req.destroy();
                reject(new Error('Request timeout'));
            });

            if (data) {
                req.write(JSON.stringify(data));
            }

            req.end();
        });
    }
}

// Export singleton instance
const vaultIntegration = new VaultIntegration();

module.exports = {
    VaultIntegration,
    vaultIntegration
};