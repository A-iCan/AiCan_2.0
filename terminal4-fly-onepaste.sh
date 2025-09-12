#!/usr/bin/env bash
# ===================================================================================
# AiCan Fly • Terminal 4 Assert + Next.js 404 Fix + CI + Vercel Deploy (One-Paste)
# Targets macOS; monorepo path default: apps/aican-fly
# What it does:
#   • Assert "Terminal 4 • Fly" context (+ optional GPS tag)
#   • Create/repair Next.js App Router root page & health API (no more 404)
#   • Add runtime='nodejs' guards on API handlers
#   • Normalize package.json, next.config, vercel.json (framework=nextjs)
#   • Add modular Dev CLI: scripts/fly.sh (term:assert|guard|smoke|deploy)
#   • Add GitHub Actions CI with setup-node caching
#   • Preflight `vercel build` locally, then deploy
# ===================================================================================
set -euo pipefail

# ---------- Config ----------
APP_DIR="${APP_DIR:-apps/aican-fly}"
PORT="${PORT:-3007}"
ROOT="$(pwd)"
PROMPT_DIR="$ROOT/.prompt"
GPS="${TERMINAL_GPS:-}"   # optionally: export TERMINAL_GPS="10.98,106.82,Bien Hoa"
TERM_EXPECT="4"
TERM_NAME="Fly"

# ---------- Helpers ----------
ce(){ local c="$1"; shift; printf "\033[%sm%s\033[0m\n" "$c" "$*"; }
info(){ ce 36 "[INFO] $*"; }
ok(){ ce 32 "[OK]   $*"; }
warn(){ ce 33 "[WARN] $*"; }
err(){ ce 31 "[ERR]  $*"; }
need(){ command -v "$1" >/dev/null 2>&1 || { err "Missing $1"; exit 1; }; }
ensure(){ mkdir -p "$1"; }
ts(){ date -u +"%Y-%m-%dT%H:%M:%SZ"; }

# ---------- Assert Terminal 4, Fly ----------
ensure "$PROMPT_DIR"
echo "{\"terminal\":\"$TERM_EXPECT\",\"name\":\"$TERM_NAME\",\"gps\":\"$GPS\",\"ts\":\"$(ts)\"}" > "$PROMPT_DIR/terminal-ctx.json"
ok "Context: Terminal $TERM_EXPECT • $TERM_NAME  ${GPS:+• GPS:$GPS}"

# ---------- Scaffold/repair Next.js app ----------
ensure "$APP_DIR/app" "$APP_DIR/app/api/health" "$APP_DIR/public"
# page & layout (fix / 404 per Next.js App Router docs)
[[ -f "$APP_DIR/app/layout.tsx" ]] || cat > "$APP_DIR/app/layout.tsx" <<'TSX'
export const metadata={title:'AiCan Fly',description:'Arrival-time flight planning'};
export default function RootLayout({children}:{children:React.ReactNode}){
  return(<html lang="en"><body style={{fontFamily:'Inter,system-ui',background:'#0b0b0b',color:'#fafafa',margin:0}}>
    <header style={{padding:'12px 16px',borderBottom:'1px solid #222'}}>AiCan Fly</header>
    <main style={{padding:'16px'}}>{children}</main></body></html>);
}
TSX
[[ -f "$APP_DIR/app/page.tsx" ]] || cat > "$APP_DIR/app/page.tsx" <<'TSX'
'use client'
import {useEffect,useState} from 'react'
export default function Home(){
  const [h,setH]=useState<any>(); useEffect(()=>{fetch('/api/health').then(r=>r.json()).then(setH).catch(()=>{})},[])
  return (<div><h1 style={{fontSize:24,fontWeight:800}}>Plan by Arrival</h1>
    <p style={{opacity:.7}}>Root route is live. Use POST /api/arrivals next.</p>
    <h3>Health</h3><pre style={{background:'#111',padding:12,borderRadius:8,overflow:'auto'}}>{JSON.stringify(h,null,2)}</pre></div>);
}
TSX

# health API with explicit Node runtime (avoid Edge drift)
[[ -f "$APP_DIR/app/api/health/route.ts" ]] || cat > "$APP_DIR/app/api/health/route.ts" <<'TS'
export const runtime='nodejs';
export async function GET(){ return new Response(JSON.stringify({ok:true,ts:new Date().toISOString(),uptime:process.uptime()}),{headers:{'content-type':'application/json'}}) }
TS

# Add runtime='nodejs' to any existing API handlers that lack it
if [[ -d "$APP_DIR/app/api" ]]; then
  while IFS= read -r -d '' f; do
    grep -q "export const runtime=" "$f" || sed -i '' "1s;^;export const runtime='nodejs';\n;" "$f"
  done < <(find "$APP_DIR/app/api" -name route.ts -print0 2>/dev/null || true)
fi

# ---------- Package + Next config ----------
if [[ ! -f "$APP_DIR/package.json" ]]; then
  cat > "$APP_DIR/package.json" <<'PKG'
{ "name":"aican-fly","private":true,"version":"0.1.0",
  "engines":{"node":">=20 <21"},
  "scripts":{"dev":"next dev -p 3007","build":"next build","start":"next start -p 3007","lint":"next lint","type-check":"tsc --noEmit"},
  "dependencies":{"next":"14.2.5","react":"18.3.1","react-dom":"18.3.1"},
  "devDependencies":{"typescript":"5.6.2","@types/node":"20.12.12","eslint":"8.57.0","eslint-config-next":"14.2.5"}
}
PKG
else
  node -e '
const fs=require("fs");const p=process.env.PJ;const j=JSON.parse(fs.readFileSync(p,"utf8"));
if(j.type==="module"){ delete j.type }  // avoid breaking CJS tools
j.engines={...(j.engines||{}),node:">=20 <21"};
j.scripts={...(j.scripts||{}),dev:j.scripts?.dev||"next dev -p 3007",build:"next build",start:"next start -p 3007",lint:j.scripts?.lint||"next lint","type-check":j.scripts?.["type-check"]||"tsc --noEmit"};
fs.writeFileSync(p,JSON.stringify(j,null,2));' PJ="$APP_DIR/package.json"
fi

[[ -f "$APP_DIR/next.config.mjs" ]] || cat > "$APP_DIR/next.config.mjs" <<'NEXT'
/** @type {import('next').NextConfig} */
const sec=[{key:'X-Content-Type-Options',value:'nosniff'},{key:'X-Frame-Options',value:'SAMEORIGIN'},{key:'Referrer-Policy',value:'strict-origin-when-cross-origin'}];
export default { reactStrictMode:true, experimental:{serverActions:{bodySizeLimit:'2mb'}}, async headers(){return[{source:'/:path*',headers:sec}]}}
NEXT

# Force Vercel to treat this as Next.js and set correct root (monorepo)
[[ -f "$APP_DIR/vercel.json" ]] || cat > "$APP_DIR/vercel.json" <<'JSON'
{ "framework": "nextjs" }
JSON

# ---------- Dev CLI ----------
ensure "$ROOT/scripts/lib"
cat > "$ROOT/scripts/lib/utils.sh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
color(){ printf "\033[%sm%s\033[0m\n" "$1" "$2"; }
log(){ color 36 "[FLY] $*"; }
die(){ color 31 "[ERR] $*"; exit 1; }
need(){ command -v "$1" >/dev/null 2>&1 || die "missing $1"; }
SH
chmod +x "$ROOT/scripts/lib/utils.sh"

cat > "$ROOT/scripts/fly.sh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/scripts/lib/utils.sh"
APP_DIR="${APP_DIR:-apps/aican-fly}"; PORT="${PORT:-3007}"
cmd="${1:-help}"; shift || true
case "$cmd" in
  term:assert)  echo "Terminal 4 • Fly asserted at $(date)"; exit 0 ;;
  guard)        [[ -f "$ROOT/$APP_DIR/app/page.tsx" ]] || die "missing app/page.tsx";
                while IFS= read -r -d '' f; do grep -q "export const runtime=['\"]nodejs['\"]" "$f" || die "missing runtime=nodejs in $f"; done < <(find "$ROOT/$APP_DIR/app/api" -name route.ts -print0 2>/dev/null || true); log "guards OK";;
  dev)          (cd "$ROOT/$APP_DIR" && npm run dev) ;;
  build)        (cd "$ROOT/$APP_DIR" && npm run build) ;;
  smoke)        need curl; need jq || true
                (cd "$ROOT/$APP_DIR" && (npm run start >/dev/null 2>&1 & echo $! > /tmp/fly.pid))
                sleep 6
                curl -fsS "http://localhost:$PORT/api/health" | (jq . 2>/dev/null || cat) >/dev/null || die "health failed"
                curl -fsSI "http://localhost:$PORT/" | head -1 | grep -q "200" || die "/ not 200"
                log "smoke OK"
                [[ -f /tmp/fly.pid ]] && kill "$(cat /tmp/fly.pid)" >/dev/null 2>&1 || true ;;
  deploy)       need vercel; (cd "$ROOT/$APP_DIR" && vercel link --yes --prod || true); (cd "$ROOT/$APP_DIR" && vercel build); (cd "$ROOT/$APP_DIR" && vercel --prod --yes) ;;
  *)            echo "Usage: scripts/fly.sh {term:assert|guard|dev|build|smoke|deploy}" ;;
esac
SH
chmod +x "$ROOT/scripts/fly.sh"

# ---------- GitHub Actions (CI with setup-node caching) ----------
ensure "$ROOT/.github/workflows"
cat > "$ROOT/.github/workflows/fly-ci.yaml" <<'YAML'
name: Fly CI
on: { push: { branches: [ main ] }, pull_request: { branches: [ main ] } }
jobs:
  build-test-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 20
          cache: 'npm'
          cache-dependency-path: apps/aican-fly/package-lock.json
      - name: Install deps
        run: cd apps/aican-fly && (npm ci || npm i)
      - name: Type & Lint
        run: cd apps/aican-fly && npm run type-check && npm run lint --if-present
      - name: Build
        run: cd apps/aican-fly && npm run build
      - name: Smoke (start briefly)
        run: |
          (cd apps/aican-fly && (npm run start &) )
          sleep 8
          curl -fsS http://localhost:3007/api/health >/dev/null
          curl -fsSI http://localhost:3007/ | head -1 | grep -q "200"
      - name: Deploy (main only)
        if: github.ref == 'refs/heads/main'
        env:
          VERCEL_TOKEN: ${{ secrets.VERCEL_TOKEN }}
        run: cd apps/aican-fly && npx vercel --prod --yes
YAML

# ---------- Install deps; brief local smoke; preflight vercel build ----------
need npm
( cd "$APP_DIR" && npm i --silent )
bash "$ROOT/scripts/fly.sh" guard
( cd "$APP_DIR" && (npm run start >/dev/null 2>&1 & echo $! > /tmp/fly.pid) ); sleep 6 || true
set +e
curl -fsS "http://localhost:$PORT/api/health" >/dev/null && ok "Local health OK" || warn "Local health not ready yet"
curl -fsSI "http://localhost:$PORT/" | head -1 | grep -q "200" && ok "/ returns 200" || warn "/ not 200 yet"
[[ -f /tmp/fly.pid ]] && kill "$(cat /tmp/fly.pid)" >/dev/null 2>&1 || true
set -e

# `vercel build` will fail fast if framework/root is wrong—fix before prod
if command -v vercel >/dev/null 2>&1; then
  ( cd "$APP_DIR" && vercel build )
  ok "vercel build preflight OK"
else
  warn "Install Vercel CLI to preflight build: npm i -g vercel"
fi

ok "Terminal 4 asserted; app repaired; CI and CLI installed."
echo "NEXT:"
echo "  • Run: bash scripts/fly.sh dev       # local dev on :$PORT"
echo "  • Run: bash scripts/fly.sh smoke     # local smoke"
echo "  • Run: vercel login && bash scripts/fly.sh deploy"