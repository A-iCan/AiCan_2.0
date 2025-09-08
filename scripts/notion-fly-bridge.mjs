import http from 'node:http';
import { spawn } from 'node:child_process';

const PORT = 8787;
const SECRET = process.env.NOTION_WEBHOOK_SECRET || 'change-me';
const FOCUS = (process.env.FOCUS_PROJECT || 'Fly').toLowerCase();

function ok(res){ res.writeHead(204); res.end(); }
function bad(res,c,m){ res.writeHead(c); res.end(m); }

http.createServer((req,res)=>{
  if(req.method!=='POST') return bad(res,405,'method not allowed');
  const sig=req.headers['x-notion-signature'];
  if(sig!==SECRET) return bad(res,401,'bad signature');
  let body=''; req.on('data',c=>body+=c);
  req.on('end',()=>{
    let evt={}; try{ evt=JSON.parse(body||'{}'); }catch{ return bad(res,400,'bad json'); }
    const project = (evt.project || evt.app || '').toLowerCase();
    if(project && project!==FOCUS) return ok(res); // ignore non-Fly
    const type = evt.type || 'unknown';
    const ft = (evt.feature_type || evt.featureType || '').toLowerCase();
    const pr = (evt.priority || '').toUpperCase();
    const title = evt.title || '(untitled)';
    const desc  = (evt.body || evt.description || '').slice(0,300);
    const goal = `[${ft||'task'}] ${title} — ${desc} (prio=${pr||'NA'})`;
    const auto = ['build','qa','deploy'].includes(ft); // auto-approve for grind phases

    if(type==='ready_to_deploy' || type==='tu_goal' || auto){
      const args = ['apps/aican-dev/agents/tu_run.py','--goal',goal];
      if(auto) args.push('--auto-approve');
      console.log(`→ Tu run: ${goal} (auto=${auto})`);
      spawn('python', args, { stdio:'inherit' });
    }
    ok(res);
  });
}).listen(PORT, ()=>console.log(`Fly bridge listening on :${PORT} (focus=${FOCUS})`));
