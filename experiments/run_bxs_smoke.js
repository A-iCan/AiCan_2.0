// Node-only smoke to ensure engine invariants. Jules subagents can extend this.
import fs from 'node:fs';

const src = fs.readFileSync('./bxs-advisor-ais/main.js','utf-8');
const sandbox = { exports:{} };

// Quick-and-dirty module execution (no DOM parts)
const wrapped = `
  const module = {};
  ${src}
  export default (typeof _test_eval === 'function') ? _test_eval : null;`;
await fs.promises.writeFile('.tmp_eval.mjs', wrapped, 'utf-8');
const mod = await import(process.cwd()+'/.tmp_eval.mjs');
if (!mod.default) { console.error("No _test_eval function found."); process.exit(1); }
const res = await mod.default();
console.log("Smoke:", res);

