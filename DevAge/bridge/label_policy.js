// Reads DevOps/policies/automerge_policy.yml and decides whether a PR's file list is "safe".
const fs = require("fs");
const yaml = require("js-yaml");

function loadPolicy(policyPath = "DevOps/policies/automerge_policy.yml") {
  const raw = fs.readFileSync(policyPath, "utf8");
  const p = yaml.load(raw) || {};
  return {
    allow: Array.isArray(p.allow) ? p.allow : [],
    forbidden: Array.isArray(p.forbidden) ? p.forbidden : [],
  };
}

function isSafe(paths, policy) {
  if (!paths || paths.length === 0) return false;
  const allow = policy.allow || [];
  const forbidden = policy.forbidden || [];
  return paths.every((p) => {
    const inAllow = allow.some((pref) => p.startsWith(pref));
    const inForbid = forbidden.some((pref) => p.startsWith(pref));
    return inAllow && !inForbid;
  });
}

module.exports = { loadPolicy, isSafe };

