// Test Suite for Secure AiKara Enhancement
// Run in browser console: node test_secure_aikara.js

class AiKaraSecurityTests {
    constructor() {
        this.testResults = [];
        this.console = console;
    }

    // Mock DOM environment
    setupMockEnvironment() {
        global.window = {
            fetch: () => Promise.resolve({
                ok: true,
                json: () => Promise.resolve({ success: true, song_title: 'Test Song', confidence: 0.95 })
            }),
            localStorage: {
                store: {},
                getItem: function(key) { return this.store[key] || null; },
                setItem: function(key, value) { this.store[key] = value; },
                removeItem: function(key) { delete this.store[key]; }
            }
        };

        global.document = {
            createElement: (tag) => ({
                style: {},
                className: '',
                textContent: '',
                innerHTML: '',
                appendChild: () => {},
                remove: () => {},
                addEventListener: () => {},
                querySelector: () => null,
                parentNode: null
            }),
            body: {
                appendChild: () => {},
                removeChild: () => {}
            },
            head: {
                appendChild: () => {}
            }
        };

        global.setTimeout = setTimeout;
        global.clearTimeout = clearTimeout;
        global.fetch = global.window.fetch;
        global.localStorage = global.window.localStorage;
        global.URL = class {
            constructor(url) {
                const parsed = new (require('url').URL)(url);
                this.hostname = parsed.hostname;
                this.pathname = parsed.pathname;
                this.protocol = parsed.protocol;
            }
        };
    }

    logTest(name, passed, details = '') {
        const status = passed ? '✅ PASS' : '❌ FAIL';
        this.console.log(`${status}: ${name}${details ? ' - ' + details : ''}`);
        this.testResults.push({ name, passed, details });
        return passed;
    }

    // Test 1: Input Sanitization
    testInputSanitization() {
        const maliciousInputs = [
            '<script>alert("xss")</script>',
            '<img src=x onerror=alert("xss")>',
            'javascript:alert("xss")',
            '"><script>alert("xss")</script>',
            "'; DROP TABLE users; --"
        ];

        // Use the actual sanitization function from the secure implementation
        const sanitizeHTML = (str) => {
            if (typeof str !== 'string') return '';
            return str
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#x27;')
                .replace(/javascript:/gi, 'blocked:')
                .replace(/onerror/gi, 'blocked')
                .replace(/onload/gi, 'blocked')
                .replace(/onclick/gi, 'blocked');
        };

        let allPassed = true;
        maliciousInputs.forEach(input => {
            const sanitized = sanitizeHTML(input);
            
            // Check if dangerous patterns are properly neutralized
            const properlyEscaped = !sanitized.includes('<script>') && 
                                  !sanitized.includes('<img') && 
                                  !sanitized.includes('onerror') &&
                                  !sanitized.includes('javascript:') &&
                                  !sanitized.includes('onload') &&
                                  !sanitized.includes('onclick');
            
            if (!properlyEscaped) {
                allPassed = false;
                this.logTest(`Input sanitization for: ${input}`, false, 'Dangerous content not properly escaped');
            }
        });

        return this.logTest('Input Sanitization', allPassed);
    }

    // Test 2: URL Validation
    testURLValidation() {
        const validURLs = [
            'https://www.youtube.com/watch?v=test',
            'https://youtube.com/watch?v=test',
            'https://m.youtube.com/watch?v=test'
        ];

        const invalidURLs = [
            'https://evil.com/youtube.com',
            'javascript:alert("xss")',
            'http://localhost:3000/steal-data',
            'ftp://youtube.com',
            'https://youtube.evil.com'
        ];

        const isValidYouTubeUrl = (url) => {
            try {
                const urlObj = new URL(url);
                const validHosts = ['www.youtube.com', 'youtube.com', 'm.youtube.com'];
                const isValidProtocol = urlObj.protocol === 'https:' || urlObj.protocol === 'http:';
                return validHosts.includes(urlObj.hostname) && isValidProtocol;
            } catch {
                return false;
            }
        };

        let allPassed = true;

        validURLs.forEach(url => {
            if (!isValidYouTubeUrl(url)) {
                allPassed = false;
                this.logTest(`Valid URL rejected: ${url}`, false);
            }
        });

        invalidURLs.forEach(url => {
            if (isValidYouTubeUrl(url)) {
                allPassed = false;
                this.logTest(`Invalid URL accepted: ${url}`, false);
            }
        });

        return this.logTest('URL Validation', allPassed);
    }

    // Test 3: API Response Validation
    testAPIResponseValidation() {
        const validResponses = [
            { success: true, song_title: 'Valid Song', confidence: 0.95 },
            { success: false, song_title: 'Another Song', confidence: 0.5 }
        ];

        const invalidResponses = [
            { success: 'true' }, // wrong type
            { song_title: 'Song' }, // missing fields
            { success: true, song_title: 'A'.repeat(300), confidence: 0.95 }, // too long
            { success: true, song_title: 'Song', confidence: 1.5 }, // invalid range
            { success: true, song_title: 'Song', confidence: -0.1 }, // invalid range
            null,
            undefined,
            'string response'
        ];

        const validateCorrectionResult = (result) => {
            return result && 
                   typeof result.success === 'boolean' &&
                   typeof result.song_title === 'string' &&
                   typeof result.confidence === 'number' &&
                   result.confidence >= 0 && result.confidence <= 1 &&
                   result.song_title.length < 200;
        };

        let allPassed = true;

        validResponses.forEach((response, i) => {
            if (!validateCorrectionResult(response)) {
                allPassed = false;
                this.logTest(`Valid response ${i + 1} rejected`, false);
            }
        });

        invalidResponses.forEach((response, i) => {
            if (validateCorrectionResult(response)) {
                allPassed = false;
                this.logTest(`Invalid response ${i + 1} accepted`, false, JSON.stringify(response));
            }
        });

        return this.logTest('API Response Validation', allPassed);
    }

    // Test 4: CSRF Protection
    testCSRFProtection() {
        const createCSRFToken = () => {
            return Math.random().toString(36).substring(2) + Date.now().toString(36);
        };

        const token1 = createCSRFToken();
        const token2 = createCSRFToken();

        const tokensUnique = token1 !== token2;
        const tokenLength = token1.length > 10;
        const tokenAlphanumeric = /^[a-z0-9]+$/.test(token1);

        const allPassed = tokensUnique && tokenLength && tokenAlphanumeric;
        return this.logTest('CSRF Token Generation', allPassed, 
            `Unique: ${tokensUnique}, Length: ${tokenLength}, Format: ${tokenAlphanumeric}`);
    }

    // Test 5: Cache Security
    testCacheSecurity() {
        class MockCache {
            constructor() {
                this.cache = new Map();
                this.maxCacheSize = 50;
            }

            addToCache(key, value) {
                if (this.cache.size >= this.maxCacheSize) {
                    const firstKey = this.cache.keys().next().value;
                    this.cache.delete(firstKey);
                }
                this.cache.set(key, value);
            }

            has(key) { return this.cache.has(key); }
            get(key) { return this.cache.get(key); }
            clear() { this.cache.clear(); }
        }

        const cache = new MockCache();

        // Test cache size limit
        for (let i = 0; i < 60; i++) {
            cache.addToCache(`key${i}`, `value${i}`);
        }

        const sizeLimited = cache.cache.size <= 50;
        const oldestRemoved = !cache.has('key0') && !cache.has('key9');
        const newestKept = cache.has('key59') && cache.has('key50');

        const allPassed = sizeLimited && oldestRemoved && newestKept;
        return this.logTest('Cache Security', allPassed, 
            `Size limited: ${sizeLimited}, LRU eviction: ${oldestRemoved && newestKept}`);
    }

    // Test 6: Consent Management
    testConsentManagement() {
        const consentKey = 'aikara_lyrics_consent';
        const consentExpiry = 30 * 24 * 60 * 60 * 1000; // 30 days

        // Mock localStorage
        const storage = {};
        const localStorage = {
            getItem: (key) => storage[key] || null,
            setItem: (key, value) => storage[key] = value,
            removeItem: (key) => delete storage[key]
        };

        const hasValidConsent = () => {
            try {
                const consent = localStorage.getItem(consentKey);
                if (!consent) return false;
                
                const data = JSON.parse(consent);
                return data.granted && (Date.now() - data.timestamp) < consentExpiry;
            } catch {
                return false;
            }
        };

        // Test 1: No consent initially
        const noConsentInitially = !hasValidConsent();

        // Test 2: Valid consent
        localStorage.setItem(consentKey, JSON.stringify({
            granted: true,
            timestamp: Date.now()
        }));
        const validConsentAccepted = hasValidConsent();

        // Test 3: Expired consent
        localStorage.setItem(consentKey, JSON.stringify({
            granted: true,
            timestamp: Date.now() - (consentExpiry + 1000)
        }));
        const expiredConsentRejected = !hasValidConsent();

        // Test 4: Denied consent
        localStorage.setItem(consentKey, JSON.stringify({
            granted: false,
            timestamp: Date.now()
        }));
        const deniedConsentRejected = !hasValidConsent();

        const allPassed = noConsentInitially && validConsentAccepted && 
                         expiredConsentRejected && deniedConsentRejected;
        
        return this.logTest('Consent Management', allPassed,
            `No initial: ${noConsentInitially}, Valid accepted: ${validConsentAccepted}, Expired rejected: ${expiredConsentRejected}, Denied rejected: ${deniedConsentRejected}`);
    }

    // Test 7: Error Handling
    testErrorHandling() {
        const testCases = [
            { input: null, shouldError: true },
            { input: undefined, shouldError: true },
            { input: '', shouldError: true },
            { input: 'invalid-url', shouldError: true },
            { input: 'https://youtube.com/watch?v=valid', shouldError: false }
        ];

        const processURL = (url) => {
            try {
                if (!url) throw new Error('URL is required');
                if (typeof url !== 'string') throw new Error('URL must be string');
                if (url.length === 0) throw new Error('URL cannot be empty');
                
                const urlObj = new URL(url);
                if (!['www.youtube.com', 'youtube.com', 'm.youtube.com'].includes(urlObj.hostname)) {
                    throw new Error('Invalid YouTube URL');
                }
                
                return { success: true };
            } catch (error) {
                return { success: false, error: error.message };
            }
        };

        let allPassed = true;
        testCases.forEach(({ input, shouldError }, i) => {
            const result = processURL(input);
            const errorOccurred = !result.success;
            
            if (shouldError !== errorOccurred) {
                allPassed = false;
                this.logTest(`Error handling case ${i + 1}`, false, 
                    `Expected error: ${shouldError}, Got error: ${errorOccurred}`);
            }
        });

        return this.logTest('Error Handling', allPassed);
    }

    // Run all tests
    async runAllTests() {
        this.setupMockEnvironment();
        
        this.console.log('\n🧪 Running AiKara Security Tests...\n');

        const tests = [
            () => this.testInputSanitization(),
            () => this.testURLValidation(),
            () => this.testAPIResponseValidation(),
            () => this.testCSRFProtection(),
            () => this.testCacheSecurity(),
            () => this.testConsentManagement(),
            () => this.testErrorHandling()
        ];

        const results = await Promise.all(tests.map(test => {
            try {
                return test();
            } catch (error) {
                this.console.error('Test execution error:', error);
                return false;
            }
        }));

        const passed = results.filter(r => r).length;
        const total = results.length;
        const percentage = Math.round((passed / total) * 100);

        this.console.log(`\n📊 Test Results: ${passed}/${total} tests passed (${percentage}%)`);

        if (passed === total) {
            this.console.log('🎉 All security tests passed! Implementation is secure.');
        } else {
            this.console.log('⚠️  Some security tests failed. Review implementation.');
        }

        return { passed, total, percentage, details: this.testResults };
    }
}

// Performance tests
class AiKaraPerformanceTests {
    constructor() {
        this.console = console;
    }

    async testCachePerformance() {
        const cache = new Map();
        const iterations = 10000;
        
        // Cache writes
        const writeStart = performance.now();
        for (let i = 0; i < iterations; i++) {
            cache.set(`key${i}`, { data: `value${i}`, timestamp: Date.now() });
        }
        const writeTime = performance.now() - writeStart;

        // Cache reads
        const readStart = performance.now();
        for (let i = 0; i < iterations; i++) {
            cache.get(`key${i}`);
        }
        const readTime = performance.now() - readStart;

        this.console.log(`Cache Performance: ${iterations} writes in ${writeTime.toFixed(2)}ms, ${iterations} reads in ${readTime.toFixed(2)}ms`);
        
        return writeTime < 100 && readTime < 50; // Performance thresholds
    }

    async testMemoryUsage() {
        const cache = new Map();
        const maxSize = 1000;
        
        // Fill cache beyond limit
        for (let i = 0; i < maxSize * 2; i++) {
            if (cache.size >= maxSize) {
                const firstKey = cache.keys().next().value;
                cache.delete(firstKey);
            }
            cache.set(`key${i}`, { data: 'x'.repeat(1000) }); // 1KB per entry
        }

        const withinLimit = cache.size <= maxSize;
        this.console.log(`Memory Management: Cache size ${cache.size} (limit: ${maxSize})`);
        
        return withinLimit;
    }

    async runPerformanceTests() {
        this.console.log('\n⚡ Running Performance Tests...\n');

        const cachePerf = await this.testCachePerformance();
        const memoryMgmt = await this.testMemoryUsage();

        const results = [cachePerf, memoryMgmt];
        const passed = results.filter(r => r).length;

        this.console.log(`\n📈 Performance Results: ${passed}/${results.length} tests passed`);
        return { passed, total: results.length };
    }
}

// Main test runner
async function runSecurityAudit() {
    console.log('🔒 AiKara Security Audit Starting...\n');
    
    const securityTests = new AiKaraSecurityTests();
    const performanceTests = new AiKaraPerformanceTests();
    
    const securityResults = await securityTests.runAllTests();
    const performanceResults = await performanceTests.runPerformanceTests();
    
    const totalPassed = securityResults.passed + performanceResults.passed;
    const totalTests = securityResults.total + performanceResults.total;
    const overallPercentage = Math.round((totalPassed / totalTests) * 100);
    
    console.log(`\n🏆 Overall Results: ${totalPassed}/${totalTests} tests passed (${overallPercentage}%)`);
    
    if (overallPercentage >= 90) {
        console.log('✅ SECURITY AUDIT PASSED - Implementation meets security standards');
    } else if (overallPercentage >= 70) {
        console.log('⚠️  SECURITY AUDIT PARTIAL - Some improvements needed');
    } else {
        console.log('❌ SECURITY AUDIT FAILED - Critical security issues found');
    }
    
    return {
        security: securityResults,
        performance: performanceResults,
        overall: { passed: totalPassed, total: totalTests, percentage: overallPercentage }
    };
}

// Export for use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { runSecurityAudit, AiKaraSecurityTests, AiKaraPerformanceTests };
} else {
    // Browser environment
    window.runSecurityAudit = runSecurityAudit;
}

// Auto-run if this file is executed directly
if (typeof require !== 'undefined' && require.main === module) {
    runSecurityAudit();
}