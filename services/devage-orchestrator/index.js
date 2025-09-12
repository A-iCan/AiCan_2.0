#!/usr/bin/env node
import fs from 'fs'; import path from 'path';
const bpPath = process.argv[2];
if(!bpPath || !fs.existsSync(bpPath)){ console.error("usage: devage <blueprint.json>"); process.exit(64); }
const bp = JSON.parse(fs.readFileSync(bpPath,'utf8'));
const app = bp.appName || `app-${Date.now()}`;
const lang = (bp.parameters && bp.parameters.language) || 'node';
const appDir = path.join('apps', app);
fs.mkdirSync(appDir, {recursive:true});
if(lang === 'python'){
  const main = `
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
app = FastAPI()
@app.get("/live") 
def live(): return {"status":"live"}
@app.get("/ready")
def ready(): return {"status":"ready"}
@app.get("/metrics", response_class=PlainTextResponse)
def metrics(): return "# HELP app_info Application info\\n# TYPE app_info gauge\\napp_info{version=\\"v7.0\\"} 1\\n"
`;
  fs.writeFileSync(path.join(appDir, 'main.py'), main.trimStart());
  fs.writeFileSync(path.join(appDir, 'requirements.txt'), "fastapi\nuvicorn\n");
} else { // node
  fs.mkdirSync(path.join(appDir,'src'), {recursive:true});
  const pkg = {
    name: app, private: true, version: "0.1.0",
    type: "module",
    scripts: { start: "node src/server.js" },
    dependencies: { express: "^4.19.2" }
  };
  const srv = `
import express from "express";
const app = express();
app.get("/live",  (req,res)=>res.json({status:"live"}));
app.get("/ready", (req,res)=>res.json({status:"ready"}));
app.get("/metrics",(req,res)=>res.type("text/plain").send("# HELP app_info Application info\\n# TYPE app_info gauge\\napp_info{version=\\"v7.0\\"} 1\\n"));
const PORT = process.env.PORT || 3000;
app.listen(PORT, ()=>console.log("up on", PORT));
`;
  fs.writeFileSync(path.join(appDir,'package.json'), JSON.stringify(pkg,null,2));
  fs.writeFileSync(path.join(appDir,'src','server.js'), srv.trimStart());
}
console.log(`✅ T3: generated ${app} (${lang}) with /live,/ready,/metrics`);
