/**
 * H4 Auto-Capture Module
 * Detects Gemini Storybook generation completion and auto-captures output
 */

interface CaptureEvent {
  timestamp: string;
  type: 'storybook_complete' | 'render_ready' | 'export_ready';
  content_title: string;
  content_preview: string;
  content_url: string;
  metadata: Record<string, any>;
}

class AutoCapture {
  private apiEndpoint: string = '/api/content/capture';
  private captureBuffer: CaptureEvent[] = [];
  private isMonitoring: boolean = false;

  /**
   * Initialize auto-capture monitoring
   */
  start(): void {
    if (this.isMonitoring) return;

    this.isMonitoring = true;
    this.monitorGeminiCompletion();
    this.monitorRenderEvents();

    console.log('✅ Auto-capture monitoring started');
  }

  /**
   * Detect Gemini Storybook generation completion
   */
  private monitorGeminiCompletion(): void {
    const observer = new MutationObserver(() => {
      const completionIndicators = document.querySelectorAll(
        '[data-state="complete"], [aria-label*="generated"], .generation-complete'
      );

      if (completionIndicators.length > 0) {
        this.captureStorybook();
      }
    });

    observer.observe(document.body, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: ['data-state', 'aria-label', 'class'],
    });
  }

  /**
   * Monitor for render-to-YouTube pipeline events
   */
  private monitorRenderEvents(): void {
    // Listen for custom events from content_script.js
    window.addEventListener('gemini:storybook:ready', (event: any) => {
      this.captureStorybook();
    });

    window.addEventListener('gemini:render:complete', (event: any) => {
      this.captureRenderedContent(event.detail);
    });
  }

  /**
   * Capture Gemini Storybook content
   */
  private async captureStorybook(): Promise<void> {
    try {
      const title = this.extractTitle();
      const preview = this.extractPreview();
      const content = document.documentElement.innerHTML;

      const capture: CaptureEvent = {
        timestamp: new Date().toISOString(),
        type: 'storybook_complete',
        content_title: title,
        content_preview: preview,
        content_url: window.location.href,
        metadata: {
          page_title: document.title,
          content_length: content.length,
          captured_at: 'browser',
        },
      };

      await this.sendCapture(capture);
      console.log('✅ Storybook captured:', title);
    } catch (error) {
      console.error('❌ Capture failed:', error);
    }
  }

  /**
   * Capture rendered content from pipeline
   */
  private async captureRenderedContent(detail: any): Promise<void> {
    const capture: CaptureEvent = {
      timestamp: new Date().toISOString(),
      type: 'render_ready',
      content_title: detail.title || 'Untitled',
      content_preview: detail.preview || '',
      content_url: detail.url || window.location.href,
      metadata: detail.metadata || {},
    };

    await this.sendCapture(capture);
  }

  /**
   * Extract content title
   */
  private extractTitle(): string {
    const titleElement = document.querySelector('h1, [role="heading"][aria-level="1"]');
    return titleElement?.textContent || 'Untitled Storybook';
  }

  /**
   * Extract content preview
   */
  private extractPreview(): string {
    const contentArea = document.querySelector('[role="main"], main, .content');
    return contentArea?.textContent?.substring(0, 200) || 'Generated content...';
  }

  /**
   * Send captured content to backend
   */
  private async sendCapture(capture: CaptureEvent): Promise<void> {
    try {
      const response = await fetch(this.apiEndpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Capture-Source': 'chrome-extension-h4',
        },
        body: JSON.stringify(capture),
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const result = await response.json();
      console.log('✅ Capture sent to backend:', result);

      // Notify user
      this.showNotification(`Captured: ${capture.content_title}`);
    } catch (error) {
      console.error('❌ Failed to send capture:', error);
      // Queue for retry
      this.captureBuffer.push(capture);
    }
  }

  /**
   * Show user notification
   */
  private showNotification(message: string): void {
    // Send message to service worker to show notification
    chrome.runtime.sendMessage({
      action: 'show_notification',
      message: message,
    });
  }

  /**
   * Get capture statistics
   */
  getStats(): { buffered: number; monitoring: boolean } {
    return {
      buffered: this.captureBuffer.length,
      monitoring: this.isMonitoring,
    };
  }

  /**
   * Flush buffered captures
   */
  async flushBuffer(): Promise<void> {
    for (const capture of this.captureBuffer) {
      await this.sendCapture(capture);
    }
    this.captureBuffer = [];
  }
}

// Initialize on content script load
export const autoCapture = new AutoCapture();
