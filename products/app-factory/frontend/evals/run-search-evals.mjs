import fs from 'node:fs'
const cases = JSON.parse(fs.readFileSync(new URL('./search-evals.json', import.meta.url)))
const base = process.env.FLY_DEV_URL ?? 'http://localhost:3000'
const results = []
for (const c of cases) {
  const res = await fetch(`${base}/api/search`, {
    method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(c)
  })
  results.push({ case: c.case, status: res.status, body: await res.json() })
}
console.log(JSON.stringify({ count: results.length, results }, null, 2))
