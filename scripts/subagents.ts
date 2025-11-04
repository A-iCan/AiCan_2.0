// scripts/subagents.ts
// Minimal "sub-agent" runner: orchestrates hypothesis trials safely.

import { execSync } from 'node:child_process';

function sh(cmd: string) { 
  execSync(cmd, { stdio: 'inherit' }); 
}

// 1) Guard the baseline snapshot (must exist)
console.log('🔍 Verifying baseline snapshot exists...');
sh('npm run test:baseline');

// 2) Example hypothesis: tweak an index or add a case, then run harness
// (In practice, your generator would write to a temp branch or patch file)
console.log('\n🧪 Running experiment loop…');
sh('npm run test:harness');      // must pass
console.log('\n✅ Experiment complete. No regression.');

