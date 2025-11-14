/**
 * Privacy Policy Endpoint for Chrome Extension
 * Serves the privacy policy content for Chrome Web Store submission
 */

export default function handler(req, res) {
  // Set CORS headers for Chrome Web Store
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  
  // Handle preflight requests
  if (req.method === 'OPTIONS') {
    res.status(200).end();
    return;
  }
  
  // Only allow GET requests
  if (req.method !== 'GET') {
    res.status(405).json({ error: 'Method not allowed' });
    return;
  }
  
  // Set content type to HTML for proper display
  res.setHeader('Content-Type', 'text/html; charset=utf-8');
  
  // Privacy Policy Content
  const privacyPolicy = `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Storybook Recorder — Privacy Policy</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; line-height: 1.6; color: #333; }
        h1 { color: #1a1a1a; border-bottom: 3px solid #007acc; padding-bottom: 15px; }
        h2 { color: #444; margin-top: 35px; border-bottom: 1px solid #eee; padding-bottom: 8px; }
        .highlight { background: #f0f8ff; padding: 20px; border-left: 5px solid #007acc; margin: 25px 0; border-radius: 4px; }
        ul { line-height: 1.8; }
        strong { color: #d32f2f; }
        .contact { background: #f9f9f9; padding: 15px; border-radius: 4px; margin-top: 30px; }
    </style>
</head>
<body>
    <h1>Storybook Recorder — Privacy Policy</h1>
    
    <div class="highlight">
        <strong>TL;DR:</strong> This extension operates entirely locally in your browser. We do NOT collect, store, or transmit any personal data. All recordings stay on your device.
    </div>

    <h2>Data Collection</h2>
    <p><strong>We collect NO user data.</strong> Storybook Recorder operates 100% locally and does not:</p>
    <ul>
        <li>Collect personal information</li>
        <li>Store data on external servers</li>
        <li>Track user behavior or analytics</li>
        <li>Share data with third parties</li>
        <li>Use cookies or similar tracking technologies</li>
    </ul>

    <h2>How the Extension Works</h2>
    <p>Storybook Recorder captures screen recordings locally using Chrome's native APIs:</p>
    <ul>
        <li><strong>Screen Capture:</strong> Uses Chrome's tab capture API to record your screen</li>
        <li><strong>Local Processing:</strong> All video encoding happens on your device</li>
        <li><strong>File Storage:</strong> Recordings are saved directly to your Downloads folder</li>
        <li><strong>No Cloud Upload:</strong> Videos never leave your device unless you manually upload them</li>
    </ul>
    <p>Everything happens on your device. No data is transmitted to our servers.</p>

    <h2>Permissions Justification</h2>
    <p>This extension requires the following permissions for <strong>local functionality only</strong>:</p>
    <ul>
        <li><strong>activeTab:</strong> Access the currently active tab to enable recording controls</li>
        <li><strong>tabCapture:</strong> Capture video and audio streams from the tab (locally)</li>
        <li><strong>tabs:</strong> Read tab title and URL for video metadata (stays local)</li>
        <li><strong>scripting:</strong> Inject UI controls for start/stop recording (local only)</li>
        <li><strong>storage:</strong> Save your preferences (license key, settings) locally on your device</li>
        <li><strong>downloads:</strong> Save recorded videos to your Downloads folder</li>
        <li><strong>offscreen:</strong> Process video encoding in the background (MV3 requirement)</li>
    </ul>
    <p><strong>No host permissions:</strong> This extension uses <code>activeTab</code> instead of broad host permissions, meaning it only accesses pages you explicitly choose to record.</p>

    <h2>License Verification (Premium Features)</h2>
    <p>If you purchase a commercial license via Gumroad, the extension will:</p>
    <ul>
        <li>Send your license key to our verification server (<code>https://devage-api.vercel.app/api/verify-license</code>)</li>
        <li>Receive a validation response (valid/invalid)</li>
        <li>Store the license status locally on your device</li>
    </ul>
    <p><strong>No personal information is transmitted during license verification.</strong> Only the license key is sent for validation.</p>

    <h2>Third-Party Services</h2>
    <p>The extension does NOT integrate with any third-party analytics, advertising, or tracking services.</p>
    <p>For premium features only:</p>
    <ul>
        <li><strong>Gumroad:</strong> Payment processing for commercial licenses (governed by Gumroad's privacy policy)</li>
        <li><strong>DevAge API:</strong> License validation only (no data collection or storage)</li>
    </ul>

    <h2>Data Sharing</h2>
    <p>We do NOT share, sell, rent, or otherwise disclose any user data because <strong>we do not collect any user data</strong>.</p>

    <h2>Children's Privacy</h2>
    <p>This extension is not directed at children under 13. We do not knowingly collect information from children.</p>

    <h2>Data Security</h2>
    <p>Since we don't collect or transmit data, there's no data to secure. All recordings and settings stay on your device and are protected by your device's security measures.</p>

    <h2>Your Rights</h2>
    <p>Since we do not collect any data, there is no user data to access, modify, or delete. All extension data stays on your device and you can:</p>
    <ul>
        <li>Clear extension data through Chrome's settings (chrome://extensions → Storybook Recorder → Remove)</li>
        <li>Uninstall the extension at any time to remove all local data</li>
        <li>Delete recorded videos from your Downloads folder</li>
    </ul>

    <h2>Changes to This Policy</h2>
    <p>We may update this privacy policy from time to time. The effective date will be updated accordingly. Continued use of the extension after changes constitutes acceptance of the updated policy.</p>

    <div class="contact">
        <h2>Contact</h2>
        <p>For questions about this privacy policy:</p>
        <ul>
            <li><strong>Email:</strong> support@devage.io</li>
            <li><strong>GitHub:</strong> <a href="https://github.com/teano-uTTu-9788/AiCan_2.0/issues">Report an issue</a></li>
        </ul>
    </div>

    <hr>
    <p><em>Last updated: ${new Date().toISOString().split('T')[0]}</em></p>
    <p><strong>Summary:</strong> Storybook Recorder does NOT collect user data. All processing is local. Your privacy is 100% protected.</p>
</body>
</html>`;

  // Return the privacy policy
  res.status(200).send(privacyPolicy);
}

