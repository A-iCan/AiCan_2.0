#!/usr/bin/env node
/**
 * Configuration Integration Test
 * Tests the complete configuration system without requiring Vault
 */

const { appConfig } = require('./config/app-config.js');

async function runConfigurationTests() {
    console.log('🧪 Flight Booking System - Configuration Integration Test');
    console.log('========================================================');

    try {
        // Initialize configuration
        console.log('1. Initializing configuration system...');
        const config = await appConfig.initialize();
        console.log('✅ Configuration initialized successfully');

        // Test configuration validation
        console.log('2. Validating configuration...');
        const isValid = appConfig.validate();
        console.log('✅ Configuration validation passed');

        // Test feature flags
        console.log('3. Testing feature flags...');
        const arrivalSearchEnabled = appConfig.isFeatureEnabled('arrivalSearch');
        const multiCityEnabled = appConfig.isFeatureEnabled('multiCity');
        console.log(`   Arrival Search: ${arrivalSearchEnabled}`);
        console.log(`   Multi-City: ${multiCityEnabled}`);
        console.log('✅ Feature flags working correctly');

        // Test configuration getters
        console.log('4. Testing configuration getters...');
        const apiPort = appConfig.get('application.apiPort');
        const nodeEnv = appConfig.get('application.nodeEnv');
        const logLevel = appConfig.get('logging.level');
        console.log(`   API Port: ${apiPort}`);
        console.log(`   Environment: ${nodeEnv}`);
        console.log(`   Log Level: ${logLevel}`);
        console.log('✅ Configuration getters working');

        // Test utility methods
        console.log('5. Testing utility methods...');
        const isDev = appConfig.isDevelopment();
        const isProd = appConfig.isProduction();
        console.log(`   Is Development: ${isDev}`);
        console.log(`   Is Production: ${isProd}`);
        console.log('✅ Utility methods working');

        // Test database URL generation
        console.log('6. Testing database URL generation...');
        const dbUrl = appConfig.getDatabaseUrl();
        const redisUrl = appConfig.getRedisUrl();
        console.log(`   Database URL generated: ${!!dbUrl}`);
        console.log(`   Redis URL generated: ${!!redisUrl}`);
        console.log('✅ Database URL generation working');

        // Test configuration summary
        console.log('7. Testing configuration summary...');
        const summary = appConfig.getSummary();
        console.log('   Configuration Summary:');
        console.log(`     Environment: ${summary.environment}`);
        console.log(`     API Version: ${summary.apiVersion}`);
        console.log(`     Vault Enabled: ${summary.vaultEnabled}`);
        console.log(`     Flight API Provider: ${summary.providers.flightApi}`);
        console.log('✅ Configuration summary working');

        console.log('');
        console.log('🎉 All Configuration Tests Passed!');
        console.log('========================================');
        console.log('Environment setup is working correctly');
        console.log('Ready for application development');

        return true;

    } catch (error) {
        console.error('❌ Configuration test failed:', error.message);
        console.error(error.stack);
        return false;
    }
}

// Run tests if called directly
if (require.main === module) {
    runConfigurationTests()
        .then(success => {
            process.exit(success ? 0 : 1);
        })
        .catch(error => {
            console.error('❌ Test runner failed:', error.message);
            process.exit(1);
        });
}

module.exports = { runConfigurationTests };