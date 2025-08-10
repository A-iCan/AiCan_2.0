// AiKara Production Configuration
// This file contains environment-specific settings for the secure AiKara enhancement

const AiKaraProductionConfig = {
    // Environment Settings
    environment: 'production',
    debug: false,
    
    // API Configuration
    api: {
        endpoint: 'https://api.aikara.com/correct-lyrics',
        backup_endpoint: 'https://backup-api.aikara.com/correct-lyrics',
        timeout: 10000,
        max_retries: 3,
        retry_delay: 1000
    },
    
    // Security Settings
    security: {
        csrf_token_length: 32,
        consent_expiry_days: 30,
        https_only: true,
        validate_ssl: true,
        allowed_origins: [
            'https://youtube.com',
            'https://www.youtube.com',
            'https://m.youtube.com'
        ]
    },
    
    // Performance Settings
    performance: {
        cache_max_size: 100,
        cache_ttl: 3600000, // 1 hour
        notification_timeout: 5000,
        max_concurrent_requests: 3,
        debounce_delay: 500
    },
    
    // UI Configuration
    ui: {
        notification_position: 'top-right',
        control_panel_position: 'bottom-left',
        animation_duration: 300,
        theme: 'auto', // 'light', 'dark', 'auto'
        compact_mode: false
    },
    
    // Feature Flags
    features: {
        auto_correction: true,
        manual_trigger: true,
        batch_processing: false,
        offline_mode: false,
        analytics: true,
        error_reporting: true
    },
    
    // Target Configuration
    targets: {
        paths: [
            '/api/process',
            '/process-video',
            '/karaoke/process',
            '/youtube/process'
        ],
        hosts: [
            'localhost',
            'aikara.local',
            'karaoke.local'
        ]
    },
    
    // Monitoring
    monitoring: {
        enable_telemetry: true,
        performance_tracking: true,
        error_tracking: true,
        user_analytics: false, // Privacy-focused
        health_check_interval: 30000
    },
    
    // Content Settings
    content: {
        supported_languages: ['vi', 'en'],
        confidence_threshold: 0.7,
        max_song_title_length: 200,
        max_lyrics_length: 10000
    }
};

// Environment-specific overrides
const AiKaraEnvironments = {
    development: {
        debug: true,
        api: {
            endpoint: 'http://localhost:3002/correct-lyrics',
            timeout: 30000
        },
        security: {
            https_only: false,
            validate_ssl: false
        },
        monitoring: {
            enable_telemetry: false
        }
    },
    
    staging: {
        debug: true,
        api: {
            endpoint: 'https://staging-api.aikara.com/correct-lyrics',
            timeout: 15000
        },
        performance: {
            cache_max_size: 50
        },
        monitoring: {
            user_analytics: true
        }
    },
    
    production: {
        debug: false,
        security: {
            https_only: true,
            validate_ssl: true
        },
        monitoring: {
            enable_telemetry: true,
            performance_tracking: true,
            error_tracking: true
        }
    }
};

// Configuration loader
function loadAiKaraConfig(environment = 'production') {
    const baseConfig = AiKaraProductionConfig;
    const envOverrides = AiKaraEnvironments[environment] || {};
    
    // Deep merge configuration
    return deepMerge(baseConfig, envOverrides);
}

// Deep merge utility
function deepMerge(target, source) {
    const result = { ...target };
    
    for (const key in source) {
        if (source[key] && typeof source[key] === 'object' && !Array.isArray(source[key])) {
            result[key] = deepMerge(target[key] || {}, source[key]);
        } else {
            result[key] = source[key];
        }
    }
    
    return result;
}

// Configuration validator
function validateAiKaraConfig(config) {
    const errors = [];
    
    // Validate API endpoint
    if (!config.api.endpoint || !config.api.endpoint.startsWith('http')) {
        errors.push('Invalid API endpoint');
    }
    
    // Validate security settings
    if (config.environment === 'production' && !config.security.https_only) {
        errors.push('HTTPS required in production');
    }
    
    // Validate performance settings
    if (config.performance.cache_max_size < 1 || config.performance.cache_max_size > 1000) {
        errors.push('Invalid cache size');
    }
    
    // Validate timeout settings
    if (config.api.timeout < 1000 || config.api.timeout > 60000) {
        errors.push('Invalid timeout setting');
    }
    
    return {
        valid: errors.length === 0,
        errors
    };
}

// Export for browser and Node.js
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        AiKaraProductionConfig,
        AiKaraEnvironments,
        loadAiKaraConfig,
        validateAiKaraConfig
    };
} else {
    window.AiKaraConfig = {
        config: AiKaraProductionConfig,
        environments: AiKaraEnvironments,
        load: loadAiKaraConfig,
        validate: validateAiKaraConfig
    };
}

// Auto-detect environment
if (typeof window !== 'undefined') {
    const hostname = window.location.hostname;
    let environment = 'production';
    
    if (hostname === 'localhost' || hostname.includes('local')) {
        environment = 'development';
    } else if (hostname.includes('staging') || hostname.includes('dev')) {
        environment = 'staging';
    }
    
    // Set global config
    window.AIKARA_CONFIG = loadAiKaraConfig(environment);
    
    // Validate configuration
    const validation = validateAiKaraConfig(window.AIKARA_CONFIG);
    if (!validation.valid) {
        console.error('[AiKara Config] Validation errors:', validation.errors);
    } else {
        console.log(`[AiKara Config] Loaded ${environment} configuration`);
    }
}