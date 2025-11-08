/**
 * DYNAMIC WAIT MODULE
 * Replaces fixed 5.5s waits with intelligent network monitoring
 * Detects when assets actually finish loading
 */

class DynamicWaitManager {
  constructor(options = {}) {
    this.maxWait = options.maxWait || 12000;        // 12s max
    this.idleThreshold = options.idleThreshold || 1500; // 1.5s idle = done
    this.checkInterval = options.checkInterval || 100;  // Check every 100ms
    this.assetTimings = [];
  }

  /**
   * Wait until assets stop loading
   * Returns metadata about wait duration and assets detected
   */
  async waitUntilAssetsDone() {
    const startTime = Date.now();
    let lastAssetTime = startTime;
    let assetCount = 0;
    const detectedAssets = [];

    // Monitor Performance API for network activity
    const performanceObserver = new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        // Only count actual network resources
        if (this.isRelevantAsset(entry)) {
          lastAssetTime = Date.now();
          assetCount++;
          detectedAssets.push({
            name: entry.name,
            type: entry.initiatorType,
            duration: entry.duration,
            size: this.estimateSize(entry)
          });
        }
      }
    });

    performanceObserver.observe({
      entryTypes: ['resource', 'navigation'],
      buffered: true
    });

    // Monitor Network tab via Chrome DevTools API (if available)
    const networkAssets = await this.monitorNetworkActivity(startTime);

    // Wait loop: Stop when idle for idleThreshold or max timeout
    let idleCount = 0;
    const idleCheckCount = Math.ceil(this.idleThreshold / this.checkInterval);

    while (true) {
      const elapsed = Date.now() - startTime;
      const idleTime = Date.now() - lastAssetTime;

      // Stop condition 1: No assets for idleThreshold period
      if (idleTime >= this.idleThreshold) {
        idleCount++;
        if (idleCount >= 3) { // Confirm 3 consecutive checks
          break;
        }
      } else {
        idleCount = 0; // Reset idle count if new asset detected
      }

      // Stop condition 2: Max timeout reached
      if (elapsed >= this.maxWait) {
        console.warn(`[Gemini] Max wait ${this.maxWait}ms reached. Assets may be incomplete.`);
        break;
      }

      await this.sleep(this.checkInterval);
    }

    performanceObserver.disconnect();

    const totalWait = Date.now() - startTime;
    const allAssets = [...detectedAssets, ...networkAssets];

    return {
      success: true,
      waited_ms: totalWait,
      assets_detected: allAssets.length,
      idle_for_ms: Date.now() - lastAssetTime,
      idle_threshold_ms: this.idleThreshold,
      assets: allAssets,
      status: totalWait >= this.maxWait ? 'timeout' : 'idle_detected'
    };
  }

  /**
   * Monitor network via Chrome DevTools Protocol (if available)
   * Fallback to Performance API above
   */
  async monitorNetworkActivity(startTime) {
    const assets = [];

    try {
      // This would be called from background.js with debugger attached
      // For content.js, we rely on Performance API
      return assets;
    } catch (error) {
      console.log('[Gemini] Network monitoring not available in content context');
      return assets;
    }
  }

  /**
   * Filter relevant assets (images, audio, stylesheets, etc)
   */
  isRelevantAsset(entry) {
    const relevant = [
      'img',        // Images
      'script',     // Scripts
      'link',       // Stylesheets
      'fetch',      // API calls
      'xmlhttprequest' // XHR requests
    ];

    const isRelevant = relevant.includes(entry.initiatorType);
    const hasValidSize = entry.transferSize > 100; // Skip tiny files

    return isRelevant && hasValidSize;
  }

  /**
   * Estimate asset size from transfer size
   */
  estimateSize(entry) {
    return entry.transferSize || entry.decodedBodySize || 0;
  }

  /**
   * Helper: sleep
   */
  sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  /**
   * Get statistics about wait times (for debugging/optimization)
   */
  getStats() {
    return {
      total_checks: this.assetTimings.length,
      avg_wait_ms: this.assetTimings.reduce((a, b) => a + b, 0) / this.assetTimings.length,
      min_wait_ms: Math.min(...this.assetTimings),
      max_wait_ms: Math.max(...this.assetTimings),
      p95_wait_ms: this.percentile(this.assetTimings, 95)
    };
  }

  /**
   * Calculate percentile
   */
  percentile(arr, p) {
    if (arr.length === 0) return 0;
    const sorted = arr.sort((a, b) => a - b);
    const index = Math.ceil((p / 100) * sorted.length) - 1;
    return sorted[index];
  }
}

// Export for use in content.js (browser global)
if (typeof window !== 'undefined') {
  window.DynamicWaitManager = DynamicWaitManager;
}
// Export for Node.js (testing)
if (typeof module !== 'undefined' && module.exports) {
  module.exports = DynamicWaitManager;
}

