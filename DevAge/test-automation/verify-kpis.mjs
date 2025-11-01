import fs from 'node:fs';
import path from 'node:path';

const lockDir = process.argv.includes('--lock') ? process.argv[process.argv.indexOf('--lock')+1] : 'outcome_locks';
const locks = fs.readdirSync(lockDir).filter(f=>f.endsWith('.json'));
if (!locks.length) { console.log('No outcome locks found. OK.'); process.exit(0); }

let failed = false;
for (const f of locks) {
  const x = JSON.parse(fs.readFileSync(path.join(lockDir,f),'utf8'));
  const P0 = x.gates?.P0 || { capture_rate_pct: 95 };
  const P1 = x.gates?.P1 || { slide_sync_error_ms: 200 };
  const P2 = x.gates?.P2 || { render_time_s: 90 };

  // P0: Audio parity gate (CRITICAL)
  if (x.audio_parity === false || (x.image_count && x.audio_count && x.image_count !== x.audio_count)) {
    console.error('P0 FAIL audio_parity - images:', x.image_count, 'audio:', x.audio_count);
    failed = true;
  }

  if (x.capture_rate_pct < P0.capture_rate_pct) { console.error('P0 FAIL capture_rate_pct', x.capture_rate_pct, '<', P0.capture_rate_pct); failed = true; }
  if (x.slide_sync_error_ms > P1.slide_sync_error_ms) { console.error('P1 FAIL slide_sync_error_ms', x.slide_sync_error_ms, '>', P1.slide_sync_error_ms); failed = true; }
  if (x.render_time_s > P2.render_time_s) { console.error('P2 FAIL render_time_s', x.render_time_s, '>', P2.render_time_s); failed = true; }
}
process.exit(failed ? 1 : 0);
