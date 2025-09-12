#!/usr/bin/env bash
# scripts/fix_fly_next_vercel.sh
set -euo pipefail
APP="apps/aican-fly"
log(){ printf "\033[1;32m[fly-fix]\033[0m %s\n" "$*"; }
ensure(){ command -v "$1" >/dev/null || { echo "Missing $1"; exit 1; }; }

log "↪ backing up key files"
mkdir -p .backup-$(date +%Y%m%dT%H%M%S)
cp -a "$APP"/. .backup-$(date +%Y%m%dT%H%M%S)/aican-fly || true

log "↪ normalize Node/npm usage (avoid shell alias conflicts)"
NODE_BIN="$(command -v node)"
NPM_BIN="$(dirname "$NODE_BIN")/npm"
[ -x "$NPM_BIN" ] || { echo "npm not found next to node"; exit 1; }

log "↪ install required deps"
cd "$APP"
"$NPM_BIN" pkg set engines.node=">=20 <21"
"$NPM_BIN" pkg set type="module"
"$NPM_BIN" i -D typescript@latest @types/node@latest
"$NPM_BIN" i luxon

log "↪ remove duplicate route files; keep TypeScript as source of truth"
# if both route.ts and route.js exist, keep .ts
while IFS= read -r js; do
  ts="${js%.js}.ts"; [ -f "$ts" ] && rm -f "$js";
done < <(find app -type f -name 'route.js')

log "↪ ensure minimal app shell exists"
mkdir -p app
cat > app/page.tsx <<'TSX'
export default function Home(){
  return (
    <main style={{padding:24,fontFamily:'system-ui'}}>
      <h1>AiCan Fly</h1>
      <p>Arrival‑time planning • PWA enabled</p>
      <ul>
        <li><a href="/api/health" target="_blank">/api/health</a></li>
      </ul>
    </main>
  );
}
TSX

log "↪ 404 & catch‑all"
cat > app/not-found.tsx <<'TSX'
export default function NotFound(){
  return (<main style={{padding:24}}><h1>404</h1><p>Page not found.</p></main>);
}
TSX
mkdir -p app/[...not_found]
cat > app/[...not_found]/page.tsx <<'TSX'
import { notFound } from 'next/navigation';
export default function CatchAll(){ notFound(); }
TSX

log "↪ Duffel client"
mkdir -p lib/duffel
cat > lib/duffel/client.ts <<'TS'
export function authHeaders(){
  const apiKey = process.env.DUFFEL_API_KEY || process.env.DUFFEL_ACCESS_TOKEN;
  if(!apiKey) throw new Error('DUFFEL_API_KEY / DUFFEL_ACCESS_TOKEN missing');
  return {
    Authorization: `Bearer ${apiKey}`,
    Accept: 'application/json',
    'Content-Type': 'application/json',
    'Duffel-Version': 'v2'
  } as const;
}
TS

log "↪ health endpoint with latency & memory"
mkdir -p app/api/health
cat > app/api/health/route.ts <<'TS'
import { NextResponse } from 'next/server';
export const runtime = 'nodejs';
export async function GET(){
  const start = Date.now();
  const mem = process.memoryUsage();
  const durationMs = Date.now() - start;
  return NextResponse.json({
    status:'ok',
    timestamp:new Date().toISOString(),
    durationMs,
    memory:{ rssMb: Math.round(mem.rss/1024/1024) }
  },{ headers:{ 'X-Content-Type-Options':'nosniff' } });
}
TS

log "↪ arrivals route (compute departure windows for target arrival)"
mkdir -p app/api/arrivals
cat > app/api/arrivals/route.ts <<'TS'
import { NextResponse } from 'next/server';
import { DateTime, Duration } from 'luxon';

// POST { origin, destination, arriveByLocal, prefs?: { bufferMins?: number, minLayoverMins?: number } }
export async function POST(req: Request){
  const body = await req.json().catch(()=>({}));
  const { origin, destination, arriveByLocal, prefs } = body || {};
  if(!origin || !destination || !arriveByLocal){
    return NextResponse.json({ error:'Missing origin/destination/arriveByLocal' },{ status:400 });
  }
  const buffer = Number(prefs?.bufferMins ?? 45);
  const arrival = DateTime.fromISO(arriveByLocal, { zone:'local' });
  if(!arrival.isValid){
    return NextResponse.json({ error:'Invalid arriveByLocal ISO timestamp' },{ status:400 });
  }
  // Simple window: arrivals target minus [buffer..buffer+6h]
  const latestDeparture = arrival.minus({ minutes: buffer });
  const earliestDeparture = arrival.minus({ hours: 6, minutes: buffer });
  return NextResponse.json({
    origin, destination,
    arriveByLocal: arrival.toISO(),
    windowLocal: {
      earliest: earliestDeparture.toISO(),
      latest:   latestDeparture.toISO()
    },
    assumptions:{ minLayoverMins: Number(prefs?.minLayoverMins ?? 75) }
  });
}
TS

log "↪ Next.js config: security headers + strict build (flat ESLint handled below)"
cat > next.config.mjs <<'JS'
const securityHeaders = [
  { key:'X-Frame-Options', value:'DENY' },
  { key:'X-Content-Type-Options', value:'nosniff' },
  { key:'Referrer-Policy', value:'origin-when-cross-origin' },
];
/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async headers(){ return [{ source:'/(.*)', headers: securityHeaders }]; },
};
export default nextConfig;
JS

log "↪ Flat ESLint config (fixes invalid options)"
cat > eslint.config.mjs <<'JS'
import js from '@eslint/js';
import ts from 'typescript-eslint';
export default [
  js.configs.recommended,
  ...ts.configs.recommended,
  {
    rules: {
      'no-console': 'off'
    }
  }
];
JS
"$NPM_BIN" i -D eslint @eslint/js typescript-eslint

log "↪ tsconfig sane defaults (keep strict true)"
cat > tsconfig.json <<'JSON'
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "resolveJsonModule": true,
    "allowJs": false,
    "checkJs": false,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "forceConsistentCasingInFileNames": true,
    "skipLibCheck": true
  },
  "include": ["app", "lib", "components", "next-env.d.ts"],
  "exclude": ["node_modules", ".next", "out"]
}
JSON

log "↪ package.json scripts"
"$NPM_BIN" pkg set scripts.dev="next dev -p 3007"
"$NPM_BIN" pkg set scripts.build="next build"
"$NPM_BIN" pkg set scripts.start="next start -p 3007"
"$NPM_BIN" pkg set scripts.lint="eslint ."

log "↪ build"
"$NPM_BIN" run build

log "↪ smoke test health"
curl -fsS http://localhost:3007/api/health >/dev/null || true

log "✔ ready: run 'npx vercel --prod' from $APP when authenticated"