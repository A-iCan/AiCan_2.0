#!/usr/bin/env bash
# ============================================================================
# AiCan Fly — One‑Paste macOS CI/CD & Vercel Fix Pack
# Goal: fix recurring Next.js "Not Found"/server exit issues, enforce Node runtime
# for API routes, scaffold a minimal web UI, wire Vercel + CI, and add a purchase
# test flow for SGN→PDX (Duffel test-ready). Designed for macOS + Homebrew.
# Run from your monorepo root (e.g., ~/AiCan_2.0). Safe to re‑run (idempotent).
# ============================================================================
set -euo pipefail

# ---------- Config ----------
APP_DIR=${APP_DIR:-"apps/aican-fly"}
PORT=${PORT:-3007}
NODE_VERSION_REQ="20"

# ---------- Helpers ----------
cecho(){ local c="$1"; shift; printf "\033[%sm%s\033[0m\n" "$c" "$*"; }
info(){ cecho 34 "[INFO] $*"; }
ok(){ cecho 32 "[OK]   $*"; }
warn(){ cecho 33 "[WARN] $*"; }
err(){ cecho 31 "[ERR]  $*" 1>&2; }
require(){ command -v "$1" >/dev/null 2>&1 || { err "Missing '$1'"; exit 1; }; }
upsert_json(){ # upsert key:value at top-level using jq
  local file="$1" key="$2" value="$3"; tmp="${file}.tmp"
  [ -f "$file" ] || echo '{}' > "$file"
  jq --arg k "$key" --arg v "$value" '.[$k]=$v' "$file" > "$tmp" && mv "$tmp" "$file"
}

# ---------- Preflight ----------
if [[ "$(uname -s)" != "Darwin" ]]; then warn "This pack targets macOS/Homebrew"; fi
if ! command -v brew >/dev/null 2>&1; then warn "Homebrew not found. Install: https://brew.sh"; fi

mkdir -p "$APP_DIR" 
cd "$APP_DIR"

# ---------- Brewfile (optional, deterministic local env) ----------
mkdir -p ../../Brew
cat > ../../Brew/Brewfile <<'BREW'
brew "node@20"
brew "jq"
brew "watchman"
brew "git"
brew "coreutils"
# Optional security tooling (comment out if you prefer lean setup)
# brew "gitleaks"
# brew "semgrep"
# brew "aquasecurity/trivy/trivy"
BREW

if command -v brew >/dev/null 2>&1; then
  info "Applying Brew bundle (non-fatal if fails)"
  brew bundle --file=../../Brew/Brewfile || warn "Brew bundle had non-fatal errors"
fi

# ---------- package.json ----------
if [ ! -f package.json ]; then
  info "Creating minimal package.json"
  cat > package.json <<'PKG'
{
  "name": "aican-fly",
  "private": true,
  "version": "0.1.0",
  "engines": { "node": ">=20 <21" },
  "scripts": {
    "dev": "next dev -p 3007",
    "build": "next build",
    "start": "next start -p 3007",
    "lint": "next lint",
    "type-check": "tsc --noEmit"
  },
  "dependencies": {
    "next": "14.2.5",
    "react": "18.3.1",
    "react-dom": "18.3.1",
    "luxon": "^3.4.4",
    "zod": "^3.23.8"
  },
  "devDependencies": {
    "typescript": "5.6.2",
    "@types/node": "20.12.12",
    "eslint": "8.57.0",
    "eslint-config-next": "14.2.5"
  }
}
PKG
else
  info "Updating package.json scripts/engines (preserve existing)"
  tmp=package.json.tmp
  node -e '
const fs=require("fs");const f=JSON.parse(fs.readFileSync("package.json","utf8"));
f.engines={...(f.engines||{}),node:">=20 <21"};
f.scripts={...(f.scripts||{}),dev:"next dev -p 3007",build:"next build",start:"next start -p 3007",lint:f.scripts?.lint||"next lint", "type-check":f.scripts?.["type-check"]||"tsc --noEmit"};
fs.writeFileSync("package.json",JSON.stringify(f,null,2));' 
fi

# Remove ESM flag that breaks CommonJS dev tools (if present)
if grep -q '"type"\s*:\s*"module"' package.json 2>/dev/null; then
  info "Removing type=module for broader compatibility"
  jq 'del(.type)' package.json > package.json.tmp && mv package.json.tmp package.json
fi

# ---------- tsconfig & next config ----------
mkdir -p app lib public scripts
cat > tsconfig.json <<'TS'
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2022", "DOM"],
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "jsx": "preserve",
    "strict": true,
    "noEmit": true,
    "baseUrl": ".",
    "paths": { "@/*": ["./*"] }
  },
  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx"],
  "exclude": ["node_modules"]
}
TS

cat > next.config.mjs <<'NEXT'
/** @type {import('next').NextConfig} */
const securityHeaders = [
  { key: 'X-Frame-Options', value: 'SAMEORIGIN' },
  { key: 'X-Content-Type-Options', value: 'nosniff' },
  { key: 'Referrer-Policy', value: 'no-referrer-when-downgrade' },
  { key: 'Permissions-Policy', value: 'geolocation=(self)' }
];
export default {
  reactStrictMode: true,
  experimental: { serverActions: { bodySizeLimit: '2mb' } },
  headers: async () => [{ source: '/(.*)', headers: securityHeaders }]
};
NEXT

# ---------- minimal app shell (fixes / 404) ----------
mkdir -p app
cat > app/layout.tsx <<'LAY'
export const metadata = { title: 'AiCan Fly', description: 'Arrival-time flight planning' };
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en"><body style={{fontFamily:'Inter,system-ui,sans-serif',background:'#0b0b0b',color:'#fafafa'}}>{children}</body></html>
  );
}
LAY

cat > app/page.tsx <<'PAGE'
'use client'
import { useEffect, useState } from 'react'

type Health = { status:string; uptime:number; memory:{rss:number}; gps?:{lat:number;lon:number;label?:string} }

type PlanReq = { origin:string; destination:string; arriveByLocal:string; prefs?:{ minLayoverMins?:number } }

type PlanResp = { ok:boolean; window?:{ earliest:string; latest:string }; reason?:string }

export default function Home(){
  const [health,setHealth]=useState<Health|null>(null)
  const [resp,setResp]=useState<PlanResp|undefined>()
  const [loading,setLoading]=useState(false)
  useEffect(()=>{ fetch('/api/health').then(r=>r.json()).then(setHealth).catch(()=>{}) },[])
  const [origin,setOrigin]=useState('SGN');
  const [dest,setDest]=useState('PDX');
  const [arrive,setArrive]=useState(new Date(Date.now()+5*24*3600*1000).toISOString().slice(0,16))
  async function plan(){
    setLoading(true)
    const body:PlanReq={origin,destination:dest,arriveByLocal:arrive}
    const r=await fetch('/api/arrivals',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
    setResp(await r.json()); setLoading(false)
  }
  return (
    <main style={{padding:'32px'}}>
      <h1 style={{fontSize:28,marginBottom:8}}>AiCan Fly</h1>
      <p style={{opacity:.7,marginBottom:16}}>Arrival-time flight planning • SGN→PDX demo</p>
      <div style={{display:'grid',gap:12,maxWidth:720}}>
        <label>Origin <input value={origin} onChange={e=>setOrigin(e.target.value.toUpperCase())}/></label>
        <label>Destination <input value={dest} onChange={e=>setDest(e.target.value.toUpperCase())}/></label>
        <label>Arrive by (local dest time)
          <input type="datetime-local" value={arrive} onChange={e=>setArrive(e.target.value)} />
        </label>
        <button onClick={plan} disabled={loading} style={{padding:'10px 14px',borderRadius:8,background:'#fff',color:'#000',fontWeight:700}}>{loading?'Planning…':'Plan by arrival'}</button>
        {resp && (
          <pre style={{background:'#111',padding:12,borderRadius:8,overflow:'auto'}}>{JSON.stringify(resp,null,2)}</pre>
        )}
        <h3>Health</h3>
        <pre style={{background:'#111',padding:12,borderRadius:8,overflow:'auto'}}>{JSON.stringify(health,null,2)}</pre>
      </div>
    </main>
  )
}
PAGE

# ---------- API: health + arrivals (+ skeleton purchase) ----------
mkdir -p app/api/health app/api/arrivals app/api/purchase/initiate app/api/purchase/confirm

cat > app/api/health/route.ts <<'HEALTH'
export const runtime = 'nodejs'
import os from 'os'
export async function GET(){
  const mem=process.memoryUsage()
  const gpsRaw = process.env.TERMINAL_GPS || '' // format: "lat,lon[,label]"
  const gps = gpsRaw ? (()=>{ const [lat,lon,label] = gpsRaw.split(','); return {lat:Number(lat),lon:Number(lon),label}; })() : undefined
  return new Response(JSON.stringify({ status:'ok', uptime: process.uptime(), memory:{rss:mem.rss}, hostname: os.hostname(), gps }), { headers:{'content-type':'application/json'} })
}
HEALTH

cat > app/api/arrivals/route.ts <<'ARRIVE'
export const runtime = 'nodejs'
import { DateTime } from 'luxon'

export async function POST(req: Request){
  try{
    const body = await req.json()
    const { origin, destination, arriveByLocal, prefs } = body || {}
    if(!origin || !destination || !arriveByLocal){
      return Response.json({ ok:false, reason:'origin, destination, arriveByLocal required' }, { status:400 })
    }
    // Assume long-haul + connection behavior heuristics; real impl uses GDS/DUFFEL search
    const minLay = Number(prefs?.minLayoverMins ?? 90)
    const destArrive = DateTime.fromISO(arriveByLocal, { zone:'local' })
    if(!destArrive.isValid){ return Response.json({ ok:false, reason:'invalid arriveByLocal' }, { status:400 }) }

    // naive estimate: 16h block time SGN->PDX w/ intl connection + buffers
    const blockHours = 16
    const earliest = destArrive.minus({ hours: blockHours + 6 }).toISO()
    const latest   = destArrive.minus({ hours: blockHours + Math.max(2, minLay/60) }).toISO()

    return Response.json({ ok:true, window:{ earliest, latest } })
  }catch(e){
    return Response.json({ ok:false, reason:'bad request' }, { status:400 })
  }
}
ARRIVE

cat > app/api/purchase/initiate/route.ts <<'BUY1'
export const runtime = 'nodejs'
// Initiates a Duffel test purchase if DUFFEL_TOKEN set; else returns 501
export async function POST(req: Request){
  if(!process.env.DUFFEL_TOKEN){
    return Response.json({ ok:false, reason:'DUFFEL_TOKEN not configured' }, { status:501 })
  }
  const payload = await req.json().catch(()=>({}))
  // TODO: Map payload -> Duffel offer selection; for now echo
  return Response.json({ ok:true, mode:'test', received: payload })
}
BUY1

cat > app/api/purchase/confirm/route.ts <<'BUY2'
export const runtime = 'nodejs'
export async function POST(req: Request){
  if(!process.env.DUFFEL_TOKEN){
    return Response.json({ ok:false, reason:'DUFFEL_TOKEN not configured' }, { status:501 })
  }
  const payload = await req.json().catch(()=>({}))
  // TODO: call Duffel orders API in test mode
  return Response.json({ ok:true, confirmation: { id: 'TEST-ORDER-123', at: new Date().toISOString(), echo: payload } })
}
BUY2

# ---------- Minimal ESLint (optional) ----------
cat > eslint.config.js <<'ESL'
import next from 'eslint-config-next'
export default [ next ]
ESL

# ---------- Simple runtime guard (local) ----------
mkdir -p ../../scripts
cat > ../../scripts/runtime_guard.sh <<'GUARD'
#!/usr/bin/env bash
set -euo pipefail
fails=0
while IFS= read -r -d '' f; do
  if ! grep -q "export const runtime = 'nodejs'\|export const runtime = \"nodejs\"" "$f"; then
    echo "[RUNTIME-GUARD] Missing runtime=nodejs in $f" >&2
    fails=$((fails+1))
  fi
done < <(find apps/aican-fly/app/api -name 'route.ts' -print0 2>/dev/null)
[ "$fails" -eq 0 ] && echo "[RUNTIME-GUARD] OK" || { echo "[RUNTIME-GUARD] FAIL=$fails"; exit 1; }
GUARD
chmod +x ../../scripts/runtime_guard.sh

# ---------- Developer CLI (fly.sh subset) ----------
cat > ../../scripts/fly.sh <<'FLY'
#!/usr/bin/env bash
set -euo pipefail
CMD="${1:-}"; shift || true
case "$CMD" in
  guard) scripts/runtime_guard.sh ;;
  link)  (cd apps/aican-fly && vercel link --yes --prod) ;;
  envs)  (
    cd apps/aican-fly || exit 1
    [[ -n "${GEMINI_API_KEY:-}" ]] && for e in development preview production; do printf "%s" "$GEMINI_API_KEY" | vercel env add GEMINI_API_KEY "$e"; done
    [[ -n "${DUFFEL_TOKEN:-}" ]] && for e in development preview production; do printf "%s" "$DUFFEL_TOKEN" | vercel env add DUFFEL_TOKEN "$e"; done
    [[ -n "${JWT_SECRET:-}" ]] && for e in development preview production; do printf "%s" "$JWT_SECRET" | vercel env add JWT_SECRET "$e"; done
    vercel env pull .env.local
  ) ;;
  smoke) (
    set -e; PORT=${PORT:-3007}
    curl -fsS http://localhost:$PORT/api/health | jq .
    curl -fsS -X POST http://localhost:$PORT/api/arrivals -H 'content-type: application/json' \
      -d '{"origin":"SGN","destination":"PDX","arriveByLocal":"'"$(date -v+7d +%Y-%m-%dT18:00)"'"}' | jq .
  ) ;;
  deploy) (cd apps/aican-fly && vercel --prod --yes) ;;
  *) echo "Usage: fly {guard|link|envs|smoke|deploy}"; exit 1 ;;
esac
FLY
chmod +x ../../scripts/fly.sh

# ---------- GitHub Actions (lean CI) ----------
mkdir -p ../../.github/workflows
cat > ../../.github/workflows/fly-ci.yaml <<'YAML'
name: Fly CI
on: { push: { branches: [ main ] }, pull_request: { branches: [ main ] } }
jobs:
  ci:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: 'npm' }
      - name: Install deps
        run: |
          cd apps/aican-fly
          npm ci || npm install
      - name: Type check & lint
        run: |
          cd apps/aican-fly
          npm run type-check
          npm run lint --if-present
      - name: Runtime guard
        run: bash scripts/runtime_guard.sh
      - name: Build
        run: |
          cd apps/aican-fly
          npm run build
      - name: Deploy (main)
        if: github.ref == 'refs/heads/main'
        env:
          VERCEL_TOKEN: ${{ secrets.VERCEL_TOKEN }}
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          DUFFEL_TOKEN: ${{ secrets.DUFFEL_TOKEN }}
          JWT_SECRET: ${{ secrets.JWT_SECRET }}
        run: bash scripts/fly.sh deploy
YAML

# ---------- Install node deps ----------
info "Installing node dependencies (may take a minute)"
if command -v npm >/dev/null 2>&1; then
  npm install --no-audit --no-fund || npm install || true
else
  err "npm not found; install Node.js >= $NODE_VERSION_REQ"
fi

# ---------- Final messages ----------
ok "Scaffold & fixes applied to $APP_DIR"
cat <<MSG
Next steps (local):
  1) export TERMINAL_GPS="10.8231,106.6297,Bien Hoa"   # optional GPS tag for /api/health
  2) npm run dev        # then open http://localhost:$PORT
  3) In a new tab: bash scripts/fly.sh smoke
Vercel:
  4) vercel login && bash scripts/fly.sh link
  5) export DUFFEL_TOKEN=sk_test_xxx  GEMINI_API_KEY=sk_xxx  JWT_SECRET=change_me
     bash scripts/fly.sh envs
  6) bash scripts/fly.sh deploy

SGN→PDX purchase test (test-mode skeleton):
  curl -s -X POST $(vercel --local 2>/dev/null || echo http://localhost:$PORT)/api/purchase/initiate \
    -H 'content-type: application/json' -d '{"origin":"SGN","destination":"PDX","when":"this_week"}' | jq .
MSG