/**
 * Privacy Policy Endpoint for Chrome Extension
 * Serves the privacy policy content for Chrome Web Store submission
 */

export default function handler(req, res) {
  // Set CORS headers for Chrome Web Store
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, HEAD, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  // Handle preflight requests
  if (req.method === 'OPTIONS') {
    res.status(200).end();
    return;
  }

  // Handle HEAD requests (CWS link checker uses this!)
  if (req.method === 'HEAD') {
    res.status(200).end();
    return;
  }

  // Only allow GET requests for full content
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
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; line-height: 1.6; }
        h1 { color: #333; border-bottom: 2px solid: #007acc; padding-bottom: 10px; }
        h2 { color: #555; margin-top: 30px; }
        .highlight { background: #f0f8ff; padding: 15px; border-left: 4px solid #007acc; margin: 20px 0; }
    </style>
</head>
<body>
    <h1>Storybook Recorder — Privacy Policy</h1>

    <div class="highlight">
        <strong>TL;DR:</strong> This extension records your browser tab locally. We do not collect, store, or transmit any personal data.
    </div>

    <h2>Data Collection</h2>
    <p><strong>We collect NO user data.</strong> This extension operates entirely within your browser and does not:</p>
    <ul>
        <li>Collect personal information</li>
        <li>Store data on external servers</li>
        <li>Track user behavior</li>
        <li>Share data with third parties</li>
    </ul>

    <h2>How the Extension Works</h2>
    <p>Storybook Recorder captures the current browser tab as a video file:</p>
    <ul>
        <li>Records tab video/audio when you click the record button</li>
        <li>Processes the recording locally using MediaRecorder API</li>
        <li>Saves the file to your Downloads folder</li>
    </ul>
    <p>All processing happens on your device. No data leaves your browser.</p>

    <h2>Permissions Justification</h2>
    <p>This extension requires the following permissions:</p>
    <ul>
        <li><strong>activeTab:</strong> Access the current tab for recording</li>
        <li><strong>tabCapture:</strong> Capture video/audio from the tab</li>
        <li><strong>tabs:</strong> Identify which tab to record</li>
        <li><strong>scripting:</strong> Inject recording controls</li>
        <li><strong>offscreen:</strong> Use MediaRecorder in MV3</li>
        <li><strong>downloads:</strong> Save recordings to your Downloads</li>
        <li><strong>storage:</strong> Store license key locally (no cloud sync)</li>
    </ul>

    <h2>License Verification</h2>
    <p>If you purchase a license, the extension verifies it with Gumroad:</p>
    <ul>
        <li>License keys are stored locally in browser storage</li>
        <li>Verification requests contain only the license key (no personal data)</li>
        <li>We do not track or log verification requests</li>
    </ul>

    <h2>Third-Party Services</h2>
    <p>License verification uses the Gumroad API. See their privacy policy at: https://gumroad.com/privacy</p>

    <h2>Data Security</h2>
    <p>Since we don't collect data, there's no data to secure. All recordings are saved locally to your device.</p>

    <h2>Changes to This Policy</h2>
    <p>We may update this privacy policy. Changes will be posted here with an updated date.</p>

    <h2>Contact</h2>
    <p>Questions? Contact us through our GitHub repository or Gumroad product page.</p>

    <hr>
    <p><em>Last updated: ${new Date().toISOString().split('T')[0]}</em></p>
</body>
</html>`;

  // Return the privacy policy
  res.status(200).send(privacyPolicy);
}

// Deployment trigger: 1761362686
