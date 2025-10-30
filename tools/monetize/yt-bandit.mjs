#!/usr/bin/env node
// Epsilon-greedy bandit for titles/descriptions/thumbnails.
// Persist stats in outcome_locks/bandit.json; wire to YouTube publisher.

import fs from 'node:fs';
const STORE = 'outcome_locks/bandit.json';
const S = fs.existsSync(STORE) ? JSON.parse(fs.readFileSync(STORE,'utf8')) : { arms:{} };

export function pick(arms, eps=0.1){
  for (const a of arms) if (!S.arms[a]) S.arms[a] = { n:0, r:0 };
  if (Math.random() < eps) return arms[Math.floor(Math.random()*arms.length)];
  return arms.map(a=>[a,avg(a)]).sort((a,b)=>b[1]-a[1])[0][0];
}

export function reward(arm, r){ 
  S.arms[arm].n++; 
  S.arms[arm].r+=r; 
  fs.mkdirSync('outcome_locks',{recursive:true}); 
  fs.writeFileSync(STORE, JSON.stringify(S,null,2)); 
}

function avg(a){ const {n,r}=S.arms[a]; return n? r/n : 0; }

// CLI usage
if (import.meta.url === `file://${process.argv[1]}`) {
  console.log(JSON.stringify({ pick: pick(['T1','T2','T3']) }));
}

