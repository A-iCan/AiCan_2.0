import https from 'node:https';
import { spawnSync } from 'node:child_process';

function postJSON(host, path, headers, body) {
  return new Promise((resolve, reject) => {
    const req = https.request({ host, path, method: 'POST', headers }, res => {
      let data=''; res.on('data', c=>data+=c); res.on('end', ()=>resolve({status:res.statusCode, body:data}));
    });
    req.on('error', reject);
    req.write(JSON.stringify(body));
    req.end();
  });
}

export async function callGemini(prompt) {
  if (!process.env.GEMINI_API_KEY) return { model:'gemini', error:'GEMINI_API_KEY not set' };
  const body = { contents:[{parts:[{text: prompt}]}] };
  const r = await postJSON('generativelanguage.googleapis.com',
    `/v1beta/models/gemini-1.5-pro:generateContent?key=${process.env.GEMINI_API_KEY}`,
    {'Content-Type':'application/json'}, body);
  let text = ''; try { text = JSON.parse(r.body)?.candidates?.[0]?.content?.parts?.[0]?.text || '';} catch {}
  return { model:'gemini', status:r.status, text };
}

export async function callOpenAI(prompt) {
  if (!process.env.OPENAI_API_KEY) return { model:'gpt', error:'OPENAI_API_KEY not set' };
  const body = { model:'gpt-4o-mini', messages:[{role:'user', content: prompt}] };
  const r = await postJSON('api.openai.com','/v1/chat/completions',
    {'Authorization':`Bearer ${process.env.OPENAI_API_KEY}`,'Content-Type':'application/json'}, body);
  let text = ''; try { text = JSON.parse(r.body)?.choices?.[0]?.message?.content || '';} catch {}
  return { model:'gpt', status:r.status, text };
}

export async function callClaudeCLI(prompt) {
  const cmd = process.env.CLAUDE_CMD || 'bin/tu-claude-yes';
  const out = spawnSync('bash', ['-lc', `${cmd} "${prompt.replace(/"/g,'\\\"')}"`], { encoding:'utf8' });
  return { model:'claude', status: out.status===0?200:500, text: out.stdout.trim() || out.stderr.trim() };
}
