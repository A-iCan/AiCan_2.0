// Epsilon-greedy bandit for creatives; persist JSON to pick winners.
import fs from 'node:fs';
const PATH = 'outcome_locks/bandit.json';
let S = fs.existsSync(PATH) ? JSON.parse(fs.readFileSync(PATH,'utf8')) : { arms:{} };

export function pick(arms, eps=0.1){
  for (const a of arms) S.arms[a] ||= { n:0, r:0 };
  if (Math.random() < eps) return arms[Math.floor(Math.random()*arms.length)];
  return arms.map(a=>[a, avg(a)]).sort((a,b)=>b[1]-a[1])[0][0];
}

export function reward(arm, r){
  S.arms[arm].n += 1; S.arms[arm].r += r; fs.writeFileSync(PATH, JSON.stringify(S,null,2));
}

function avg(a){ const {n,r}=S.arms[a]; return n? (r/n): 0; }

// Example: pick between 3 thumbnails; r = CTR delta or watch time proxy
if (import.meta.url === `file://${process.argv[1]}`) {
  const arm = pick(['thumbA','thumbB','thumbC']);
  console.log(JSON.stringify({ chosen: arm, state: S }));
}
