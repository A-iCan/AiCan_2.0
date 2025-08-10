// AiKara Automation - Secure Implementation
(function() {
    'use strict';
    
    // Load configuration from external config file or use defaults
    const CONFIG = window.AIKARA_CONFIG || {
        API_ENDPOINT: 'https://api.aikara.com/correct-lyrics',
        NOTIFICATION_TIMEOUT: 5000,
        MAX_RETRIES: 3,
        REQUEST_TIMEOUT: 10000
    };
    
    // Utility functions for security
    const SecurityUtils = {
        sanitizeHTML: (str) => {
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
        },
        
        isValidYouTubeUrl: (url) => {
            try {
                const urlObj = new URL(url);
                const validHosts = ['www.youtube.com', 'youtube.com', 'm.youtube.com'];
                const isValidProtocol = urlObj.protocol === 'https:' || urlObj.protocol === 'http:';
                return validHosts.includes(urlObj.hostname) && isValidProtocol;
            } catch {
                return false;
            }
        },
        
        validateCorrectionResult: (result) => {
            return result && 
                   typeof result.success === 'boolean' &&
                   typeof result.song_title === 'string' &&
                   typeof result.confidence === 'number' &&
                   result.confidence >= 0 && result.confidence <= 1 &&
                   result.song_title.length < 200;
        },
        
        createCSRFToken: () => {
            return Math.random().toString(36).substring(2) + Date.now().toString(36);
        }
    };
    
    // Network utilities with security
    const NetworkUtils = {
        async fetchWithTimeout(url, options = {}, timeout = CONFIG.REQUEST_TIMEOUT) {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), timeout);
            
            try {
                const response = await fetch(url, {
                    ...options,
                    signal: controller.signal
                });
                clearTimeout(timeoutId);
                return response;
            } catch (error) {
                clearTimeout(timeoutId);
                if (error.name === 'AbortError') {
                    throw new Error('Request timeout');
                }
                throw error;
            }
        }
    };
    
    // Secure notification system
    class SecureNotificationManager {
        constructor() {
            this.notifications = new Set();
            this.maxNotifications = 5;
        }
        
        show(message, type = 'success', duration = CONFIG.NOTIFICATION_TIMEOUT) {
            // Limit number of notifications
            if (this.notifications.size >= this.maxNotifications) {
                return;
            }
            
            const sanitizedMessage = SecurityUtils.sanitizeHTML(message);
            const notification = this.createNotificationElement(sanitizedMessage, type);
            
            this.notifications.add(notification);
            document.body.appendChild(notification);
            
            // Auto-cleanup
            setTimeout(() => this.remove(notification), duration);
            
            // Manual close button
            const closeBtn = notification.querySelector('.close-btn');
            if (closeBtn) {
                closeBtn.addEventListener('click', () => this.remove(notification));
            }
        }
        
        createNotificationElement(message, type) {
            const notification = document.createElement('div');
            notification.className = `aikara-notification aikara-notification--${type}`;
            
            // Secure styling
            Object.assign(notification.style, {
                position: 'fixed',
                top: `${20 + this.notifications.size * 80}px`,
                right: '20px',
                zIndex: '10000',
                background: type === 'success' ? '#10b981' : '#ef4444',
                color: 'white',
                padding: '15px 20px',
                borderRadius: '8px',
                fontFamily: 'system-ui, -apple-system, sans-serif',
                fontSize: '14px',
                maxWidth: '350px',
                wordWrap: 'break-word',
                boxShadow: '0 4px 12px rgba(0,0,0,0.2)',
                transition: 'all 0.3s ease-in-out'
            });
            
            // Use textContent for security
            const messageEl = document.createElement('div');
            messageEl.textContent = message;
            
            const closeBtn = document.createElement('button');
            closeBtn.textContent = '×';
            closeBtn.className = 'close-btn';
            Object.assign(closeBtn.style, {
                position: 'absolute',
                top: '5px',
                right: '8px',
                background: 'none',
                border: 'none',
                color: 'white',
                fontSize: '16px',
                cursor: 'pointer',
                padding: '0',
                width: '20px',
                height: '20px'
            });
            
            notification.appendChild(messageEl);
            notification.appendChild(closeBtn);
            
            return notification;
        }
        
        remove(notification) {
            if (this.notifications.has(notification)) {
                this.notifications.delete(notification);
                notification.style.opacity = '0';
                notification.style.transform = 'translateX(100%)';
                setTimeout(() => {
                    if (notification.parentNode) {
                        notification.parentNode.removeChild(notification);
                    }
                }, 300);
            }
        }
        
        clearAll() {
            this.notifications.forEach(notification => this.remove(notification));
        }
    }
    
    // Lyrics correction service with caching
    class SecureLyricsCorrector {
        constructor() {
            this.cache = new Map();
            this.maxCacheSize = 50;
            this.csrfToken = SecurityUtils.createCSRFToken();
        }
        
        async correctLyrics(youtubeUrl) {
            if (!SecurityUtils.isValidYouTubeUrl(youtubeUrl)) {
                throw new Error('Invalid YouTube URL format');
            }
            
            // Check cache first
            if (this.cache.has(youtubeUrl)) {
                return this.cache.get(youtubeUrl);
            }
            
            try {
                const response = await NetworkUtils.fetchWithTimeout(CONFIG.API_ENDPOINT, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRF-Token': this.csrfToken
                    },
                    body: JSON.stringify({ 
                        url: youtubeUrl,
                        timestamp: Date.now()
                    })
                });
                
                if (!response.ok) {
                    throw new Error(`API request failed: ${response.status} ${response.statusText}`);
                }
                
                const result = await response.json();
                
                if (!SecurityUtils.validateCorrectionResult(result)) {
                    throw new Error('Invalid API response structure');
                }
                
                // Cache management
                this.addToCache(youtubeUrl, result);
                
                return result;
            } catch (error) {
                console.error('[AiKara] Lyrics correction failed:', error.message);
                throw error;
            }
        }
        
        addToCache(key, value) {
            if (this.cache.size >= this.maxCacheSize) {
                // Remove oldest entry
                const firstKey = this.cache.keys().next().value;
                this.cache.delete(firstKey);
            }
            this.cache.set(key, value);
        }
        
        clearCache() {
            this.cache.clear();
        }
    }
    
    // User consent manager
    class ConsentManager {
        constructor() {
            this.consentKey = 'aikara_lyrics_consent';
            this.consentExpiry = 30 * 24 * 60 * 60 * 1000; // 30 days
        }
        
        hasValidConsent() {
            try {
                const consent = localStorage.getItem(this.consentKey);
                if (!consent) return false;
                
                const data = JSON.parse(consent);
                return data.granted && (Date.now() - data.timestamp) < this.consentExpiry;
            } catch {
                return false;
            }
        }
        
        async requestConsent() {
            if (this.hasValidConsent()) return true;
            
            return new Promise((resolve) => {
                const modal = this.createConsentModal();
                document.body.appendChild(modal);
                
                const handleResponse = (granted) => {
                    try {
                        localStorage.setItem(this.consentKey, JSON.stringify({
                            granted,
                            timestamp: Date.now()
                        }));
                    } catch (error) {
                        console.warn('[AiKara] Could not save consent preference:', error);
                    }
                    
                    modal.remove();
                    resolve(granted);
                };
                
                modal.addEventListener('click', (e) => {
                    if (e.target.dataset.action === 'allow') {
                        handleResponse(true);
                    } else if (e.target.dataset.action === 'deny') {
                        handleResponse(false);
                    }
                });
                
                // Auto-deny after 30 seconds
                setTimeout(() => {
                    if (modal.parentNode) {
                        handleResponse(false);
                    }
                }, 30000);
            });
        }
        
        createConsentModal() {
            const modal = document.createElement('div');
            modal.style.cssText = `
                position: fixed; top: 0; left: 0; right: 0; bottom: 0;
                background: rgba(0,0,0,0.8); z-index: 999999;
                display: flex; align-items: center; justify-content: center;
                font-family: system-ui, -apple-system, sans-serif;
            `;
            
            const content = document.createElement('div');
            content.style.cssText = `
                background: white; padding: 30px; border-radius: 12px; 
                max-width: 450px; text-align: center; box-shadow: 0 8px 32px rgba(0,0,0,0.3);
            `;
            
            content.innerHTML = `
                <h3 style="margin: 0 0 15px 0; color: #1f2937;">AiKara Lyrics Enhancement</h3>
                <p style="margin: 0 0 15px 0; color: #4b5563; line-height: 1.5;">
                    Enable automatic Vietnamese lyrics correction for YouTube videos?
                </p>
                <p style="margin: 0 0 20px 0; color: #6b7280; font-size: 13px;">
                    This will send YouTube URLs to our correction service. No personal data is stored.
                </p>
                <div style="display: flex; gap: 10px; justify-content: center;">
                    <button data-action="allow" style="background: #10b981; color: white; border: none; padding: 12px 24px; border-radius: 6px; cursor: pointer; font-weight: 500;">Allow</button>
                    <button data-action="deny" style="background: #6b7280; color: white; border: none; padding: 12px 24px; border-radius: 6px; cursor: pointer; font-weight: 500;">Not Now</button>
                </div>
            `;
            
            modal.appendChild(content);
            return modal;
        }
        
        revokeConsent() {
            localStorage.removeItem(this.consentKey);
        }
    }
    
    // Main enhancement system
    class AiKaraEnhancement {
        constructor() {
            this.lyricsCorrector = new SecureLyricsCorrector();
            this.notificationManager = new SecureNotificationManager();
            this.consentManager = new ConsentManager();
            this.originalFetch = window.fetch;
            this.isEnabled = false;
            this.targetPaths = ['/api/process', '/process-video', '/karaoke/process'];
        }
        
        async initialize() {
            try {
                const hasConsent = await this.consentManager.requestConsent();
                
                if (hasConsent) {
                    this.enableEnhancement();
                    console.log('[AiKara] Enhancement enabled with user consent');
                } else {
                    console.log('[AiKara] Enhancement disabled - user declined');
                }
            } catch (error) {
                console.error('[AiKara] Initialization failed:', error);
            }
        }
        
        enableEnhancement() {
            this.isEnabled = true;
            this.setupTargetedInterception();
            this.addControlPanel();
        }
        
        setupTargetedInterception() {
            const self = this;
            
            // Targeted fetch interception
            window.fetch = function(url, options) {
                const urlString = typeof url === 'string' ? url : url.toString();
                const shouldIntercept = self.targetPaths.some(path => urlString.includes(path));
                
                if (shouldIntercept && self.isEnabled) {
                    return self.handleKaraokeRequest(url, options);
                }
                
                return self.originalFetch.apply(this, arguments);
            };
        }
        
        async handleKaraokeRequest(url, options) {
            try {
                if (options?.body) {
                    const data = JSON.parse(options.body);
                    const youtubeUrl = data.videoUrl || data.url || data.youtube_url;
                    
                    if (youtubeUrl && SecurityUtils.isValidYouTubeUrl(youtubeUrl)) {
                        console.log('[AiKara] Processing lyrics correction for:', youtubeUrl);
                        
                        const correctionResult = await this.lyricsCorrector.correctLyrics(youtubeUrl);
                        
                        if (correctionResult.success) {
                            this.showSuccessNotification(correctionResult);
                            
                            // Enhance original request
                            data._aikaraEnhanced = {
                                correctedLyrics: correctionResult,
                                timestamp: Date.now(),
                                version: '2.0'
                            };
                            options.body = JSON.stringify(data);
                        }
                    }
                }
            } catch (error) {
                console.warn('[AiKara] Enhancement failed:', error.message);
                this.notificationManager.show(`Enhancement failed: ${error.message}`, 'error');
            }
            
            return this.originalFetch.call(window, url, options);
        }
        
        showSuccessNotification(result) {
            const title = result.song_title.substring(0, 50);
            const confidence = Math.round(result.confidence * 100);
            const message = `✨ Lyrics corrected: "${title}" (${confidence}% confidence)`;
            
            this.notificationManager.show(message, 'success');
        }
        
        addControlPanel() {
            const panel = document.createElement('div');
            panel.id = 'aikara-control-panel';
            panel.style.cssText = `
                position: fixed; bottom: 20px; left: 20px; z-index: 10000;
                background: white; border: 1px solid #e5e7eb; border-radius: 8px;
                padding: 10px; font-family: system-ui; font-size: 12px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.1); max-width: 200px;
            `;
            
            panel.innerHTML = `
                <div style="font-weight: 600; margin-bottom: 8px;">AiKara Enhancement</div>
                <button id="aikara-toggle" style="background: #10b981; color: white; border: none; padding: 4px 8px; border-radius: 4px; font-size: 11px; cursor: pointer; margin-right: 5px;">Enabled</button>
                <button id="aikara-clear-cache" style="background: #6b7280; color: white; border: none; padding: 4px 8px; border-radius: 4px; font-size: 11px; cursor: pointer;">Clear Cache</button>
            `;
            
            document.body.appendChild(panel);
            
            // Event listeners
            document.getElementById('aikara-toggle').addEventListener('click', () => {
                this.toggleEnhancement();
            });
            
            document.getElementById('aikara-clear-cache').addEventListener('click', () => {
                this.lyricsCorrector.clearCache();
                this.notificationManager.show('Cache cleared', 'success', 2000);
            });
        }
        
        toggleEnhancement() {
            this.isEnabled = !this.isEnabled;
            const button = document.getElementById('aikara-toggle');
            
            if (this.isEnabled) {
                button.textContent = 'Enabled';
                button.style.background = '#10b981';
            } else {
                button.textContent = 'Disabled';
                button.style.background = '#ef4444';
            }
            
            this.notificationManager.show(
                this.isEnabled ? 'Enhancement enabled' : 'Enhancement disabled',
                'success',
                2000
            );
        }
        
        destroy() {
            // Restore original fetch
            window.fetch = this.originalFetch;
            
            // Clear notifications
            this.notificationManager.clearAll();
            
            // Remove control panel
            const panel = document.getElementById('aikara-control-panel');
            if (panel) panel.remove();
            
            // Clear cache
            this.lyricsCorrector.clearCache();
        }
    }
    
    // Initialize enhancement system
    const enhancement = new AiKaraEnhancement();
    enhancement.initialize();
    
    // Global access for debugging
    window.AiKaraEnhancement = enhancement;
    
    console.log('[AiKara] Secure enhancement system loaded');
})();