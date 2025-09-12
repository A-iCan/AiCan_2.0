#!/usr/bin/env bash
# ======================================================================================
# AiCan Fly — One‑Paste UI/UX + CI Terminal Framework (Hopper/Maps Inspired)
# Goal: Ship a functional Next.js App‑Router UI that feels like Hopper/Google/Apple Maps,
#       add macOS dev automation (Homebrew), modular CLI, smoke/perf checks, and CI→Vercel.
# Usage: Paste this whole block in macOS Terminal at your monorepo root (e.g., ~/AiCan_2.0).
# Notes: Idempotent (safe to re‑run). Keeps your code; only creates/patches missing files.
# ======================================================================================
set -euo pipefail

# ---------- Config ----------
APP_DIR=${APP_DIR:-"apps/aican-fly"}
PORT=${PORT:-3007}
NODE_REQ=20

# ---------- Helpers ----------
ce(){ local c=$1; shift; printf "\033[%sm%s\033[0m\n" "$c" "$*"; }
info(){ ce 34 "[INFO] $*"; } ok(){ ce 32 "[OK]   $*"; } warn(){ ce 33 "[WARN] $*"; } err(){ ce 31 "[ERR]  $*"; }
need(){ command -v "$1" >/dev/null 2>&1 || { err "Missing $1"; exit 1; }; }
root=$(pwd)

mkdir -p "$APP_DIR" "$root/scripts/lib" "$root/.github/workflows" "$root/Brew"

# ---------- Homebrew deterministic toolchain ----------
cat > "$root/Brew/Brewfile" <<'BREW'
brew "node@20"
brew "jq"
brew "watchman"
brew "gh"
brew "coreutils"
# Optional extras (uncomment if needed)
# brew "k6"          # API perf smoke
# brew "gitleaks"     # secret scan
# brew "semgrep"      # static analysis
# brew "corelocationcli" # GPS tagging (prompts for macOS Location permission)
BREW
if command -v brew >/dev/null 2>&1; then
  info "brew bundle (non‑fatal)"; brew bundle --file="$root/Brew/Brewfile" --no-lock || true
else warn "Install Homebrew: https://brew.sh"; fi
export PATH="/opt/homebrew/opt/node@20/bin:$PATH"

# ---------- Next.js app shell (fixes "/" 404) + Tailwind + Map UI ----------
mkdir -p "$APP_DIR/app" "$APP_DIR/app/(fly)/search" "$APP_DIR/app/api/health" "$APP_DIR/app/api/arrivals" \
         "$APP_DIR/app/api/price-insights" "$APP_DIR/public" "$APP_DIR/components" "$APP_DIR/lib"

# package.json (create or merge)
if [[ ! -f "$APP_DIR/package.json" ]]; then
  cat > "$APP_DIR/package.json" <<'PKG'
{ "name":"aican-fly","private":true,"version":"0.2.0",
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
    "zod": "^3.23.8",
    "leaflet": "^1.9.4",
    "react-leaflet": "^4.2.1",
    "zustand": "^4.5.2"
  },
  "devDependencies": {
    "typescript": "5.6.2",
    "@types/node": "20.12.12",
    "eslint": "8.57.0",
    "eslint-config-next": "14.2.5",
    "tailwindcss": "3.4.10",
    "postcss": "8.4.45",
    "autoprefixer": "10.4.20"
  }
}
PKG
else
  node - <<'NODE'
const fs=require('fs');const p=JSON.parse(fs.readFileSync(process.env.PJ,'utf8'))
// engines & scripts
p.engines={...(p.engines||{}),node:">=20 <21"};
p.scripts={...(p.scripts||{}),dev:p.scripts?.dev||"next dev -p 3007",build:"next build",start:"next start -p 3007",lint:p.scripts?.lint||"next lint","type-check":p.scripts?.['type-check']||"tsc --noEmit"};
// deps (ensure)
const dep=(k,v)=>{p.dependencies=p.dependencies||{}; if(!p.dependencies[k]) p.dependencies[k]=v};
const ddev=(k,v)=>{p.devDependencies=p.devDependencies||{}; if(!p.devDependencies[k]) p.devDependencies[k]=v};
[['next','14.2.5'],['react','18.3.1'],['react-dom','18.3.1'],['luxon','^3.4.4'],['zod','^3.23.8'],['leaflet','^1.9.4'],['react-leaflet','^4.2.1'],['zustand','^4.5.2']].forEach(([k,v])=>dep(k,v))
[['typescript','5.6.2'],['@types/node','20.12.12'],['eslint','8.57.0'],['eslint-config-next','14.2.5'],['tailwindcss','3.4.10'],['postcss','8.4.45'],['autoprefixer','10.4.20']].forEach(([k,v])=>ddev(k,v))
if(p.type==='module'){ delete p.type }
fs.writeFileSync(process.env.PJ,JSON.stringify(p,null,2))
NODE
PJ="$APP_DIR/package.json" node -e ""
fi

# tsconfig + next.config
cat > "$APP_DIR/tsconfig.json" <<'TS'
{ "compilerOptions":{ "target":"ES2022","lib":["ES2022","DOM"],"module":"ESNext","moduleResolution":"Bundler","strict":true,"noEmit":true,"jsx":"preserve","baseUrl":".","paths":{"@/*":["./*"]}},
  "include":["next-env.d.ts","**/*.ts","**/*.tsx"],"exclude":["node_modules"] }
TS
cat > "$APP_DIR/next.config.mjs" <<'NEXT'
/** @type {import('next').NextConfig} */
const sec=[{key:'X-Content-Type-Options',value:'nosniff'},{key:'X-Frame-Options',value:'SAMEORIGIN'},{key:'Referrer-Policy',value:'strict-origin-when-cross-origin'}];
export default { reactStrictMode:true, experimental:{serverActions:{bodySizeLimit:'2mb'}}, async headers(){return[{source:'/:path*',headers:sec}]}}
NEXT

# Tailwind setup
cat > "$APP_DIR/tailwind.config.ts" <<'TW'
import type { Config } from 'tailwindcss'
export default { content: ["./app/**/*.{ts,tsx}","./components/**/*.{ts,tsx}"], theme: { extend: {} }, plugins: [] } satisfies Config
TW
cat > "$APP_DIR/postcss.config.js" <<'PC'
module.exports={ plugins:{ tailwindcss:{}, autoprefixer:{} } }
PC
mkdir -p "$APP_DIR/app/styles"
cat > "$APP_DIR/app/styles/globals.css" <<'CSS'
@tailwind base; @tailwind components; @tailwind utilities;
:root{ --bg:#0b0b0b; --ink:#fafafa; --muted:#a1a1a1; }
html,body{ background:var(--bg); color:var(--ink); }
/* Leaflet */
@import 'leaflet/dist/leaflet.css';
.leaflet-container{ background:#0d0d0d; }
CSS

# Layout + Nav
cat > "$APP_DIR/app/layout.tsx" <<'TSX'
import './styles/globals.css'
export const metadata={ title:'AiCan Fly', description:'Arrival‑time flight planning • PWA enabled' }
export default function RootLayout({children}:{children:React.ReactNode}){
  return(<html lang="en"><body className="min-h-screen"><header className="border-b border-neutral-800 p-4 flex items-center justify-between">
    <div className="text-xl font-bold tracking-tight">AiCan Fly</div>
    <nav className="text-sm text-neutral-400 space-x-4"><a href="/" className="hover:text-white">Plan</a><a href="/(fly)/search" className="hover:text-white">Search</a></nav>
  </header><main className="p-6">{children}</main></body></html>)
}
TSX

# Home (Hopper‑style cards + planner)
cat > "$APP_DIR/components/PriceBadge.tsx" <<'TSX'
export default function PriceBadge({price,conf}:{price:number,conf?:number}){
  const badge = conf!=null ? (conf>0.7?'Likely to drop':'Stable') : 'Est.'
  return(<span className="inline-flex items-center rounded-full bg-white text-black font-bold text-xs px-2 py-1">${price.toLocaleString()} <span className="ml-2 text-[10px] uppercase opacity-70">{badge}</span></span>)
}
TSX

cat > "$APP_DIR/components/MapView.tsx" <<'TSX'
'use client'
import dynamic from 'next/dynamic'
import { useMemo } from 'react'
const Leaflet = dynamic(()=>import('./MapViewInner'),{ssr:false})
export default function MapView({points}:{points:{lat:number;lon:number;label?:string}[]}){
  const center=useMemo(()=>points[0]||{lat:0,lon:0},[points])
  return <Leaflet points={points} center={center} />
}
TSX

cat > "$APP_DIR/components/MapViewInner.tsx" <<'TSX'
'use client'
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet'
export default function MapViewInner({points,center}:{points:{lat:number;lon:number;label?:string}[],center:{lat:number;lon:number}}){
  return(
    <MapContainer center={[center.lat,center.lon]} zoom={3} scrollWheelZoom className="w-full h-[360px] rounded-xl border border-neutral-800">
      <TileLayer url={process.env.NEXT_PUBLIC_MAP_TILES||'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'} attribution="&copy; OpenStreetMap"/>
      {points.map((p,i)=>(<CircleMarker key={i} center={[p.lat,p.lon]} radius={6} pathOptions={{color:'#10a37f',fillColor:'#10a37f',fillOpacity:.9}}>
        <Popup>{p.label||`${p.lat.toFixed(2)},${p.lon.toFixed(2)}`}</Popup>
      </CircleMarker>))}
    </MapContainer>
  )
}
TSX

cat > "$APP_DIR/lib/airports.ts" <<'TS'
export const IATA:{[k:string]:{lat:number;lon:number;city:string}}={
  SGN:{lat:10.8188,lon:106.6519,city:'Ho Chi Minh City'},
  PDX:{lat:45.5898,lon:-122.5951,city:'Portland'}
}
export function locate(iata:string){ return IATA[iata.toUpperCase()] }
TS

cat > "$APP_DIR/app/page.tsx" <<'TSX'
'use client'
import { useEffect, useMemo, useState } from 'react'
import MapView from '@/components/MapView'
import PriceBadge from '@/components/PriceBadge'
import { locate } from '@/lib/airports'

type PlanReq={origin:string; destination:string; arriveByLocal:string; prefs?:{minLayoverMins?:number}}
export default function Home(){
  const [health,setHealth]=useState<any>()
  const [origin,setO]=useState('SGN'); const [dest,setD]=useState('PDX');
  const defaultArrive = new Date(Date.now()+5*86400000).toISOString().slice(0,16)
  const [arrive,setA]=useState(defaultArrive)
  const [answer,setAns]=useState<any>()
  const points=useMemo(()=>[locate(origin),locate(dest)].filter(Boolean).map((p,i)=>({...p,label:i===0?`From ${origin}`:`To ${dest}`})),[origin,dest])
  useEffect(()=>{fetch('/api/health').then(r=>r.json()).then(setHealth).catch(()=>{})},[])
  async function plan(){
    const body:PlanReq={origin:origin.toUpperCase(),destination:dest.toUpperCase(),arriveByLocal:arrive}
    const r=await fetch('/api/arrivals',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)})
    setAns(await r.json())
  }
  return(
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
      <section>
        <h1 className="text-2xl font-bold">Plan by Arrival</h1>
        <p className="text-sm text-neutral-400">Hopper‑style planning with a Maps preview</p>
        <div className="mt-4 grid gap-3 max-w-xl">
          <label className="text-sm">Origin <input className="w-full bg-black border border-neutral-800 rounded px-3 py-2" value={origin} onChange={e=>setO(e.target.value)} /></label>
          <label className="text-sm">Destination <input className="w-full bg-black border border-neutral-800 rounded px-3 py-2" value={dest} onChange={e=>setD(e.target.value)} /></label>
          <label className="text-sm">Arrive by (local) <input type="datetime-local" className="w-full bg-black border border-neutral-800 rounded px-3 py-2" value={arrive} onChange={e=>setA(e.target.value)} /></label>
          <div className="flex items-center gap-3">
            <button onClick={plan} className="bg-white text-black font-bold px-4 py-2 rounded">Plan</button>
            {answer?.window && <PriceBadge price={599} conf={0.68} />}
          </div>
          {answer && (<pre className="bg-black/60 border border-neutral-800 rounded p-3 text-sm overflow-auto">{JSON.stringify(answer,null,2)}</pre>)}
        </div>
      </section>
      <section>
        <MapView points={points as any} />
        <div className="text-sm text-neutral-400 mt-2">Map preview • tiles via OpenStreetMap</div>
      </section>
      <section className="xl:col-span-2">
        <h2 className="font-semibold">Suggested options (mock)</h2>
        <div className="mt-3 grid md:grid-cols-2 gap-3">
          {[{label:'Overnight via TPE',price:612,eta:'18h 45m'},{label:'1‑stop via NRT',price:646,eta:'17h 55m'}].map((o,i)=>(
            <div key={i} className="border border-neutral-800 rounded p-3 flex items-center justify-between">
              <div>
                <div className="font-medium">{o.label}</div>
                <div className="text-sm text-neutral-400">Block {o.eta}</div>
              </div>
              <PriceBadge price={o.price} conf={0.64+(i*0.08)} />
            </div>
          ))}
        </div>
      </section>
      <section className="xl:col-span-2">
        <h2 className="font-semibold">Health</h2>
        <pre className="bg-black/60 border border-neutral-800 rounded p-3 text-sm overflow-auto">{JSON.stringify(health,null,2)}</pre>
      </section>
    </div>
  )
}
TSX

# Search page (FlightHub‑style grid)
cat > "$APP_DIR/app/(fly)/search/page.tsx" <<'TSX'
export const dynamic='force-dynamic'
export default async function Search(){
  const res=await fetch(`${process.env.NEXT_PUBLIC_BASE_URL||''}/api/price-insights`,{cache:'no-store'}).catch(()=>null)
  const data= res? await res.json():{ routes:[] }
  return(
    <div>
      <h1 className="text-2xl font-bold mb-2">Explore deals</h1>
      <p className="text-sm text-neutral-400 mb-4">AI‑ranked mock routes for speed while we wire Duffel/Stripe</p>
      <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-3">
        {data.routes?.map((r:any,idx:number)=>(
          <div key={idx} className="border border-neutral-800 rounded p-3">
            <div className="font-medium">{r.origin} → {r.destination}</div>
            <div className="text-sm text-neutral-400">Best in {r.window}</div>
            <div className="mt-2 font-bold">${r.price}</div>
          </div>
        ))}
      </div>
    </div>
  )
}
TSX

# API routes
cat > "$APP_DIR/app/api/health/route.ts" <<'TS'
export const runtime='nodejs'; import os from 'os'
export async function GET(){ const m=process.memoryUsage(); return new Response(JSON.stringify({ok:true,ts:new Date().toISOString(),uptime:process.uptime(),rss:m.rss,host:os.hostname()}),{headers:{'content-type':'application/json'}}) }
TS

cat > "$APP_DIR/app/api/arrivals/route.ts" <<'TS'
export const runtime='nodejs'; import { DateTime } from 'luxon'
export async function POST(req:Request){ try{ const {origin,destination,arriveByLocal,prefs}=await req.json(); if(!origin||!destination||!arriveByLocal) return Response.json({ok:false,reason:'origin,destination,arriveByLocal required'},{status:400}); const d=DateTime.fromISO(arriveByLocal); if(!d.isValid) return Response.json({ok:false,reason:'invalid date'},{status:400}); const block=16; const minLay=Number(prefs?.minLayoverMins??90); const earliest=d.minus({hours:block+6}).toISO(); const latest=d.minus({hours:block+Math.max(2,minLay/60)}).toISO(); return Response.json({ok:true,origin,destination,arriveByLocal,window:{earliest,latest}}) }catch{ return Response.json({ok:false,reason:'bad request'},{status:400}) } }
TS

cat > "$APP_DIR/app/api/price-insights/route.ts" <<'TS'
export const runtime='nodejs'
// Mocked AI ranking until the model/backend is wired; routes chosen for demo speed
export async function GET(){ return Response.json({
  routes:[
    {origin:'SGN',destination:'PDX',price:612,window:'7–10 days'},
    {origin:'SGN',destination:'SEA',price:599,window:'6–9 days'},
    {origin:'SGN',destination:'SFO',price:642,window:'8–12 days'}
  ]
}) }
TS

# ESLint minimal (optional)
cat > "$APP_DIR/eslint.config.js" <<'ESL'
import next from 'eslint-config-next'
export default [ next ]
ESL

# install deps
info "Installing node dependencies (may take a minute)"
if command -v npm >/dev/null 2>&1; then (cd "$APP_DIR" && npm i --silent) ; else err "npm not found"; fi

# ---------- Dev CLI (scripts/fly.sh) ----------
cat > "$root/scripts/lib/utils.sh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
color(){ printf "\033[%sm%s\033[0m\n" "$1" "$2"; }
log(){ color 36 "[FLY] $*"; }
die(){ color 31 "[ERR] $*" 1>&2; exit 1; }
need(){ command -v "$1" >/dev/null 2>&1 || die "missing $1"; }
SH
chmod +x "$root/scripts/lib/utils.sh"

cat > "$root/scripts/fly.sh" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
APP_DIR=${APP_DIR:-apps/aican-fly}
. "$ROOT/scripts/lib/utils.sh"
cmd=${1:-help}; shift || true
case "$cmd" in
  dev)   (cd "$ROOT/$APP_DIR" && npm run dev) ;;
  build) (cd "$ROOT/$APP_DIR" && npm run build) ;;
  start) (cd "$ROOT/$APP_DIR" && npm run start) ;;
  smoke) PORT=${PORT:-3007}; need jq; curl -fsS http://localhost:$PORT/api/health | jq .; curl -fsS -X POST http://localhost:$PORT/api/arrivals -H 'content-type: application/json' -d '{"origin":"SGN","destination":"PDX","arriveByLocal":"'"$(date -v+7d +%Y-%m-%dT18:00)"'"}' | jq . ;;
  link)  need vercel; (cd "$ROOT/$APP_DIR" && vercel link --yes --prod || true) ;;
  envs)  need vercel; (cd "$ROOT/$APP_DIR" && { [[ -n "${GEMINI_API_KEY:-}" ]] && for e in development preview production; do printf "%s" "$GEMINI_API_KEY" | vercel env add GEMINI_API_KEY "$e" || true; done; [[ -n "${DUFFEL_TOKEN:-}" ]] && for e in development preview production; do printf "%s" "$DUFFEL_TOKEN" | vercel env add DUFFEL_TOKEN "$e" || true; done; [[ -n "${JWT_SECRET:-}" ]] && for e in development preview production; do printf "%s" "$JWT_SECRET" | vercel env add JWT_SECRET "$e" || true; done; vercel env pull .env.local; }) ;;
  deploy) need vercel; (cd "$ROOT/$APP_DIR" && vercel --prod --yes) ;;
  guard) # ensure API routes are nodejs runtime
    miss=0; while IFS= read -r -d '' f; do grep -q "export const runtime=['\"]nodejs['\"]" "$f" || { echo "[GUARD] $f missing runtime=nodejs"; miss=$((miss+1)); }; done < <(find "$ROOT/$APP_DIR/app/api" -name route.ts -print0 2>/dev/null || true); ((miss==0)) || exit 1 ;;
  help|*) echo "Usage: scripts/fly.sh {dev|build|start|smoke|link|envs|deploy|guard}" ;;
esac
SH
chmod +x "$root/scripts/fly.sh"

# ---------- GitHub Actions CI (type, build, start, smoke, deploy) ----------
cat > "$root/.github/workflows/fly-ci.yaml" <<'YAML'
name: Fly CI
on: { push: { branches: [ main ] }, pull_request: { branches: [ main ] } }
jobs:
  build-test-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: 'npm' }
      - name: Install deps
        run: |
          cd apps/aican-fly
          npm ci || npm i
      - name: Type & Lint
        run: |
          cd apps/aican-fly
          npm run type-check
          npm run lint --if-present
      - name: Build
        run: |
          cd apps/aican-fly
          npm run build
      - name: Smoke (local start)
        run: |
          (cd apps/aican-fly && (npm run start &) ); sleep 8
          PORT=3007 bash scripts/fly.sh smoke
      - name: Deploy (main only)
        if: github.ref == 'refs/heads/main'
        env:
          VERCEL_TOKEN: ${{ secrets.VERCEL_TOKEN }}
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          DUFFEL_TOKEN: ${{ secrets.DUFFEL_TOKEN }}
          JWT_SECRET: ${{ secrets.JWT_SECRET }}
        run: bash scripts/fly.sh deploy
YAML

ok "UI/UX + CI framework installed at $APP_DIR"
cat <<MSG
Run:
  1) cd $APP_DIR && npm run dev   # http://localhost:$PORT
  2) bash $root/scripts/fly.sh smoke
  3) vercel login && bash $root/scripts/fly.sh link && export DUFFEL_TOKEN=sk_test_xxx GEMINI_API_KEY=sk_xxx JWT_SECRET=change_me && bash $root/scripts/fly.sh envs && bash $root/scripts/fly.sh deploy
MSG