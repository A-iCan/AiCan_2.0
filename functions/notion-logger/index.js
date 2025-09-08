/**
 * Google Cloud Function - Notion Logger
 * Maximizes Ultra account usage with serverless logging
 */

const functions = require('@google-cloud/functions-framework');
const { Firestore } = require('@google-cloud/firestore');

// Initialize Firestore
const firestore = new Firestore();

functions.http('logToNotion', async (req, res) => {
  // Enable CORS
  res.set('Access-Control-Allow-Origin', '*');
  res.set('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.set('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') {
    res.status(204).send('');
    return;
  }

  try {
    const { message, project = 'AiCan Fly', source = 'unknown', tags = [] } = req.body || {};

    if (!message) {
      res.status(400).json({
        error: 'Message is required',
        example: {
          message: 'Your log message',
          project: 'AiCan Fly',
          source: 'claude-code-cli',
          tags: ['deployment', 'automation']
        }
      });
      return;
    }

    // Create log entry
    const logEntry = {
      message,
      project,
      source,
      tags,
      timestamp: new Date().toISOString(),
      environment: process.env.FUNCTION_REGION || 'unknown',
      function_name: process.env.FUNCTION_NAME || 'notion-logger',
      session_id: req.headers['x-session-id'] || generateSessionId(),
      ip_address: req.ip,
      user_agent: req.headers['user-agent'] || 'unknown'
    };

    // Store in Firestore
    const docRef = await firestore
      .collection('notion-logs')
      .add(logEntry);

    // Also try to send to actual Notion webhook if URL is provided
    let notionStatus = 'not_configured';
    const notionWebhookUrl = process.env.NOTION_WEBHOOK_URL;

    if (notionWebhookUrl) {
      try {
        const notionResponse = await fetch(notionWebhookUrl, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(logEntry)
        });
        notionStatus = notionResponse.ok ? 'sent' : 'failed';
      } catch (error) {
        console.error('Notion webhook failed:', error);
        notionStatus = 'error';
      }
    }

    res.json({
      ok: true,
      service: 'notion-logger-gcf',
      log_id: docRef.id,
      firestore_status: 'stored',
      notion_status: notionStatus,
      timestamp: new Date().toISOString(),
      ultra_account: 'active'
    });

  } catch (error) {
    console.error('Notion logger error:', error);
    res.status(500).json({
      error: 'Logging failed',
      details: error.message,
      service: 'notion-logger-gcf'
    });
  }
});

function generateSessionId() {
  return 'gcf-' + Date.now().toString(36) + '-' + Math.random().toString(36).substr(2, 5);
}
