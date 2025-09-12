#!/usr/bin/env node
// S² DevAge Orchestrator (runnable skeletons)
import fs from "fs";
import path from "path";

function aw(dir){ fs.mkdirSync(path.dirname(dir), { recursive:true }); return dir; }
function atomicWrite(dest, content){ const tmp = `${dest}.tmp.${process.pid}`; fs.writeFileSync(tmp, content); fs.renameSync(tmp, dest); }

const bpPath = process.argv[2];
if(!bpPath){ console.error("usage: devage <blueprint.json>"); process.exit(2); }

try{
  const bp = JSON.parse(fs.readFileSync(bpPath,"utf8"));
  const appDir = path.join("apps", bp.appName);
  fs.mkdirSync(appDir, { recursive: true });

  const lang = (bp.parameters?.language || "python").toLowerCase();
  const fw   = (bp.parameters?.framework || "").toLowerCase();

  if(lang === "python"){
    const req = "fastapi\nuvicorn\nprometheus-client\n";
    atomicWrite(aw(path.join(appDir,"requirements.txt")), req);
    const py = `
from fastapi import FastAPI
from prometheus_client import CollectorRegistry, Counter, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response
app = FastAPI()
reg = CollectorRegistry()
hits = Counter("http_hits_total","HTTP hits", registry=reg)
@app.get("/live")
def live(): hits.inc(); return {"status":"ok","component":"${bp.appName}"}
@app.get("/ready")
def ready(): hits.inc(); return {"status":"ok","framework":"${fw || 'fastapi'}"}
@app.get("/metrics")
def metrics(): return Response(content=generate_latest(reg), media_type=CONTENT_TYPE_LATEST)
`;
    atomicWrite(aw(path.join(appDir,"main.py")), py.trimStart());
    const run = `#!/usr/bin/env bash
set -Eeuo pipefail
DIR="$(cd "$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
PY="\${PYTHON_BIN:-python3}"
if [[ ! -x "$DIR/.venv/bin/python" ]]; then
  "$PY" -m venv "$DIR/.venv"
  "$DIR/.venv/bin/pip" -q install --upgrade pip
  "$DIR/.venv/bin/pip" -q install -r "$DIR/requirements.txt"
fi
"$DIR/.venv/bin/python" -m uvicorn main:app --app-dir "$DIR" --host 127.0.0.1 --port "\\\${PORT:-8787}"
`;
    atomicWrite(aw(path.join(appDir,"run.sh")), run); fs.chmodSync(path.join(appDir,"run.sh"),0o755);
  } else if(lang === "node"){
    const pkg = {
      name: bp.appName, private: true, type: "module",
      scripts: { start: "node server.js" },
      dependencies: { express: "^4.19.2", "prom-client": "^15.1.3" }
    };
    atomicWrite(aw(path.join(appDir,"package.json")), JSON.stringify(pkg,null,2));
    const js = `
import express from "express";
import client from "prom-client";
const app = express();
const register = new client.Registry();
register.setDefaultLabels({ app: "${bp.appName}" });
client.collectDefaultMetrics({ register });
app.get("/live", (req,res)=>res.json({status:"ok"}));
app.get("/ready",(req,res)=>res.json({status:"ok"}));
app.get("/metrics", async (req,res)=>{ res.set("Content-Type", register.contentType); res.end(await register.metrics()); });
const PORT = process.env.PORT || 8787;
app.listen(PORT, ()=>console.log("up on", PORT));
`;
    atomicWrite(aw(path.join(appDir,"server.js")), js.trimStart());
  } else {
    // Fallback: drop a README to explain unsupported lang for smoke
    const rd = `# ${bp.appName}
Language '${lang}' not yet auto-wired for runnable smoke; please adapt.`;
    atomicWrite(aw(path.join(appDir,"README.md")), rd);
  }

  console.log(`✅ [DevAge] Runnable skeleton emitted for ${bp.appName} (lang=${lang})`);
} catch(e){
  console.error(`❌ [DevAge] Failed: ${e.message}`); process.exit(1);
}
