#!/usr/bin/env node
import fs from "fs";
import path from "path";

const bpPath = process.argv[2];
if (!bpPath) { console.error("usage: node .../index.js <blueprint.json>"); process.exit(64); }
const bp = JSON.parse(fs.readFileSync(bpPath, "utf8"));

const app = bp.appName || "app-unknown";
const lang = (bp.parameters && bp.parameters.language) || "node";
const appDir = path.join("apps", app);
fs.mkdirSync(appDir, { recursive: true });

function w(p, s){ fs.mkdirSync(path.dirname(p), {recursive:true}); fs.writeFileSync(p, s); }

if (lang === "python") {
  // minimal FastAPI with /live /ready /metrics
  w(path.join(appDir, "pyproject.toml"), `
[project]
name = "${app}"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = ["fastapi>=0.111", "uvicorn>=0.30"]
  `.trimStart());
  w(path.join(appDir, "app", "main.py"), `
from fastapi import FastAPI, Response
app = FastAPI()
@app.get("/live")  # k8s liveness
def live():  return {"status":"live"}
@app.get("/ready") # k8s readiness
def ready(): return {"status":"ready"}
@app.get("/metrics")
def metrics():
    body = "# HELP app_info Application info\\n# TYPE app_info gauge\\napp_info{version=\\"v7.5\\"} 1\\n"
    return Response(content=body, media_type="text/plain")
  `.trimStart());
  w(path.join(appDir, "start.sh"), `
#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
python3 -m pip -q install --upgrade pip build >/dev/null 2>&1 || true
python3 -m pip -q install fastapi uvicorn >/dev/null 2>&1
exec python3 -m uvicorn app.main:app --host 127.0.0.1 --port "\${PORT:-3000}"
  `.trimStart());
  fs.chmodSync(path.join(appDir,"start.sh"), 0o755);
} else if (lang === "go") {
  w(path.join(appDir, "go.mod"), `module ${app}\n\ngo 1.21\n`);
  w(path.join(appDir, "main.go"), `
package main
import ("github.com/gin-gonic/gin")
func main(){
  r := gin.Default()
  r.GET("/live", func(c){ c.JSON(200, gin.H{"status":"live"}) })
  r.GET("/ready",func(c){ c.JSON(200, gin.H{"status":"ready"}) })
  r.GET("/metrics",func(c){ c.Header("Content-Type","text/plain"); c.String(200, "# HELP app_info Application info\\n# TYPE app_info gauge\\napp_info{version=\\"v7.5\\"} 1\\n") })
  r.Run(":3000")
}
  `.trimStart());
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
app.get("/metrics",(req,res)=>res.type("text/plain").send("# HELP app_info Application info\\n# TYPE app_info gauge\\napp_info{version=\\"v7.5\\"} 1\\n"));
const PORT = process.env.PORT || 3000;
app.listen(PORT, ()=>console.log("up on", PORT));
  `;
  w(path.join(appDir,'package.json'), JSON.stringify(pkg,null,2));
  w(path.join(appDir,'src','server.js'), srv.trimStart());
}
console.log(`✅ T3: generated ${app} (${lang}) with /live,/ready,/metrics`);
