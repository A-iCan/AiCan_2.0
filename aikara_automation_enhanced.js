
// AiKara Automation Enhancement
(function() {
    console.log('🎵 AiKara Auto-Correction Loaded');
    
    // Enhanced Vietnamese lyrics correction
    const originalFetch = window.fetch;
    window.fetch = function(...args) {
        const [url, options] = args;
        
        // Intercept karaoke processing requests
        if (url.includes('/api/process') || url.includes('process')) {
            console.log('🔍 Intercepting karaoke request for auto-correction');
            
            // Extract YouTube URL from request
            if (options && options.body) {
                try {
                    const data = JSON.parse(options.body);
                    const youtubeUrl = data.videoUrl || data.url;
                    
                    if (youtubeUrl && youtubeUrl.includes('youtube.com')) {
                        console.log('🎯 YouTube URL detected:', youtubeUrl);
                        
                        // Auto-correct lyrics before processing
                        return fetch('http://localhost:3002/correct-lyrics', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ url: youtubeUrl })
                        })
                        .then(response => response.json())
                        .then(correctionResult => {
                            console.log('✅ Auto-correction result:', correctionResult);
                            
                            if (correctionResult.success) {
                                // Show success message
                                const notification = document.createElement('div');
                                notification.style.cssText = `
                                    position: fixed; top: 20px; right: 20px; z-index: 10000;
                                    background: linear-gradient(135deg, #10b981, #059669);
                                    color: white; padding: 15px 20px; border-radius: 10px;
                                    box-shadow: 0 4px 20px rgba(16, 185, 129, 0.3);
                                    font-family: system-ui; font-weight: 500;
                                    animation: slideIn 0.3s ease-out;
                                `;
                                notification.innerHTML = `
                                    🎵 Auto-corrected Vietnamese lyrics!<br>
                                    <small>Song: ${correctionResult.song_title}</small><br>
                                    <small>Confidence: ${(correctionResult.confidence * 100).toFixed(0)}%</small>
                                `;
                                document.body.appendChild(notification);
                                
                                setTimeout(() => notification.remove(), 5000);
                                
                                // Enhance the original request with corrected data
                                if (options.body) {
                                    const originalData = JSON.parse(options.body);
                                    originalData._correctedLyrics = correctionResult;
                                    options.body = JSON.stringify(originalData);
                                }
                            }
                            
                            // Continue with original request
                            return originalFetch.apply(this, args);
                        })
                        .catch(error => {
                            console.log('⚠️ Auto-correction failed:', error);
                            // Continue with original request anyway
                            return originalFetch.apply(this, args);
                        });
                    }
                } catch (e) {
                    console.log('⚠️ Could not parse request body for auto-correction');
                }
            }
        }
        
        return originalFetch.apply(this, args);
    };
    
    // Add CSS animations
    const style = document.createElement('style');
    style.textContent = `
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
    `;
    document.head.appendChild(style);
})();
