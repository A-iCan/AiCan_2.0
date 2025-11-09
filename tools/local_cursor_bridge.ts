// tools/local_cursor_bridge.ts
// Minimal Actions-DOWN mirror of .github/workflows/cursor-bridge.yml
// - Polls Team Bus #525 for new DIRECTIVEs
// - Writes docs/cursor_tasks/cursor_task_<correlation_id>.md
// - Commits and pushes
//
// ENV required:
//   GH_TOKEN           - fine-scoped PAT or GitHub App token
//   REPO               - e.g. "A-iCan/AiCan_2.0" (default)
//   ISSUE              - e.g. "525" (default)
//   TASKS_DIR          - e.g. "docs/cursor_tasks" (default)
import { execSync } from 'node:child_process';

const GH_TOKEN = process.env.GH_TOKEN;
const REPO = process.env.REPO || 'A-iCan/AiCan_2.0';
const ISSUE = process.env.ISSUE || '525';
const TASKS_DIR = process.env.TASKS_DIR || 'docs/cursor_tasks';
const STATE_FILE = 'tools/local_cursor_bridge_state.json';

if (!GH_TOKEN) {
  console.error('GH_TOKEN not set'); process.exit(1);
}

async function gh(path: string, init?: RequestInit) {
  const res = await fetch(`https://api.github.com${path}`, {
    ...init,
    headers: {
      Authorization: `Bearer ${GH_TOKEN}`,
      Accept: 'application/vnd.github.v3+json',
      'Content-Type': 'application/json',
      ...(init?.headers || {})
    }
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res;
}

function extractFirstBusBlock(text: string): string | null {
  // Find first ```bus ... ``` block
  const start = text.indexOf('```bus');
  if (start < 0) return null;
  const end = text.indexOf('```', start + 6);
  if (end < 0) return null;
  const block = text.slice(start + 6, end).trim();
  return block || null;
}

async function loadState(): Promise<{ seen: string[] }> {
  try {
    const fs = await import('node:fs/promises');
    const s = await fs.readFile(STATE_FILE, 'utf-8');
    return JSON.parse(s);
  } catch {
    return { seen: [] };
  }
}

async function saveState(state: { seen: string[] }) {
  const fs = await import('node:fs/promises');
  await fs.mkdir('tools', { recursive: true });
  await fs.writeFile(STATE_FILE, JSON.stringify(state, null, 2), 'utf-8');
}

async function run() {
  const res = await gh(`/repos/${REPO}/issues/${ISSUE}/comments?per_page=30&sort=created&direction=desc`);
  const comments = await res.json() as Array<{ body: string }>;

  const state = await loadState();
  const seen = new Set(state.seen);

  for (const c of comments) {
    const block = extractFirstBusBlock(c.body || '');
    if (!block) continue;
    let msg: any;
    try { msg = JSON.parse(block); } catch { continue; }
    if (msg?.schema !== 'v3' || msg?.type !== 'DIRECTIVE' || !msg?.correlation_id) continue;
    const cid: string = msg.correlation_id;
    if (seen.has(cid)) continue;

    // Prepare cursor task file (match GH workflow output)
    const fs = await import('node:fs/promises');
    await fs.mkdir(TASKS_DIR, { recursive: true });
    const out = `${TASKS_DIR}/cursor_task_${cid}.md`;
    const title = (msg.payload?.action ?? 'directive').toString();
    const priority = (msg.priority ?? 'P2').toString();
    const pointers = msg.pointers && typeof msg.pointers === 'object'
      ? Object.entries(msg.pointers).map(([k, v]) => `- **${k}**: ${String(v)}`).join('\n')
      : 'None';

    const content = `# Cursor Task: ${title}

**Correlation ID:** \`${cid}\`  
**Priority:** \`${priority}\`  
**Source:** Team Bus #${ISSUE} (schema v3, pointers-only)  
**Generated:** ${new Date().toISOString()}

## What to do
1) Review the directive on Team Bus #${ISSUE}.  
2) Execute using the authoritative pointers below.  
3) Post a STATUS update (schema v3, \`\`\`bus fence\`\`\`) with evidence.

## Pointers

${pointers}

## Definition of done
- [ ] Directive requirements satisfied
- [ ] Tests updated / executed as required
- [ ] STATUS posted to Team Bus with correlation ID \`${cid}\`
`;

    await fs.writeFile(out, content, 'utf-8');

    // Commit and push (no-op if nothing changed)
    try {
      execSync(`git add "${out}"`, { stdio: 'inherit' });
      execSync(`git -c user.name="cursor-local-bridge" -c user.email="cursor-local-bridge@users.noreply.github.com" commit -m "chore(local-bridge): add task for ${cid}"`, { stdio: 'inherit' });
      execSync('git push', { stdio: 'inherit' });
    } catch {
      // ignore (e.g., nothing to commit)
    }

    // Record as seen
    seen.add(cid);
  }

  await saveState({ seen: Array.from(seen).slice(-1000) });
  console.log('local_cursor_bridge: done');
}

run().catch(err => { console.error(err); process.exit(1); });

