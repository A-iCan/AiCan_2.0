/**
 * GitHub App Token Helper
 * Mints installation token for GitHub App orchestration
 * 
 * Requires environment variables:
 * - ORCHESTRATOR_APP_ID: GitHub App ID
 * - ORCHESTRATOR_PRIVATE_KEY: GitHub App private key (PEM format)
 */

const jwt = require('jsonwebtoken');

/**
 * Mint a GitHub App installation token
 * @param {string} owner - Repository owner
 * @param {string} repo - Repository name
 * @returns {Promise<string>} Installation token
 */
async function mintInstallationToken(owner, repo) {
  const appId = process.env.ORCHESTRATOR_APP_ID;
  const privateKey = process.env.ORCHESTRATOR_PRIVATE_KEY;

  if (!appId) {
    throw new Error('Missing required environment variable: ORCHESTRATOR_APP_ID');
  }
  
  if (!privateKey) {
    throw new Error('Missing required environment variable: ORCHESTRATOR_PRIVATE_KEY');
  }

  const now = Math.floor(Date.now() / 1000);
  
  // Create JWT for GitHub App authentication
  const jwtToken = jwt.sign(
    {
      iat: now - 60,
      exp: now + 9 * 60,
      iss: parseInt(appId, 10)
    },
    privateKey,
    { algorithm: 'RS256' }
  );

  const headers = {
    'Authorization': `Bearer ${jwtToken}`,
    'Accept': 'application/vnd.github+json'
  };

  // Get installation ID for repository
  const installationResponse = await fetch(
    `https://api.github.com/repos/${owner}/${repo}/installation`,
    { headers }
  );

  if (!installationResponse.ok) {
    throw new Error(`Failed to get installation: ${installationResponse.status}`);
  }

  const installation = await installationResponse.json();
  const installationId = installation.id;

  if (!installationId) {
    throw new Error(`Installation not found for ${owner}/${repo}`);
  }

  // Mint installation token
  const tokenResponse = await fetch(
    `https://api.github.com/app/installations/${installationId}/access_tokens`,
    {
      method: 'POST',
      headers,
      body: JSON.stringify({})
    }
  );

  if (!tokenResponse.ok) {
    throw new Error(`Failed to mint token: ${tokenResponse.status}`);
  }

  const tokenData = await tokenResponse.json();
  
  if (!tokenData.token) {
    throw new Error('No token in response');
  }

  return tokenData.token;
}

module.exports = {
  mintInstallationToken
};
