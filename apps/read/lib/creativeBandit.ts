import fs from 'node:fs';
const PATH = 'outcome_locks/bandit.json';
type Arm = string;
type Arms = Arm[];

function state(){ return fs.existsSync(PATH) ? JSON.parse(fs.readFileSync(PATH,'utf8')) : { arms:{} }; }
function save(s:any){ fs.writeFileSync(PATH, JSON.stringify(s,null,2)); }

export function pick(arms:Arms, eps=0.1){
  const S = state(); for (const a of arms) S.arms[a] ||= { n:0, r:0 };
  if (Math.random() < eps) return arms[Math.floor(Math.random()*arms.length)];
  return arms.map(a=>[a, S.arms[a].n? S.arms[a].r/S.arms[a].n : 0]).sort((a,b)=>(b[1] as number)-(a[1] as number))[0][0] as Arm;
}
export function reward(arm:Arm, r:number){
  const S = state(); S.arms[arm].n += 1; S.arms[arm].r += r; save(S);
}

