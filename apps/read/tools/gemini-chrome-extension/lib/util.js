// lib/util.js
// Small helpers: hashing, CSS url() rewrite, HTML sanitize, base64, ZIP (store-only)

// ——— base64 helpers ———
export function b64ToUint8(b64) {
  const bin = atob(b64);
  const u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  return u8;
}

export function uint8ToB64(u8) {
  let s = ""; for (let i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]);
  return btoa(s);
}

// ——— sha256 (fast-enough JS) ———
// Minimal SHA-256 (Uint8Array in, hex out). Source: compact implementation (public domain style)
export async function sha256Hex(u8) {
  const digest = await crypto.subtle.digest('SHA-256', u8);
  const b = new Uint8Array(digest);
  return [...b].map(x => x.toString(16).padStart(2,'0')).join('');
}

// ——— mime/ext helpers ———
export function guessExt(contentType = 'application/octet-stream', fallback = 'bin') {
  const map = {
    'image/png': 'png',
    'image/jpeg': 'jpg',
    'image/jpg': 'jpg',
    'image/webp': 'webp',
    'image/svg+xml': 'svg',
    'audio/ogg': 'ogg',
    'audio/mpeg': 'mp3',
    'audio/wav': 'wav',
    'text/css': 'css'
  };
  return map[contentType] || fallback;
}

export function absolutize(base, href) {
  try { return new URL(href, base).toString(); } catch { return href; }
}

export function rewriteUrlsInCss(cssText, mapper) {
  return cssText.replace(/url\(([^)]+)\)/g, (m, p1) => {
    const raw = p1.trim().replace(/^['"]|['"]$/g, '');
    return `url(${JSON.stringify(mapper(raw))})`;
  });
}

export function simpleSanitizeHtml(html) {
  // remove <script>...</script> tags (very basic; good enough for local preview)
  return html.replace(/<script[\s\S]*?>[\s\S]*?<\/script>/gi, '');
}

// ——— inline JSON collectors ———
export function collectInlineJSON(html) {
  const out = [];
  const re = /<script([^>]*)>([\s\S]*?)<\/script>/gi;
  let m;
  while ((m = re.exec(html))) {
    const attrs = m[1] || '';
    const body = (m[2] || '').trim();
    if (/type\s*=\s*"application\/(ld\+json|json)"/i.test(attrs) || /id\s*=\s*"(data|story|config|__NEXT_DATA__|__APOLLO_STATE__)"/i.test(attrs)) {
      try { out.push({ attrs, json: JSON.parse(body) }); } catch {}
    }
  }
  return out;
}

export function heuristicsForStory(jsonBlocks) {
  for (const b of jsonBlocks) {
    const j = b.json; if (!j || typeof j !== 'object') continue;
    const keys = Object.keys(j).join(' ').toLowerCase();
    if (/(story|slides|pages|narration|audio|image)/.test(keys)) return j;
  }
  return null;
}

// ——— ZIP (store-only) ———
// minimal ZIP writer: no compression (method=0), CRC32 required
const CRC_TABLE = (() => {
  let c, table = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { c = n; for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1); table[n] = c >>> 0; }
  return table;
})();

function crc32(u8) {
  let c = ~0;
  for (let i = 0; i < u8.length; i++) c = CRC_TABLE[(c ^ u8[i]) & 0xFF] ^ (c >>> 8);
  return (~c) >>> 0;
}

function le32(n) { const b = new Uint8Array(4); new DataView(b.buffer).setUint32(0, n >>> 0, true); return b; }
function le16(n) { const b = new Uint8Array(2); new DataView(b.buffer).setUint16(0, n & 0xFFFF, true); return b; }

function dosDateTime(d = new Date()) {
  const time = ((d.getHours() << 11) | (d.getMinutes() << 5) | (Math.floor(d.getSeconds()/2))) & 0xFFFF;
  const date = ((((d.getFullYear()-1980) & 0x7F) << 9) | ((d.getMonth()+1) << 5) | d.getDate()) & 0xFFFF;
  return { time, date };
}

export async function zipStore(files) {
  // files: [{ name: 'path/in/zip', data: Uint8Array }]
  const encoder = new TextEncoder();
  const chunks = [];
  const central = [];
  let offset = 0;
  const { time, date } = dosDateTime();

  for (const f of files) {
    const nameBytes = encoder.encode(f.name);
    const crc = crc32(f.data);
    const size = f.data.length;

    // local file header
    const lf = [
      0x50,0x4B,0x03,0x04,   // signature
      0x14,0x00,             // version needed
      0x00,0x00,             // flags
      0x00,0x00,             // method=0 (store)
      ...le16(time),         // last mod time
      ...le16(date),         // last mod date
      ...le32(crc),          // crc32
      ...le32(size),         // comp size
      ...le32(size),         // uncomp size
      ...le16(nameBytes.length),
      0x00,0x00              // extra len
    ];
    chunks.push(new Uint8Array(lf));
    chunks.push(nameBytes);
    chunks.push(f.data);

    // central directory header (gathers later)
    const cd = [
      0x50,0x4B,0x01,0x02,   // signature
      0x17,0x03,             // version made by
      0x14,0x00,             // version needed
      0x00,0x00,             // flags
      0x00,0x00,             // method
      ...le16(time), ...le16(date),
      ...le32(crc), ...le32(size), ...le32(size),
      ...le16(nameBytes.length), 0x00,0x00, 0x00,0x00, // name, extra, comment
      0x00,0x00, 0x00,0x00, // disk/start attrs
      0x00,0x00,0x00,0x00,  // ext attrs
      ...le32(offset)       // local header offset
    ];
    central.push(new Uint8Array(cd));
    central.push(nameBytes);

    // advance offset
    offset += 30 + nameBytes.length + size;
  }

  const sizeOfCentral = central.reduce((n,a)=> n+a.length, 0);
  const startOfCentral = offset;

  // EOCD
  const eocd = new Uint8Array([
    0x50,0x4B,0x05,0x06,
    0x00,0x00,0x00,0x00, // disk nums
    ...le16(files.length), ...le16(files.length),
    ...le32(sizeOfCentral),
    ...le32(startOfCentral),
    0x00,0x00 // comment len
  ]);

  const allParts = [...chunks, ...central, eocd];
  const total = allParts.reduce((n,a)=> n+a.length, 0);
  const out = new Uint8Array(total);
  let p = 0; for (const a of allParts) { out.set(a, p); p += a.length; }
  return new Blob([out], { type: 'application/zip' });
}

