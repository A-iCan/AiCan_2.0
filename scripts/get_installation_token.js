#!/usr/bin/env node
/**
 * Get GitHub App Installation Token
 * 
 * Generates a JWT for GitHub App authentication, then exchanges it for an
 * installation access token.
 * 
 * Required environment variables:
 * - APP_ID: GitHub App ID
 * - APP_PRIVATE_KEY: GitHub App private key (PEM format)
 * - INSTALLATION_ID: GitHub App installation ID
 * 
 * Usage:
 *   node scripts/get_installation_token.js
 * 
 * Returns:
 *   Installation token (printed to stdout)
 */

const jwt = require('jsonwebtoken');
const https = require('https');

const APP_ID = process.env.APP_ID;
const APP_PRIVATE_KEY = process.env.APP_PRIVATE_KEY;
const INSTALLATION_ID = process.env.INSTALLATION_ID;

if (!APP_ID || !APP_PRIVATE_KEY || !INSTALLATION_ID) {
  console.error('Error: Missing required environment variables');
  console.error('Required: APP_ID, APP_PRIVATE_KEY, INSTALLATION_ID');
  process.exit(1);
}

// Generate JWT for GitHub App authentication
function generateJWT() {
  const now = Math.floor(Date.now() / 1000);
  const payload = {
    iat: now - 60,  // Issued 60 seconds in the past to account for clock drift
    exp: now + 600, // Expires in 10 minutes
    iss: APP_ID
  };

  // Normalize private key (handle escaped newlines)
  const privateKey = APP_PRIVATE_KEY.replace(/\\n/g, '\n');

  return jwt.sign(payload, privateKey, { algorithm: 'RS256' });
}

// Get installation access token
function getInstallationToken(appJWT) {
  return new Promise((resolve, reject) => {
    const options = {
      hostname: 'api.github.com',
      path: `/app/installations/${INSTALLATION_ID}/access_tokens`,
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${appJWT}`,
        'Accept': 'application/vnd.github.v3+json',
        'User-Agent': 'AiCan-Bridge-Publisher/v22'
      }
    };

    const req = https.request(options, (res) => {
      let data = '';

      res.on('data', (chunk) => {
        data += chunk;
      });

      res.on('end', () => {
        if (res.statusCode === 201) {
          const response = JSON.parse(data);
          resolve(response.token);
        } else {
          reject(new Error(`Failed to get installation token: ${res.statusCode} ${data}`));
        }
      });
    });

    req.on('error', (error) => {
      reject(error);
    });

    req.end();
  });
}

async function main() {
  try {
    const appJWT = generateJWT();
    const installationToken = await getInstallationToken(appJWT);
    
    // Output only the token (for use in scripts)
    console.log(installationToken);
  } catch (error) {
    console.error('Error:', error.message);
    process.exit(1);
  }
}

main();
