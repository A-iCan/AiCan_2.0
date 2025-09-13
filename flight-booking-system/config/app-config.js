/**
 * Application Configuration Manager
 * Integrates with Vault for secure secret management
 */

const { vaultIntegration } = require('./vault-integration');

class AppConfig {
    constructor() {
        this.config = null;
        this.initialized = false;
        this.logger = console;
    }

    /**
     * Initialize configuration system
     */
    async initialize(logger = console) {
        this.logger = logger;

        try {
            // Load environment variables first
            this.loadEnvironment();

            // Initialize vault integration
            const vaultEnabled = await vaultIntegration.initialize();

            if (vaultEnabled) {
                this.logger.info('🔐 Vault integration enabled');
                this.config = await vaultIntegration.getAllConfig();
            } else {
                this.logger.info('📄 Using environment variables only');
                this.config = this.createConfigFromEnv();
            }

            this.initialized = true;
            this.logger.info('✅ Application configuration initialized');

            return this.config;
        } catch (error) {
            this.logger.error('❌ Failed to initialize configuration:', error.message);

            // Fallback to environment variables
            this.logger.warn('🔄 Falling back to environment variables');
            this.config = this.createConfigFromEnv();
            this.initialized = true;

            return this.config;
        }
    }

    /**
     * Load environment variables from .env files
     */
    loadEnvironment() {
        try {
            require('dotenv').config();

            // Load vault-specific environment if exists
            const fs = require('fs');
            const path = require('path');

            const vaultEnvPath = path.join(process.cwd(), '.env.vault');
            if (fs.existsSync(vaultEnvPath)) {
                require('dotenv').config({ path: vaultEnvPath });
                this.logger.info('📋 Loaded vault environment variables');
            }

            const localEnvPath = path.join(process.cwd(), '.env.local');
            if (fs.existsSync(localEnvPath)) {
                require('dotenv').config({ path: localEnvPath });
                this.logger.info('📋 Loaded local environment variables');
            }
        } catch (error) {
            this.logger.warn('⚠️  Could not load .env files:', error.message);
        }
    }

    /**
     * Create configuration from environment variables
     */
    createConfigFromEnv() {
        return {
            application: {
                nodeEnv: process.env.NODE_ENV || 'development',
                apiHost: process.env.API_HOST || 'localhost',
                apiPort: parseInt(process.env.API_PORT) || 8000,
                apiVersion: process.env.API_VERSION || 'v2',
                debug: process.env.DEBUG || false,
                logLevel: process.env.LOG_LEVEL || 'info'
            },

            flightApi: {
                primary: {
                    provider: 'amadeus',
                    apiKey: process.env.FLIGHT_API_KEY || process.env.AMADEUS_API_KEY,
                    apiSecret: process.env.FLIGHT_API_SECRET || process.env.AMADEUS_API_SECRET,
                    endpoint: process.env.FLIGHT_API_URL || 'https://api.amadeus.com',
                    timeout: parseInt(process.env.FLIGHT_API_TIMEOUT) || 30000
                },
                backup: {
                    provider: 'sabre',
                    apiKey: process.env.BACKUP_FLIGHT_API_KEY || process.env.SABRE_API_KEY,
                    apiSecret: process.env.BACKUP_FLIGHT_API_SECRET || process.env.SABRE_API_SECRET,
                    endpoint: process.env.BACKUP_FLIGHT_API_URL || 'https://api.sabre.com'
                },
                useMock: process.env.USE_MOCK_FLIGHT_API === 'true',
                mockSeed: parseInt(process.env.MOCK_DATA_SEED) || 42
            },

            database: {
                primary: {
                    host: process.env.DATABASE_HOST || 'localhost',
                    port: parseInt(process.env.DATABASE_PORT) || 5432,
                    database: process.env.DATABASE_NAME || 'flight_booking_db',
                    username: process.env.DATABASE_USER || 'postgres',
                    password: process.env.DATABASE_PASSWORD || 'password',
                    url: process.env.DATABASE_URL,
                    timeout: parseInt(process.env.DATABASE_TIMEOUT) || 5000
                },
                redis: {
                    host: process.env.REDIS_HOST || 'localhost',
                    port: parseInt(process.env.REDIS_PORT) || 6379,
                    password: process.env.REDIS_PASSWORD,
                    database: parseInt(process.env.REDIS_DB) || 0,
                    url: process.env.REDIS_URL
                }
            },

            auth: {
                jwt: {
                    secret: process.env.JWT_SECRET || 'dev_secret_key_change_in_production',
                    expiresIn: process.env.JWT_EXPIRES_IN || '24h',
                    refreshExpiresIn: process.env.JWT_REFRESH_EXPIRES_IN || '7d'
                },
                encryption: {
                    key: process.env.ENCRYPTION_KEY || 'dev_encryption_key_32_characters_',
                    algorithm: process.env.ENCRYPTION_ALGORITHM || 'aes-256-gcm'
                }
            },

            payment: {
                stripe: {
                    publicKey: process.env.STRIPE_PUBLIC_KEY,
                    secretKey: process.env.STRIPE_SECRET_KEY,
                    webhookSecret: process.env.STRIPE_WEBHOOK_SECRET
                },
                paypal: {
                    clientId: process.env.PAYPAL_CLIENT_ID,
                    clientSecret: process.env.PAYPAL_CLIENT_SECRET,
                    mode: process.env.PAYPAL_MODE || 'sandbox'
                },
                useMock: process.env.USE_MOCK_PAYMENT === 'true'
            },

            services: {
                email: {
                    provider: process.env.EMAIL_SERVICE || 'console',
                    apiKey: process.env.EMAIL_API_KEY,
                    fromEmail: process.env.EMAIL_FROM || 'noreply@flightbooking.com',
                    fromName: process.env.EMAIL_FROM_NAME || 'Flight Booking System'
                },
                sms: {
                    provider: process.env.SMS_SERVICE || 'console',
                    accountSid: process.env.SMS_ACCOUNT_SID,
                    authToken: process.env.SMS_AUTH_TOKEN,
                    fromNumber: process.env.SMS_FROM_NUMBER || '+1234567890'
                }
            },

            features: {
                arrivalSearch: process.env.ENABLE_ARRIVAL_SEARCH === 'true',
                multiCity: process.env.ENABLE_MULTI_CITY === 'true',
                pricePrediction: process.env.ENABLE_PRICE_PREDICTION === 'true',
                savedCards: process.env.ENABLE_SAVED_CARDS === 'true',
                splitPayment: process.env.ENABLE_SPLIT_PAYMENT === 'true',
                smsNotifications: process.env.ENABLE_SMS_NOTIFICATIONS === 'true',
                pushNotifications: process.env.ENABLE_PUSH_NOTIFICATIONS === 'true'
            },

            cache: {
                ttl: {
                    searchResults: parseInt(process.env.CACHE_TTL_SEARCH_RESULTS) || 300,
                    flightDetails: parseInt(process.env.CACHE_TTL_FLIGHT_DETAILS) || 600,
                    userSessions: parseInt(process.env.CACHE_TTL_USER_SESSIONS) || 3600
                }
            },

            rateLimit: {
                windowMs: parseInt(process.env.RATE_LIMIT_WINDOW) || 900000,
                maxRequests: parseInt(process.env.RATE_LIMIT_MAX_REQUESTS) || 100,
                skipSuccessful: process.env.RATE_LIMIT_SKIP_SUCCESSFUL === 'true'
            },

            cors: {
                origins: process.env.CORS_ORIGINS ? process.env.CORS_ORIGINS.split(',') : ['http://localhost:3000'],
                credentials: process.env.CORS_CREDENTIALS === 'true'
            },

            monitoring: {
                sentry: {
                    dsn: process.env.SENTRY_DSN
                },
                newrelic: {
                    licenseKey: process.env.NEW_RELIC_LICENSE_KEY
                },
                prometheus: {
                    port: parseInt(process.env.PROMETHEUS_PORT) || 9090,
                    enabled: process.env.METRICS_ENABLED === 'true'
                }
            },

            health: {
                checkInterval: parseInt(process.env.HEALTH_CHECK_INTERVAL) || 30000,
                timeout: parseInt(process.env.HEALTH_CHECK_TIMEOUT) || 5000
            },

            logging: {
                level: process.env.LOG_LEVEL || 'info',
                format: process.env.LOG_FORMAT || 'json',
                file: process.env.LOG_FILE,
                verbose: process.env.VERBOSE_LOGGING === 'true'
            },

            ssl: {
                certPath: process.env.SSL_CERT_PATH,
                keyPath: process.env.SSL_KEY_PATH,
                forceHttps: process.env.FORCE_HTTPS === 'true'
            }
        };
    }

    /**
     * Get configuration value by path
     */
    get(path, defaultValue = null) {
        if (!this.initialized) {
            throw new Error('Configuration not initialized. Call initialize() first.');
        }

        const keys = path.split('.');
        let value = this.config;

        for (const key of keys) {
            if (value && typeof value === 'object' && key in value) {
                value = value[key];
            } else {
                return defaultValue;
            }
        }

        return value;
    }

    /**
     * Get all configuration
     */
    getAll() {
        if (!this.initialized) {
            throw new Error('Configuration not initialized. Call initialize() first.');
        }

        return this.config;
    }

    /**
     * Check if feature is enabled
     */
    isFeatureEnabled(featureName) {
        return this.get(`features.${featureName}`, false);
    }

    /**
     * Get database URL for connection
     */
    getDatabaseUrl() {
        const dbConfig = this.get('database.primary');

        if (dbConfig.url) {
            return dbConfig.url;
        }

        return `postgresql://${dbConfig.username}:${dbConfig.password}@${dbConfig.host}:${dbConfig.port}/${dbConfig.database}`;
    }

    /**
     * Get Redis URL for connection
     */
    getRedisUrl() {
        const redisConfig = this.get('database.redis');

        if (redisConfig.url) {
            return redisConfig.url;
        }

        let url = `redis://${redisConfig.host}:${redisConfig.port}`;
        if (redisConfig.password) {
            url = `redis://:${redisConfig.password}@${redisConfig.host}:${redisConfig.port}`;
        }

        if (redisConfig.database) {
            url += `/${redisConfig.database}`;
        }

        return url;
    }

    /**
     * Check if running in production
     */
    isProduction() {
        return this.get('application.nodeEnv') === 'production';
    }

    /**
     * Check if running in development
     */
    isDevelopment() {
        return this.get('application.nodeEnv') === 'development';
    }

    /**
     * Check if running in test
     */
    isTest() {
        return this.get('application.nodeEnv') === 'test';
    }

    /**
     * Refresh configuration from vault (if enabled)
     */
    async refresh() {
        if (!this.initialized) {
            throw new Error('Configuration not initialized. Call initialize() first.');
        }

        if (vaultIntegration.useVault) {
            this.logger.info('🔄 Refreshing configuration from vault');
            vaultIntegration.clearCache();
            this.config = await vaultIntegration.getAllConfig();
            this.logger.info('✅ Configuration refreshed');
        } else {
            this.logger.info('📄 Refreshing configuration from environment');
            this.loadEnvironment();
            this.config = this.createConfigFromEnv();
            this.logger.info('✅ Configuration refreshed');
        }

        return this.config;
    }

    /**
     * Validate required configuration
     */
    validate() {
        const required = [
            'application.nodeEnv',
            'application.apiPort'
        ];

        const missing = [];

        for (const path of required) {
            if (this.get(path) === null || this.get(path) === undefined) {
                missing.push(path);
            }
        }

        if (missing.length > 0) {
            throw new Error(`Missing required configuration: ${missing.join(', ')}`);
        }

        // Validate production-specific requirements
        if (this.isProduction()) {
            const productionRequired = [
                'auth.jwt.secret',
                'database.primary.password'
            ];

            const missingProd = [];

            for (const path of productionRequired) {
                const value = this.get(path);
                if (!value || value.includes('dev_') || value.includes('change_in_production')) {
                    missingProd.push(path);
                }
            }

            if (missingProd.length > 0) {
                throw new Error(`Production environment requires secure values for: ${missingProd.join(', ')}`);
            }
        }

        this.logger.info('✅ Configuration validation passed');
        return true;
    }

    /**
     * Get configuration summary for logging (without secrets)
     */
    getSummary() {
        const summary = {
            environment: this.get('application.nodeEnv'),
            apiVersion: this.get('application.apiVersion'),
            vaultEnabled: vaultIntegration.useVault,
            features: this.get('features'),
            providers: {
                flightApi: this.get('flightApi.primary.provider'),
                email: this.get('services.email.provider'),
                sms: this.get('services.sms.provider')
            }
        };

        return summary;
    }
}

// Export singleton instance
const appConfig = new AppConfig();

module.exports = {
    AppConfig,
    appConfig
};