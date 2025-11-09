#!/usr/bin/env node
/**
 * Automated Team Bus Poster (Node.js)
 * Bypasses shell connector issues
 * 
 * REQUIRES: GH_TOKEN or GITHUB_TOKEN environment variable
 */

const https = require('https');

// Read token from environment (no hardcoded tokens)
const GH_TOKEN = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
if (!GH_TOKEN) {
  console.error('ERROR: GH_TOKEN or GITHUB_TOKEN environment variable required');
  process.exit(1);
}

const REPO = process.env.BUS_REPO || 'A-iCan/AiCan_2.0';
const ISSUE = parseInt(process.env.BUS_ISSUE || '525', 10);

function postComment(body, callback) {
  const data = JSON.stringify({ body });
  const options = {
    hostname: 'api.github.com',
    path: `/repos/${REPO}/issues/${ISSUE}/comments`,
    method: 'POST',
    headers: {
      'Authorization': `token ${GH_TOKEN}`,
      'Accept': 'application/vnd.github.v3+json',
      'Content-Type': 'application/json',
      'Content-Length': data.length,
      'User-Agent': 'CU1-Auto-Poster'
    }
  };

  const req = https.request(options, (res) => {
    let responseData = '';
    res.on('data', (chunk) => { responseData += chunk; });
    res.on('end', () => {
      if (res.statusCode === 201) {
        console.log(`✅ Posted to Team Bus #${ISSUE}`);
        callback(null, JSON.parse(responseData));
      } else {
        console.error(`❌ Error posting: ${res.statusCode}`);
        console.error(responseData);
        callback(new Error(`HTTP ${res.statusCode}`), null);
      }
    });
  });

  req.on('error', (error) => {
    console.error('❌ Request error:', error);
    callback(error, null);
  });

  req.write(data);
  req.end();
}

if (require.main === module) {
  const message = process.argv[2];
  if (!message) {
    console.error('Usage: node post_bus_auto.js "<message>"');
    process.exit(1);
  }
  postComment(message, (err, result) => {
    if (err) process.exit(1);
  });
}

module.exports = { postComment };
