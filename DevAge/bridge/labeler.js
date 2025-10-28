// After creating/refreshing a PR, evaluate safe scope and add/remove label "bridge:auto-merge-ok".
const { loadPolicy, isSafe } = require("./label_policy");

async function ensureLabel(github, owner, repo, prNumber, paths, label = "bridge:auto-merge-ok") {
  const policy = loadPolicy();
  const safe = isSafe(paths, policy);

  // Fetch current labels
  const { data: pr } = await github.rest.issues.get({ owner, repo, issue_number: prNumber });
  const labels = new Set((pr.labels || []).map((l) => (typeof l === "string" ? l : l.name)));

  if (safe && !labels.has(label)) {
    await github.rest.issues.addLabels({ owner, repo, issue_number: prNumber, labels: [label] });
    return { changed: true, safe, action: "added" };
  }
  if (!safe && labels.has(label)) {
    await github.rest.issues.removeLabel({ owner, repo, issue_number: prNumber, name: label }).catch(() => {});
    return { changed: true, safe, action: "removed" };
  }
  return { changed: false, safe, action: "none" };
}

module.exports = { ensureLabel };

