#!/usr/bin/env node
/**
 * Lightweight script to mint a GitHub App installation token.
 * Expects:
 * - BRIDGE_APP_ID (App numeric id)
 * - BRIDGE_APP_PRIVATE_KEY (PEM private key, multiline)
 * - Optionally BRIDGE_APP_INSTALLATION_ID (numeric). If not provided, script will find installation for repo via the REST API.
 *
 * Outputs JSON { token, expires_at } to stdout.
 *
 * Note: this runs on Actions runner; ensure @octokit/auth-app is installed (workflow installs it).
 */

const { createAppAuth } = require("@octokit/auth-app");
const { Octokit } = require("@octokit/rest");

async function main() {
  const appId = process.env.BRIDGE_APP_ID;
  const privateKey = process.env.BRIDGE_APP_PRIVATE_KEY;
  const installationId = process.env.BRIDGE_APP_INSTALLATION_ID;
  const repo = process.env.GITHUB_REPOSITORY; // owner/repo

  if (!appId || !privateKey) {
    console.error("BRIDGE_APP_ID and BRIDGE_APP_PRIVATE_KEY are required");
    process.exit(2);
  }

  // Create app auth object to request installation tokens
  const auth = createAppAuth({
    id: Number(appId),
    privateKey: privateKey,
  });

  // If installationId provided, use it; otherwise lookup installation for repo
  let installId = installationId;
  if (!installId) {
    const appOctokit = new Octokit({
      authStrategy: createAppAuth,
      auth: {
        id: Number(appId),
        privateKey: privateKey,
      },
    });

    if (!repo) {
      console.error("GITHUB_REPOSITORY not set and BRIDGE_APP_INSTALLATION_ID not provided; cannot discover installation");
      process.exit(3);
    }
    const [owner, repoName] = repo.split("/");
    try {
      const res = await appOctokit.request("GET /repos/{owner}/{repo}/installation", {
        owner,
        repo: repoName,
      });
      installId = res.data.id;
    } catch (e) {
      console.error("Error discovering installation id for repo:", e.message || e);
      process.exit(4);
    }
  }

  // Use app auth to create an installation token
  try {
    const installationAuth = await auth({
      type: "installation",
      installationId: Number(installId),
    });
    // installationAuth has token, expiresAt, etc.
    console.log(JSON.stringify({ token: installationAuth.token, expires_at: installationAuth.expiresAt }));
    process.exit(0);
  } catch (e) {
    console.error("Failed to create installation token:", e.message || e);
    process.exit(5);
  }
}

main();

