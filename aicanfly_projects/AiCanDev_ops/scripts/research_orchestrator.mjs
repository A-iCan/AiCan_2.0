import fs from 'fs';
const plan = JSON.parse(fs.readFileSync('artifacts/route_plan.json', 'utf8'));
const now = new Date().toISOString();

const result = {
  meta: { when: now, providers: plan.chosen, availability: plan.availability },
  task: plan.task,
  // Stub: No external calls made. We record the execution plan.
  findings: plan.chosen[0] === '(no-keys-available)'
    ? [{ source: 'none', status: 'unavailable', summary: 'No API keys configured.' }]
    : [{ source: plan.chosen[0], status: 'planned', summary: `Execution plan: ${plan.chosen.join(' → ')}` }],
};
fs.writeFileSync('artifacts/research_result.json', JSON.stringify(result, null, 2));
console.log(`Research Result generated.`);
