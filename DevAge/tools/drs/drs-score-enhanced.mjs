#!/usr/bin/env node
/**
 * H17: Enhanced DRS (Diff Risk Score) with Append-Ratio Heuristic
 * 
 * Addresses GG's "Velocity Paradox" finding: 233:1 append-only ratio
 * Integrates append-ratio as a critical risk signal
 * 
 * Scientific Method: Iteration 4
 * Correlation: cu1-enhanced-drs-h17-20251029
 */

import { execSync } from 'node:child_process';
import fs from 'node:fs';

function lines(cmd) {
  try {
    return execSync(cmd).toString().trim().split('\n').filter(Boolean);
  } catch {
    return [];
  }
}

function safeExec(cmd, fallback = '') {
  try {
    return execSync(cmd).toString().trim();
  } catch {
    return fallback;
  }
}

// Get diff stats
const files = lines('git diff --name-only origin/main...HEAD || true');
const statsLine = lines('git diff --shortstat origin/main...HEAD || true')[0] || '';

// Parse additions and deletions
const addMatch = statsLine.match(/(\d+) insertion/);
const delMatch = statsLine.match(/(\d+) deletion/);
const additions = addMatch ? parseInt(addMatch[1], 10) : 0;
const deletions = delMatch ? parseInt(delMatch[1], 10) : 0;
const totalChanges = additions + deletions;

// Calculate append ratio (GG heuristic)
const appendRatio = totalChanges > 0 ? additions / totalChanges : 0;

let score = 0;
let reasons = [];

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// HEURISTIC 1: Append-Only Behavior (GG Directive)
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
if (appendRatio > 0.99) {
  // Critical: 99%+ append (e.g., 233:1 ratio)
  score += 4;
  reasons.push('append_only_critical');
} else if (appendRatio > 0.95) {
  // High: 95-99% append
  score += 3;
  reasons.push('append_only_high');
} else if (appendRatio > 0.90) {
  // Medium: 90-95% append
  score += 2;
  reasons.push('append_only_medium');
} else if (appendRatio < 0.05) {
  // Healthy refactoring detected
  score -= 1;
  reasons.push('healthy_refactoring');
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// HEURISTIC 2: Size of Change (Monolithic PR Risk)
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
if (additions > 2000) {
  score += 4;
  reasons.push('monolithic_critical');
} else if (additions > 1000) {
  score += 3;
  reasons.push('monolithic_high');
} else if (additions > 500) {
  score += 2;
  reasons.push('large_change');
} else if (additions > 300) {
  score += 1;
  reasons.push('medium_change');
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// HEURISTIC 3: File Count (Blast Radius)
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
if (files.length > 50) {
  score += 3;
  reasons.push('large_blast_radius');
} else if (files.length > 30) {
  score += 2;
  reasons.push('medium_blast_radius');
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// HEURISTIC 4: Critical Components (Monetization, Infra)
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
const criticalPaths = [
  /monetiz/i,
  /bandit/i,
  /payment/i,
  /auth/i,
  /security/i,
  /render.*service/i,
  /youtube.*upload/i,
  /^\.github\/workflows\//,
  /k8s\//,
  /docker/i,
  /deploy/i
];

const riskyExt = ['.yaml', '.yml', '.rego', '.mjs', '.ts', '.tsx', '.js', '.py'];

let criticalFileCount = 0;
for (const f of files) {
  if (!riskyExt.some(e => f.endsWith(e))) continue;
  
  if (criticalPaths.some(r => r.test(f))) {
    criticalFileCount++;
    score += 2;
    reasons.push(`critical_component:${f.split('/').pop()}`);
  }
  
  // Large per-file delta
  try {
    const diff = execSync(`git diff -U0 origin/main...HEAD -- "${f}" | grep '^[+|-]' | wc -l`)
      .toString()
      .trim();
    const delta = parseInt(diff, 10) || 0;
    if (delta > 200) {
      score += 1;
      reasons.push(`large_file_delta:${f.split('/').pop()}`);
    }
  } catch {}
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// HEURISTIC 5: Test Coverage (if available)
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
try {
  const covData = JSON.parse(fs.readFileSync('coverage/summary.json', 'utf8'));
  const pct = covData.total?.statements?.pct ?? 100;
  if (pct < 60) {
    score += 3;
    reasons.push('low_coverage');
  } else if (pct < 70) {
    score += 2;
    reasons.push('medium_coverage');
  } else if (pct >= 90) {
    score -= 1;
    reasons.push('excellent_coverage');
  }
} catch {
  // No coverage data available
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// Risk Level Classification
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
const level = score >= 10
  ? 'critical'
  : score >= 6
  ? 'high'
  : score >= 3
  ? 'medium'
  : 'low';

// Mitigation strategy based on level
const mitigation = {
  critical: 'ENHANCED_CANARY_STRICT_ACA_ROLLBACK_AND_DECOMPOSE',
  high: 'ENHANCED_CANARY_STRICT_ACA_ROLLBACK',
  medium: 'STANDARD_CANARY',
  low: 'STANDARD_DEPLOY'
};

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
// Output
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
const result = {
  score,
  level,
  mitigation: mitigation[level],
  statistics: {
    files: files.length,
    additions,
    deletions,
    totalChanges,
    appendRatio: parseFloat(appendRatio.toFixed(4)),
    criticalFiles: criticalFileCount
  },
  reasons: [...new Set(reasons)], // Deduplicate
  gates: {
    require_manual_review: level === 'critical' || level === 'high',
    require_taa_validation: score >= 3,
    require_enhanced_canary: score >= 6,
    block_auto_merge: score >= 10,
    recommend_decompose: appendRatio > 0.95 && additions > 1000
  },
  framework: {
    name: '[A]iCan Dev Scientific Method - Enhanced DRS',
    version: '2.0',
    iteration: 'H17',
    gg_directive: 'Append-ratio heuristic integrated'
  }
};

console.log(JSON.stringify(result, null, 2));

// Exit with non-zero if critical
if (level === 'critical') {
  process.exit(1);
}

